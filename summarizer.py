import os
import base64
import pickle
import requests
from google import genai
from googleapiclient.discovery import build

# --- SECURE CONFIGURATION ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def get_gmail_service():
    # We skip writing credentials.json and go straight to the token
    token_b64 = os.getenv("GMAIL_TOKEN")
    creds_data = base64.b64decode(token_b64)
    creds = pickle.loads(creds_data) # Loads directly from memory
    
    return build('gmail', 'v1', credentials=creds)

def fetch_marketing_emails(service):
    # Expanded query to catch the newsletters we discussed
    query = "(category:promotions OR category:updates OR from:substack.com) newer_than:7d"
    print(f"DEBUG: Searching Gmail with query: {query}")
    
    results = service.users().messages().list(userId='me', q=query, maxResults=25).execute()
    messages = results.get('messages', [])
    
    email_data = ""
    for msg in messages:
        m = service.users().messages().get(userId='me', id=msg['id']).execute()
        snippet = m.get('snippet', '')
        headers = m.get('payload', {}).get('headers', [])
        subject = next((h['value'] for h in headers if h['name'] == 'Subject'), "No Subject")
        sender = next((h['value'] for h in headers if h['name'] == 'From'), "Unknown")
        email_data += f"From: {sender}\nSubject: {subject}\nSnippet: {snippet}\n---\n"
    
    return email_data

def summarize_and_send():
    # 1. Initialize without forcing 'v1' (let it use the default v1beta for preview models)
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    try:
        service = get_gmail_service()
        content = fetch_marketing_emails(service)
        
        if not content:
            message_text = "No new newsletters found in the last 7 days. ☕"
        else:
            print(f"DEBUG: Found content. Sending to Gemini 3 Flash for summary...")
            prompt = f"Summarize these newsletters into clear bullet points. Group by topic (e.g., Tech, Fashion, Crypto). Use emojis:\n\n{content}"
            
            # 2. Use the 'preview' model ID
            response = client.models.generate_content(
                model='gemini-3-flash-preview', 
                contents=prompt
            )
            message_text = f"📧 *Your Newsletter Digest*\n\n{response.text}"

        # Send to Telegram
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID, 
            "text": message_text, 
            "parse_mode": "Markdown"
        }
        requests.post(url, data=payload)
        
    except Exception as e:
        print(f"Error occurred: {e}")

if __name__ == "__main__":
    summarize_and_send()
