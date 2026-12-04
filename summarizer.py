import os
import base64
import pickle
import requests
import traceback
import time
from googleapiclient.discovery import build

# --- SECURE CONFIGURATION ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

# One secret per Gmail account. To add another, list it here and in schedule.yml.
GMAIL_TOKEN_NAMES = ["GMAIL_TOKEN", "GMAIL_TOKEN_2"]
MAX_EMAILS_PER_ACCOUNT = 50
TELEGRAM_LIMIT = 3500  # Telegram rejects over 4096, and counts most emojis as two

OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"

# Tried in order. Only use ":free" IDs or "openrouter/free" here: anything else is billed.
# Free models get retired often, so "openrouter/free" (picks any live free model) stays last.
FREE_MODELS = [
    "google/gemma-4-31b-it:free",
    "nvidia/nemotron-3-ultra-550b-a55b:free",
    "openrouter/free",
]

def get_gmail_service(name, token_b64):
    token_b64 = "".join(token_b64.split())  # Ignore spaces and line breaks picked up when copying
    try:
        creds = pickle.loads(base64.b64decode(token_b64, validate=True))
    except Exception as e:
        raise ValueError(
            f"{name} is not a complete token (it has {len(token_b64)} characters). "
            "It was probably cut off when copied: run get_token.py again and paste the whole token."
        ) from e
    return build('gmail', 'v1', credentials=creds)

def fetch_emails(service):
    # All unread emails from the last 2 days (Gmail leaves out spam and trash)
    query = "newer_than:2d is:unread"
    print(f"DEBUG: Searching Gmail with query: {query}")
    
    results = service.users().messages().list(userId='me', q=query, maxResults=MAX_EMAILS_PER_ACCOUNT).execute()
    messages = results.get('messages', [])
    
    if not messages:
        return ""
    
    email_data = ""
    for msg in messages:
        try:
            m = service.users().messages().get(userId='me', id=msg['id']).execute()
            headers = m.get('payload', {}).get('headers', [])
            subject = next((h['value'] for h in headers if h['name'] == 'Subject'), "No Subject")
            sender = next((h['value'] for h in headers if h['name'] == 'From'), "Unknown")
            snippet = m.get('snippet', '')
            email_data += f"From: {sender}\nSubject: {subject}\nSnippet: {snippet}\n---\n"
        except Exception as e:
            print(f"DEBUG: Skipping message {msg['id']} due to error: {e}")
            continue
    
    return email_data

def fetch_all_accounts():
    """Read every configured account. Returns (emails, names of accounts that failed)"""
    tokens = {name: os.getenv(name) for name in GMAIL_TOKEN_NAMES}
    tokens = {name: token for name, token in tokens.items() if token}
    if not tokens:
        raise ValueError("GMAIL_TOKEN secret is missing!")

    content = ""
    failed = []
    last_error = None
    for name, token in tokens.items():
        try:
            content += fetch_emails(get_gmail_service(name, token))
            print(f"DEBUG: {name} read successfully.")
        except Exception as e:
            # One broken login shouldn't cost you the other accounts' digest
            print(f"DEBUG: {name} failed: {e}")
            failed.append(name)
            last_error = e

    if len(failed) == len(tokens):
        raise RuntimeError(f"Could not read any Gmail account. Last error: {last_error}")
    return content, failed

def split_message(message):
    """Split a long message at line breaks so that each part fits in Telegram"""
    parts = []
    while len(message) > TELEGRAM_LIMIT:
        cut = message.rfind("\n", 1, TELEGRAM_LIMIT)
        if cut == -1:
            cut = TELEGRAM_LIMIT
        parts.append(message[:cut])
        message = message[cut:].lstrip("\n")
    if message:
        parts.append(message)
    return parts

def send_telegram(message):
    for part in split_message(message):
        send_telegram_part(part)

def send_telegram_part(message):
    """Helper function to handle Telegram sending with Markdown fallback"""
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID, 
        "text": message, 
        "parse_mode": "Markdown"
    }
    
    tg_res = requests.post(url, data=payload)
    if not tg_res.ok:
        print("DEBUG: Telegram Markdown failed. Retrying with plain text...")
        payload.pop("parse_mode")
        tg_res = requests.post(url, data=payload)
    
    if tg_res.ok:
        print("DEBUG: Telegram message sent successfully!")
    else:
        print(f"ERROR: Telegram failed completely: {tg_res.text}")

def call_model(model, prompt):
    """Send the prompt to one OpenRouter model and return its text"""
    res = requests.post(
        OPENROUTER_URL,
        headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
        json={"model": model, "messages": [{"role": "user", "content": prompt}]},
        timeout=180,
    )
    try:
        data = res.json()
    except ValueError:
        data = {}
    choice = (data.get("choices") or [{}])[0]

    # OpenRouter can report an upstream failure inside a 200 response.
    # Log only its message: the full body can include account details.
    error = data.get("error") or choice.get("error") or {}
    reason = f"{res.status_code} {error.get('message', '')}".strip()
    if res.status_code in (401, 402):
        # Bad key or account problem: another model won't help
        raise PermissionError(f"OpenRouter rejected the API key/account: {reason}")
    if not res.ok or error:
        raise RuntimeError(f"{model} failed: {reason}")

    text = (choice.get("message") or {}).get("content")
    if not text or not text.strip():
        raise RuntimeError(f"{model} returned an empty response.")
    return text.strip()

def generate_summary(prompt):
    """Try each free model in turn, for up to 3 rounds"""
    if not OPENROUTER_API_KEY:
        raise ValueError("OPENROUTER_API_KEY secret is missing!")

    max_rounds = 3
    last_error = None
    for attempt in range(max_rounds):
        for model in FREE_MODELS:
            try:
                text = call_model(model, prompt)
                print(f"DEBUG: Summary generated by {model}.")
                return text
            except (RuntimeError, requests.RequestException) as e:
                print(f"DEBUG: {e}")
                last_error = e
        if attempt < max_rounds - 1:
            wait_time = (attempt + 1) * 15  # Wait 15s, then 30s
            print(f"DEBUG: All free models failed. Retrying in {wait_time}s...")
            time.sleep(wait_time)

    raise RuntimeError(f"All free models failed. Last error: {last_error}")

def summarize_and_send():
    try:
        content, failed_accounts = fetch_all_accounts()
        
        if not content:
            message_text = "No new emails found in the last 2 days. ☕"
            print("DEBUG: No content found.")
        else:
            print(f"DEBUG: Content found ({len(content)} chars). Sending to OpenRouter...")
            prompt = (
                "Summarize these emails into clear bullet points. "
                "Group by topic (e.g., Personal, University, Tech, Fashion). Use emojis. "
                "Keep it concise for a mobile screen.\n\n" + content
            )
            
            summary = generate_summary(prompt)
            message_text = f"📧 *Your Email Digest*\n\n{summary}"

        if failed_accounts:
            # Plain names in backticks: a bare "_" would break Telegram Markdown
            names = ", ".join(f"`{name}`" for name in failed_accounts)
            message_text += f"\n\n⚠️ Could not read: {names}. The Gmail login may have expired."

        # Send the final result
        send_telegram(message_text)

    except Exception as e:
        print("!!! CRITICAL ERROR !!!")
        traceback.print_exc()
        
        # --- FAILURE NOTIFICATION ---
        fail_msg = f"❌ Summarizer crashed. Error: {str(e)[:300]}"
            
        try:
            send_telegram(fail_msg)
        except:
            pass
            
        exit(1)

if __name__ == "__main__":
    summarize_and_send()
