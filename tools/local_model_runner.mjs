import { readFileSync } from "node:fs";
import { getLlama, LlamaChatSession } from "node-llama-cpp";

const request = JSON.parse(readFileSync(0, "utf8"));
const llama = await getLlama({ gpu: false, logLevel: "error" });
const model = await llama.loadModel({ modelPath: process.argv[2] });
const context = await model.createContext({ contextSize: 4096, threads: 4 });
try {
  const sequence = context.getSequence();
  const session = new LlamaChatSession({ contextSequence: sequence, systemPrompt: request.instructions });
  const grammar = await llama.getGrammarFor("json");
  const answer = await session.prompt(request.input, {
    grammar,
    maxTokens: request.max_output_tokens,
    temperature: 0,
  });
  const meter = sequence.tokenMeter.getState();
  process.stdout.write(JSON.stringify({
    status: "completed",
    model: request.model,
    output: [{ type: "message", content: [{ type: "output_text", text: answer }] }],
    usage: { input_tokens: meter.usedInputTokens, output_tokens: meter.usedOutputTokens },
  }));
} finally {
  await context.dispose();
  await model.dispose();
}
