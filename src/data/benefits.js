export const BENEFITS = Object.freeze([
  {
    id: "national-scholarship-1",
    name: "국가장학금 I유형",
    provider: "한국장학재단",
    category: "장학금",
    summary: "학자금 지원구간과 성적 기준을 충족한 대학생의 등록금 부담을 낮추는 장학금",
    benefit: "지원구간별 등록금 범위 내 차등 지원",
    period: { type: "range", start: "2026-11-24", end: "2027-01-07", label: "2026.11.24 ~ 2027.01.07" },
    verifiedAt: "2026-12-06",
    officialUrl: "https://www.kosaf.go.kr/ko/scholar.do?pg=scholarship05_12_01_01_01p",
    applyUrl: "https://www.kosaf.go.kr/ko/main.do",
    documents: ["가족관계증명서 등 대상자별 제출서류", "가구원 정보제공 동의", "본인 명의 전자서명수단"],
    rules: [
      { field: "citizenship", op: "eq", value: "KR", label: "대한민국 국적" },
      { field: "studentStatus", op: "oneOf", value: ["enrolled", "new"], label: "국내 대학 재학·입학 예정" },
      { field: "incomeBracket", op: "lte", value: 9, label: "학자금 지원 9구간 이하" }
    ],
    manualChecks: ["성적 기준과 대학별 지원 제한 여부는 한국장학재단의 최종 심사가 필요합니다."],
    sourceNote: "재학생은 원칙적으로 1차 신청 기간에 신청해야 합니다."
  },
  {
    id: "national-work-study",
    name: "국가근로장학금",
    provider: "한국장학재단",
    category: "근로·장학",
    summary: "교내·교외 근로 경험과 장학금을 함께 얻을 수 있는 국가 장학사업",
    benefit: "근로 시간과 유형에 따라 장학금 지급",
    period: { type: "range", start: "2026-11-24", end: "2027-01-07", label: "2027년 1학기 1차: 2026.11.24 ~ 2027.01.07" },
    verifiedAt: "2026-12-06",
    officialUrl: "https://www.kosaf.go.kr/ko/scholar.do?pg=scholarship05_04_01",
    applyUrl: "https://www.kosaf.go.kr/ko/main.do",
    documents: ["국가근로장학금 통합신청", "가구원 정보제공 동의", "대학별 선발 제출자료"],
    rules: [
      { field: "citizenship", op: "eq", value: "KR", label: "대한민국 국적" },
      { field: "studentStatus", op: "oneOf", value: ["enrolled", "new"], label: "참여 대학 재학생·입학 예정" },
      { field: "incomeBracket", op: "lte", value: 9, label: "학자금 지원 9구간 이하" },
      { field: "gradeScore", op: "gte", value: 70, label: "직전 학기 C0(70점) 이상" }
    ],
    manualChecks: ["최종 선발은 대학별 배정 인원과 자체 기준을 함께 적용합니다."],
    sourceNote: "봉사·취업연계 유형의 상시 신청 여부는 소속 대학 공지를 확인해야 합니다."
  },
  {
    id: "k-pass",
    name: "K-패스",
    provider: "국토교통부·한국교통안전공단",
    category: "교통",
    summary: "월 15회 이상 대중교통을 이용하면 이용액 일부를 환급하는 교통비 지원",
    benefit: "청년층 기준 대중교통비 30% 환급",
    period: { type: "always", label: "상시 가입" },
    verifiedAt: "2026-12-06",
    officialUrl: "https://main.kotsa.or.kr/portal/contents.do?menuCode=01080300",
    applyUrl: "https://korea-pass.kr/",
    documents: ["K-패스 참여 카드사의 카드", "본인 명의 휴대전화", "주소지 검증 정보"],
    rules: [
      { field: "age", op: "gte", value: 19, label: "만 19세 이상" },
      { field: "participatingRegion", op: "eq", value: true, label: "K-패스 참여 지자체 주민등록" }
    ],
    manualChecks: [],
    sourceNote: "청년 환급률은 만 19~34세에 적용되며 월 이용 조건은 공식 안내를 확인하세요."
  },
  {
    id: "youth-rent-2026",
    name: "2026 청년월세 지원사업",
    provider: "국토교통부·복지로",
    category: "주거",
    summary: "부모와 별도 거주하는 무주택 청년의 월세를 월 최대 20만 원 지원",
    benefit: "월 최대 20만 원, 최장 24개월",
    period: { type: "range", start: "2026-03-30", end: "2026-05-29", label: "2026.03.30 ~ 2026.05.29 (접수 종료)" },
    verifiedAt: "2026-12-06",
    officialUrl: "https://www.bokjiro.go.kr/ssis-tbu/twataa/wlfareInfo/moveTWAT52011M.do?wlfareInfoId=WLF00004661",
    applyUrl: "https://www.bokjiro.go.kr/",
    documents: ["임대차계약서", "최근 월세 이체 증빙", "가족관계증명서", "소득·재산 신고 관련 서류"],
    rules: [
      { field: "age", op: "between", value: [19, 34], label: "만 19~34세" },
      { field: "housing", op: "eq", value: "separateRent", label: "부모와 별도 월세 거주" },
      { field: "ownsHome", op: "eq", value: false, label: "무주택 청년" }
    ],
    manualChecks: ["원가구·청년가구 소득과 재산 기준은 복지로 모의계산 또는 담당기관 확인이 필요합니다."],
    sourceNote: "2026년 신규 신청 접수는 종료되었습니다. 다음 공고가 게시되면 기준을 다시 확인해야 합니다."
  }
]);
