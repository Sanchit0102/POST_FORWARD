# Telegram Post Forwarder

A small Kurigram user-session script that copies new videos and documents from one or more source channels to another without Telegram's forwarded-from tag. The user account must be able to read the source channels and post in `DATABASE_CHANNEL`.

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

   Complete Telegram's login prompts and copy the printed `SESSION_STRING=...` line into `.env`. Set `SOURCE_CHANNEL` to one or more comma-separated usernames or numeric IDs, and set `DATABASE_CHANNEL` to the destination username or numeric ID.

5. Start the forwarder:

   ```powershell
   python forwarder.py
   ```

## Deploy on Koyeb

Push this folder to a private GitHub repository, then create a Koyeb App from that repository. Select the **Buildpack** builder and deploy it as a **Web service**.

Use these commands in the Koyeb deployment settings:

Build command:

```text
python -m pip install --no-cache-dir -r requirements.txt
```

Run command:

```text
python forwarder.py
```

The application listens on Koyeb's `PORT` environment variable for health checks while the Telegram forwarder runs.

Add these environment variables in Koyeb (do not commit `.env`):

```text
API_ID
API_HASH
SESSION_STRING
SOURCE_CHANNEL
DATABASE_CHANNEL
REMOVE_WORDS (optional, comma-separated caption text to remove)
BATCH_SIZE (optional, defaults to 5)
BATCH_DELAY (optional, defaults to 5 seconds)
RETRY_DELAY (optional, defaults to 5 seconds)
MAX_RETRIES (optional, defaults to 5 for non-FloodWait errors)
```

Set the service to restart automatically if that option is shown. Store `SESSION_STRING` as a secret, and use a private repository because the session string gives access to your Telegram account.

The forwarder announces `Automation mode on` in the database channel at startup. It listens only for videos and documents arriving after startup, so it does not backfill old messages. Media is copied rather than forwarded, so there is no forwarded-from tag. Captions are copied with configured text removed; media metadata is unchanged. Items are processed through a queue, with a pause after each batch. FloodWait responses are honored by sleeping for Telegram's requested duration plus one second before retrying the same message; they are never discarded. Other copy errors are retried according to `MAX_RETRIES`. Avoid running multiple automation processes on the same account. Telegram can still restrict accounts that violate its rules.

Keep `.env` private. Never commit the session string or API credentials.
