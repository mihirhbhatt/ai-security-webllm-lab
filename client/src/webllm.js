import { CreateMLCEngine } from "@mlc-ai/web-llm";

let engine = null;

export async function loadModel() {
  // Load Llama-3-8B-Instruct (requires ~5GB RAM and WebGPU)
  engine = await CreateMLCEngine("Llama-3-8B-Instruct");
  return engine;
}

export function getEngine() {
  return engine;
}