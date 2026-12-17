import math
import os
import re
from collections import Counter
from typing import Dict, List

KB_DIR = os.path.join("knowledge_base", "travel_documents")


def _tokenize(text: str) -> List[str]:
    return re.findall(r"[a-z0-9]+", text.lower())


def _chunk_markdown(text: str, source_file: str) -> List[Dict[str, str]]:
    """Splits markdown documents by heading into retrievable knowledge chunks."""
    sections = re.split(r"\n(?=# )", text.strip())
    chunks: List[Dict[str, str]] = []
    for section in sections:
        lines = [line.strip() for line in section.strip().splitlines() if line.strip()]
        if not lines:
            continue
        title = lines[0].lstrip("#").strip()
        body = " ".join(lines[1:]) if len(lines) > 1 else lines[0]
        chunks.append({"source": source_file, "title": title, "content": body})
    return chunks


def load_knowledge_base(kb_dir: str = KB_DIR) -> List[Dict[str, str]]:
    if not os.path.isdir(kb_dir):
        return []
    all_chunks: List[Dict[str, str]] = []
    for fname in sorted(os.listdir(kb_dir)):
        if fname.endswith((".md", ".txt")):
            path = os.path.join(kb_dir, fname)
            with open(path, "r", encoding="utf-8") as f:
                all_chunks.extend(_chunk_markdown(f.read(), fname))
    return all_chunks


def retrieve_travel_context(query: str, top_k: int = 2) -> List[Dict[str, object]]:
    """Retrieves the most relevant travel guide chunks using cosine similarity."""
    chunks = load_knowledge_base()
    if not chunks or not query.strip():
        return []

    q_counts = Counter(_tokenize(query))
    q_norm = math.sqrt(sum(v * v for v in q_counts.values())) or 1.0

    scored: List[Dict[str, object]] = []
    for chunk in chunks:
        doc_text = f"{chunk['title']} {chunk['content']}"
        d_counts = Counter(_tokenize(doc_text))
        d_norm = math.sqrt(sum(v * v for v in d_counts.values())) or 1.0
        dot = sum(q_counts[t] * d_counts[t] for t in q_counts if t in d_counts)
        score = round(dot / (q_norm * d_norm), 4)
        if score > 0:
            scored.append({**chunk, "score": score})

    scored.sort(key=lambda x: x["score"], reverse=True)
    return scored[:top_k]