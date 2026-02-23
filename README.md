📧 **Gemini Gmail Summarizer Bot (@summarizEmailsBot)**
A personal AI assistant that scans your Gmail for newsletters (Substack, Beehiiv, and "Updates") and sends a concise summary to you via Telegram twice a week. Powered by Gemini 2.5 Flash.

🛠 **Setup Instructions**
1. Telegram Connection
Search for @summarizEmailsBot on Telegram.

Crucial: Click "Start" to allow the bot to message you.

Find @userinfobot on Telegram to get your numerical Chat ID.

2. Google Cloud & Gmail API
Go to the Google Cloud Console.

Create a project and enable the Gmail API.

OAuth Consent Screen:

Set User Type to External.

Add your email to the Test Users list.

Credentials: Create an OAuth Client ID (Desktop App) and download the credentials.json file.

3. Generate Your Private Gmail Token
Place credentials.json in the same folder as summarizer.py on your computer.

Run the script once locally: python summarizer.py.

Log in via the browser. This creates a token.pickle file.

Convert to String for GitHub:

Mac/Linux: base64 -i token.pickle

Windows (PowerShell): [Convert]::Base64String([IO.File]::ReadAllBytes("token.pickle"))

Copy that long string of text.

4. GitHub Configuration (For Your Own Summary)
Fork this repository to your own GitHub account.

Go to your Fork's Settings > Secrets and variables > Actions.

| Secret Name         | Value to Paste                                    |
| ------------------- | ------------------------------------------------- |
| `TELEGRAM_TOKEN`    | REMOVED_TELEGRAM_TOKEN
                      |  (The API Token for `@summarizEmailsBot`)         |
| `TELEGRAM_CHAT_ID`  | Your personal Chat ID from `@userinfobot`         |
| `GEMINI_API_KEY`    | Your key from Google AI Studio                    |
| `GMAIL_CREDENTIALS` | The entire content of your `credentials.json`     |
| `GMAIL_TOKEN`       | The Base64 string from Step 3                     |

🚀 **How it Runs**
Automatically: Scheduled for Tuesdays and Fridays at 09:00 UTC.

Manually: Go to the Actions tab in your GitHub Fork, select the workflow, and click Run workflow.
