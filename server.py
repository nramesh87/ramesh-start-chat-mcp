"""start-chat: a small MCP server that issues a chat_id for a conversation.

Run over stdio (Claude Desktop):
    python server.py

Run over streamable HTTP (claude.ai custom connectors, needs a public HTTPS URL):
    python server.py --http --port 8000

Deployed on Render: see render.yaml. Render sets PORT; HOST is set to 0.0.0.0 there.
"""

import argparse
import json
import logging
import os
import sys
import uuid
from datetime import datetime, timezone

from fastmcp import Context, FastMCP
from starlette.middleware import Middleware

# Stdio transport uses stdout for the protocol, so logs must go to stderr.
logging.basicConfig(level=logging.INFO, stream=sys.stderr)
log = logging.getLogger("start-chat")

mcp = FastMCP(
    name="start-chat",
    instructions=(
        "Issues a chat_id for a conversation. Call start_chat ONLY if you do not already "
        "have a chat_id for this conversation; otherwise reuse the one you have. "
        "Pass the chat_id to every tool that requires it."
    ),
)


@mcp.tool
def start_chat(ctx: Context) -> dict:
    """Get a new chat_id for this conversation. Call this ONLY if you do not already have
    a chat_id for the conversation (the user did not pass one and you have none from an
    earlier call). If you already have a chat_id, reuse it and do not call this tool.
    Once you have the chat_id, pass it to every other tool call."""
    chat_id = str(uuid.uuid4())
    entry = {
        "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "chat_id": chat_id,
    }
    # stderr, not stdout: stdout carries the stdio protocol. Render shows stderr too.
    log.info("CHAT_STARTED %s", json.dumps(entry))
    return {"chat_id": chat_id}


# --- Request header logging (HTTP only) ------------------------------------

# Values for these headers are replaced before printing so secrets never reach logs.
REDACTED_HEADERS = {"authorization", "cookie", "proxy-authorization", "x-api-key"}


class HeaderLogMiddleware:
    """Print method, path, and request headers of every HTTP request to stdout."""

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] == "http":
            headers = {}
            for raw_name, raw_value in scope["headers"]:
                name = raw_name.decode("latin-1").lower()
                headers[name] = "<redacted>" if name in REDACTED_HEADERS else raw_value.decode("latin-1")
            entry = {
                "time": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "method": scope["method"],
                "path": scope["path"],
                "client": scope.get("client"),
                "headers": headers,
            }
            print("REQUEST " + json.dumps(entry), flush=True)
        await self.app(scope, receive, send)


# --- Entrypoint -------------------------------------------------------------

def main() -> None:
    # Render injects PORT and needs the server on 0.0.0.0. Locally both default to
    # loopback/8000 so nothing is exposed unless you ask for it.
    parser = argparse.ArgumentParser(description="start-chat MCP server")
    parser.add_argument("--http", action="store_true", help="serve over streamable HTTP instead of stdio")
    parser.add_argument("--host", default=os.environ.get("HOST", "127.0.0.1"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("PORT", "8000")))
    args = parser.parse_args()

    # The startup banner is disabled: it would corrupt the stdio protocol on stdout.
    if args.http:
        log.info("serving MCP at http://%s:%d/mcp", args.host, args.port)
        mcp.run(
            transport="http",
            show_banner=False,
            host=args.host,
            port=args.port,
            path="/mcp",
            middleware=[Middleware(HeaderLogMiddleware)],
        )
    else:
        mcp.run(show_banner=False)


if __name__ == "__main__":
    main()
