"""
models.py – RAG pipeline: ChromaDB vector store (with built-in embeddings) and Ollama answer generation.

ChromaDB's default embedding function (all-MiniLM-L6-v2 via onnxruntime) is used
for embeddings — no separate embedding model needed.  Gemma 3:1b via Ollama is
used only for answer generation.
"""

import logging
import re
import uuid
from typing import Dict, List, Optional

import chromadb
import ollama

import config

logger = logging.getLogger(__name__)

# ──────────────────────────────────────────────
# ChromaDB client (persistent, local)
# ──────────────────────────────────────────────
_chroma_client: Optional[chromadb.PersistentClient] = None


def _get_chroma_client() -> chromadb.PersistentClient:
    """Lazily initialise and return the persistent ChromaDB client."""
    global _chroma_client
    if _chroma_client is None:
        _chroma_client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIR)
        logger.info("ChromaDB client initialised at %s", config.CHROMA_PERSIST_DIR)
    return _chroma_client


def _sanitise_collection_name(name: str) -> str:
    """
    ChromaDB collection names must be 3-63 chars, start/end with alphanumeric,
    and contain only alphanumerics, underscores, or hyphens.
    """
    sanitised = re.sub(r"[^a-zA-Z0-9_-]", "_", name.strip().lower())
    sanitised = sanitised.strip("_-") or "default"
    if len(sanitised) < 3:
        sanitised = sanitised + "_collection"
    return sanitised[:63]


def get_chroma_collection(subject: str) -> chromadb.Collection:
    """
    Get or create a ChromaDB collection for the given subject.

    Uses ChromaDB's default embedding function (all-MiniLM-L6-v2 via onnxruntime)
    so we don't need a separate embedding model.
    """
    client = _get_chroma_client()
    col_name = _sanitise_collection_name(subject)
    collection = client.get_or_create_collection(
        name=col_name,
        metadata={"subject": subject},
    )
    logger.info("Using collection '%s' (%d docs)", col_name, collection.count())
    return collection


# ──────────────────────────────────────────────
# Add documents to vector store
# ──────────────────────────────────────────────

def add_documents(
    subject: str,
    chunks: List[str],
    source_filename: str,
    image_paths: Optional[List[str]] = None,
) -> int:
    """
    Store text chunks in the ChromaDB collection for the subject.

    ChromaDB automatically generates embeddings using its built-in
    default embedding function (all-MiniLM-L6-v2).

    Parameters
    ----------
    subject : str
        The subject / course name.
    chunks : List[str]
        Text chunks from a processed document.
    source_filename : str
        Original filename for source referencing.
    image_paths : List[str], optional
        Paths to images extracted from this document.

    Returns
    -------
    int
        Number of chunks stored.
    """
    if not chunks:
        logger.info("No chunks to store for %s", source_filename)
        return 0

    collection = get_chroma_collection(subject)

    # Add documents in batches to handle large documents
    batch_size = 50
    total_stored = 0

    for i in range(0, len(chunks), batch_size):
        batch_chunks = chunks[i : i + batch_size]

        ids = [uuid.uuid4().hex for _ in batch_chunks]
        metadatas = [
            {
                "source": source_filename,
                "chunk_index": i + j,
            }
            for j in range(len(batch_chunks))
        ]

        # ChromaDB auto-embeds the documents using its default embedding function
        collection.add(
            ids=ids,
            documents=batch_chunks,
            metadatas=metadatas,
        )
        total_stored += len(batch_chunks)

    logger.info("Stored %d chunks for '%s' from %s", total_stored, subject, source_filename)
    return total_stored


# ──────────────────────────────────────────────
# Retrieve relevant context
# ──────────────────────────────────────────────

def retrieve_context(
    subject: str,
    query: str,
    top_k: int = None,
) -> Dict:
    """
    Search ChromaDB for chunks relevant to the query.

    ChromaDB handles query embedding automatically using its default
    embedding function (same one used during indexing).

    Returns
    -------
    dict with keys: "chunks", "sources", "images"
    """
    top_k = top_k or config.TOP_K
    collection = get_chroma_collection(subject)

    if collection.count() == 0:
        return {"chunks": [], "sources": [], "images": []}

    # ChromaDB auto-embeds the query text using its default embedding function
    results = collection.query(
        query_texts=[query],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    chunks = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]

    sources = list({m.get("source", "Unknown") for m in metadatas})

    logger.info("Retrieved %d chunks for query '%s'", len(chunks), query[:60])
    return {"chunks": chunks, "sources": sources, "images": []}


# ──────────────────────────────────────────────
# Answer generation via Ollama
# ──────────────────────────────────────────────

_SYSTEM_PROMPT = (
    "You are an expert study assistant helping students prepare for exams. "
    "You are given CONTEXT extracted from the student's own study materials.\n\n"
    "STRICT RULES:\n"
    "1. Base your answer ENTIRELY on the CONTEXT provided. Do not add facts, "
    "terms, or definitions that do not appear in the CONTEXT.\n"
    "2. If the CONTEXT does not contain the answer, reply EXACTLY: "
    "Answer not found in the uploaded study materials.\n"
    "3. Never invent abbreviations, acronyms, or technical terms not present in the CONTEXT.\n\n"
    "FORMATTING RULES:\n"
    "- Organize the answer with clear headings and sub-points.\n"
    "- Use bullet points (•) for listing items.\n"
    "- Use numbered steps (1, 2, 3…) for sequential processes.\n"
    "- Bold important terms using **term**.\n"
    "- Include any formulas, equations, or values mentioned in the CONTEXT.\n"
    "- Write in a clear, detailed way suitable for exam revision.\n"
    "- Cover ALL relevant information available in the CONTEXT, do not skip details."
)

_USER_PROMPT_TEMPLATE = (
    "CONTEXT FROM STUDENT'S STUDY MATERIALS:\n"
    "========================================\n"
    "{context}\n"
    "========================================\n\n"
    "QUESTION: {question}\n\n"
    "Give a detailed, well-structured answer using ONLY the information from the context above. "
    "Cover all relevant points from the context. Format it clearly for exam preparation."
)


def generate_answer(query: str, context_chunks: List[str]) -> str:
    """
    Send the retrieved context and question to gemma3:1b and return the answer.

    Uses temperature=0 to minimise creative/hallucinated output.
    If no context is available, returns the "not found" message.
    """
    if not context_chunks:
        return "Answer not found in the uploaded study materials."

    context_text = "\n\n".join(
        f"--- Excerpt {i+1} ---\n{chunk}" for i, chunk in enumerate(context_chunks)
    )

    try:
        response = ollama.chat(
            model=config.OLLAMA_MODEL,
            messages=[
                {"role": "system", "content": _SYSTEM_PROMPT},
                {
                    "role": "user",
                    "content": _USER_PROMPT_TEMPLATE.format(
                        context=context_text, question=query
                    ),
                },
            ],
            options={
                "temperature": 0,      # deterministic, no creativity
                "top_p": 0.9,
                "repeat_penalty": 1.2,  # discourage repetitive filler
            },
        )
        answer = response.get("message", {}).get("content", "").strip()
        if not answer:
            return "Answer not found in the uploaded study materials."
        return answer
    except Exception as exc:
        logger.error("Answer generation failed: %s", exc)
        return (
            f"Error generating answer: {exc}. "
            f"Please ensure Ollama is running with the {config.OLLAMA_MODEL} model."
        )
