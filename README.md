📧 Gemini Gmail Summarizer Bot
This project uses Gemini 2.5 Flash to scan your Gmail for newsletters (Substack, Beehiiv, and "Updates" category) and send a bi-weekly summary to a Telegram bot.

🛠 Setup Instructions
1. Telegram Setup
Message @BotFather on Telegram.

Create a new bot and copy the API Token.

Message @userinfobot to get your Chat ID.

Important: Send a message to your new bot and click "Start."

2. Google Cloud & Gmail API
Go to the Google Cloud Console.

Create a new project and enable the Gmail API.

Configure the OAuth Consent Screen:

Set User Type to External.

Add your email to the Test Users list.

Go to Credentials, create an OAuth Client ID (Desktop App), and download the credentials.json file.

3. Generate Your Access Token
Run the summarizer.py script locally on your laptop once.

Log in via the browser window that pops up.

This generates a token.pickle file in your folder.

Convert that file to a text string:

Mac/Linux: base64 -i token.pickle

Windows: [Convert]::Base64String([IO.File]::ReadAllBytes("token.pickle"))

Copy the resulting long string of text.

4. GitHub Actions Configuration
Fork this repository to your own account.

Go to Settings > Secrets and variables > Actions.

Add the following Repository Secrets:

TELEGRAM_TOKEN: Your bot token.

TELEGRAM_CHAT_ID: Your chat ID.

GEMINI_API_KEY: Your key from Google AI Studio.

GMAIL_CREDENTIALS: The full text inside your credentials.json.

GMAIL_TOKEN: The long Base64 string you created in Step 3.

🚀 How to Run
Automatically: The script is scheduled to run every Tuesday and Friday at 09:00 UTC (defined in .github/workflows/schedule.yml).

Manually: Go to the Actions tab, select the workflow, and click Run workflow.
