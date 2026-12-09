import json
import boto3
from botocore.config import Config
from ..core.config import get_settings


def invoke_explainer(payload: dict, *, read_timeout: float = 18) -> dict:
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
    return body
