"""Local contract demo: real MySQL/API, deterministic model/embedding doubles.
Never deploy this file. No AWS SDK client can be constructed in this process.
Run: PYTHONPATH=services/api/src python tooling/local-api.py
"""
import os
import re
from urllib.parse import urlsplit
import boto3
import uvicorn

if urlsplit(os.environ.get('DATABASE_URL', '')).hostname not in {'127.0.0.1', 'localhost'}:
    raise SystemExit('local-api requires a dedicated loopback MySQL DATABASE_URL')
os.environ['AWS_EC2_METADATA_DISABLED'] = 'true'
os.environ['AI_LAMBDA_NAME'] = ''
os.environ['ALLOWED_ORIGINS'] = 'http://127.0.0.1:4173,http://localhost:4173'


def no_aws(*args, **kwargs):
    raise RuntimeError('AWS is disabled in the local contract server')


boto3.client = no_aws
from dondream_api.services import conversation, recommendations  # noqa: E402
from dondream_api.api import routes  # noqa: E402
from dondream_api.main import app  # noqa: E402


def model_double(payload, **kwargs):
    if payload.get('task') == 'suggest_answers':
        field = payload['question']['field']
        values = {'age':(23,'23세'), 'incomeBracket':(4,'4구간'), 'gradeScore':(88,'88점'),
                  'participatingRegion':(True,'참여 지역에 살아요'), 'ownsHome':(False,'주택이 없어요'),
                  'housing':('separateRent','별도 월세 거주'), 'studentStatus':('enrolled','재학생'),
                  'citizenship':('KR','대한민국 국적')}
        value, text = values[field]
        basis = [r['basisId'] for b in payload['catalog'] for r in b['rules']][:1]
        return {'suggestions':[dict(label=text,text=text,answerValue=value,basisIds=basis)]}
    if payload.get('task') != 'interpret':
        return {'explanation':'로컬 모델 대역 응답입니다. 카드의 규칙 판정과 공식 신청 경로를 확인하세요.'}
    message = payload['message']
    if '장애' in message:
        raise TimeoutError('local simulated model failure')
    if '필터 해제' in message:
        return {'intent': {'action':'recommend','filters':{}}}
    if '교통만' in message:
        return {'intent': {'action':'recommend','filters':{'category':'교통'}}}
    profile, quotes = {}, {}
    if not payload['state']['profile'] and '재학생' in message:
        profile = {'studentStatus':'enrolled','age':23,'citizenship':'KR'}
        quotes = {'studentStatus':'재학생','age':'23세','citizenship':'대한민국'}
    elif payload.get('question'):
        field = payload['question']['field']
        if message in ('모름','모르겠어요'):
            profile[field] = 'unknown'
        elif field in ('age','incomeBracket','gradeScore') and (match := re.search(r'\d+',message)):
            profile[field] = int(match[0])
        elif field in ('participatingRegion','ownsHome'):
            profile[field] = not any(x in message for x in ['아니','없','않'])
        quotes = {key:message for key in profile}
    return {'intent':{'action':'recommend','profile':profile,'quotes':quotes,'query':'교통비'}}


conversation.invoke_explainer = model_double
routes.invoke_explainer = model_double
recommendations.embed_query = lambda _: [1.0] + [0.0] * 1023
if __name__ == '__main__':
    print('LOCAL CONTRACT SERVER: MySQL real, model/embedding doubles, AWS disabled')
    uvicorn.run(app, host='127.0.0.1', port=8008)
