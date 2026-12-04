"""Log in to one Gmail account and save its token for GitHub.

Needs credentials.json in this folder. Run once per Gmail account:
    pip install google-api-python-client google-auth-oauthlib
    python get_token.py
"""
import base64
import os
import pickle
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
FOLDER = os.path.dirname(os.path.abspath(__file__))
OUTPUT = os.path.join(FOLDER, "gmail_token.txt")

def main():
    flow = InstalledAppFlow.from_client_secrets_file(os.path.join(FOLDER, "credentials.json"), SCOPES)
    creds = flow.run_local_server(port=0, prompt="select_account consent")
    if not creds.refresh_token:
        raise SystemExit("Google did not return a refresh token. Please run this again.")

    email = build("gmail", "v1", credentials=creds).users().getProfile(userId="me").execute()["emailAddress"]

    # This file gives read access to the mailbox, so only you may open it
    fd = os.open(OUTPUT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(base64.b64encode(pickle.dumps(creds)).decode())

    print(f"Logged in as {email}")
    print("Token saved to gmail_token.txt. Paste its content into a GitHub secret, then delete the file.")

if __name__ == "__main__":
    main()
