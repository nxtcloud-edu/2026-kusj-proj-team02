import { writeFile } from "node:fs/promises";

const [apiBaseUrl = "", cognitoDomain = "", cognitoClientId = "", cognitoRedirectUri = ""] = process.argv.slice(2);
const content = `window.CAMPUS_FIT_CONFIG = Object.freeze(${JSON.stringify({ apiBaseUrl, cognitoDomain, cognitoClientId, cognitoRedirectUri }, null, 2)});\n`;
await writeFile(new URL("../../apps/web/dist/config.js", import.meta.url), content);
console.log("apps/web/dist/config.js 런타임 설정 완료");
