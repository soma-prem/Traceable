import asyncio
import json
import sys
from pathlib import Path

# Add backend directory to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent))

from main import app

async def run_test():
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/health",
        "raw_path": b"/health",
        "query_string": b"",
        "headers": [],
    }
    status = None
    response_body = b""

    async def receive():
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message):
        nonlocal status, response_body
        if message["type"] == "http.response.start":
            status = message["status"]
        elif message["type"] == "http.response.body":
            response_body += message.get("body", b"")

    await app(scope, receive, send)

    parsed_body = json.loads(response_body.decode("utf-8"))
    print(f"Status Code: {status}")
    print(f"Response Body: {parsed_body}")

    assert status == 200, f"Expected 200, got {status}"
    assert parsed_body == {"status": "ok"}, f"Expected {{'status': 'ok'}}, got {parsed_body}"
    print("SUCCESS: /health endpoint returned 200 with {'status': 'ok'}")

if __name__ == "__main__":
    asyncio.run(run_test())
