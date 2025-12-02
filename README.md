# Law Reader - RAG System 📚⚖️

A Retrieval-Augmented Generation (RAG) system for querying legal documents. Upload PDF files and ask questions - the system finds relevant clauses and provides answers based on your documents.

## Features

- 📄 **PDF Ingestion** - Upload and process legal documents
- 🔍 **Semantic Search** - Find relevant document sections using vector similarity
- 🤖 **AI-Powered Answers** - Get answers from a local LLM (Ollama)
- 🎯 **Document Filtering** - Query specific documents by source ID
- 💾 **Vector Storage** - Efficient storage with Qdrant

## Tech Stack

| Component | Technology | Purpose |
|-----------|------------|---------|
| Web Framework | FastAPI | API endpoints |
| Background Jobs | Inngest | Async PDF processing |
| Vector Database | Qdrant | Store & search embeddings |
| Embeddings | Sentence Transformers | Convert text to vectors (free, local) |
| LLM | Ollama (llama3.2) | Generate answers (free, local) |
| PDF Processing | LlamaIndex | Extract text from PDFs |

## Prerequisites

- Python 3.12+
- Docker (for Qdrant)
- Ollama
- Node.js (for Inngest CLI)

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/hyu-uit/rag-law-reader.git
cd rag-law-reader
```

### 2. Install dependencies

```bash
# Install uv package manager (if not installed)
curl -LsSf https://astral.sh/uv/install.sh | sh
source ~/.local/bin/env

# Install Python dependencies
uv sync
```

### 3. Start Qdrant (Vector Database)

```bash
docker run -d --name qdrantRagDb -p 6333:6333 -v "./qdrant_storage:/qdrant/storage" qdrant/qdrant
```

### 4. Install and run Ollama

```bash
# Install Ollama
brew install ollama

# Start Ollama server
ollama serve

# Pull the LLM model (in another terminal)
ollama pull llama3.2
```

### 5. Create environment file

```bash
# Create .env file (optional - only if using OpenAI)
echo "OPENAI_API_KEY=your_key_here" > .env
```

## Running the Application

### Terminal 1: Start FastAPI server

```bash
uv run uvicorn main:app --reload
```

### Terminal 2: Start Inngest Dev Server

```bash
npx inngest-cli@latest dev -u http://127.0.0.1:8000/api/inngest --no-discovery
```

### Access the services

| Service | URL |
|---------|-----|
| FastAPI | http://127.0.0.1:8000 |
| Inngest Dev UI | http://127.0.0.1:8288 |
| Qdrant Dashboard | http://localhost:6333/dashboard |

## Usage

### 1. Ingest a PDF Document

Send event `rag/ingest_pdf` via Inngest Dev UI:

```json
{
  "name": "rag/ingest_pdf",
  "data": {
    "pdf_path": "/path/to/your/document.pdf",
    "source_id": "law_1"
  }
}
```

### 2. Query the Document

Send event `rag/query_pdf_ai` via Inngest Dev UI:

```json
{
  "name": "rag/query_pdf_ai",
  "data": {
    "question": "What is the penalty for violation?",
    "source_id": "law_1",
    "top_k": 5
  }
}
```

**Parameters:**
- `question` (required): Your question
- `source_id` (optional): Filter by specific document
- `top_k` (optional): Number of relevant chunks to retrieve (default: 5)

### 3. Response Format

```json
{
  "answer": "According to the document...",
  "sources": ["law_1"],
  "num_contexts": 5
}
```

## Project Structure

```
Law_Reader/
├── main.py           # FastAPI app & Inngest functions
├── data_loader.py    # PDF processing & embeddings
├── vector_db.py      # Qdrant vector database operations
├── custom_types.py   # Pydantic models
├── pyproject.toml    # Project dependencies
├── .env              # Environment variables (not in git)
└── README.md         # This file
```

## API Flow

### Ingestion Flow
```
PDF → Extract Text → Chunk → Embed → Store in Qdrant
```

### Query Flow
```
Question → Embed → Search Qdrant → Get relevant chunks → LLM generates answer
```

## Clearing the Database

```bash
# Delete collection
curl -X DELETE "http://localhost:6333/collections/docs"

# Or restart Qdrant
docker stop qdrantRagDb && docker rm qdrantRagDb
docker run -d --name qdrantRagDb -p 6333:6333 -v "./qdrant_storage:/qdrant/storage" qdrant/qdrant
```

## License

MIT

## Contributing

Pull requests are welcome!

