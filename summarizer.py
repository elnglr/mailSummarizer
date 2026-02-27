import os
import base64
import pickle
import requests
import traceback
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
    query = "(category:promotions OR category:updates OR from:substack.com) newer_than:7d"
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


def summarize_and_send():
    # Fix 1: Set the API version at the Client level, not the call level
    client = genai.Client(
        api_key=GEMINI_API_KEY,
        http_options={'api_version': 'v1beta'}
    )
    
    try:
        service = get_gmail_service()
        content = fetch_marketing_emails(service)
        
        if not content:
            message_text = "No new newsletters found in the last 7 days. ☕"
            print("DEBUG: No content found.")
        else:
            print(f"DEBUG: Content found ({len(content)} chars). Sending to Gemini...")
            prompt = (
                "Summarize these newsletters into clear bullet points. "
                "Group by topic (e.g., Tech, Fashion, Crypto). Use emojis. "
                "Keep it concise for a mobile screen.\n\n" + content
            )
            
            # Fix 2: Use the model string without the 'models/' prefix 
            # as the SDK usually adds it automatically.
            response = client.models.generate_content(
                model='gemini-1.5-flash', 
                contents=prompt
            )
            
            if not response.text:
                raise ValueError("Gemini returned an empty response.")
                
            message_text = f"📧 *Your Newsletter Digest*\n\n{response.text}"
            print("DEBUG: Summary generated successfully.")

        # --- TELEGRAM SENDING (Keep this as is, it's good!) ---
        print("DEBUG: Sending to Telegram...")
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID, 
            "text": message_text, 
            "parse_mode": "Markdown"
        }
        
        tg_res = requests.post(url, data=payload)
        if not tg_res.ok:
            print(f"DEBUG: Telegram Markdown failed. Retrying with plain text...")
            payload.pop("parse_mode")
            tg_res = requests.post(url, data=payload)
            
        if tg_res.ok:
            print("DEBUG: Telegram message sent successfully!")
        else:
            print(f"ERROR: Telegram failed completely: {tg_res.text}")

    except Exception as e:
        print("!!! CRITICAL ERROR !!!")
        traceback.print_exc()
        exit(1)
if __name__ == "__main__":
    summarize_and_send()
        
