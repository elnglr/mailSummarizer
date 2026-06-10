import os
import base64
import pickle
import requests
import traceback
import time
from google import genai
from googleapiclient.discovery import build

# --- SECURE CONFIGURATION ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def get_gmail_service():
    try:
        token_b64 = os.getenv("GMAIL_TOKEN")
        if not token_b64:
            raise ValueError("GMAIL_TOKEN secret is missing!")
        creds_data = base64.b64decode(token_b64)
        creds = pickle.loads(creds_data)
        return build('gmail', 'v1', credentials=creds)
    except Exception as e:
        print(f"DEBUG: Failed to initialize Gmail service: {e}")
        raise

def fetch_marketing_emails(service):
    # Updated query: only fetch unread emails from the last 2 days
    query = "(category:promotions OR category:updates OR from:substack.com) newer_than:2d is:unread"
    print(f"DEBUG: Searching Gmail with query: {query}")
    
    results = service.users().messages().list(userId='me', q=query, maxResults=25).execute()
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

def send_telegram(message):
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

def summarize_and_send():
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    try:
        service = get_gmail_service()
        content = fetch_marketing_emails(service)
        
        if not content:
            message_text = "No new newsletters found in the last 2 days. ☕"
            print("DEBUG: No content found.")
        else:
            print(f"DEBUG: Content found ({len(content)} chars). Sending to Gemini...")
            prompt = (
                "Summarize these newsletters into clear bullet points. "
                "Group by topic (e.g., Tech, Fashion, Crypto). Use emojis. "
                "Keep it concise for a mobile screen.\n\n" + content
            )
            
            # --- RETRY LOGIC FOR 503 / SERVER ERRORS ---
            response = None
            max_retries = 3
            for attempt in range(max_retries):
                try:
                    response = client.models.generate_content(
                        model='gemini-flash-latest', 
                        contents=prompt
                    )
                    break  # Success!
                except Exception as e:
                    error_msg = str(e)
                    # If server is busy (503) or rate limited (429), we wait and retry
                    if ("503" in error_msg or "429" in error_msg) and attempt < max_retries - 1:
                        wait_time = (attempt + 1) * 15 # Wait 15s, then 30s
                        print(f"DEBUG: Gemini busy or rate-limited. Retrying in {wait_time}s...")
                        time.sleep(wait_time)
                    else:
                        print("DEBUG: Final attempt failed or non-retryable error.")
                        raise e
            
            if not response or not response.text:
                raise ValueError("Gemini returned an empty response.")
                
            message_text = f"📧 *Your Newsletter Digest*\n\n{response.text}"
            print("DEBUG: Summary generated successfully.")

        # Send the final result
        send_telegram(message_text)

    except Exception as e:
        print("!!! CRITICAL ERROR !!!")
        traceback.print_exc()
        
        # --- FAILURE NOTIFICATION ---
        # If it specifically failed due to Google being busy, tell the user
        if "503" in str(e):
            fail_msg = "⚠️ Gemini is currently overloaded (503). I tried 3 times but couldn't get your summary. Try again later!"
        else:
            fail_msg = f"❌ Summarizer crashed. Error: {str(e)[:100]}"
            
        try:
            send_telegram(fail_msg)
        except:
            pass
            
        exit(1)

if __name__ == "__main__":
    summarize_and_send()
