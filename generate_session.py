import asyncio
from pyrogram import Client
from dotenv import load_dotenv
from forwarder import required

load_dotenv()

api_id = int(required("API_ID"))
api_hash = required("API_HASH")

async def main():
    async with Client("session-generator", api_id=api_id, api_hash=api_hash, in_memory=True) as app:
        print("SESSION_STRING=" + await app.export_session_string())


if __name__ == "__main__":
    asyncio.run(main())
