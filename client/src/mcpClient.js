import { Client } from "@modelcontextprotocol/sdk/client/index.js";
import { SSEClientTransport } from "@modelcontextprotocol/sdk/client/sse.js";

export async function connectMCP() {
  const transport = new SSEClientTransport(
    new URL("http://localhost:8000/sse"),
    { headers: { "x-api-key": "secret-api-key" } }  // Add your API key here
  );
  const client = new Client({ name: "webllm-mcp-demo", version: "1.0.0" });
  await client.connect(transport);
  return client;
}