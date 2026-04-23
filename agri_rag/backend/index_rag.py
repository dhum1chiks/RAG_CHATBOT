"""
RAG Indexing Pipeline
========================
Stores chunked .txt files into ChromaDB for RAG queries.
"""

import argparse
import logging
from pathlib import Path
from tqdm import tqdm

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger(__name__)

_ROOT     = Path(__file__).parent.parent
PROC_DIR  = _ROOT / "data" / "processed"
CHROMA_DIR = _ROOT / "data" / "chroma_db"
COLLECTION = "agriculture_rag"
EMBED_MODEL = "all-MiniLM-L6-v2"
BATCH_SIZE  = 64

def build_index():
    try:
        import chromadb
        from sentence_transformers import SentenceTransformer
    except ImportError:
        print("Install deps:  pip install sentence-transformers chromadb")
        return

    CHROMA_DIR.mkdir(parents=True, exist_ok=True)
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_or_create_collection(name=COLLECTION)

    model = SentenceTransformer(EMBED_MODEL)
    chunk_files = sorted(PROC_DIR.rglob("*.txt"))
    log.info(f"Found {len(chunk_files)} chunk files to index.")

    ids, texts, metas = [], [], []

    for path in tqdm(chunk_files, desc="Loading chunks"):
        text = path.read_text(encoding="utf-8", errors="ignore").strip()
        if not text: continue
        ids.append(path.stem)
        texts.append(text)
        metas.append({"source": path.parent.name, "file": path.name})

    for i in range(0, len(ids), BATCH_SIZE):
        b_ids = ids[i : i + BATCH_SIZE]
        b_texts = texts[i : i + BATCH_SIZE]
        b_metas = metas[i : i + BATCH_SIZE]
        embeddings = model.encode(b_texts).tolist()
        collection.upsert(ids=b_ids, documents=b_texts, embeddings=embeddings, metadatas=b_metas)

    log.info(f"✅ Index complete. Total vectors: {collection.count()}")

def query_index(query: str, top_k: int = 5):
    import chromadb
    from sentence_transformers import SentenceTransformer
    client = chromadb.PersistentClient(path=str(CHROMA_DIR))
    collection = client.get_collection(COLLECTION)
    model = SentenceTransformer(EMBED_MODEL)

    results = collection.query(query_embeddings=model.encode([query]).tolist(), n_results=top_k)
    print(f"\n🔍 Query: {query}\n{'─'*60}")
    for doc, meta in zip(results["documents"][0], results["metadatas"][0]):
        print(f"\nSource: {meta['source']} | {doc[:200]}...")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--query", type=str, default=None)
    args = parser.parse_args()

    if args.query:
        query_index(args.query)
    else:
        build_index()
