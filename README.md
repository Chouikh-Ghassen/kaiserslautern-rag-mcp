# University RAG Chatbot + MCP Server

A domain-specific RAG system for Kaiserslautern University 
of Applied Sciences, extended as an MCP server that exposes 
the chatbot as callable tools to Claude Desktop.

## Architecture
Browser (Gradio) → original RAG chatbot
Claude Desktop → MCP Server (TypeScript) → FastAPI (Python) → RAG chain

## Tech Stack
- Python, LangChain, ChromaDB, OpenAI API, FastAPI
- TypeScript, Anthropic MCP SDK, stdio transport

## How to run

### 1. Start the Python RAG API
Create .env file in the python folder and put your openAI API :
OPENAI_API_KEY= (your API KEY)
for more information about the RAG part you can check this link :
https://github.com/Chouikh-Ghassen/RAG_Hochschule_Kaiserslautern_Chatbot

```bash
cd python
pip install fastapi uvicorn langchain-openai langchain-chroma
python api.py
```
Test it: http://localhost:8000/health

### 2. Build and run the MCP server
```bash
cd mcp-server
npm install
npm run build
```

### 3. Connect to Claude Desktop
Add this to your Claude Desktop config file:
```json
{
  "mcpServers": {
    "kaiserslautern-rag": {
      "type": "stdio",
      "command": "node",
      "args": ["path/to/mcp-server/dist/index.js"],
      "env": {
        "RAG_API_URL": "http://localhost:8000"
      }
    }
  }
}
```

### 4. Ask Claude anything
- "Who is the AI professor?"
- "When are the next Klausuren?"
- "What are the Vorpraktikum requirements?"
