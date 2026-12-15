# 해커톤 AWS 배포

## 소개 페이지와 서비스 분리 배포 · 2026-12-15

[소개 페이지](http://kusj-dl-07-kusj-proj-team02-s3.s3-website-us-east-1.amazonaws.com/)는 S3 landing 산출물로, [서비스](https://main.d28al244jf569i.amplifyapp.com/)는 Amplify web.zip으로 각각 배포한다. tooling/scripts/release-aws.py web은 서비스 기본 주소와 기존 /app/에 동일한 진단 화면을 넣는다. 소개 페이지의 두 시작 링크도 /app/으로 연결된다.

## V14 · 2026-12-15 로컬 검증본

2026-12-15 실습 배포 완료. 아래 로컬 검증 이후 기존 EC2 및 Lambda, S3, Amplify main 작업 3 반영. Gateway 주소를 갱신했다. db_07에 012를 적용하고 처리 상태 포함 2,469건과 복지로 상세 100건을 반영했다. AL2023의 dondream-campus는 release14/bin/tesseract 래퍼와 tesserocr 2.13.0, release14/tessdata의 kor·eng를 사용한다. 다음 자동 수집 주기는 미검증이다. URL과 재시작 방법은 12월 14일과 동일하다.

운영 미반영. 승인 후 MySQL 백업과 대상 스키마를 확인하고 `database/migrations/012_source_passages.sql`을 먼저 적용한다. 수집기에 최신 requirements와 Tesseract의 kor·eng 언어 데이터를 설치한다. API의 details.py, MySQL 조회, AI 작성 프롬프트, 웹을 함께 반영한다. 새 키는 필요 없다. 운영 수집은 기존 승인된 실행 경로에서만 진행한다. DEVELOPMENT의 로컬 전용 CLI를 RDS에 실행하지 않는다. 수집 실패율과 OCR 품질을 별도로 점검한다.

## V13 · 2026-12-14 로컬 검증본

V13은 운영 반영 전이다. 별도 DB 마이그레이션은 없다. 로컬 루프백 MySQL에서 `PYTHONPATH=services/crawler/src .venv/bin/python -m dondream_crawler.notice_facts`로 최근 365일의 추출 결과를 갱신한다. 기존 파일의 전문을 모두 재수집하는 작업은 아니다.

배포 시 API 패키지에 followup.py와 program_guides.json을 포함하고 AI 함수의 두 프롬프트, 수집기, 웹 빌드의 버전을 맞춘다. 운영 데이터 재처리 전 대상 DB와 백업을 확인한다. chat 로그에는 요청별 무작위 식별자, 단계별 경과 시간, 집계 수, 웹 상태와 실패 분류만 남긴다. 테스터 대화 원문을 복원할 수 없으며 피드백 수집 API도 없다.

## V12 · 2026-12-14 상담 업데이트

기존 Lambda 코드와 EC2 API·수집기를 갱신했다. API 배포에 services/api/src 아래의 program_guides.json을 포함한다. Amplify main 수동 배포 2와 S3 소개 빌드를 반영했다. 추가 마이그레이션이나 환경 변수 변경은 없다. EC2의 dondream-api 서비스와 Gateway 상태를 확인했다.

최근 365일 본문 누락 공지만 기존 수집기 환경에서 `process(db,client,missing_only=True)`로 보강했다. 이미지 대체 텍스트와 허용된 첨부파일을 사용한다. 로컬은 `python -m dondream_crawler.notice_facts --missing-only`로 확인한다. 누락 34건을 보강했고 대체 텍스트가 없는 이미지 등은 미확인으로 남긴다. Gemini 502·503·504는 한 호출의 제한 시간 안에서 최대 두 번 재시도한다. 공급자 혼잡이 지속되면 사용자 재시도가 필요하다.

## 2026-12-14 실습 배포 결과

- [S3 소개](http://kusj-dl-07-kusj-proj-team02-s3.s3-website-us-east-1.amazonaws.com/) → [Amplify 체험](https://main.d28al244jf569i.amplifyapp.com/app/) → [HTTP API 상태](https://6yha8ab4w0.execute-api.us-east-1.amazonaws.com/health) → EC2 FastAPI → MySQL 및 Gemini Lambda. 390px·1366px에서 소개 링크와 체험 첫 화면을 확인했다.
- HandsOnRestriction의 DenyUnapprovedAMI는 AMI의 Name 태그에 `nxtcloud-ami-v*`를 요구한다. 실습 AMI `nxtcloud-ami-v1.2.0`과 지정 프로필로 t3.small을 생성했다. 실습 자동 종료 타이머는 그대로 유지했다.
- 기존 db_07에 TLS로 001~011과 검토 시드를 적용했다. 기존 다른 테이블은 유지하고 공개 데이터만 이전했다. 학교 공지 2,872건, 공고 근거 856건, 학과 게시판 동기화 58건, 공공 혜택 2,990건, 원문 4건, 청크 26건이다.
- API Gateway의 요청 헤더 매핑과 `infrastructure/ec2/gateway.py`를 함께 사용한다. 인증 헤더 없는 직접 요청은 403이다. 매핑 값은 통합 설정을 조회할 수 있는 사람에게 보인다. 통합 설정 전체를 로그로 남기지 않는다. /etc/dondream/{api,crawler,gateway}.env는 root 0600이다. Gemini 키는 Lambda 설정에만 주입했다.
- 실습 한계가 있다. S3 소개와 Gateway에서 EC2까지의 구간은 HTTP다. 공유 RDS의 기존 3306 전체 공개 규칙은 관리자가 제한해야 한다. 실정보 입력을 피하고 가상 조건으로 시연한다. Titan 임베딩은 실습 역할의 InvokeModel 거부로 미가동이다. 문자열 검색·규칙·Gemini 대화는 동작한다.
- systemd에서 dondream-public.timer는 매일 한국 시간 04시 5개 API의 첫 페이지를, dondream-campus.timer는 06시 학교 증분 및 근거 수집을 예약한다. 실행 중인 인스턴스가 필요하며 첫 예약 실행은 미검증이다. 첫 페이지 갱신만으로 전체 데이터가 최신임을 보장하지 않는다. Titan 의존 작업은 예약하지 않았다.

### 발표 전 복구

1. us-east-1의 i-0702b8e069e04a0af 상태를 확인하고 중지 상태라면 실습 허용 시간에 시작한다. 중지·재시작 시 이전 IP가 재할당될 수 있으므로 주소 갱신 전 요청을 보내지 않는다.
2. AWS CLI 로그인 후 boto3와 awscrt가 설치된 환경에서 `python tooling/scripts/refresh-aws-origin.py`로 Gateway 통합 주소를 갱신한다. SSH 연결에도 새 주소를 반영하고 호스트 키를 검증한다.
3. 위 상태 링크에서 ok와 모바일 체험 답변을 확인한다. EC2에서 `systemctl is-active dondream-api`, `systemctl list-timers "dondream*"`와 각 수집 서비스 종료 상태를 확인한다. 실패 시 공개 전에 원인을 점검한다.

## 배포 범위와 이름

리전은 `us-east-1`이다. 새 프로젝트 자원에는 `kusj-proj-team02-` 접두사를 사용한다. S3 이름은 실습 username으로 시작해야 하므로 `kusj-dl-07-kusj-proj-team02-s3`를 사용한다. `SafeInstanceProfile-kusj-dl-07`과 `SafeRole-kusj-dl-07`은 주최 측에서 제공한 권한이므로 새로 만들거나 이름을 바꾸지 않는다. IAM Access Key를 발급하거나 새 역할을 만들지 않는다.

| 자원 | 이름 | 설정 |
|---|---|---|
| EC2 | `kusj-proj-team02-ec2` | `t3.nano`~`t3.medium` 중 `t3.small`, 기본 VPC, `SafeInstanceProfile-kusj-dl-07`; FastAPI·규칙 엔진·크롤러를 한 인스턴스에서 실행 |
| RDS | 기존 `nxt-kusj-dl-3tier` | MySQL 8.4.11, `db_07` 데이터베이스; 새 RDS를 만들거나 기존 인스턴스를 교체하지 않음 |
| Lambda | `kusj-proj-team02-lambda` | Node.js 22 이상, `SafeRole-kusj-dl-07`; `AI_PROVIDER=gemini` |
| API Gateway | `kusj-proj-team02-apigateway` | HTTP API, `$default` stage, EC2 FastAPI 프록시 |
| Amplify | `kusj-proj-team02-amplify` | 정적 빌드 수동 업로드, 기본 HTTPS 도메인 |
| S3 | `kusj-dl-07-kusj-proj-team02-s3` | 소개 페이지용 정적 빌드, `index.html` 웹 호스팅 |
| 보안 그룹 | `kusj-proj-team02-ec2-sg`, `kusj-proj-team02-rds-sg` | 기본 VPC에서 필요한 포트만 구성; 새 VPC·서브넷·라우팅 테이블은 만들지 않음 |

기존 실행 앱 자원은 재사용하지 않고, 사용자가 지정한 RDS 인스턴스만 DB로 사용한다. 기존 타 서비스 EC2는 허용 인스턴스 범위 밖인 `m5.large`이므로 새 허용 타입 EC2를 대상으로 한다. DynamoDB·SQS·SNS는 현재 기능에 필요하지 않아 도입하지 않는다. Cognito, Route 53, ACM, CloudFront, ALB, ASG, CI/CD, Secrets Manager, SSM, 새 IAM 역할은 사용하지 않는다.

## 읽기 전용 사전 확인 당시 기록

2026-12-12 AWS CLI 조회 결과:

- 현재 CLI 신원은 `kusj-dl-07`; 대상 리전의 기존 RDS는 `available`, MySQL 8.4.11이며 사용자가 지정한 엔드포인트와 일치한다. `MasterUserSecret`은 없다.
- RDS 보안 그룹의 3306 인바운드가 현재 `0.0.0.0/0`에 열려 있다. RDS는 공유 자원이므로 규칙을 바꾸기 전에 소유자와 조율하고, 배포 전에는 승인된 EC2만 허용하도록 제한한다. 퍼블릭 액세스 허용은 실습 조건이지만 전 세계에 3306을 공개하는 것은 배포 설정으로 사용하지 않는다.
- Bedrock Titan 임베딩 모델은 `us-east-1`에서 계정 사용 가능 상태로 조회됐다. EC2 SafeRole의 실제 모델 호출 권한은 검증하지 않았다.
- 프로젝트 전용 API Gateway·Amplify 구성은 조회되지 않았다. 새 이름으로 준비한다.
- IAM 권한 시뮬레이션이 거부되어 자원 생성·수정 권한은 확인되지 않았다. 권한이 거부되면 주최 측에 요청하고 역할/Access Key 생성으로 우회하지 않는다.

위 사전 확인은 읽기 전용 AWS API만 사용했다. AWS 자원은 변경하지 않았고, DB 데이터와 Lambda 환경변수는 조회하지 않았다. `db_07`의 존재·테이블 상태·`user_07` 권한은 아직 DB 연결로 확인하지 않았다.

## 환경값을 넣는 위치

로컬과 AWS는 같은 API·규칙·대화 계약을 사용한다. DB 주소와 외부 연결 주소만 환경에 맞게 바꾼다. 키와 DB 비밀번호는 Git·브라우저·채팅에 입력하지 않는다.

| 실행 위치 | 설정 위치 | 입력할 값 |
|---|---|---|
| 로컬 API | `services/api/.env` (Git 무시) | 전용 로컬 MySQL의 `DATABASE_URL`, 선택 `DATA_GO_KR_SERVICE_KEY`, `DATA_GO_KR_SURVEY_YEAR=2025` |
| 로컬 AI | `services/ai-explainer/.env` (Git 무시) | `GEMINI_API_KEY`, 선택값 `GEMINI_MODEL_ID` |
| 로컬 Web | 빌드 후 `apps/web/dist/config.js` | 정적 preview는 `npm run config:web -- 'http://127.0.0.1:8010'`로 공개 API 주소 생성. Vite 개발 서버는 `/api` 프록시 사용 |
| EC2 API | `/etc/dondream/api.env` (권한 600) | RDS URL/TLS CA, `AWS_REGION`, Lambda 이름, CORS, `DEMO_MODE`, `DATA_GO_KR_SERVICE_KEY`, `DATA_GO_KR_SURVEY_YEAR` |
| EC2 crawler | `/etc/dondream/crawler.env` (권한 600) | 같은 RDS URL/TLS CA, `AWS_REGION`, Titan 임베딩 모델 |
| Lambda | Lambda 콘솔 → Configuration → Environment variables | `AI_PROVIDER=gemini`, `GEMINI_API_KEY`, 선택값 `GEMINI_MODEL_ID` |
| Amplify/S3 | 환경변수 없음 | API Gateway 주소가 설정된 동일 정적 빌드 업로드 |

Gemini 키는 [Google AI Studio API key 안내](https://ai.google.dev/gemini-api/docs/get-started)에서 발급한다. 로컬 키는 `services/ai-explainer/.env`, AWS 키는 Lambda 설정에 각각 직접 입력한다. 브라우저에 공개되는 `config.js`에는 API 주소만 넣는다.

학교는 고려대학교 세종캠퍼스(대학알리미 코드 `0000070`)로 고정한다. 학과 선택은 한국대학교육협의회 대학별 학과정보 API를 사용하며, `DATA_GO_KR_SERVICE_KEY`는 로컬 `services/api/.env` 또는 향후 API 서버 보호 환경 파일에만 둔다. 검색 API 연결이 없거나 실패해도 입력은 비활성화하지 않고 오류를 안내해 학과 없이 진행할 수 있다. 지역 범위는 사용자의 질문에 서울·세종이 명시된 경우 API가 결정하며, 언급이 없으면 전국 혜택만 표시한다. AWS는 현재 배포하지 않는다.

## RDS 연결과 테이블 초기화

사용자가 지정한 연결 대상:

- Host: `nxt-kusj-dl-3tier.c89gcme2mmcs.us-east-1.rds.amazonaws.com`
- User: `user_07`
- Database: `db_07`
- Port: `3306`
- Password: 운영자가 EC2의 보호된 환경 파일에 직접 설정한다. 실제 비밀번호를 문서·Git·명령 인자·로그에 저장하지 않는다. 대화 등 비밀이 노출된 경로에 입력한 값은 운영 전에 교체한다.

현재 API와 크롤러는 `DB_HOST`·`DB_USER` 개별 변수가 아니라 `DATABASE_URL`을 읽는다. DB 이름은 URL 경로에서 사용하므로 `db_07`을 지정하면 된다. 다음 예시의 비밀번호 자리에는 URL 인코딩된 실제 값을 비밀 환경 파일에만 입력한다.

```dotenv
DATABASE_URL=mysql://user_07:<URL-encoded-password>@nxt-kusj-dl-3tier.c89gcme2mmcs.us-east-1.rds.amazonaws.com:3306/db_07
DATABASE_SSL_CA=<RDS CA bundle absolute path>
AWS_REGION=us-east-1
BEDROCK_EMBEDDING_MODEL_ID=amazon.titan-embed-text-v2:0
```

원격 MySQL 연결은 RDS CA 파일을 사용해 인증서와 호스트를 검증한다. 검증을 비활성화하지 않는다. 실제 값은 Git 밖의 EC2 환경 파일에 권한 `600`으로 관리한다. 기존 RDS의 공유 네트워크 규칙 변경은 담당자의 승인을 먼저 받는다.

저장소의 `.env.example` 파일은 로컬 개발용 localhost 설정으로 유지한다. 원격 RDS 연결값은 `.env.example`이나 다른 Git 추적 파일에 넣지 않는다.

마이그레이션 전에 다음을 확인한다.

1. `db_07`이 존재하고 프로젝트 테이블을 둘 용도로 배정된 DB인지 확인한다. 기존 테이블과 데이터를 확인하고 필요한 백업을 확보한다. 다른 DB나 공유 업무 스키마에는 실행하지 않는다.
2. `user_07`에 `db_07` 범위의 테이블 생성·수정·인덱스·참조·조회·삽입·갱신 권한이 있는지 확인한다. 부족하면 RDS 소유자가 승인된 계정을 준비한다.
3. 보호된 환경 파일을 로드한 뒤 EC2에서 `PYTHONPATH=services/api/src python -m dondream_api.migrations`를 운영자가 명시적으로 실행한다. 앱 시작과 마이그레이션을 결합하지 않는다.
4. 마이그레이션은 `schema_migrations`, `benefit_programs`, `source_documents`, `document_chunks`, `crawl_runs` 테이블을 만들고 검토된 seed 데이터를 적재한다. DB 이름과 테이블 이름은 코드 계약에 맞춰 유지한다.
5. MySQL DDL은 문장별 자동 커밋된다. 마이그레이션의 버전/체크섬과 일부 적용 여부를 확인하고 재실행한다. 기존 데이터의 자동 변환 수단으로 사용하지 않는다.
6. `tooling/scripts/export-catalog.py --check`로 검토된 seed와 오프라인 카탈로그를 확인한다.

## EC2·Lambda·API Gateway 설정

EC2에서는 저장소를 `/opt/dondream`에 두고 Python 가상환경을 사용한다. `infrastructure/aws/README.md`의 systemd unit이 읽는 `/etc/dondream/api.env`에 다음 값을 설정한다. RDS 연결 섹션의 `DATABASE_URL`과 `DATABASE_SSL_CA`도 같은 파일에 둔다.

```dotenv
AWS_REGION=us-east-1
AI_LAMBDA_NAME=kusj-proj-team02-lambda
BEDROCK_EMBEDDING_MODEL_ID=amazon.titan-embed-text-v2:0
ALLOWED_ORIGINS=https://<Amplify 기본 도메인>
DEMO_MODE=false
```

크롤러 systemd 환경 파일 `/etc/dondream/crawler.env`에는 `DATABASE_URL`, `DATABASE_SSL_CA`, `AWS_REGION=us-east-1`, `BEDROCK_EMBEDDING_MODEL_ID=amazon.titan-embed-text-v2:0`를 둔다. `AI_LAMBDA_NAME`과 Gemini 키는 크롤러에 필요 없다. Titan 임베딩은 생성 모델 선택과 별개다. API는 `infrastructure/ec2/dondream-api.service`과 systemd로 실행한다. 크롤러는 첫 실행 확인 후 systemd timer로 12시간 주기를 설정하며 중복 실행하지 않는다.

Lambda는 `services/ai-explainer`의 의존성을 포함해 zip으로 만들고 콘솔에서 수동 업로드한다. 기존 `SafeRole-kusj-dl-07`을 선택한다. 환경 변수는 다음과 같이 설정한다.

```dotenv
AI_PROVIDER=gemini
GEMINI_API_KEY=<Lambda에 직접 설정하는 비밀값>
GEMINI_MODEL_ID=gemini-3.5-flash-lite
```

Lambda 함수 자체를 `us-east-1`에 생성한다. `AWS_REGION`은 Lambda가 자동 제공하는 예약 환경변수이므로 환경 설정에서 직접 지정하지 않는다. `GEMINI_MODEL_ID`는 현재 코드 기본값이므로 선택 입력이다. Gemini 키는 Lambda 서버 설정에만 두며 코드·Git·브라우저에 넣지 않는다. Gemini API로 나가는 HTTPS 연결이 필요하다. 생성 모델을 Bedrock으로 바꾸는 경우에만 `AI_PROVIDER=bedrock`과 `BEDROCK_MODEL_ID`를 설정하며, 미국 `us` 추론 프로필과 역할 권한을 별도로 확인한다. 공급자 간 자동 fallback은 없다.

EC2 SafeRole에는 Lambda 호출 권한이, EC2 런타임에는 Titan `InvokeModel` 권한이 필요하다. 실행 검증에서 Lambda 호출은 성공했고 Titan 호출은 거부됐다. 권한이 없으면 주최 측에 요청하고 새 역할·정책 생성으로 우회하지 않는다.

API Gateway HTTP API는 `ANY /api/{proxy+}`와 `GET /health`를 EC2 HTTP FastAPI로 전달한다. `$default` stage를 사용하고 `overwrite:path=$request.path`로 요청 경로를 보존한다. CORS는 FastAPI에서 Amplify 기본 도메인만 허용한다. 포트 8000은 이 public HTTP 통합을 위해 외부 연결이 가능하므로 API Gateway throttling을 설정하고 EC2에서는 헤더를 검증한다. API Gateway는 HTTPS 진입점이며 API Gateway→EC2는 HTTP인 실습 구성이다.

EC2는 기존 기본 네트워크를 사용하고 사용자 지정 VPC, private subnet, routing table, VPC endpoint를 만들지 않는다. SSH는 관리자 IP만 허용한다. 서비스에 필요하지 않은 포트는 열지 않는다.

## S3·Amplify 정적 배포

```bash
npm run build
npm run config:web -- 'https://<api-id>.execute-api.us-east-1.amazonaws.com'
```

Web에는 `.env`나 비밀 변수가 없다. `config:web`가 빌드 산출물 `apps/web/dist/config.js`에 API Gateway 공개 주소만 기록한다. 그 뒤 `apps/web/dist` 파일을 zip 최상위에 두고 Amplify에 수동 업로드한다. 기본 Amplify HTTPS 도메인을 체험 링크로 사용하며 `/`, `/app/`, 새로고침에 index 파일이 제공되도록 설정한다. 같은 정적 빌드를 `kusj-dl-07-kusj-proj-team02-s3`의 `index.html` 웹 호스팅에 올려 소개 페이지로 사용하고, 정적 파일만 공개한다. S3 website 주소는 HTTP이므로 HTTPS 체험에는 Amplify 주소를 안내한다. S3와 Lambda의 파일 업로드는 콘솔 또는 SafeInstanceProfile이 연결된 EC2에서 한다. 로컬 PC에서 Access Key를 발급하거나 사용하지 않는다.

## 배포 전 로컬 준비

```bash
npm ci
npm run verify
python3 -m venv .venv
.venv/bin/pip install -r services/api/requirements.txt -r services/crawler/requirements.txt
PYTHONPATH=services/api/src:services/crawler/src .venv/bin/python -m unittest discover -s services/api/tests
PYTHONPATH=services/crawler/src .venv/bin/python -m unittest discover -s services/crawler/tests
```

MySQL 통합 검사는 별도 전용 테스트 DB에서 수행한다. 로컬 검증 성공만으로 RDS 또는 AWS 배포가 검증된 것은 아니다.

## 배포 순서와 완료 확인

1. `db_07` 배정·권한·백업을 확인하고 RDS 3306 규칙을 소유자와 조율한다.
2. 허용된 타입의 `kusj-proj-team02-ec2`와 프로젝트 EC2 보안 그룹을 준비한다. 기존 `SafeInstanceProfile-kusj-dl-07`만 사용한다.
3. `kusj-proj-team02-lambda`를 생성하고 기존 SafeRole, Gemini 환경값, 코드 zip을 설정한다.
4. EC2에 환경 파일과 CA를 배치하고 DB 마이그레이션·seed, API, 크롤러를 순서대로 설정한다.
5. `kusj-proj-team02-apigateway`를 EC2에 연결해 HTTPS API 주소를 확인한다.
6. S3 bucket과 `kusj-proj-team02-amplify`를 준비해 같은 웹 빌드를 수동 배포한다. API CORS와 프론트 런타임 URL을 각 기본 도메인으로 맞춘다.
7. 별도 승인 후 실제 브라우저/API 흐름, RDS TLS, Gemini, Titan 임베딩, 크롤러 실행 결과를 검증한다. AWS 라이브 검증 전에는 배포 완료로 표시하지 않는다.

완료 판정에는 Amplify의 `/`·`/app/`·새로고침, API Gateway `/health`, 게스트 대화에서 확인 조건·추천·공식 신청 링크, `source: rds-mysql`, `searchStatus: ok`, RDS TLS와 역할 권한 확인이 포함된다. `searchStatus: unavailable`을 의미 검색 성공으로 표시하지 않는다. 실제 AWS 호출·배포·DB DDL은 이 계획 문서 작성에서 수행하지 않았다.

## 공식 근거

- [Amplify Hosting 수동 배포](https://docs.aws.amazon.com/amplify/hosting/userguide/manual-deploys.html): Git 연결 없이 정적 zip 업로드.
- [Gemini API function calling](https://ai.google.dev/gemini-api/docs/function-calling): Interactions API의 한정 함수 호출 설정.
- [MySQL JSON Schema 검증](https://dev.mysql.com/doc/refman/8.4/en/json-validation-functions.html): CHECK 안의 JSON_SCHEMA_VALID 사용.
- [MySQL DDL 자동 커밋](https://dev.mysql.com/doc/refman/8.4/en/implicit-commit.html): 전체 migration을 단일 롤백으로 되돌릴 수 없음.
- [RDS TLS 안내](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/UsingWithRDS.SSL.html): CA 인증서와 클라이언트 TLS.
- [Lambda 환경 변수](https://docs.aws.amazon.com/lambda/latest/dg/configuration-envvars.html): `AWS_REGION`은 Lambda 예약 변수라 직접 설정하지 않는다.
- [API Gateway HTTP proxy](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-http.html), [경로 매핑](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-parameter-mapping.html): 기존 HTTP 서버를 HTTPS API에 연결한다.

### CHAT-07 수동 배포 전 확인
007_official_details.sql까지의 마이그레이션과 검토 시드를 API 교체 전에 적용한다. API·수집기는 DATA_GO_KR_SERVICE_KEY를 공유하고 온통청년 수집에만 YOUTH_CENTER_API_KEY를 사용한다. 기존 GOV24_SERVICE_KEY는 공통 키가 없는 경우 정부24에만 허용한다. 각 키는 서버에만 주입한다. 신규 공식 링크 4건은 sources.json의 manual 항목이며 자동 수집하지 않는다. 정적 배포 시 config:web으로 공개 HTTPS API를 명시한다. 4173 로컬 preview의 8010 자동 연결은 운영 주소에 적용되지 않는다. AWS 배포 및 운영 검증은 유보 상태다.

## KU-01 학교 공지 갱신 · 배포 시 적용
기존 MySQL에 008·009와 검토한 장학금 seed를 적용한다. 승인 후 기존 EC2의 crawler 환경에서 최초 1회 `python -m dondream_crawler.campus --full`을 실행한다. 이후 매일 한국 시간 06시(UTC 21시)에 같은 환경으로 `python -m dondream_crawler.campus`를 한 번 실행하도록 기존 호스트 스케줄러에 등록한다. 작업 디렉터리와 PYTHONPATH=services/crawler/src, DB TLS 환경을 유지한다. 종료 코드와 미완료 건수를 확인하고 403·429 시 반복 실행을 중단한다. 이번 배포에서는 초기 데이터를 로컬에서 이전하고 증분 일정을 등록했다.

## V9 배포 전 확인

공식 웹 검색은 API 서버에만 `WEB_SEARCH_ENABLED=true`와 `TAVILY_API_KEY`를 설정한다. 기존 AI 공급자 설정을 유지한다. 배포 승인 후 실제 경로에서 API Gateway의 Accept 전달과 NDJSON 중간 이벤트 도착 여부를 점검한다. 버퍼링되면 진행 표시가 늦을 수 있다. Accept를 생략하는 기존 클라이언트는 JSON 응답을 사용한다. AWS 경로는 아직 검증하지 않았다.

## V10 · 배포 승인 후 적용 순서

이번 배포에서 적용했다. 재배포 시 010_notice_facts.sql을 API보다 먼저 적용한다. 구버전 서비스는 새 테이블을 읽지 않으므로 되돌릴 때 원문과 추출 결과를 보존한다. 크롤러 의존성을 갱신하고 승인된 학교 수집 작업에서 학교 수집 명령에 `--facts`를 붙여 동기화 직후 최근 공고를 정비한다. 별도 개발용 notice_facts CLI는 루프백 전용이다. AI 핸들러와 API를 먼저 교체하고 검증 후 정적 웹을 갱신한다. 429 재시도 제한은 API 프로세스별로 적용한다.

### V11 학과 게시판 수집

API와 수집기를 실행하기 전에 기존 010에 이어 `database/migrations/011_department_sync.sql`을 적용한다. 두 서비스가 같은 저장소 경로의 `database/seeds/departments.json`을 읽을 수 있게 포함한다. 아래는 루프백 MySQL에서만 실행하는 명령이다.

```sh
PYTHONPATH=services/crawler/src .venv/bin/python -m dondream_crawler.campus --local --departments-only --full --facts
.venv/bin/python tooling/scripts/check-departments-local.py
```

최초 365일을 조회한다. 이후 일 단위로 같은 명령에서 `--full`을 빼면 마지막 성공일에서 14일을 겹쳐 읽는다. 주기적으로 전체 재수집해 과거 글 수정을 확인한다. 실패한 게시판은 `--board secu173 --full --facts`처럼 개별 재처리한다. 최초 적재와 정기 실행을 구분하며 로컬 상시 스케줄러는 설치하지 않는다. 본문·첨부 변경과 게시판 오류는 별도로 기록한다. PDF 추출, HWP 미리보기, DOCX 텍스트에 없는 내용은 원문에서 확인한다.
