"""Read deployment configuration; never substitute fake provider responses."""

import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Provider:
    url: str
    key: str
    model: str

    @property
    def headers(self):
        return {"Authorization": f"Bearer {self.key}"} if self.key else {}


def provider(name: str) -> Provider:
    return Provider(
        os.getenv(f"{name}_BASE_URL", "").rstrip("/"),
        os.getenv(f"{name}_API_KEY", ""),
        os.getenv(f"{name}_MODEL_NAME", ""),
    )


SYSTEM = (
    "You are KeraLLM, a helpful assistant from Kerala. Default to Malayalam; "
    "switch to English if requested. Be honest about uncertainty and tool failures. "
    "Never claim media was generated unless a tool confirmed it."
)
