import asyncio
import logging
import os
import re
from dotenv import load_dotenv
from pyrogram import Client, filters, idle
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

def clean_caption(caption: str | None, words: tuple[str, ...]) -> str | None:
    if caption is None:
        return None
        
    # Remove http/https URLs and www links
    url_pattern = r"https?://\S+|www\.\S+"
    cleaned = re.sub(url_pattern, "", caption)
    
    # Remove specified words
    for word in words:
        cleaned = cleaned.replace(word, "")
        
    # Collapse multiple consecutive spaces down to a single space
    cleaned = re.sub(r"[^\S\r\n]+", " ", cleaned)
    return cleaned.strip()
    

api_id = int(required("API_ID"))
api_hash = required("API_HASH")
session_string = required("SESSION_STRING")
database_channel = chat_value(required("DATABASE_CHANNEL"))
source_channels = [chat_value(value.strip()) for value in required("SOURCE_CHANNELS").split(",") if value.strip()]
remove_words = tuple(word.strip() for word in os.getenv("REMOVE_WORDS", "").split(",") if word.strip())
batch_size = int(os.getenv("BATCH_SIZE", "5"))
batch_delay = float(os.getenv("BATCH_DELAY", "5"))
retry_delay = float(os.getenv("RETRY_DELAY", "5"))
max_retries = int(os.getenv("MAX_RETRIES", "5"))
web_port = int(os.getenv("PORT", "8000"))

if not source_channels:
    raise RuntimeError("SOURCE_CHANNEL must contain at least one channel")

if batch_size < 1:
    raise RuntimeError("BATCH_SIZE must be at least 1")
if batch_delay < 0:
    raise RuntimeError("BATCH_DELAY cannot be negative")
if retry_delay < 0:
    raise RuntimeError("RETRY_DELAY cannot be negative")
if max_retries < 1:
    raise RuntimeError("MAX_RETRIES must be at least 1")

app = Client(
    "post-forwarder",
    api_id=api_id,
    api_hash=api_hash,
    session_string=session_string,
)

media_queue: asyncio.Queue[tuple[int | str, int, str | None]] = asyncio.Queue()

@app.on_message(filters.channel & filters.chat(source_channels) & (filters.video | filters.document))
async def queue_media(_, message):
    await media_queue.put((message.chat.id, message.id, message.caption))
    logger.info("Queued media from source message %s", message.id)


async def copy_media() -> None:
    copied_in_batch = 0
    while True:
        source_channel, message_id, caption = await media_queue.get()
        try:
            retries = 0
            while True:
                try:
                    await app.copy_message(
                        chat_id=database_channel,
                        from_chat_id=source_channel,
                        message_id=message_id,
                        caption=clean_caption(caption, remove_words),
                    )
                    break
                except FloodWait as error:
                    wait_seconds = int(error.value) + 1
                    logger.warning(
                        "FloodWait for source message %s: sleeping for %s seconds",
                        message_id,
                        wait_seconds,
                    )
                    await asyncio.sleep(wait_seconds)
                except Exception:
                    retries += 1
                    if retries >= max_retries:
                        raise
                    logger.exception(
                        "Copy failed for source message %s; retrying (%s/%s)",
                        message_id,
                        retries,
                        max_retries,
                    )
                    await asyncio.sleep(retry_delay)

            copied_in_batch += 1
            logger.info("Copied media from source message %s", message_id)
            if copied_in_batch >= batch_size:
                logger.info("Batch limit reached; waiting for %s seconds", batch_delay)
                await asyncio.sleep(batch_delay)
                copied_in_batch = 0
        except Exception:
            logger.exception("Could not copy media from source message %s", message_id)
            logger.error("Source message %s was not copied after retries", message_id)
        finally:
            media_queue.task_done()


async def health_check(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        await reader.read(1024)
        response = (
            "HTTP/1.1 200 OK\r\n"
            "Content-Type: text/plain\r\n"
            "Content-Length: 2\r\n"
            "Connection: close\r\n"
            "\r\n"
            "OK"
        )
        writer.write(response.encode("ascii"))
        await writer.drain()
    finally:
        writer.close()
        await writer.wait_closed()


async def main() -> None:
    await app.start()
    worker = asyncio.create_task(copy_media())
    health_server = await asyncio.start_server(health_check, "0.0.0.0", web_port)
    logger.info("Health server is listening on port %s", web_port)
    try:
        await app.send_message(database_channel, "Automation mode on ✅")
        logger.info("Automation mode notification sent")
        await idle()
    finally:
        worker.cancel()
        await asyncio.gather(worker, return_exceptions=True)
        health_server.close()
        await health_server.wait_closed()
        await app.stop()


if __name__ == "__main__":
    logger.info("Forwarder is running")
    app.loop.run_until_complete(main())
