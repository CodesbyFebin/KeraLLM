import asyncio
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
import httpx
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


class MCPTests(unittest.TestCase):
    def test_real_stdio_gateway_roundtrip(self):
        # Run an actual uvicorn HTTP server and real MCP subprocess on localhost.
        with tempfile.TemporaryDirectory() as directory:
            with socket.socket() as s:
                s.bind(("127.0.0.1", 0))
                port = s.getsockname()[1]
            url = f"http://127.0.0.1:{port}"
            token = "mcp-integration-token-" + "x" * 32
            env = {
                **os.environ,
                "DATABASE_URL": "sqlite:///" + str(Path(directory) / "db.sqlite"),
                "KERALLM_USERS": '{"mcp":"' + token + '"}',
                "KERALLM_API_URL": url,
                "KERALLM_TOKEN": token,
            }
            server = subprocess.Popen(
                [sys.executable, "-m", "uvicorn", "agents.api:app", "--port", str(port)],
                env=env,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            try:
                for _ in range(100):
                    try:
                        if httpx.get(url + "/health", timeout=0.5, trust_env=False).status_code == 200:
                            break
                    except httpx.HTTPError:
                        pass
                    time.sleep(0.05)
                else:
                    self.fail("Actual gateway did not start")
                r = httpx.post(
                    url + "/sessions",
                    json={"title": "Real MCP session"},
                    headers={"Authorization": "Bearer " + token},
                    trust_env=False,
                )
                r.raise_for_status()

                async def main():
                    async with stdio_client(
                        StdioServerParameters(
                            command=sys.executable, args=["-m", "agents.mcp.server"], env=env
                        )
                    ) as (read, write):
                        async with ClientSession(read, write) as session:
                            await session.initialize()
                            tools = await session.list_tools()
                            self.assertEqual(
                                {t.name for t in tools.tools},
                                {
                                    "generate_image",
                                    "generate_video",
                                    "generate_speech",
                                    "media_status",
                                    "list_sessions",
                                },
                            )
                            result = await session.call_tool("list_sessions", {})
                            self.assertFalse(result.is_error)
                            self.assertIn("Real MCP session", str(result))

                asyncio.run(main())
            finally:
                server.terminate()
                server.wait(timeout=10)
