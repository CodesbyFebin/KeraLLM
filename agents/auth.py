"""Bearer authentication: static tokens with rotation, or OIDC/JWT access tokens.

Static tokens come from ``KERALLM_USERS``; a user's value may be one token or
a list of up to four, so a token can be rotated without downtime. OIDC/JWT
tokens are accepted when ``KERALLM_JWT_ISSUER`` and one of
``KERALLM_JWT_JWKS_URL``, ``KERALLM_JWT_PUBLIC_KEY`` or
``KERALLM_JWT_HS256_SECRET`` are configured. The JWT ``sub`` (or
``preferred_username`` / ``email``) claim becomes the owner name.
"""

import hmac
import logging
import os

import jwt
from jwt import PyJWKClient

from agents.store import configured_users

log = logging.getLogger("kerallm.auth")

_JWKS_CLIENTS = {}
_ASYMMETRIC = ["RS256", "ES256"]


def static_user(token):
    """Return the user that owns static *token*, or None."""
    for username, tokens in configured_users().items():
        for expected in tokens:
            if hmac.compare_digest(token.encode(), expected.encode()):
                return username
    return None


def _jwt_config():
    issuer = os.getenv("KERALLM_JWT_ISSUER", "").strip()
    audience = os.getenv("KERALLM_JWT_AUDIENCE", "").strip()
    jwks_url = os.getenv("KERALLM_JWT_JWKS_URL", "").strip()
    public_key = os.getenv("KERALLM_JWT_PUBLIC_KEY", "").replace("\\n", "\n").strip()
    secret = os.getenv("KERALLM_JWT_HS256_SECRET", "").strip()
    if not issuer or not (jwks_url or public_key or secret):
        return None
    return {
        "issuer": issuer,
        "audience": audience or None,
        "jwks_url": jwks_url,
        "public_key": public_key,
        "secret": secret,
    }


def validate_auth_config():
    """Fail at startup on a malformed auth configuration."""
    config = _jwt_config()
    if config:
        if config["secret"] and len(config["secret"]) < 32:
            raise ValueError("KERALLM_JWT_HS256_SECRET must be at least 32 characters")
        jwks_url = config["jwks_url"]
        if jwks_url and not (
            jwks_url.startswith("https://")
            or jwks_url.startswith("http://127.0.0.1")
            or jwks_url.startswith("http://localhost")
        ):
            raise ValueError("KERALLM_JWT_JWKS_URL must use HTTPS")
    configured_users()
    return config


def _jwt_key(config, token):
    if config["secret"]:
        return config["secret"], ["HS256"]
    if config["public_key"]:
        return config["public_key"], _ASYMMETRIC
    client = _JWKS_CLIENTS.get(config["jwks_url"])
    if client is None:
        client = PyJWKClient(config["jwks_url"], cache_jwk_set=True, lifespan=300)
        _JWKS_CLIENTS[config["jwks_url"]] = client
    return client.get_signing_key_from_jwt(token).key, _ASYMMETRIC


def jwt_user(token):
    """Verify a JWT access token and return its owner name, or None."""
    config = _jwt_config()
    if not config:
        return None
    try:
        key, algorithms = _jwt_key(config, token)
        claims = jwt.decode(
            token,
            key,
            algorithms=algorithms,
            issuer=config["issuer"],
            audience=config["audience"],
            options={"require": ["exp", "sub", "iss"], "verify_aud": bool(config["audience"])},
        )
    except Exception:
        log.info("Rejected bearer token that failed JWT verification")
        return None
    username = claims.get("preferred_username") or claims.get("email") or claims.get("sub")
    if not isinstance(username, str) or not username.strip() or len(username) > 128:
        return None
    return username.strip()


def resolve_user(token):
    """Return the authenticated user for *token*, or None."""
    user = static_user(token)
    if user is not None:
        return user
    return jwt_user(token)
