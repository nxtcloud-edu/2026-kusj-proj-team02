"""Restrict the EC2 origin to requests forwarded by the project gateway."""
import hmac
import os

from starlette.responses import Response
from dondream_api.main import app as api

TOKEN = os.environ["DONDREAM_ORIGIN"].encode()
HEADER = b"x-dondream-origin"


async def app(scope, receive, send):
    if scope["type"] == "http":
        headers = scope["headers"]
        tokens = [v for k, v in headers if k.lower() == HEADER]
        if not TOKEN or len(tokens) != 1 or not hmac.compare_digest(tokens[0], TOKEN):
            return await Response(status_code=403)(scope, receive, send)
        scope = dict(scope, headers=[(k, v) for k, v in headers if k.lower() != HEADER])
    return await api(scope, receive, send)
