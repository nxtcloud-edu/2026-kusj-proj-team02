# AWS Deployment

## 0. 필요한 권한과 도구

- Node.js 24와 npm
- Terraform 1.7+
- AWS CLI v2와 서울 리전(`ap-northeast-2`) 계정
- Bedrock에서 사용할 Converse 모델 및 Titan Embeddings 모델 접근
- Terraform이 VPC, IAM, EC2, ALB, RDS, Lambda, S3, CloudFront, Cognito, ECR을 생성할 권한

이 저장소에는 AWS 자격 증명을 커밋하지 않는다.

## 1. 인프라 생성

```bash
cp infrastructure/aws/terraform/terraform.tfvars.example infrastructure/aws/terraform/terraform.tfvars
terraform -chdir=infrastructure/aws/terraform init
terraform -chdir=infrastructure/aws/terraform plan -out=tfplan
terraform -chdir=infrastructure/aws/terraform apply tfplan
```

`bedrock_model_id`는 해당 계정과 리전에서 실제 활성화한 모델/추론 프로필 ID로 바꾼다. `apply`는 과금 리소스를 생성하므로 plan의 대상과 예상 비용을 확인한 뒤 실행한다.

## 2. 첫 애플리케이션 배포

Terraform 출력값을 GitHub Actions repository variables에 등록한다.

| GitHub variable | Terraform output |
|---|---|
| `SITE_URL` | `site_url` |
| `S3_BUCKET` | `s3_bucket` |
| `CLOUDFRONT_DISTRIBUTION_ID` | `cloudfront_distribution_id` |
| `ECR_REPOSITORY_URL` | `ecr_repository_url` |
| `EC2_INSTANCE_ID` | `ec2_instance_id` |
| `COGNITO_DOMAIN` | `cognito_domain` |
| `COGNITO_CLIENT_ID` | `cognito_client_id` |
| `COGNITO_REDIRECT_URI` | `cognito_redirect_uri` |
| `AI_LAMBDA_NAME` | `ai_lambda_name` |

AWS OIDC 배포 역할 ARN은 GitHub Actions secret `AWS_DEPLOY_ROLE_ARN`에 등록한다. 역할은 최소한 ECR push, S3 sync, CloudFront invalidation, Lambda code update, 대상 EC2에 대한 SSM SendCommand 권한이 필요하다.

이후 Actions의 `Deploy application`을 수동 실행한다. 워크플로는 다음을 수행한다.

1. `npm ci` 후 React 타입·테스트 검증과 Vite 다중 진입점 정적 빌드
2. Cognito/API 런타임 설정 주입 및 S3 동기화
3. ARM64 API 이미지를 ECR에 push
4. Lambda 코드 갱신
5. SSM으로 EC2 컨테이너 재시작
6. CloudFront 캐시 무효화

## 3. 수동 배포 대안

```bash
npm ci
npm run verify
npm run config:web -- "$SITE_URL" "$COGNITO_DOMAIN" "$COGNITO_CLIENT_ID" "$COGNITO_REDIRECT_URI"
aws s3 sync apps/web/dist/ "s3://$S3_BUCKET/" --delete

aws ecr get-login-password --region ap-northeast-2 \
  | docker login --username AWS --password-stdin "${ECR_REPOSITORY_URL%/*}"
docker buildx build --platform linux/arm64 -f infrastructure/docker/api.Dockerfile \
  -t "$ECR_REPOSITORY_URL:latest" --push .
```

EC2는 ECR 이미지가 처음 올라온 뒤 `campus-fit.service`를 재시작해야 한다. SSH 대신 SSM Run Command를 사용한다.

## 4. 배포 검증

- `SITE_URL/` 소개 페이지 응답
- `SITE_URL/app/` 데모 프로필 입력부터 결과까지 완료
- `SITE_URL/api/recommend` POST가 `source: rds-pgvector` 반환
- 로그인 후 추천 요청에서 `saved: true`, 게스트는 `saved: false`
- AI 설명 라벨이 `Lambda + Amazon Bedrock`
- EC2에서 `systemctl status campus-fit-crawler.timer`
- RDS `crawl_runs` 최신 행이 `succeeded` 또는 원인이 기록된 `partial`
- 모바일 390px 및 발표 노트북 1440px 화면 점검

## 5. 발표 후 비용 정리

발표 후 유지하지 않는다면 먼저 RDS 백업 필요 여부를 확인하고 다음을 실행한다.

```bash
terraform -chdir=infrastructure/aws/terraform plan -destroy
terraform -chdir=infrastructure/aws/terraform destroy
```

RDS, ALB, EC2는 사용량이 적어도 비용이 발생한다. CloudWatch 로그, ECR 이미지, Secrets Manager secret도 잔존 여부를 확인한다.

## 자연어 대화 배포 확인

기존 EC2와 AI Lambda 배포를 함께 갱신한다. `BEDROCK_MODEL_ID`는 Converse tool use를 지원하고 계정/리전에서 호출 가능한 모델이어야 한다. 단순 텍스트 응답 모델은 fallback으로 처리된다. 새 MCP Gateway·DB·서비스는 배포하지 않는다.

- Lambda 도구 선택과 설명은 모델 타임아웃 15초, SDK 자동 재시도 없음. EC2 Lambda 읽기 18초, 웹 20초. 카탈로그/검색까지 포함한 실제 전체 지연은 측정 후 조정한다.
- 기존 Lambda 예약 동시성 2를 그대로 사용한다. 혼잡 시 선택형 흐름이 유지되는지 실제 호출로 확인한다.
- Lambda는 `Dondream/AI` Embedded Metric Format으로 `Operation`, `Outcome`, `InvocationCount`, `LatencyMs`만 기록한다. 원문·프로필·모델 응답은 로그와 지표에 넣지 않는다.
- Terraform은 Lambda `Errors`, `Throttles`, 15초 초과 `Duration` 알람을 구성한다. 알람 통지 대상은 운영 환경에서 별도로 연결하며, 이번 구성에는 SNS를 추가하지 않는다.
- Bedrock 모델 호출 로깅과 CloudWatch 설정에서 원문·프로필을 저장하지 않는지 확인한다. 애플리케이션은 payload를 로그에 쓰지 않는다.
- 배포 후 자연어 복합 조건→확인→추천→설명·링크, 모름, 수정, 범위 밖 요청, 모델 장애 복구를 검증한다. mock 성공은 실 AWS 검증을 대신하지 않는다.

## 저장소 이전 · 2026-12-08

프로젝트 기준 저장소는 `nxtcloud-edu/2026-kusj-proj-team02`다. Terraform github_repository 기본값·예시를 새 저장소에 맞췄다. Git 이력·파일 복사는 GitHub Actions secrets/variables/environments나 기존 AWS OIDC trust를 자동 이전하지 않는다. 실 배포 전 새 저장소 설정과 실제 IAM trust의 repository subject를 검증해야 하며, 이번 이전에서는 AWS apply·배포를 실행하지 않는다.
