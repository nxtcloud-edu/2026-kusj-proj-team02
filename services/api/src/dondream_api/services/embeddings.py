import json
import boto3
from botocore.config import Config
from ..core.config import get_settings


def embed_query(text: str) -> list[float]:
    settings = get_settings()
    client = boto3.client("bedrock-runtime", region_name=settings.aws_region, config=Config(connect_timeout=1, read_timeout=3, retries={"total_max_attempts": 1}))
    response = client.invoke_model(
        modelId=settings.bedrock_embedding_model_id,
        body=json.dumps({"inputText": text, "dimensions": 1024, "normalize": True}),
    )
    return json.loads(response["body"].read())["embedding"]
