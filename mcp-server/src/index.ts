import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { z } from "zod";

// ── config ───────────────────────────────────────────────────────────────────
const RAG_API_URL = process.env.RAG_API_URL ?? "http://localhost:8000";

// ── helpers ───────────────────────────────────────────────────────────────────
async function askRag(question: string): Promise<string> {
  const response = await fetch(`${RAG_API_URL}/ask`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ question }),
  });

  if (!response.ok) {
    throw new Error(`RAG API error: ${response.status} ${response.statusText}`);
  }

  const data = (await response.json()) as { answer: string };
  return data.answer;
}

async function resetMemory(): Promise<string> {
  const response = await fetch(`${RAG_API_URL}/reset`, { method: "POST" });
  if (!response.ok) {
    throw new Error(`Reset failed: ${response.status}`);
  }
  return "Conversation memory cleared successfully.";
}

async function checkHealth(): Promise<string> {
  const response = await fetch(`${RAG_API_URL}/health`);
  if (!response.ok) {
    throw new Error(`Health check failed: ${response.status}`);
  }
  const data = (await response.json()) as {
    status: string;
    model: string;
    chunks: number;
  };
  return `RAG system is ${data.status}. Model: ${data.model}. Indexed chunks: ${data.chunks}.`;
}

// ── MCP server ────────────────────────────────────────────────────────────────
const server = new McpServer({
  name: "kaiserslautern-university-rag",
  version: "1.0.0",
});

// Tool 1 — ask a question to the RAG chatbot
server.tool(
  "ask_university_chatbot",
  "Ask a question about Kaiserslautern University of Applied Sciences. " +
    "The chatbot has knowledge about: professors, contacts, exam dates (Klausuren), " +
    "internship requirements (Vorpraktikum), appointments (Termine), and extra information. " +
    "It remembers the conversation history so you can ask follow-up questions.",
  {
    question: z
      .string()
      .min(1)
      .describe(
        "The question to ask — e.g. 'Who is the professor for AI?' or 'When is the next exam?'"
      ),
  },
  async ({ question }) => {
    try {
      const answer = await askRag(question);
      return {
        content: [
          {
            type: "text",
            text: answer,
          },
        ],
      };
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      return {
        content: [
          {
            type: "text",
            text: `Error contacting RAG system: ${message}. Make sure the Python API is running on ${RAG_API_URL}`,
          },
        ],
        isError: true,
      };
    }
  }
);

// Tool 2 — reset conversation memory
server.tool(
  "reset_conversation",
  "Clear the chatbot's conversation history and start fresh. " +
    "Use this when you want to start a new topic unrelated to the previous conversation.",
  {},
  async () => {
    try {
      const result = await resetMemory();
      return {
        content: [{ type: "text", text: result }],
      };
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      return {
        content: [{ type: "text", text: `Error resetting memory: ${message}` }],
        isError: true,
      };
    }
  }
);

// Tool 3 — health check
server.tool(
  "check_rag_status",
  "Check if the RAG system is running correctly. " +
    "Returns the status, model name, and number of indexed document chunks.",
  {},
  async () => {
    try {
      const result = await checkHealth();
      return {
        content: [{ type: "text", text: result }],
      };
    } catch (error) {
      const message = error instanceof Error ? error.message : String(error);
      return {
        content: [
          {
            type: "text",
            text: `RAG system is not reachable: ${message}. Make sure the Python API is running on ${RAG_API_URL}`,
          },
        ],
        isError: true,
      };
    }
  }
);

// ── start ─────────────────────────────────────────────────────────────────────
async function main() {
  const transport = new StdioServerTransport();
  await server.connect(transport);
  console.error("Kaiserslautern University RAG MCP server running...");
}

main().catch((error) => {
  console.error("Fatal error:", error);
  process.exit(1);
});
