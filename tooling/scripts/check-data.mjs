import { readFile } from "node:fs/promises";

const BENEFITS = JSON.parse(await readFile(new URL("../../apps/web/src/domain/benefits/catalog.json", import.meta.url), "utf8"));

const required = ["id", "name", "provider", "summary", "verifiedAt", "officialUrl", "applyUrl", "rules", "regions"];
const ids = new Set();
const errors = [];
for (const benefit of BENEFITS) {
  required.forEach((key) => benefit[key] === undefined && errors.push(`${benefit.id || "unknown"}: ${key} 누락`));
  if (ids.has(benefit.id)) errors.push(`${benefit.id}: ID 중복`);
  ids.add(benefit.id);
  for (const key of ["officialUrl", "applyUrl"]) {
    try { if (new URL(benefit[key]).protocol !== "https:") errors.push(`${benefit.id}: ${key}는 HTTPS여야 함`); }
    catch { errors.push(`${benefit.id}: ${key} URL 형식 오류`); }
  }
  if (!/^\d{4}-\d{2}-\d{2}$/.test(benefit.verifiedAt)) errors.push(`${benefit.id}: verifiedAt 형식 오류`);
  if (!Array.isArray(benefit.regions) || !benefit.regions.length ||
      benefit.regions.some((region) => !["national", "seoul", "sejong"].includes(region))) {
    errors.push(`${benefit.id}: regions는 national/seoul/sejong 중 하나 이상이어야 함`);
  }
}
if (errors.length) {
  console.error(errors.join("\n"));
  process.exit(1);
}
console.log(`데이터 검사 완료: ${BENEFITS.length}개 혜택, ID·필수 필드·공식 URL 정상`);
