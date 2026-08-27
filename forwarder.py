import asyncio
import logging
import os

from dotenv import load_dotenv
from pyrogram import Client, filters
from pyrogram.errors import FloodWait

load_dotenv()

logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
logger = logging.getLogger("telegram-forwarder")


def required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def chat_value(value: str):
    try:
        return int(value)
    except ValueError:
        return value


api_id = int(required("API_ID"))
api_hash = required("API_HASH")
session_string = required("SESSION_STRING")
source_channel = chat_value(required("SOURCE_CHANNEL"))
database_channel = chat_value(required("DATABASE_CHANNEL"))

app = Client(
    "post-forwarder",
    api_id=api_id,
    api_hash=api_hash,
    session_string=session_string,
)


@app.on_message(filters.channel & filters.chat(source_channel) & (filters.video | filters.document))
async def copy_media(_, message):
    while True:
        try:
            await app.copy_message(
                chat_id=database_channel,
                from_chat_id=source_channel,
                message_id=message.id,
            )
            logger.info("Copied media from source message %s", message.id)
            return
        except FloodWait as error:
            wait_seconds = int(error.value) + 1
            logger.warning("FloodWait: sleeping for %s seconds", wait_seconds)
            await asyncio.sleep(wait_seconds)
        except Exception:
            logger.exception("Could not copy media from source message %s", message.id)
            return


if __name__ == "__main__":
    logger.info("Forwarder is running")
    app.run()
