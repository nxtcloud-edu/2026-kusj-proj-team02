from functools import lru_cache
from typing import Annotated
import httpx
import jwt
from fastapi import Header, HTTPException
from ..core.config import get_settings


@lru_cache
def _jwks() -> dict:
    settings = get_settings()
    url = f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.cognito_user_pool_id}/.well-known/jwks.json"
    return httpx.get(url, timeout=5).json()


def optional_user(authorization: Annotated[str | None, Header()] = None) -> str | None:
    settings = get_settings()
    if not authorization:
        return None
    if not authorization.startswith("Bearer ") or not settings.cognito_user_pool_id:
        raise HTTPException(status_code=401, detail="invalid authorization")
    token = authorization.removeprefix("Bearer ")
    try:
        header = jwt.get_unverified_header(token)
        key = next(item for item in _jwks()["keys"] if item["kid"] == header["kid"])
        issuer = f"https://cognito-idp.{settings.aws_region}.amazonaws.com/{settings.cognito_user_pool_id}"
        claims = jwt.decode(token, jwt.PyJWK(key).key, algorithms=["RS256"], issuer=issuer, options={"verify_aud": False})
        if claims.get("token_use") != "access":
            raise ValueError("access token required")
        return claims["sub"]
    except Exception as exc:
        raise HTTPException(status_code=401, detail="invalid token") from exc
