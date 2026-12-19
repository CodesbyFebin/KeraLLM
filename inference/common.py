"""GPU services bind privately; optional bearer authentication."""

import hmac
import os
from fastapi import Header, HTTPException
from pydantic import BaseModel, Field


def authorize(authorization: str = Header(default="")):
    key = os.getenv("INFERENCE_API_KEY")
    if key and not hmac.compare_digest(authorization.encode(), f"Bearer {key}".encode()):
        raise HTTPException(401, "Unauthorized")


def model_path():
    value = os.getenv("MODEL_PATH")
    if not value:
        raise RuntimeError("Set MODEL_PATH to a verified model checkpoint")
    return value


class ImageRequest(BaseModel):
    prompt: str = Field(min_length=1, max_length=4000)
    width: int = Field(default=768, ge=256, le=1024, multiple_of=16)
    height: int = Field(default=768, ge=256, le=1024, multiple_of=16)


class SpeechRequest(BaseModel):
    input: str = Field(min_length=1, max_length=4000)
