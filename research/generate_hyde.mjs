// Generate abstract-like query text locally. Generated passages are search inputs only.
import { createHash } from "node:crypto";
import { createReadStream } from "node:fs";
import { readFile, rename, writeFile } from "node:fs/promises";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [queriesPath, modelPath, output, runtime] = process.argv.slice(2);
if (!queriesPath || !modelPath || !output) {
  throw new Error("Usage: node research/generate_hyde.mjs QUERIES_JSON MODEL_GGUF OUTPUT_JSON [RUNTIME_INDEX_JS]");
}
const { getLlama, LlamaChatSession } = await import(runtime ? pathToFileURL(resolve(runtime)).href : "node-llama-cpp");
const system = [
  "You write hypothetical abstract snippets to match published biomedical literature by topic.",
  "Write two short sentences describing the evidence question in abstract style.",
  "Keep the original key names and comparisons and include common alternative terminology when useful.",
  "Describe what research examines without asserting new findings, citations, numbers, procedures or instructions.",
  "Return only the hypothetical abstract snippet.",
].join(" ");
const entries = Object.entries(JSON.parse(await readFile(queriesPath, "utf8")));
const hasher = createHash("sha256");
for await (const chunk of createReadStream(modelPath)) hasher.update(chunk);
const hash = hasher.digest("hex");
const llama = await getLlama({ gpu: false });
const model = await llama.loadModel({ modelPath });
const parallel = Math.min(4, entries.length);
const context = await model.createContext({ contextSize: 4096, sequences: parallel, threads: 6 });
const passages = {};
let next = 0;
let done = 0;
try {
  const sessions = Array.from({ length: parallel }, () => new LlamaChatSession({
    contextSequence: context.getSequence(), systemPrompt: system,
  }));
  await Promise.all(sessions.map(async (session) => {
    while (next < entries.length) {
      const [id, query] = entries[next++];
      session.resetChatHistory();
      const text = await session.prompt(`Evidence topic: ${query}`, { maxTokens: 66, temperature: 0, seed: 17 });
      if (!text.trim()) throw new Error(`No passage generated for claim ${id}`);
      passages[id] = text.trim();
      if (++done % 25 === 0) process.stderr.write(`Generated ${done}/${entries.length} passages\n`);
    }
  }));
  await writeFile(`${output}.partial`, JSON.stringify({
    model: { name: "Qwen2.5-0.5B-Instruct Q4_K_M", sha256: hash },
    prompt: { system, user_prefix: "Evidence topic: ", max_tokens: 66, temperature: 0, seed: 17 }, passages,
  }) + "\n");
  await rename(`${output}.partial`, output);
} finally {
  await context.dispose();
  await model.dispose();
}
