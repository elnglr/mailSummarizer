"""Log in to one Gmail account and copy its token for GitHub.

Needs credentials.json in this folder. Run once per Gmail account:
    pip install google-api-python-client google-auth-oauthlib
    python get_token.py
"""
import base64
import os
import pickle
import subprocess
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]
FOLDER = os.path.dirname(os.path.abspath(__file__))
OUTPUT = os.path.join(FOLDER, "gmail_token.txt")

# Clipboard tools to try, in order: Wayland, then X11
CLIPBOARD_COMMANDS = [["wl-copy"], ["xclip", "-selection", "clipboard"]]

def copy_to_clipboard(text):
    """Copying by hand from the terminal can cut the token off, so do it here"""
    for command in CLIPBOARD_COMMANDS:
        try:
            # These tools stay in the background to hold the clipboard,
            # so their output is discarded instead of waited for
            subprocess.run(command, input=text.encode(), stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL, timeout=10, check=True)
            return True
        except (OSError, subprocess.SubprocessError):
            continue
    return False

def main():
    flow = InstalledAppFlow.from_client_secrets_file(os.path.join(FOLDER, "credentials.json"), SCOPES)
    creds = flow.run_local_server(port=0, prompt="select_account consent")
    if not creds.refresh_token:
        raise SystemExit("Google did not return a refresh token. Please run this again.")

    email = build("gmail", "v1", credentials=creds).users().getProfile(userId="me").execute()["emailAddress"]
    token = base64.b64encode(pickle.dumps(creds)).decode()
    print(f"Logged in as {email}")

    if copy_to_clipboard(token):
        print(f"The token ({len(token)} characters) is in your clipboard: paste it into the GitHub secret with Ctrl+V.")
        print("Afterwards, copy something else so the token doesn't stay in your clipboard.")
        return

    # No clipboard tool: save it instead. It gives read access to the mailbox, so only you may open it
    fd = os.open(OUTPUT, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        f.write(token + "\n")
    print(f"Couldn't reach the clipboard, so the token ({len(token)} characters) is saved to gmail_token.txt.")
    print("Open it with 'code gmail_token.txt', press Ctrl+A and Ctrl+C, paste it into GitHub, then delete the file.")

if __name__ == "__main__":
    main()
