"""Manual release helpers. No credentials are included in deployment artifacts or command arguments."""
import json
import os
import re
import boto3
import sys
import zipfile
from pathlib import Path
from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[2]
WORK = Path.home()/".dondream-release"
REGION = "us-east-1"
PREFIX = "kusj-proj-team02-"
AI = PREFIX+"lambda"
API = PREFIX+"api"
WEB = "https://main.d28al244jf569i.amplifyapp.com"
GATEWAY = "https://6yha8ab4w0.execute-api.us-east-1.amazonaws.com"
ai = dotenv_values(ROOT/"services/ai-explainer/.env")
api = dotenv_values(ROOT/"services/api/.env")
os.umask(0o077)


def configure(name, values):
    if not all(values.values()):
        raise SystemExit("Missing server settings")
    client = boto3.client("lambda",region_name=REGION)
    state = client.get_function_configuration(FunctionName=name)
    if state["Role"]!="arn:aws:iam::327784329358:role/SafeRole-kusj-dl-07":
        raise SystemExit("Unexpected role")
    prior = state.get("Environment",{}).get("Variables",{})
    client.update_function_configuration(FunctionName=name,RevisionId=state["RevisionId"],
                                         Environment={"Variables":{**prior,**values}})
    client.get_waiter("function_updated_v2").wait(FunctionName=name)
    print(name,"configuration applied")


def validate(data):
    for mapping in [ai,api]:
        for key,value in mapping.items():
            if value and (key.endswith("_KEY") or key=="DATABASE_URL") and value.encode() in data:
                raise SystemExit("Secret detected in release content")
    if b"-----BEGIN PRIVATE KEY-----" in data or b"-----BEGIN OPENSSH PRIVATE KEY-----" in data:
        raise SystemExit("Private key in package")


def check(path):
    with zipfile.ZipFile(path) as archive:
        for name in archive.namelist():
            if any(part.startswith(".env") or part==".." for part in Path(name).parts):
                raise SystemExit("Unexpected file in package")
            validate(archive.read(name))
    print(path.name,"checked")


def web():
    dist = ROOT/"apps/web/dist"
    site = WORK/"landing"
    site.mkdir(exist_ok=True)
    assets = set(re.findall(r'/assets/[\w.-]+', (dist/"index.html").read_text()))
    service_assets = set(re.findall(r'/assets/[\w.-]+', (dist/"app/index.html").read_text()))
    with zipfile.ZipFile(WORK/"web.zip","w",zipfile.ZIP_DEFLATED) as archive:
        for path in dist.rglob("*"):
            if not path.is_file():
                continue
            key = path.relative_to(dist).as_posix()
            if key not in ("index.html","app/index.html","config.js") and not re.fullmatch(r'assets/[\w.-]+\.(?:js|css)',key):
                raise SystemExit("Unexpected frontend file")
            data = path.read_bytes()
            if key=="config.js":
                data = ('window.CAMPUS_FIT_CONFIG=Object.freeze('+json.dumps({"apiBaseUrl":GATEWAY})+');').encode()
            validate(data)
            # Amplify serves the assessment at both the root and its original URL.
            if key == "app/index.html":
                archive.writestr("index.html", data)
            if key in ("app/index.html", "config.js") or "/"+key in service_assets:
                archive.writestr(key, data)
            if key=="index.html" or "/"+key in assets:
                output = site/key
                output.parent.mkdir(exist_ok=True)
                if key.startswith("assets/landing-") and key.endswith(".js"):
                    if data.count(b'`/app/`')!=2:
                        raise SystemExit("Unexpected landing links")
                    data = data.replace(b'`/app/`',json.dumps(WEB+"/app/").encode())
                output.write_bytes(data)
    check(WORK/"web.zip")


if __name__=="__main__":
    task = sys.argv[1]
    if task=="web":
        web()
    elif task=="ai":
        check(WORK/"lambda.zip")
        configure(AI,dict(AI_PROVIDER="gemini", GEMINI_API_KEY=ai["GEMINI_API_KEY"], GEMINI_MODEL_ID=ai["GEMINI_MODEL_ID"]))
