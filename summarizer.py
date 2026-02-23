import os
import base64
import requests
from google.generativeai import GenerativeModel, configure
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from google.auth.transport.requests import Request
import pickle

# --- CONFIGURATION ---
TELEGRAM_TOKEN = "REMOVED_TELEGRAM_TOKEN"
TELEGRAM_CHAT_ID = "1813970697"
GEMINI_API_KEY = "REMOVED_GOOGLE_API_KEY"
SCOPES = ['https://www.googleapis.com/auth/gmail.readonly']

configure(api_key=GEMINI_API_KEY)
model = GenerativeModel('gemini-1.5-flash')

def get_gmail_service():
    creds = None
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('credentials.json', SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    return build('gmail', 'v1', credentials=creds)

def fetch_marketing_emails(service):
    # Searches for unread marketing/newsletter emails from the last 3 days
    query = "category:updates is:unread newer_than:3d"
    results = service.users().messages().list(userId='me', q=query, maxResults=10).execute()
    messages = results.get('messages', [])
    
    email_data = ""
    for msg in messages:
        m = service.users().messages().get(userId='me', id=msg['id']).execute()
        snippet = m.get('snippet', '')
        subject = next(h['value'] for h in m['payload']['headers'] if h['name'] == 'Subject')
        email_data += f"Subject: {subject}\nSnippet: {snippet}\n---\n"
    return email_data

def summarize_and_send():
    service = get_gmail_service()
    content = fetch_marketing_emails(service)
    
    if not content:
        summary = "No new marketing emails to summarize! ☕"
    else:
        prompt = f"Summarize these newsletters into a bulleted list of the most important deals or news. Keep it brief:\n{content}"
        summary = model.generate_content(prompt).text

    # Send to Telegram
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    requests.post(url, data={"chat_id": TELEGRAM_CHAT_ID, "text": f"📧 **Your Bi-Weekly Digest**\n\n{summary}"})

if __name__ == "__main__":
    summarize_and_send()