# Mail Summarizer 📬

One Telegram message a day with a short summary of my unread emails.

I built this because I was checking my inbox like crazy. Now I get one notification around noon, when most of my emails have come in. It has been running every day since February 2026.

## What it does

- Reads unread emails from the last 2 days, from one or two Gmail accounts
- Summarizes them with free models on OpenRouter
- Groups them by topic (university, tech, personal...)
- Sends the result to Telegram
- Runs on GitHub Actions, so there is no server to look after

## How it works

```mermaid
flowchart LR
    A[GitHub Actions<br>daily, 11:55 Zurich] --> B[Gmail API<br>read-only]
    B --> C[Free model<br>on OpenRouter]
    C --> D[Telegram message]
```

GitHub often starts scheduled runs a bit late, so the message usually arrives between 12:00 and 12:30.

## When something goes wrong

- **A model doesn't answer:** it tries the next one, for up to 3 rounds. Free models get retired often, so the last option picks any free model that works.
- **One Gmail login fails:** you still get the summary of the other account, plus a note about the one that failed.
- **The summary is too long for Telegram:** it gets split into several messages.
- **The script crashes:** you get the error on Telegram.

## Privacy

- Gmail access is read-only. The bot can't send, change or delete emails.
- The model only gets the sender, the subject and Gmail's short preview, not the full email.
- That preview still goes to OpenRouter and the company running the model. Some free models may store what you send, so check your OpenRouter privacy settings first.
- All keys are stored as GitHub secrets, never in the code.

## Set it up yourself

You need Python 3, a Google account, a Telegram account and a free OpenRouter account.

### 1. Telegram

1. Message [@BotFather](https://t.me/BotFather), send `/newbot` and save the token it gives you.
2. Open your new bot and press **Start**, or it can't message you.
3. Message [@userinfobot](https://t.me/userinfobot) to get your chat ID.

### 2. Gmail

1. Create a project in the [Google Cloud Console](https://console.cloud.google.com/) and turn on the **Gmail API**.
2. Set up the OAuth consent screen as **External** and add your email as a test user.
3. Create an OAuth client ID of type **Desktop app**, and save the file as `credentials.json` in this folder.
4. Log in:

```bash
pip install google-api-python-client google-auth-oauthlib
python get_token.py
```

The script copies your token to the clipboard. If it can't, it saves it to `gmail_token.txt`. Delete that file once you've used it.

For a second Gmail account, run the script again and log in with that account.

> While your Google app is in "Testing" mode, the login expires after 7 days. Publish the app in the Google Cloud Console to avoid that.

### 3. OpenRouter

Create a free key at [openrouter.ai/settings/keys](https://openrouter.ai/settings/keys).

### 4. GitHub

In your own copy of this repo, go to **Settings > Secrets and variables > Actions** and add:

| Secret | Value |
| --- | --- |
| `TELEGRAM_TOKEN` | Your bot's token from BotFather |
| `TELEGRAM_CHAT_ID` | Your chat ID |
| `OPENROUTER_API_KEY` | Your OpenRouter key |
| `GMAIL_TOKEN` | The token from `get_token.py` |
| `GMAIL_TOKEN_2` | Optional, for a second account |

To test it, open the **Actions** tab, pick **Daily Newsletter Summary** and click **Run workflow**.

## Make it yours

| Change | Where |
| --- | --- |
| Time of day | `cron` and `timezone` in `.github/workflows/schedule.yml` |
| Models | `FREE_MODELS` in `summarizer.py` |
| Topics and style | `prompt` in `summarizer.py` |
| How far back it looks | `query` in `summarizer.py` |

## Files

| File | What it does |
| --- | --- |
| `summarizer.py` | Reads the emails, writes the summary, sends it |
| `get_token.py` | Logs in to Gmail once and gives you the token |
| `.github/workflows/schedule.yml` | Runs it every day |
