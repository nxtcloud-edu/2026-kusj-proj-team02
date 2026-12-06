import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const repoRoot = fileURLToPath(new URL("../../", import.meta.url));
const root = path.join(repoRoot, ".kiro/skills");
const agentPath = path.join(repoRoot, ".kiro/agents/team-developer.md");
const errors = [];
const expectedSkills = [
  "dondream-accessible-ui",
  "dondream-execution",
  "dondream-fastapi",
  "dondream-figma-workflow",
  "dondream-frontend",
  "dondream-product-design",
  "dondream-verification",
];

const directories = fs.readdirSync(root, { withFileTypes: true })
  .filter((entry) => entry.isDirectory())
  .map((entry) => entry.name)
  .sort();

for (const directory of directories) {
  const skillPath = path.join(root, directory, "SKILL.md");
  if (!fs.existsSync(skillPath)) {
    errors.push(`${directory}: SKILL.md 누락`);
    continue;
  }

  const source = fs.readFileSync(skillPath, "utf8");
  const match = source.match(/^---\n([\s\S]*?)\n---\n/);
  if (!match) {
    errors.push(`${directory}: YAML frontmatter 형식 오류`);
    continue;
  }

  const lines = match[1].split("\n").filter(Boolean);
  const keys = lines.map((line) => line.match(/^([a-z-]+):/)?.[1]).filter(Boolean);
  if (keys.join(",") !== "name,description") errors.push(`${directory}: frontmatter는 name, description만 허용`);

  const name = lines.find((line) => line.startsWith("name:"))?.slice(5).trim();
  const description = lines.find((line) => line.startsWith("description:"))?.slice(12).trim().replace(/^"|"$/g, "");
  if (name !== directory) errors.push(`${directory}: name과 폴더명이 다름`);
  if (!/^[a-z0-9-]{1,64}$/.test(name || "")) errors.push(`${directory}: name 형식 오류`);
  if (!description || description.length > 1024) errors.push(`${directory}: description 길이 오류`);
  if (/TODO|TBD|PLACEHOLDER/.test(source)) errors.push(`${directory}: 미완성 placeholder 존재`);

  for (const match of source.matchAll(/\[[^\]]+\]\(([^)]+)\)/g)) {
    const target = match[1];
    if (/^(?:https?:|mailto:|file:|skill:|#)/.test(target)) continue;
    const relativePath = target.split("#", 1)[0];
    if (!relativePath) continue;
    const resolved = path.resolve(path.dirname(skillPath), relativePath);
    const skillRoot = `${path.dirname(skillPath)}${path.sep}`;
    if (!resolved.startsWith(skillRoot)) {
      errors.push(`${directory}: 스킬 폴더 밖 참조 금지 (${target})`);
    } else if (!fs.existsSync(resolved)) {
      errors.push(`${directory}: 참조 파일 누락 (${target})`);
    }
  }
}

const agent = fs.readFileSync(agentPath, "utf8");
if (!agent.includes("skill://.kiro/skills/**/SKILL.md")) errors.push("team-developer: skill resource glob 누락");

for (const skill of expectedSkills) {
  if (!directories.includes(skill)) errors.push(`필수 스킬 누락: ${skill}`);
}
for (const skill of directories) {
  if (!expectedSkills.includes(skill)) errors.push(`등록되지 않은 스킬: ${skill}`);
}

if (errors.length) {
  console.error(errors.join("\n"));
  process.exit(1);
}

console.log(`스킬 검사 완료: ${directories.length}개, frontmatter·참조·리소스 연결 정상`);
