// Local-only bridge that reuses the production Gemini Lambda handler.
// Input/output use Lambda's JSON event contract; no AWS service is called.
import { handler } from "../services/ai-explainer/src/index.mjs";

console.log = () => {};

let input = "";
for await (const chunk of process.stdin) input += chunk;

try {
  const result = await handler(JSON.parse(input));
  process.stdout.write(JSON.stringify(result));
} catch {
  process.stderr.write("Local AI invocation failed\n");
  process.exitCode = 1;
}
