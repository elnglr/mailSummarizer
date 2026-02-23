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
    # Reconstruct files from GitHub Secrets
    with open('credentials.json', 'w') as f:
        f.write(os.getenv("GMAIL_CREDENTIALS"))

    token_b64 = os.getenv("GMAIL_TOKEN")
    with open('token.pickle', 'wb') as f:
        f.write(base64.b64decode(token_b64))

    with open('token.pickle', 'rb') as token:
        creds = pickle.load(token)
    
    return build('gmail', 'v1', credentials=creds)

def fetch_marketing_emails(service):
    # Optimized Query: Substack, Beehiiv, or Category Updates from last 7 days
    query = "(from:substack.com OR from:beehiiv.com OR category:updates) newer_than:7d"
    
    print(f"DEBUG: Searching Gmail with query: {query}")
    results = service.users().messages().list(userId='me', q=query, maxResults=20).execute()
    messages = results.get('messages', [])
    
    email_data = ""
    for msg in messages:
        m = service.users().messages().get(userId='me', id=msg['id']).execute()
        snippet = m.get('snippet', '')
        subject = next((h['value'] for h in m['payload']['headers'] if h['name'] == 'Subject'), "No Subject")
        sender = next((h['value'] for h in m['payload']['headers'] if h['name'] == 'From'), "Unknown")
        email_data += f"From: {sender}\nSubject: {subject}\nSnippet: {snippet}\n---\n"
    
    return email_data

def summarize_and_send():
    # Using the NEW Google GenAI Client
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    try:
        service = get_gmail_service()
        content = fetch_marketing_emails(service)
        
        if not content:
            message_text = "No newsletters from Substack, Beehiiv, or Updates found in the last 7 days. ☕"
            print("DEBUG: No content found.")
        else:
            print(f"DEBUG: Found content. Sending to Gemini 2.0 for summary...")
            prompt = f"Summarize the following newsletter snippets into a brief bulleted list for Telegram. Focus on major news or deals:\n\n{content}"
            
            # Use the new generate_content syntax
            response = client.models.generate_content(
                model='gemini-2.0-flash', 
                contents=prompt
            )
            message_text = f"📧 *Your 7-Day Newsletter Digest*\n\n{response.text}"

        # Send to Telegram
        url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
        payload = {
            "chat_id": TELEGRAM_CHAT_ID, 
            "text": message_text, 
            "parse_mode": "Markdown"
        }
        r = requests.post(url, data=payload)
        print(f"DEBUG: Telegram response status: {r.status_code}")
        
    except Exception as e:
        print(f"Error occurred: {e}")

if __name__ == "__main__":
    summarize_and_send()
