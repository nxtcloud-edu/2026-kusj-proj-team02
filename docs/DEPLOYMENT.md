# 해커톤 배포

2026-12-08 사용자 제한을 적용한다. 이전 Terraform/Actions 배포는 폐기했다. **이 문서는 배포 절차이며 실제 AWS 배포 완료 기록이 아니다.**

## 사용할 구성

- 리전 `us-east-1`. EC2는 기존 public/default 네트워크의 `t3.nano`~`t3.medium`, 기존 `SafeInstanceProfile-{username}`을 연결한다.
- 기존 RDS `nxt-kusj-dl-3tier`: MySQL 8.4.11, db.t4g.micro, 사용자 admin. 엔드포인트는 콘솔에서 확인한다. PostgreSQL로 교체하거나 기존 DB를 삭제하지 않는다.
- Lambda는 기존 `SafeRole-{username}`을 선택한다. 새 IAM 역할·정책·Access Key를 만들지 않는다. 접근 거부 시 주최 측 권한 확인이 필요하다.
- 소개 페이지는 `{username}`으로 시작하는 S3 버킷에 정적 빌드를 배포한다. 공개 체험 링크는 동일 빌드를 **Amplify 수동 업로드**로 호스팅하여 기본 HTTPS 도메인을 사용한다. Git 저장소 자동 연결을 사용하지 않는다.
- 브라우저 API는 **API Gateway HTTP API 기본 HTTPS 주소 → EC2 HTTP FastAPI**로 연결한다. `ANY /api/{proxy+}`와 `GET /health`를 전달한다. `$default` stage를 사용하고 `overwrite:path=$request.path`로 FastAPI 경로를 유지한다. CORS는 FastAPI에서 처리하고 OPTIONS도 전달한다. API Gateway는 TLS 진입점만 담당하며 추가 Lambda/API 서버는 만들지 않는다.
- 도메인 구매, ACM, CloudFront, ALB, NAT/private subnet, ECR, SSM, Secrets Manager, CI/CD 권한을 전제로 하지 않는다. API Gateway→EC2 구간은 public HTTP이며 이 실습 구성의 한계다. 시연은 예시 조건을 사용하고 이름·연락처·학번 등 민감 식별정보를 입력받지 않는다.

## 로컬 준비

```bash
npm ci
npm run verify
python3 -m venv .venv
.venv/bin/pip install -r services/api/requirements.txt -r services/crawler/requirements.txt
PYTHONPATH=services/api/src:services/crawler/src .venv/bin/python -m unittest discover -s services/api/tests
PYTHONPATH=services/crawler/src .venv/bin/python -m unittest discover -s services/crawler/tests
```

MySQL 통합 검사는 [DEVELOPMENT.md](DEVELOPMENT.md)의 별도 테스트 DB에서 수행한다. npm 검사만으로 DB 검증이 완료되지 않는다.

## RDS 연결과 초기화

1. 콘솔에서 실제 엔진·엔드포인트·보안 그룹을 확인한다. 사용자 제공 정보의 `available` 상태는 이번 작업에서 라이브 확인하지 않았다.
2. public access는 실습 조건대로 유지하되 3306 인바운드는 EC2 보안 그룹 또는 필요한 운영자 IP로 제한한다. `0.0.0.0/0` 전체 공개 금지. 기존 VPC/라우팅을 생성·교체하지 않는다.
3. DB 비밀번호는 운영자가 기존 비밀번호를 확인해 EC2의 권한 600 환경 파일에 직접 넣는다. 채팅·Git·명령 인자·로그에 붙이지 않는다. `MasterUserSecret`이 없으므로 Secrets Manager 자동 조회를 하지 않는다. IAM Role은 AWS API 인증용이며 MySQL 비밀번호를 대신하지 않는다.
4. 기존 DB 목록을 확인하고 프로젝트 전용 `campusfit` 스키마를 선택한다. 공유/기존 업무 스키마에 마이그레이션하지 않는다. admin은 초기화에만 사용하고 가능하면 별도 제한 DB 계정을 운영자가 설정한다.
5. `DATABASE_URL=mysql://<db-user>:<URL-encoded-password>@<endpoint>:3306/campusfit`, `DATABASE_SSL_CA=<RDS CA bundle absolute path>`를 환경 파일에 설정한다. 원격 DB는 CA·호스트 검증이 필수다. 비밀번호 특수문자는 URL 인코딩한다.
6. [공식 RDS 인증서 안내](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.SSL.html)에서 CA를 받아 배치한다. 인증서 검증을 끄지 않는다.
7. 환경을 읽은 뒤 `PYTHONPATH=services/api/src python -m dondream_api.migrations`를 **운영자가 명시적으로** 실행한다. 자동 앱 기동 시 seed를 덮어쓰지 않는다. 재실행은 버전·체크섬을 확인한다. MySQL DDL은 자동 커밋하므로 사전 백업/스키마 확인이 필요하다. 기존 PostgreSQL 데이터의 자동 변환 도구가 아니다.
8. `tooling/scripts/export-catalog.py --check`로 4개 검토된 seed와 웹 오프라인 카탈로그의 동등성을 확인한다.

## EC2·Lambda·정적 파일 배포

EC2에서 저장소를 checkout하고 Python 가상환경에 의존성을 설치한다. `AWS_REGION=us-east-1`, `AI_LAMBDA_NAME`, `ALLOWED_ORIGINS=https://<Amplify 기본 도메인>`을 지정한다. API는 `uvicorn dondream_api.main:app --host 0.0.0.0 --port 8000`으로 실행하고 systemd로 유지한다. 예시는 `infrastructure/aws/README.md`에 있다. role credential chain을 사용하며 로컬 AWS 키 파일을 복사하지 않는다.

Lambda는 `services/ai-explainer`와 설치한 런타임 의존성을 zip으로 묶어 콘솔 또는 역할이 있는 EC2에서 수동 업로드한다. 런타임 Node.js 22 이상, 기존 SafeRole을 선택한다. AI 공급자는 `AI_PROVIDER`로 하나만 고른다. 기본값은 `gemini`이며, 이 경우 `GEMINI_API_KEY`를 Lambda 환경에 서버 전용 값으로 설정하고 `GEMINI_MODEL_ID`는 선택 입력(기본 `gemini-3.8-flash`)이다. Gemini API 요청에는 `store: false`를 보내 서버 상호작용 이력을 만들지 않는다. 키는 코드·저장소·브라우저에 넣지 않는다.

Bedrock을 선택할 때만 `AI_PROVIDER=bedrock`과 `BEDROCK_MODEL_ID`를 지정한다. 모델 ID는 tool use 지원과 실제 호출 권한을 확인한 **us로 시작하는 미국 추론 프로필**이어야 한다. 임의의 모델 ID를 작성하지 않는다. Lambda AWS_REGION은 us-east-1이며 Bedrock US 프로필의 목적지 권한도 확인한다. 선택된 공급자 설정이 없거나 호출이 실패해도 다른 공급자로 전환하지 않는다. 하나의 Lambda 환경에서 동시 사용하지 않는다.

Gemini 선택 시 Lambda에서 `generativelanguage.googleapis.com:443`으로 나가는 HTTPS 연결이 가능해야 한다. 요청 내용은 Gemini API 제공자의 데이터 처리 정책을 따른다. `store: false`는 Interactions 대화 상태를 저장하지 않는 설정이며, 모든 로그·보존을 없앤다는 의미로 간주하지 않는다. 이 네트워크와 실제 키/모델 권한은 현재 미검증이며, 사용자가 AWS 검증을 다시 요청할 때 확인한다.

임베딩은 Titan v2의 `amazon.titan-embed-text-v2:0`, 1024차원을 미국 리전에서 사용한다. 이것은 생성 모델 추론 프로필과 다른 모델 ID다. 지원하지 않는 `us.` 접두사를 임의로 붙이지 않는다. 실습 정책상 이 직접 모델 호출이 허용되는지 먼저 확인해야 한다. 접근 거부 시 의미 검색은 `unavailable`, 규칙 추천은 유지하며 의미 검색 배포 완료로 표시하지 않는다.

```bash
npm run build
npm run config:web -- 'https://<api-id>.execute-api.us-east-1.amazonaws.com'
```

`apps/web/dist`의 내용이 zip 최상위가 되도록 압축해 Amplify 수동 배포한다. 같은 빌드를 S3 소개 페이지 버킷에 올린다. S3 website URL은 HTTP이며 HTTPS 체험 링크는 Amplify 주소를 사용한다. `/`와 `/app/` 모두 index 파일이 제공되어야 한다. AWS CLI 업로드는 SafeInstanceProfile이 연결된 EC2에서만 수행하거나 콘솔을 사용한다. 개인 PC에서 Access Key를 발급하지 않는다.

크롤러는 같은 EC2에서 `PYTHONPATH=services/crawler/src python -m dondream_crawler.main`으로 단일 실행한다. 첫 수집을 확인한 후 systemd timer로 12시간 주기를 설정한다. 중복 수집 프로세스를 동시에 실행하지 않는다. 원문·프로필·비밀번호를 로그에 남기지 않는다.

## 완료 판정

- Amplify HTTPS `/`, `/app/`, 새로고침 및 API Gateway `/health` 확인.
- 자연어→명시 조건 확인→후속 질문→추천→공식 신청 링크를 390/1440px에서 확인.
- 결과 `source: rds-mysql`, `saved: false`. 로그인·회원가입·프로필 저장 버튼 없음.
- 실제 수집된 공식 청크가 있는 질의에서 `searchStatus: ok`와 근거/점수 확인. `unavailable`을 성공으로 처리하지 않는다.
- DB 장애 503, 선택 AI 공급자 장애 시 입력 보존과 명시적 오프라인 시연 확인.
- CORS는 배포 도메인만 허용하고 브라우저 혼합 콘텐츠 오류가 없는지 확인.
- RDS TLS, Lambda 역할, 선택한 AI 공급자 권한·설정, crawl_runs 결과를 실제로 검증하기 전에는 배포 완료로 표시하지 않는다.
- 발표 후 자원 정리는 주최 측과 소유 리소스를 확인해 수동으로 진행한다. 공유 RDS/역할/네트워크를 삭제하는 명령은 제공하지 않는다.

## 공식 근거

- [Amplify Hosting 수동 배포](https://docs.aws.amazon.com/amplify/hosting/userguide/manual-deploys.html): Git 연결 없이 정적 zip 업로드.
- [Gemini API function calling](https://ai.google.dev/gemini-api/docs/function-calling): Interactions API의 한정 함수 호출 설정.
- [MySQL JSON Schema 검증](https://dev.mysql.com/doc/refman/8.4/en/json-validation-functions.html): CHECK 안의 JSON_SCHEMA_VALID 사용.
- [MySQL DDL 자동 커밋](https://dev.mysql.com/doc/refman/8.4/en/implicit-commit.html): 전체 migration을 단일 롤백으로 되돌릴 수 없음.
- [RDS 트리거 권한 제한](https://repost.aws/knowledge-center/rds-mysql-functions): 추가 파라미터 권한에 의존하지 않기 위해 트리거를 사용하지 않음. 교차 필드 검증은 적재/조회 경계에서 수행.
- [PyMySQL 연결 옵션](https://pymysql.readthedocs.io/en/latest/modules/connections.html): 원격 TLS CA·호스트 검증.

- [API Gateway HTTP proxy](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-http.html), [경로 매핑](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-parameter-mapping.html): 기존 HTTP 서버를 HTTPS API에 연결한다.
