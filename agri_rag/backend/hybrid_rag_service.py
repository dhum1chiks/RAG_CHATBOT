"""
Hybrid RAG service combining:
  1. Dense semantic search  (ChromaDB + sentence-transformers)
  2. Sparse keyword search  (BM25, zero extra dependencies)
  3. Graph-based context expansion (NetworkX sequential-chunk traversal)
Results merged via Reciprocal Rank Fusion (RRF).
"""

import chromadb
import networkx as nx
from sentence_transformers import SentenceTransformer
from pathlib import Path
import time
import re
import math
from collections import defaultdict
from typing import List, Dict, Tuple

CHROMA_DIR = Path(__file__).parent.parent / "data" / "chroma_db"
COLLECTION_NAME = "agriculture_rag"


# ---------------------------------------------------------------------------
# Helpers for chunk ID parsing
# ---------------------------------------------------------------------------

def _extract_doc_id(chunk_id: str) -> str:
    return re.sub(r"_chunk\d+$", "", chunk_id)


def _extract_chunk_number(chunk_id: str) -> int:
    match = re.search(r"_chunk(\d+)$", chunk_id)
    return int(match.group(1)) if match else 0


# ---------------------------------------------------------------------------
# BM25 (Robertson–Sparck Jones, pure Python)
# ---------------------------------------------------------------------------

class BM25:
    def __init__(self, k1: float = 1.5, b: float = 0.75):
        self.k1 = k1
        self.b = b
        self._doc_freqs: List[Dict[str, int]] = []
        self._doc_len: List[int] = []
        self._idf: Dict[str, float] = {}
        self._doc_ids: List[str] = []
        self._avgdl: float = 0.0

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return re.findall(r"\b[a-zA-Z]{2,}\b", text.lower())

    def fit(self, documents: List[str], doc_ids: List[str]) -> None:
        self._doc_ids = list(doc_ids)
        nd: Dict[str, int] = {}

        for doc in documents:
            tokens = self._tokenize(doc)
            self._doc_len.append(len(tokens))
            freq: Dict[str, int] = defaultdict(int)
            for token in tokens:
                freq[token] += 1
            self._doc_freqs.append(dict(freq))
            for word in freq:
                nd[word] = nd.get(word, 0) + 1

        n = len(documents)
        self._avgdl = sum(self._doc_len) / n if n else 1.0
        for word, df in nd.items():
            self._idf[word] = math.log((n - df + 0.5) / (df + 0.5) + 1)

    def get_scores(self, query: str, top_k: int = 10) -> List[Tuple[str, float]]:
        query_tokens = self._tokenize(query)
        scores: List[Tuple[str, float]] = []

        for i, doc_freq in enumerate(self._doc_freqs):
            score = 0.0
            dl = self._doc_len[i]
            for token in query_tokens:
                if token not in doc_freq:
                    continue
                freq = doc_freq[token]
                idf = self._idf.get(token, 0.0)
                tf = (freq * (self.k1 + 1)) / (
                    freq + self.k1 * (1 - self.b + self.b * dl / self._avgdl)
                )
                score += idf * tf
            if score > 0:
                scores.append((self._doc_ids[i], score))

        scores.sort(key=lambda x: x[1], reverse=True)
        return scores[:top_k]


# ---------------------------------------------------------------------------
# Reciprocal Rank Fusion
# ---------------------------------------------------------------------------

def _rrf(dense_ids: List[str], sparse_ids: List[str], k: int = 60) -> List[str]:
    rrf_scores: Dict[str, float] = defaultdict(float)
    for rank, doc_id in enumerate(dense_ids, start=1):
        rrf_scores[doc_id] += 1.0 / (k + rank)
    for rank, doc_id in enumerate(sparse_ids, start=1):
        rrf_scores[doc_id] += 1.0 / (k + rank)
    return sorted(rrf_scores, key=rrf_scores.__getitem__, reverse=True)


# ---------------------------------------------------------------------------
# HybridRAG
# ---------------------------------------------------------------------------

class HybridRAG:
    """
    Drop-in replacement for GraphRAG.
    query() returns the same dict shape but retrieves better context by
    fusing dense + sparse results and expanding via graph neighbours.
    """

    def __init__(self):
        self.client = chromadb.PersistentClient(path=str(CHROMA_DIR))
        self.collection = self.client.get_or_create_collection(COLLECTION_NAME)
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.graph = nx.Graph()

        self._all_ids: List[str] = []
        self._all_docs: List[str] = []
        self._all_metas: List[dict] = []
        self._doc_map: Dict[str, int] = {}

        self.bm25 = BM25()
        self._load_corpus()
        self._build_graph()

    # ------------------------------------------------------------------
    # Initialisation helpers
    # ------------------------------------------------------------------

    def _load_corpus(self) -> None:
        results = self.collection.get()
        self._all_ids = results["ids"]
        self._all_docs = results["documents"]
        self._all_metas = results["metadatas"]
        self._doc_map = {doc_id: i for i, doc_id in enumerate(self._all_ids)}
        self.bm25.fit(self._all_docs, self._all_ids)

    def _build_graph(self) -> None:
        for i, doc_id in enumerate(self._all_ids):
            self.graph.add_node(doc_id, text=self._all_docs[i], **self._all_metas[i])

        doc_groups: Dict[str, List[str]] = defaultdict(list)
        for chunk_id in self._all_ids:
            doc_groups[_extract_doc_id(chunk_id)].append(chunk_id)

        for chunk_ids in doc_groups.values():
            sorted_chunks = sorted(chunk_ids, key=_extract_chunk_number)
            for j in range(1, len(sorted_chunks)):
                self.graph.add_edge(sorted_chunks[j - 1], sorted_chunks[j])

    # ------------------------------------------------------------------
    # Graph expansion: return adjacent chunks not already in seed_ids
    # ------------------------------------------------------------------

    def _expand_via_graph(self, seed_ids: List[str], max_extra: int = 2) -> List[str]:
        extra: List[str] = []
        seen = set(seed_ids)
        for seed_id in seed_ids:
            for neighbour in self.graph.neighbors(seed_id):
                if neighbour not in seen:
                    extra.append(neighbour)
                    seen.add(neighbour)
                    if len(extra) >= max_extra:
                        return extra
        return extra

    # ------------------------------------------------------------------
    # Main query
    # ------------------------------------------------------------------

    # ------------------------------------------------------------------
    # Corpus management
    # ------------------------------------------------------------------

    def reload(self) -> int:
        """Re-read ChromaDB, rebuild BM25 + graph. Returns new doc count."""
        self._all_ids   = []
        self._all_docs  = []
        self._all_metas = []
        self._doc_map   = {}
        self.bm25       = BM25()
        self.graph      = nx.Graph()
        self._load_corpus()
        self._build_graph()
        return len(self._all_ids)

    def add_documents(self, records: List[Dict], batch_size: int = 64) -> int:
        """
        Embed chunks, upsert to ChromaDB, then reload in-memory corpus.
        Returns new total doc count.
        Re-uploading the same file (same content hash in the chunk IDs)
        is safe — ChromaDB upsert overwrites with identical data.
        """
        ids   = [r["id"]   for r in records]
        texts = [r["text"] for r in records]
        metas = [r["meta"] for r in records]

        for i in range(0, len(ids), batch_size):
            b_ids   = ids  [i : i + batch_size]
            b_texts = texts[i : i + batch_size]
            b_metas = metas[i : i + batch_size]
            embeddings = self.model.encode(b_texts).tolist()
            self.collection.upsert(
                ids=b_ids, documents=b_texts,
                embeddings=embeddings, metadatas=b_metas,
            )

        return self.reload()

    # ------------------------------------------------------------------
    # Main query
    # ------------------------------------------------------------------

    def query(self, text: str, top_k: int = 5) -> dict:
        start = time.time()
        corpus_size = len(self._all_ids)

        if corpus_size == 0:
            return {
                "answer_context":    "",
                "expanded_context":  "",
                "graph_nodes":       [],
                "sources":           [],
                "query_time":        time.time() - start,
                "dense_hits":        0,
                "sparse_hits":       0,
                "fused_count":       0,
                "graph_expanded":    0,
            }

        # 1. Dense retrieval
        embedding = self.model.encode([text]).tolist()
        dense_results = self.collection.query(
            query_embeddings=embedding,
            n_results=min(top_k * 2, max(1, corpus_size)),
            include=["documents", "metadatas", "distances"],
        )
        dense_ids: List[str] = dense_results["ids"][0]
        # Cosine distance: 0=identical, 2=opposite. Lower is more relevant.
        distances: List[float] = dense_results.get("distances", [[]])[0]
        best_distance: float = min(distances) if distances else 2.0

        # 2. Sparse retrieval (BM25)
        sparse_hits = self.bm25.get_scores(text, top_k=top_k * 2)
        sparse_ids: List[str] = [doc_id for doc_id, _ in sparse_hits]

        # 3. Reciprocal Rank Fusion
        fused_ids = _rrf(dense_ids, sparse_ids)[:top_k]

        # 4. Graph expansion (actual neighbour traversal)
        extra_ids = self._expand_via_graph(fused_ids, max_extra=2)
        all_ids = fused_ids + extra_ids

        # 5. Fetch texts and metadata
        contexts: List[str] = []
        sources: List[str] = []
        for doc_id in all_ids:
            idx = self._doc_map.get(doc_id)
            if idx is not None:
                contexts.append(self._all_docs[idx])
                sources.append(self._all_metas[idx].get("source", "unknown"))

        return {
            "answer_context": "\n\n---\n\n".join(contexts),
            "expanded_context": "\n\n---\n\n".join(contexts),
            "graph_nodes": all_ids[:5],
            "sources": sources[:top_k],
            "query_time": time.time() - start,
            "dense_hits": len(dense_ids),
            "sparse_hits": len(sparse_ids),
            "fused_count": len(fused_ids),
            "graph_expanded": len(extra_ids),
            "best_distance": best_distance,
        }


if __name__ == "__main__":
    hrag = HybridRAG()
    res = hrag.query("How to manage wheat rust?")
    print(
        f"Dense: {res['dense_hits']}  Sparse: {res['sparse_hits']}  "
        f"Fused: {res['fused_count']}  Graph-expanded: {res['graph_expanded']}"
    )
    print(res["answer_context"][:500])
