# ramesh-start-chat-mcp

A small MCP server with one tool, `start_chat`, which returns a new UUID `chat_id` for a conversation.

claude.ai has no conversation ID of its own. Claude calls `start_chat` once when a conversation has no `chat_id`, then passes that ID to tools on other MCP servers, such as [ramesh-tasker-mcp](https://github.com/nramesh87/ramesh-tasker-mcp). Your own apps and agents can generate a UUID themselves and skip this server.

## Setup

```powershell
cd C:\D-Data\AI-Code\ramesh-start-chat-mcp
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe test_client.py      # smoke test over stdio
```

Run over HTTP locally:

```powershell
.\.venv\Scripts\python.exe server.py --http --port 8000
```

The MCP endpoint is `http://127.0.0.1:8000/mcp`.

## Deploy on Render

`render.yaml` defines the service. Push the repo to GitHub, then in Render choose **New → Blueprint** and select the repo, or create a Web Service with:

- Build command: `pip install -r requirements.txt`
- Start command: `python server.py --http`
- Environment: `HOST=0.0.0.0` (`PYTHON_VERSION=3.13.1` is set by `render.yaml`)

Render sets `PORT` itself. The MCP URL is `https://<service-name>.onrender.com/mcp`.

Every HTTP request's method, path, and headers are printed to the Render logs. `Authorization`, `Cookie`, `Proxy-Authorization`, and `X-Api-Key` values are replaced with `<redacted>`. Each `start_chat` call logs a `CHAT_STARTED` line with the new `chat_id`.

## Connect to claude.ai

Settings → Connectors → Add custom connector, then enter the `/mcp` URL above. Custom connectors are available on the Free plan (one custom connector), Pro, Max, Team, and Enterprise, but plan limits change, so check Anthropic's help center. After changing the tools, disconnect and re-add the connector.

## Security

There is no authentication. `chat_id` is for tracking only: the server doesn't verify that an ID was issued by it. Anyone who can reach the URL can call `start_chat`. Add auth before exposing this beyond testing.
