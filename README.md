# Telegram Post Forwarder

A small Kurigram user-session script that copies new videos and documents from one channel to another without Telegram's forwarded-from tag. The user account must be able to read `SOURCE_CHANNEL` and post in `DATABASE_CHANNEL`.

## Setup

1. Create an API ID and API hash at <https://my.telegram.org>.
2. Create and activate a virtual environment, then install dependencies:

   ```powershell
   py -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. Copy `.env.example` to `.env` and set `API_ID` and `API_HASH`.
4. Generate a user session string:

   ```powershell
   python generate_session.py
   ```

   Complete Telegram's login prompts and copy the printed `SESSION_STRING=...` line into `.env`. Then set `SOURCE_CHANNEL` and `DATABASE_CHANNEL` to usernames or numeric IDs.

5. Start the forwarder:

   ```powershell
   python forwarder.py
   ```

## Deploy on Koyeb

Push this folder to a private GitHub repository, then create a Koyeb App from that repository. Select `Dockerfile` as the build method and deploy it as a **Worker** service. This project does not expose an HTTP port.

Add these environment variables in Koyeb (do not commit `.env`):

```text
API_ID
API_HASH
SESSION_STRING
SOURCE_CHANNEL
DATABASE_CHANNEL
```

Koyeb starts the container with `python forwarder.py`. Set the service to restart automatically if that option is shown. Store `SESSION_STRING` as a secret, and use a private repository because the session string gives access to your Telegram account.

The handler listens only for videos and documents arriving after startup, so it does not backfill old messages. It copies media rather than forwarding it, so there is no forwarded-from tag. FloodWait responses are honored by sleeping for Telegram's requested duration plus one second before retrying. Avoid running multiple automation processes on the same account. Telegram can still restrict accounts that violate its rules.

Keep `.env` private. Never commit the session string or API credentials.
