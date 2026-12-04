📧 **Gmail Summarizer Bot (@summarizEmailsBot)**
A personal AI assistant that reads the unread emails in one or two Gmail accounts and sends a concise summary to you via Telegram every morning. Powered by free models on OpenRouter.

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

Install the libraries: pip install google-api-python-client google-auth-oauthlib

Run the login script: python get_token.py

Log in via the browser. The script copies the token to your clipboard; paste it into the GitHub secret from Step 4.

If it can't reach the clipboard, it saves gmail_token.txt instead. Open it in an editor, copy everything, and delete the file afterwards. Don't copy the token from the terminal: it is easy to cut it off.

For a second Gmail account, run the script again and log in with that account.

4. GitHub Configuration (For Your Own Summary)
Fork this repository to your own GitHub account.

Go to your Fork's Settings > Secrets and variables > Actions.

| Secret Name         | Value to Paste                                    |
| ------------------- | ------------------------------------------------- |
| `TELEGRAM_TOKEN`    | `753...` (The API Token for `@summarizEmailsBot`) |
| `TELEGRAM_CHAT_ID`  | Your personal Chat ID from `@userinfobot`         |
| `OPENROUTER_API_KEY` | Your free key from openrouter.ai/settings/keys   |
| `GMAIL_TOKEN`       | The content of gmail_token.txt from Step 3        |
| `GMAIL_TOKEN_2`     | Optional: the same for a second Gmail account     |

🚀 **How it Runs**
Automatically: Scheduled for Tuesdays and Fridays at 09:00 UTC.

Manually: Go to the Actions tab in your GitHub Fork, select the workflow, and click Run workflow.
