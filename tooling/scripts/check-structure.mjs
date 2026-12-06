import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const repoRoot = fileURLToPath(new URL("../../", import.meta.url));
const errors = [];

const required = [
  "apps/web/package.json",
  "apps/web/src/pages",
  "apps/web/src/domain",
  "apps/web/src/shared",
  "services/api/requirements.txt",
  "services/api/src/dondream_api/main.py",
  "services/crawler/requirements.txt",
  "services/crawler/src/dondream_crawler/main.py",
  "services/ai-explainer/src/index.mjs",
  "database/migrations",
  "database/seeds",
  "infrastructure/local/compose.yaml",
  "infrastructure/docker/api.Dockerfile",
  "infrastructure/aws/terraform/main.tf",
  "tooling/scripts"
];

for (const relativePath of required) {
  if (!fs.existsSync(path.join(repoRoot, relativePath))) errors.push(`필수 경로 누락: ${relativePath}`);
}

for (const legacyPath of ["src", "backend", "crawler", "lambda", "infra", "app", "assets", "public", "scripts", "tests"]) {
  if (fs.existsSync(path.join(repoRoot, legacyPath))) errors.push(`레거시 루트 경로가 남음: ${legacyPath}/`);
}

const apiRoot = path.join(repoRoot, "services/api/src");
const crawlerRoot = path.join(repoRoot, "services/crawler/src");

function sourceFiles(root, extension) {
  const files = [];
  const visit = (directory) => {
    for (const entry of fs.readdirSync(directory, { withFileTypes: true })) {
      const fullPath = path.join(directory, entry.name);
      if (entry.isDirectory()) visit(fullPath);
      else if (entry.name.endsWith(extension)) files.push(fullPath);
    }
  };
  visit(root);
  return files;
}

for (const file of sourceFiles(apiRoot, ".py")) {
  if (fs.readFileSync(file, "utf8").includes("dondream_crawler")) {
    errors.push(`API가 crawler 구현에 의존함: ${path.relative(repoRoot, file)}`);
  }
}
for (const file of sourceFiles(crawlerRoot, ".py")) {
  if (fs.readFileSync(file, "utf8").includes("dondream_api")) {
    errors.push(`crawler가 API 구현에 의존함: ${path.relative(repoRoot, file)}`);
  }
}

if (errors.length) {
  console.error(errors.join("\n"));
  process.exit(1);
}

console.log("구조 검사 완료: 앱·서비스·데이터베이스·인프라 경계 정상");
