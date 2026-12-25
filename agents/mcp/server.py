"""Real MCP STDIO server; invokes the same authenticated gateway."""

import os
import httpx
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("KeraLLM")


async def request(method, path, body=None):
    url = os.environ["KERALLM_API_URL"].rstrip("/")
    token = os.environ["KERALLM_TOKEN"]
    async with httpx.AsyncClient(trust_env=False, timeout=320) as client:
        r = await client.request(method, url + path, json=body, headers={"Authorization": f"Bearer {token}"})
        r.raise_for_status()
        return r.json()


@mcp.tool()
async def generate_image(prompt: str) -> dict:
    """Generate an actual image and return its authenticated media reference."""
    return await request("POST", "/image", {"prompt": prompt})


@mcp.tool()
async def generate_video(prompt: str) -> dict:
    """Queue a real video job; poll media_status."""
    return await request("POST", "/video", {"prompt": prompt})


@mcp.tool()
async def generate_speech(text: str) -> dict:
    """Generate an actual WAV speech asset."""
    return await request("POST", "/speech", {"prompt": text})


@mcp.tool()
async def media_status(media_id: str) -> dict:
    """Read status for media owned by the authenticated account."""
    from uuid import UUID

    return await request("GET", f"/media/{UUID(media_id)}")


@mcp.tool()
async def list_sessions() -> list:
    """List the authenticated account's sessions."""
    return await request("GET", "/sessions")


if __name__ == "__main__":
    mcp.run(transport="stdio")
