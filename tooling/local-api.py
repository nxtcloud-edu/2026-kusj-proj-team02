"""Local contract server with a real MySQL DB and selectable local AI.

LOCAL_AI_MODE=stub keeps deterministic responses for tests and offline work.
LOCAL_AI_MODE=gemini calls the existing Node Lambda handler locally, using the
GEMINI_API_KEY from services/ai-explainer/.env. AWS SDK calls stay disabled.
Never deploy this file.
"""
import io
import json
import os
from pathlib import Path
import subprocess
from urllib.parse import urlsplit

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
for env_file in (ROOT / "services/api/.env", ROOT / "services/ai-explainer/.env"):
    if env_file.is_file():
        for key, value in dotenv_values(env_file).items():
            if value is not None:
                os.environ.setdefault(key, value)

if urlsplit(os.environ.get("DATABASE_URL", "")).hostname not in {"127.0.0.1", "localhost"}:
    raise SystemExit("local-api requires a dedicated loopback MySQL DATABASE_URL")

os.environ["AWS_EC2_METADATA_DISABLED"] = "true"
os.environ["ALLOWED_ORIGINS"] = "http://127.0.0.1:4173,http://localhost:4173"
LOCAL_AI_MODE = os.environ.get("LOCAL_AI_MODE", "gemini").strip().lower()
if LOCAL_AI_MODE not in {"stub", "gemini"}:
    raise SystemExit("LOCAL_AI_MODE must be stub or gemini")
LOCAL_API_PORT = int(os.environ.get("LOCAL_API_PORT", "8010"))
if not 1024 <= LOCAL_API_PORT <= 65535:
    raise SystemExit("LOCAL_API_PORT must be between 1024 and 65535")

if LOCAL_AI_MODE == "gemini":
    if not os.environ.get("GEMINI_API_KEY", "").strip():
        raise SystemExit("Set GEMINI_API_KEY in services/ai-explainer/.env for real local Gemini chat")
    os.environ["AI_PROVIDER"] = "gemini"
    os.environ["AI_LAMBDA_NAME"] = "local-gemini"
else:
    os.environ["WEB_SEARCH_ENABLED"] = "false"
    os.environ["AI_LAMBDA_NAME"] = ""

import boto3  # noqa: E402
import uvicorn  # noqa: E402


class LocalLambdaClient:
    """Call the real Lambda handler in a local Node process, without AWS."""

    def __init__(self, timeout: float):
        self.timeout = timeout

    def invoke(self, *, Payload, InvocationType="RequestResponse", **_kwargs):
        if InvocationType != "RequestResponse":
            raise RuntimeError("local AI supports synchronous invocation only")
        payload = Payload.read() if hasattr(Payload, "read") else Payload
        if isinstance(payload, str):
            payload = payload.encode("utf-8")
        child_env = os.environ.copy()
        child_env["AI_PROVIDER"] = "gemini"
        try:
            result = subprocess.run(
                ["node", str(ROOT / "tooling/local-ai-invoke.mjs")],
                input=payload,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                env=child_env,
                timeout=self.timeout,
                check=False,
            )
        except subprocess.TimeoutExpired:
            result = None

        if result is None or result.returncode != 0:
            import re
            # Emit only an allowlisted failure type. No provider body or input.
            kind = re.search(rb'GeminiHTTP[0-9]{3}|SyntaxError|TimeoutError', result.stderr) if result else None
            print("Local AI failure",kind.group().decode() if kind else "timeout" if not result else "provider",flush=True)
            body = json.dumps({"errorMessage": "Local Gemini invocation failed"}).encode("utf-8")
            return {"Payload": io.BytesIO(body), "FunctionError": "Unhandled"}
        return {"Payload": io.BytesIO(result.stdout)}


def local_boto3_client(service_name, *args, **kwargs):
    if LOCAL_AI_MODE == "gemini" and service_name == "lambda":
        config = kwargs.get("config")
        return LocalLambdaClient(getattr(config, "read_timeout", 18.0))
    raise RuntimeError(f"AWS SDK calls are disabled in local mode ({service_name})")


boto3.client = local_boto3_client
from dondream_api.services import conversation, recommendations  # noqa: E402
from dondream_api.api import routes  # noqa: E402
from dondream_api.main import app  # noqa: E402


def model_double(payload, **_kwargs):
    if payload.get("task") == "compose_answer":
        context = payload["context"]
        records = context["records"]
        suggestions = model_double({"task":"suggest_answers", **context["examples"]}) if context.get("examples") else {}
        text = (context.get("question") or {}).get("prompt") or "선택한 조건으로 공고를 확인했어요."
        return {"paragraphs":[{"text":text,"sourceIds":[r["id"] for r in records]}], **suggestions}
    if payload.get("task") == "suggest_answers":
        field = payload["question"]["field"]
        if field == "query":
            benefit = payload["catalog"][0] if payload["catalog"] else None
            if not benefit:
                return {"suggestions": []}
            text = f"{benefit.get('category') or benefit.get('name')} 혜택"
            return {"suggestions": [dict(
                label=text, text=text, answerValue=text, basisIds=[benefit["id"]],
            )]}
        values = {
            "age": (23, "23세"), "incomeBracket": (4, "4구간"), "gradeScore": (88, "88점"),
            "participatingRegion": (True, "참여 지역에 살아요"), "ownsHome": (False, "주택이 없어요"),
            "housing": ("separateRent", "별도 월세 거주"), "studentStatus": ("enrolled", "재학생"),
            "citizenship": ("KR", "대한민국 국적"),
        }
        value, text = values[field]
        basis = [r["basisId"] for b in payload["catalog"] for r in b["rules"]][:1]
        return {"suggestions": [dict(label=text, text=text, answerValue=value, basisIds=basis)]}
    if payload.get("task") != "interpret":
        return {"explanation": "로컬 모델 대역 응답입니다. 카드의 규칙 판정과 공식 신청 경로를 확인하세요."}
    message = payload["message"]
    if any(word in message for word in ("전자기기", "교통비", "도서관", "장학금", "항공권")):
        return {"intent": {"action": "discover", "query": message}}
    if "장애" in message:
        raise TimeoutError("local simulated model failure")
    if "추천 이유" in message or "왜 추천" in message:
        benefit = payload["catalog"][0] if payload.get("catalog") else None
        if benefit:
            return {"intent": {"action": "explain", "reply": "확인한 규칙을 기준으로 추천 이유를 설명할게요.",
                               "benefitId": benefit["id"]}}
    if "필터 해제" in message:
        return {"intent": {"action": "recommend", "reply": "필터를 해제하고 전체 혜택을 보여드릴게요.", "filters": {}}}
    if "교통만" in message:
        return {"intent": {"action": "recommend", "reply": "교통 분야 혜택으로 좁혀볼게요.", "filters": {"category": "교통"}}}
    profile, quotes = {}, {}
    if not payload["state"]["profile"] and "재학생" in message:
        profile = {"studentStatus": "enrolled", "age": 23, "citizenship": "KR"}
        quotes = {"studentStatus": "재학생", "age": "23세", "citizenship": "대한민국"}
    elif payload.get("question"):
        field = payload["question"]["field"]
        if message in ("모름", "모르겠어요"):
            profile[field] = "unknown"
        elif field in ("age", "incomeBracket", "gradeScore"):
            import re
            if match := re.search(r"\d+", message):
                profile[field] = int(match[0])
        elif field in ("participatingRegion", "ownsHome") and any(x in message for x in ["아니", "없", "않", "참여", "있어"]):
            profile[field] = not any(x in message for x in ["아니", "없", "않"])
        quotes = {key: message for key in profile}
    intent = {"action": "recommend", "reply": "말씀하신 내용을 반영해 혜택을 확인할게요.",
              "profile": profile, "quotes": quotes}
    if any(term in message for term in ("교통", "장학금", "월세", "서울", "세종")):
        intent["query"] = message
    return {"intent": intent}


if LOCAL_AI_MODE == "stub":
    conversation.invoke_explainer = model_double
    routes.invoke_explainer = model_double

# Semantic search stays deterministic and local; no Bedrock/Titan call is made.
recommendations.embed_query = lambda _query: [1.0] + [0.0] * 1023


if __name__ == "__main__":
    mode_label = "real Gemini via local Lambda handler" if LOCAL_AI_MODE == "gemini" else "deterministic AI stub"
    print(f"LOCAL API: MySQL real, {mode_label}, AWS SDK calls disabled")
    uvicorn.run(app, host="127.0.0.1", port=LOCAL_API_PORT)
