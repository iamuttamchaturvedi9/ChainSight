
import hashlib
import re
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[3]

DOCUMENTS_DIR = PROJECT_ROOT / "documents"
CHROMA_DIR = Path(__file__).resolve().parents[2] / "chroma_data"

# Local embedding model
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE = 900
CHUNK_OVERLAP = 120

COLLECTION_NAME = "supply_chain_documents_v1"


def read_documents():
    """Read Markdown and text documents recursively."""

    documents = []

    for file_path in DOCUMENTS_DIR.rglob("*"):
        if file_path.is_file() and file_path.suffix.lower() in {
            ".md",
            ".txt"
        }:
            content = file_path.read_text(
                encoding="utf-8",
                errors="replace"
            )

            if content.strip():
                source = file_path.relative_to(
                    PROJECT_ROOT
                ).as_posix()

                documents.append((source, content))

    return documents

def chunk_text(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP
):
    """Split text into overlapping chunks without splitting words."""

    if chunk_size <= 0 or overlap < 0 or overlap >= chunk_size:
        raise ValueError("Invalid chunk size or overlap.")

    words = re.findall(r"\S+", text.strip())

    chunks = []
    start = 0

    while start < len(words):

        end = start
        current_length = 0

        # Build a chunk using complete words.
        while end < len(words):

            word_length = len(words[end])
            separator_length = 1 if end > start else 0

            if (
                end > start
                and current_length + word_length + separator_length
                > chunk_size
            ):
                break

            current_length += word_length + separator_length
            end += 1

        chunks.append(" ".join(words[start:end]))

        if end >= len(words):
            break

        # Retain complete words for contextual overlap.
        next_start = end
        overlap_length = 0

        while next_start > start and overlap_length < overlap:
            next_start -= 1
            overlap_length += len(words[next_start]) + 1

        start = max(start + 1, next_start)

    return chunks


def ingest_documents():

    if not DOCUMENTS_DIR.exists():
        raise FileNotFoundError(
            f"Documents directory not found: {DOCUMENTS_DIR}"
        )

    source_documents = read_documents()

    if not source_documents:
        print("No Markdown or text documents found.")
        return

    print(f"Found {len(source_documents)} source documents.")

    print("Loading local embedding model...")
    model = SentenceTransformer(
        MODEL_NAME,
        device="cpu"
    )

    print("Opening local ChromaDB...")
    client = chromadb.PersistentClient(
        path=str(CHROMA_DIR)
    )

    collection = client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"}
    )

    total_chunks = 0

    for source, content in source_documents:

        chunks = chunk_text(content)

        if not chunks:
            continue

        print(f"\nProcessing: {source}")
        print(f"Chunks created: {len(chunks)}")

        # Generate local embeddings
        embeddings = model.encode_document(
            chunks,
            show_progress_bar=False,
            convert_to_numpy=True
        )

        # Remove previous chunks for this source
        collection.delete(
            where={"source": source}
        )

        ids = []
        metadata = []

        for index, chunk in enumerate(chunks):

            unique_id = hashlib.sha256(
                f"{source}:{index}".encode("utf-8")
            ).hexdigest()

            ids.append(unique_id)

            metadata.append({
                "source": source,
                "chunk_index": index
            })

        # Save text, embeddings and source metadata
        collection.add(
            ids=ids,
            documents=chunks,
            embeddings=embeddings.tolist(),
            metadatas=metadata
        )

        total_chunks += len(chunks)

    print("\n===================================")
    print("DOCUMENT INGESTION COMPLETED")
    print("===================================")
    print(f"Documents processed: {len(source_documents)}")
    print(f"Chunks indexed: {total_chunks}")
    print(f"ChromaDB records: {collection.count()}")
    print(f"Database location: {CHROMA_DIR}")


if __name__ == "__main__":
    ingest_documents()
