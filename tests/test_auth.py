"""Bearer authentication: static token rotation, JWT and OIDC-style JWKS."""

import json
import os
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import jwt
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient

from agents.api import create_app
from agents.auth import resolve_user, validate_auth_config
from agents.store import configured_users, Store

TOKEN_A = "a" * 40
TOKEN_B = "b" * 40
SECRET = "s" * 40
ISSUER = "https://issuer.example.test"


class JwksServer:
    def __init__(self, jwks):
        body = json.dumps(jwks).encode()
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        self.server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_address[1]}/jwks.json"
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        outer.body = body

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class AuthTests(unittest.TestCase):
    def setUp(self):
        self.env = os.environ.copy()
        self.addCleanup(self.restore_env)
        for name in (
            "KERALLM_JWT_ISSUER",
            "KERALLM_JWT_AUDIENCE",
            "KERALLM_JWT_JWKS_URL",
            "KERALLM_JWT_PUBLIC_KEY",
            "KERALLM_JWT_HS256_SECRET",
        ):
            os.environ.pop(name, None)

    def restore_env(self):
        os.environ.clear()
        os.environ.update(self.env)

    def test_static_token_rotation(self):
        os.environ["KERALLM_USERS"] = json.dumps({"alice": [TOKEN_A, TOKEN_B]})
        self.assertEqual(configured_users(), {"alice": [TOKEN_A, TOKEN_B]})
        self.assertEqual(resolve_user(TOKEN_A), "alice")
        self.assertEqual(resolve_user(TOKEN_B), "alice")
        self.assertIsNone(resolve_user("x" * 40))

    def test_configured_users_rejects_short_and_duplicate_tokens(self):
        os.environ["KERALLM_USERS"] = json.dumps({"alice": "short"})
        with self.assertRaises(ValueError):
            configured_users()
        os.environ["KERALLM_USERS"] = json.dumps({"alice": TOKEN_A, "bob": TOKEN_A})
        with self.assertRaises(ValueError):
            configured_users()

    def test_hs256_jwt(self):
        os.environ["KERALLM_USERS"] = "{}"
        os.environ["KERALLM_JWT_ISSUER"] = ISSUER
        os.environ["KERALLM_JWT_HS256_SECRET"] = SECRET
        claims = {"sub": "jwt-user", "iss": ISSUER, "exp": int(time.time()) + 300}
        token = jwt.encode(claims, SECRET, algorithm="HS256")
        self.assertEqual(resolve_user(token), "jwt-user")
        self.assertIsNone(resolve_user(jwt.encode({**claims, "exp": int(time.time()) - 5}, SECRET, algorithm="HS256")))
        self.assertIsNone(resolve_user(jwt.encode({**claims, "iss": "other"}, SECRET, algorithm="HS256")))
        os.environ["KERALLM_JWT_AUDIENCE"] = "kerallm-api"
        self.assertEqual(
            resolve_user(jwt.encode({**claims, "aud": "kerallm-api"}, SECRET, algorithm="HS256")), "jwt-user"
        )
        self.assertIsNone(resolve_user(jwt.encode({**claims, "aud": "someone"}, SECRET, algorithm="HS256")))

    def test_rs256_jwt_via_jwks(self):
        os.environ["KERALLM_USERS"] = "{}"
        os.environ["KERALLM_JWT_ISSUER"] = ISSUER
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        jwk = json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(key.public_key()))
        jwk.update({"kid": "test-key", "use": "sig", "alg": "RS256"})
        server = JwksServer({"keys": [jwk]})
        self.addCleanup(server.close)
        os.environ["KERALLM_JWT_JWKS_URL"] = server.url
        claims = {"sub": "oidc-user", "iss": ISSUER, "exp": int(time.time()) + 300}
        token = jwt.encode(claims, key, algorithm="RS256", headers={"kid": "test-key"})
        self.assertEqual(resolve_user(token), "oidc-user")
        self.assertIsNone(resolve_user("not-a-jwt"))

    def test_validate_auth_config_fails_closed(self):
        os.environ["KERALLM_USERS"] = "{}"
        os.environ["KERALLM_JWT_ISSUER"] = ISSUER
        os.environ["KERALLM_JWT_HS256_SECRET"] = "too-short"
        with self.assertRaises(ValueError):
            validate_auth_config()
        os.environ["KERALLM_JWT_HS256_SECRET"] = SECRET
        os.environ["KERALLM_JWT_JWKS_URL"] = "http://example.test/jwks.json"
        with self.assertRaises(ValueError):
            validate_auth_config()

    def test_gateway_accepts_jwt_bearer(self):
        os.environ["KERALLM_USERS"] = "{}"
        os.environ["KERALLM_JWT_ISSUER"] = ISSUER
        os.environ["KERALLM_JWT_HS256_SECRET"] = SECRET
        os.environ["RATE_LIMIT_FREE"] = "100"
        claims = {"sub": "jwt-user", "iss": ISSUER, "exp": int(time.time()) + 300}
        token = jwt.encode(claims, SECRET, algorithm="HS256")
        with tempfile.TemporaryDirectory() as directory:
            store = Store("sqlite:///" + str(Path(directory) / "auth.db"))
            with TestClient(create_app(store)) as client:
                self.assertEqual(client.get("/sessions").status_code, 401)
                self.assertEqual(client.get("/sessions", headers={"Authorization": "Bearer " + token}).status_code, 200)
                self.assertEqual(client.get("/sessions", headers={"Authorization": "Bearer nope"}).status_code, 401)


if __name__ == "__main__":
    unittest.main()
