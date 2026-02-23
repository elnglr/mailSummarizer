import os
import base64
import pickle
import requests
from google.generativeai import GenerativeModel, configure
from googleapiclient.discovery import build

# --- SECURE CONFIGURATION ---
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

def get_gmail_service():
    # 1. Reconstruct the credentials.json from Secrets
    with open('credentials.json', 'w') as f:
        f.write(os.getenv("GMAIL_CREDENTIALS"))

    # 2. Reconstruct the token.pickle from Secrets
    token_b64 = os.getenv("GMAIL_TOKEN")
    with open('token.pickle', 'wb') as f:
        f.write(base64.b64decode(token_b64))

    # 3. Load the credentials
    with open('token.pickle', 'rb') as token:
        creds = pickle.load(token)
    
    return build('gmail', 'v1', credentials=creds)

def fetch_marketing_emails(service):
    # Searches for unread marketing emails from the last 4 days (to cover the gap)
    query = "category:updates is:unread newer_than:4d"
    results = service.users().messages().list(userId='me', q=query, maxResults=15).execute()
    messages = results.get('messages', [])
    
    email_data = ""
    for msg in messages:
        m = service.users().messages().get(userId='me', id=msg['id']).execute()
        snippet = m.get('snippet', '')
        subject = next((h['value'] for h in m['payload']['headers'] if h['name'] == 'Subject'), "No Subject")
        email_data += f"Subject: {subject}\nSnippet: {snippet}\n---\n"
    return email_data

def summarize_and_send():
    configure(api_key=GEMINI_API_KEY)
    model = GenerativeModel('gemini-1.5-flash')
    
    try:
        service = get_gmail_service()
        content = fetch_marketing_emails(service)
        
        if not content:
            summary = "No new newsletters found in your 'Updates' category. Enjoy the quiet! ☕"
        else:
            prompt = f"You are a personal assistant. Summarize these marketing emails into a brief, high-value bulleted list for Telegram. Highlight the best deals or major news:\n\n{content}"
            response = model.generate_content(prompt)
            summary = response.text

        # Send to Telegram
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {"chat_id": TELEGRAM_CHAT_ID, "text": f"📧 *Your Newsletter Summary*\n\n{summary}", "parse_mode": "Markdown"}
        requests.post(url, data=payload)
        
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    summarize_and_send()

