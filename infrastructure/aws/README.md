# 기존 실습 자원 사용

배포 기준은 `docs/DEPLOYMENT.md`다. Terraform으로 IAM/VPC/CloudFront/Cognito/ALB를 생성하지 않는다. AWS 자원은 이 저장소 실행만으로 변경되지 않는다.

EC2 t3 계열(x86_64), us-east-1, SafeInstanceProfile-{username}. Lambda는 SafeRole-{username}. S3 버킷 prefix는 실제 실습 username이며 GitHub ID와 같다고 가정하지 않는다.

EC2의 프로젝트 경로를 `/opt/dondream`, 가상환경을 `.venv`로 배치한 경우 systemd unit 예시:

```ini
[Unit]
Description=Dondream API
After=network-online.target
[Service]
User=ec2-user
WorkingDirectory=/opt/dondream
Environment=PYTHONPATH=/opt/dondream/services/api/src
EnvironmentFile=/etc/dondream/api.env
ExecStart=/opt/dondream/.venv/bin/uvicorn dondream_api.main:app --host 0.0.0.0 --port 8000
Restart=on-failure
[Install]
WantedBy=multi-user.target
```

같은 인스턴스에서 실행하는 공식 출처 크롤러의 oneshot unit 예시. systemd timer는 이 unit을 12시간마다 시작한다.

```ini
[Unit]
Description=Dondream official-source crawler
After=network-online.target
[Service]
Type=oneshot
User=ec2-user
WorkingDirectory=/opt/dondream
Environment=PYTHONPATH=/opt/dondream/services/crawler/src
EnvironmentFile=/etc/dondream/crawler.env
ExecStart=/opt/dondream/.venv/bin/python -m dondream_crawler.main
```

API 환경 파일은 `services/api/.env.example`을 참고하고 crawler 환경 파일은 `docs/DEPLOYMENT.md`의 crawler 항목을 따른다. 실제 비밀번호는 Git 밖에서 권한 600으로 관리한다. 앱 기동에 migration/seed를 결합하지 않는다. API Gateway HTTP API의 HTTP integration을 EC2 엔드포인트로 연결하고 API의 CORS에 HTTPS 프론트 origin을 지정한다. 게이트웨이는 통합 기본 timeout/페이로드 제한 안에서 검증한다. 외부 요청 제한을 위해 EC2 포트 노출과 게이트웨이 throttling을 실습 권한 내에서 설정한다. CORS는 인증이나 서버 접근 제한을 대신하지 않는다.

라이브 연결 정보·role 권한·DB 비밀번호는 아직 이 저장소에서 검증하지 않았다. 접근 거부를 우회하는 키·새 역할은 만들지 않는다.
