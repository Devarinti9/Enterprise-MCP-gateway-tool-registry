from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from dataclasses import dataclass
from typing import Callable

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import settings

bearer = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class User:
    username: str
    role: str
    password_hash: str


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def hash_password(password: str, salt: str) -> str:
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 150_000)
    return f"{salt}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    salt, _ = encoded.split("$", 1)
    return hmac.compare_digest(hash_password(password, salt), encoded)


def _user(username: str, role: str, password: str) -> User:
    return User(username=username, role=role, password_hash=hash_password(password, f"demo-{username}"))


DEMO_USERS = {
    "admin": _user("admin", "admin", "admin123"),
    "developer": _user("developer", "developer", "developer123"),
    "viewer": _user("viewer", "viewer", "viewer123"),
}


def authenticate(username: str, password: str) -> User | None:
    user = DEMO_USERS.get(username)
    if not user or not verify_password(password, user.password_hash):
        return None
    return user


def create_token(user: User) -> tuple[str, int]:
    now = int(time.time())
    ttl = settings.jwt_exp_minutes * 60
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": user.username, "role": user.role, "iat": now, "exp": now + ttl}
    parts = [_b64url(json.dumps(header, separators=(",", ":")).encode()), _b64url(json.dumps(payload, separators=(",", ":")).encode())]
    signing_input = ".".join(parts).encode()
    signature = hmac.new(settings.jwt_secret.encode(), signing_input, hashlib.sha256).digest()
    return ".".join(parts + [_b64url(signature)]), ttl


def decode_token(token: str) -> dict:
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
        signing_input = f"{header_b64}.{payload_b64}".encode()
        expected = hmac.new(settings.jwt_secret.encode(), signing_input, hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _b64url_decode(signature_b64)):
            raise ValueError("Invalid token signature")
        payload = json.loads(_b64url_decode(payload_b64))
        if int(payload["exp"]) < int(time.time()):
            raise ValueError("Token expired")
        return payload
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired bearer token") from exc


def get_current_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)) -> User:
    if not credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Bearer token required")
    payload = decode_token(credentials.credentials)
    user = DEMO_USERS.get(payload.get("sub", ""))
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown user")
    return user


def require_roles(*roles: str) -> Callable:
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient role")
        return user
    return dependency


def new_trace_id() -> str:
    return secrets.token_hex(16)
