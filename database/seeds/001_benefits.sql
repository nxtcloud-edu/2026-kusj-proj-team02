INSERT INTO benefit_programs (
  slug, name, provider, category, summary, benefit_text, application_period,
  eligibility_rules, documents, manual_checks, source_note, official_url, apply_url, verified_at
) VALUES
(
  'national-scholarship-1', '국가장학금 I유형', '한국장학재단', '장학금',
  '학자금 지원구간과 성적 기준을 충족한 대학생의 등록금 부담을 낮추는 장학금',
  '지원구간별 등록금 범위 내 차등 지원',
  '{"type":"range","start":"2026-11-24","end":"2027-01-07","label":"2026.11.24 ~ 2027.01.07"}',
  '[{"field":"citizenship","op":"eq","value":"KR","label":"대한민국 국적"},{"field":"studentStatus","op":"oneOf","value":["enrolled","new"],"label":"국내 대학 재학·입학 예정"},{"field":"incomeBracket","op":"lte","value":9,"label":"학자금 지원 9구간 이하"}]',
  '["가족관계증명서 등 대상자별 제출서류","가구원 정보제공 동의","본인 명의 전자서명수단"]',
  '["성적 기준과 대학별 지원 제한 여부는 한국장학재단의 최종 심사가 필요합니다."]',
  '재학생은 원칙적으로 1차 신청 기간에 신청해야 합니다.',
  'https://www.kosaf.go.kr/ko/scholar.do?pg=scholarship05_12_01_01_01p', 'https://www.kosaf.go.kr/ko/main.do', '2026-12-06'
),
(
  'national-work-study', '국가근로장학금', '한국장학재단', '근로·장학',
  '교내·교외 근로 경험과 장학금을 함께 얻을 수 있는 국가 장학사업',
  '근로 시간과 유형에 따라 장학금 지급',
  '{"type":"range","start":"2026-11-24","end":"2027-01-07","label":"2027년 1학기 1차: 2026.11.24 ~ 2027.01.07"}',
  '[{"field":"citizenship","op":"eq","value":"KR","label":"대한민국 국적"},{"field":"studentStatus","op":"oneOf","value":["enrolled","new"],"label":"참여 대학 재학생·입학 예정"},{"field":"incomeBracket","op":"lte","value":9,"label":"학자금 지원 9구간 이하"},{"field":"gradeScore","op":"gte","value":70,"label":"직전 학기 C0(70점) 이상"}]',
  '["국가근로장학금 통합신청","가구원 정보제공 동의","대학별 선발 제출자료"]',
  '["최종 선발은 대학별 배정 인원과 자체 기준을 함께 적용합니다."]',
  '봉사·취업연계 유형의 상시 신청 여부는 소속 대학 공지를 확인해야 합니다.',
  'https://www.kosaf.go.kr/ko/scholar.do?pg=scholarship05_04_01', 'https://www.kosaf.go.kr/ko/main.do', '2026-12-06'
),
(
  'k-pass', 'K-패스', '국토교통부·한국교통안전공단', '교통',
  '월 15회 이상 대중교통을 이용하면 이용액 일부를 환급하는 교통비 지원',
  '청년층 기준 대중교통비 30% 환급',
  '{"type":"always","label":"상시 가입"}',
  '[{"field":"age","op":"gte","value":19,"label":"만 19세 이상"},{"field":"participatingRegion","op":"eq","value":true,"label":"K-패스 참여 지자체 주민등록"}]',
  '["K-패스 참여 카드사의 카드","본인 명의 휴대전화","주소지 검증 정보"]', '[]',
  '청년 환급률은 만 19~34세에 적용되며 월 이용 조건은 공식 안내를 확인하세요.',
  'https://main.kotsa.or.kr/portal/contents.do?menuCode=01080300', 'https://korea-pass.kr/', '2026-12-06'
),
(
  'youth-rent-2026', '2026 청년월세 지원사업', '국토교통부·복지로', '주거',
  '부모와 별도 거주하는 무주택 청년의 월세를 월 최대 20만 원 지원',
  '월 최대 20만 원, 최장 24개월',
  '{"type":"range","start":"2026-03-30","end":"2026-05-29","label":"2026.03.30 ~ 2026.05.29 (접수 종료)"}',
  '[{"field":"age","op":"between","value":[19,34],"label":"만 19~34세"},{"field":"housing","op":"eq","value":"separateRent","label":"부모와 별도 월세 거주"},{"field":"ownsHome","op":"eq","value":false,"label":"무주택 청년"}]',
  '["임대차계약서","최근 월세 이체 증빙","가족관계증명서","소득·재산 신고 관련 서류"]',
  '["원가구·청년가구 소득과 재산 기준은 복지로 모의계산 또는 담당기관 확인이 필요합니다."]',
  '2026년 신규 신청 접수는 종료되었습니다. 다음 공고가 게시되면 기준을 다시 확인해야 합니다.',
  'https://www.bokjiro.go.kr/ssis-tbu/twataa/wlfareInfo/moveTWAT52011M.do?wlfareInfoId=WLF00004661', 'https://www.bokjiro.go.kr/', '2026-12-06'
)
ON CONFLICT (slug) DO UPDATE SET
  provider = EXCLUDED.provider, category = EXCLUDED.category, benefit_text = EXCLUDED.benefit_text,
  official_url = EXCLUDED.official_url, apply_url = EXCLUDED.apply_url,
  name = EXCLUDED.name, summary = EXCLUDED.summary, application_period = EXCLUDED.application_period,
  eligibility_rules = EXCLUDED.eligibility_rules, documents = EXCLUDED.documents,
  manual_checks = EXCLUDED.manual_checks, source_note = EXCLUDED.source_note,
  verified_at = EXCLUDED.verified_at, updated_at = now();
