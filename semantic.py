"""Local semantic retrieval with explicit embeddings and ephemeral Chroma index."""
import json
import os
from pathlib import Path
from urllib.request import Request, urlopen
from uuid import uuid4

def embed(texts):
    endpoint = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434").rstrip("/")
    req = Request(endpoint + "/api/embed", data=json.dumps({"model":"nomic-embed-text","input":texts}).encode(), headers={"Content-Type":"application/json"})
    with urlopen(req, timeout=120) as response:
        return json.loads(response.read(4000000))["embeddings"]

def semantic_retrieve(query, limit=3, embedder=embed):
    import chromadb
    if len(query) > 24000:
        raise ValueError("Query too large")
    if not query.strip() or limit <= 0:
        return []
    docs = json.loads(Path(__file__).with_name("knowledge_base.json").read_text())
    if not docs:
        return []
    vectors = embedder([d["text"] for d in docs] + [query])
    if not isinstance(vectors, list) or len(vectors) != len(docs) + 1:
        raise ValueError("Unexpected embedding count")
    client = chromadb.EphemeralClient()
    name = "kb_" + uuid4().hex
    collection = client.create_collection(name, embedding_function=None)
    try:
        collection.add(ids=[d["id"] for d in docs], documents=[d["text"] for d in docs], embeddings=vectors[:-1])
        result = collection.query(query_embeddings=[vectors[-1]], n_results=min(limit,len(docs)), include=["documents","distances"])
        return [{"id":i,"text":t,"distance":d} for i,t,d in zip(result["ids"][0],result["documents"][0],result["distances"][0])]
    finally:
        client.delete_collection(name)
