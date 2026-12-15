import json
import time
import boto3
from botocore.config import Config
from ..core.config import get_settings

# Provider-wide, process-local backoff. Contains no user input.
_backoff_until = 0.0


def remaining_backoff():
    return max(0, int(_backoff_until - time.monotonic() + .999))


class ProviderUnavailable(RuntimeError):
    pass


def invoke_explainer(payload: dict, *, read_timeout: float = 18) -> dict:
    global _backoff_until
    if remaining_backoff():
        raise ProviderUnavailable("rate_limit")
    settings = get_settings()
    if not settings.ai_lambda_name:
        raise RuntimeError("AI_LAMBDA_NAME is not configured")
    response = boto3.client("lambda", region_name=settings.aws_region,
                           config=Config(connect_timeout=1, read_timeout=read_timeout,
                                         retries={"total_max_attempts": 1})).invoke(
        FunctionName=settings.ai_lambda_name,
        InvocationType="RequestResponse",
        Payload=json.dumps({**payload, "timeoutMs": max(1, min(15000, int((read_timeout - 0.5) * 1000)))}, ensure_ascii=False).encode("utf-8"),
    )
    body = json.loads(response["Payload"].read())
    if "FunctionError" in response:
        raise RuntimeError(body.get("errorMessage", "AI Lambda failed"))
    if body.get("failure")=="rate_limit":
        _backoff_until = time.monotonic() + max(1,min(int(body.get("retryAfter",60)),86400))
        raise ProviderUnavailable("rate_limit")
    if body.get("failure")=="unavailable":
        raise ProviderUnavailable("unavailable")
    return body
