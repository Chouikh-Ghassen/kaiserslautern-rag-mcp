# University RAG Chatbot + MCP Server

A domain-specific RAG system for Kaiserslautern University 
of Applied Sciences, extended as an MCP server that exposes 
the chatbot as callable tools to Claude Desktop.

## Architecture
Browser (Gradio) → original RAG chatbot
Claude Desktop → MCP Server (TypeScript) → FastAPI (Python) → RAG chain

## Tech Stack
- Python, LangChain, ChromaDB, OpenAI API
- TypeScript, Anthropic MCP SDK
- FastAPI, stdio transport

## How to run
1. Start the Python API: python api.py
2. Build the MCP server: cd mcp-server && npm run build
3. Add to Claude Desktop config
4. Ask Claude anything about Kaiserslautern University
