"""Smoke test: start server.py over stdio and call start_chat.

    python test_client.py
"""

import asyncio
import os
import sys
import uuid
from pathlib import Path

from fastmcp import Client
from fastmcp.client.transports import StdioTransport

SERVER = Path(__file__).parent / "server.py"


async def main() -> None:
    transport = StdioTransport(command=sys.executable, args=[str(SERVER)], env={**os.environ})
    async with Client(transport) as client:
        tools = [t.name for t in await client.list_tools()]
        print("tools:", tools)
        assert tools == ["start_chat"], tools

        chat_id = (await client.call_tool("start_chat", {})).data["chat_id"]
        print("chat_id:", chat_id)
        assert str(uuid.UUID(chat_id)) == chat_id, "chat_id must be a UUID"

        second = (await client.call_tool("start_chat", {})).data["chat_id"]
        assert second != chat_id, "each start_chat call should issue a new chat_id"
        print("second call gave a different id: ok")


if __name__ == "__main__":
    asyncio.run(main())
