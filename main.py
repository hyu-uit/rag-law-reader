import logging
from fastapi import FastAPI
import inngest
import inngest.fast_api
from dotenv import load_dotenv
import ollama
import uuid
import os
import datetime
from data_loader import load_and_chunk_pdf, embed_texts
from vector_db import QdrantStorage
from custom_types import RAGChunkAndSrc, RAGUpsertResult, RAGSearchResult, RAGQueryResult

load_dotenv()

inngest_client = inngest.Inngest(
    app_id="law_agent",
    logger=logging.getLogger('uvicorn'),
    is_production=False,
)

@inngest_client.create_function(
    fn_id="RAG: Ingest PDF",
    trigger=inngest.TriggerEvent(event="rag/ingest_pdf")
)
async def rag_ingest_pdf(ctx: inngest.Context):
    def _load():
        pdf_path = ctx.event.data.get("pdf_path")
        source_id = ctx.event.data.get("source_id", pdf_path)
        chunks = load_and_chunk_pdf(pdf_path)
        return {"chunks": chunks, "source_id": source_id}

    def _upsert(data: dict):
        chunks = data["chunks"]
        source_id = data["source_id"]
        vecs = embed_texts(chunks)
        ids = [str(uuid.uuid5(uuid.NAMESPACE_URL, f"{source_id}:{i}")) for i in range(len(chunks))]
        payloads = [{"source": source_id, "text": chunks[i]} for i in range(len(chunks))]
        QdrantStorage().upsert(ids, vecs, payloads)
        return {"ingested": len(chunks)}

    chunks_and_src = await ctx.step.run("load-and-chunk", _load)
    ingested = await ctx.step.run("embed-and-upsert", lambda: _upsert(chunks_and_src))
    return ingested

@inngest_client.create_function(
    fn_id="RAG: Query PDF",
    trigger=inngest.TriggerEvent(event="rag/query_pdf_ai")
)
async def rag_query_pdf_ai(ctx: inngest.Context):
    def _search(question: str, top_k: int = 5, source_id: str = None):
       query_vec = embed_texts([question])[0]
       store = QdrantStorage()
       found = store.search(query_vec, top_k, source_id)
       return {"contexts": found["contexts"], "sources": found["sources"]}

    question = ctx.event.data.get("question")
    top_k = ctx.event.data.get("top_k", 5)
    source_id = ctx.event.data.get("source_id") 
    found = await ctx.step.run("embed-and-search", lambda: _search(question, top_k, source_id))
    
    content_block = "\n\n".join(f"- {c}" for c in found["contexts"])
    user_content = (
        f"Use the following context to answer the question.\n\n"
        f"Context:\n{content_block}\n\n"
        f"Question: {question}\n\n"
        "Answer concisely using the context provided."
    )

    def _generate_answer():
        response = ollama.chat(
            model="llama3.2",  
            messages=[
                {"role": "system", "content": "You are a helpful assistant that answers questions based on the context provided."},
                {"role": "user", "content": user_content}
            ]
        )
        return {"answer": response["message"]["content"].strip()}

    result = await ctx.step.run("llm-answer", _generate_answer)
    return {"answer": result["answer"], "sources": found["sources"], "num_contexts": len(found["contexts"])}

app = FastAPI()

inngest.fast_api.serve(app, inngest_client, [rag_ingest_pdf, rag_query_pdf_ai])
