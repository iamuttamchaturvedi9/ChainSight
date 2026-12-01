
import argparse
from pathlib import Path

import chromadb
from sentence_transformers import SentenceTransformer


PROJECT_ROOT = Path(__file__).resolve().parents[3]

CHROMA_DIR = Path(__file__).resolve().parents[2] / "chroma_data"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

COLLECTION_NAME = "supply_chain_documents_v1"


def search_documents(query: str, top_k: int = 3) -> list[dict]:

    if not query.strip():
        raise ValueError("Search query cannot be empty.")

    if top_k < 1:
        raise ValueError("top_k must be at least 1.")

    print("Loading local embedding model...")

    model = SentenceTransformer(
        MODEL_NAME,
        device="cpu"
    )

    print("Connecting to ChromaDB...")

    client = chromadb.PersistentClient(
        path=str(CHROMA_DIR)
    )

    try:
        collection = client.get_collection(
            name=COLLECTION_NAME
        )
    except Exception as exc:
        raise RuntimeError(
            "RAG collection not found. Run ingestion first."
        ) from exc

    total_records = collection.count()

    if total_records == 0:
        raise RuntimeError("The RAG collection is empty.")

    # Convert the question into a local embedding.
    query_embedding = model.encode_query(
        [query],
        show_progress_bar=False
    )

    # Retrieve the nearest document chunks.
    results = collection.query(
        query_embeddings=query_embedding.tolist(),
        n_results=min(top_k, total_records),
        include=[
            "documents",
            "metadatas",
            "distances"
        ]
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    retrieved = []

    for document, metadata, distance in zip(
        documents, metadatas, distances
    ):
        retrieved.append({
            "source": metadata.get("source", "Unknown"),
            "chunk_index": metadata.get("chunk_index", -1),
            "distance": float(distance),
            "text": document
        })

    return retrieved


def main():

    parser = argparse.ArgumentParser(
        description="Search ChainSight supply-chain documents"
    )

    parser.add_argument(
        "--query",
        default="What should the planner do when a supplier shipment is delayed?",
        help="Question to search for"
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=3,
        help="Number of document chunks to retrieve"
    )

    args = parser.parse_args()

    results = search_documents(
        args.query,
        args.top_k
    )

    print("\n===================================")
    print("CHAINSIGHT RAG SEARCH RESULTS")
    print("===================================")

    for index, item in enumerate(results, start=1):

        print(f"\nResult {index}")
        print(f"Source: {item['source']}")
        print(f"Chunk: {item['chunk_index']}")
        print(f"Cosine distance: {item['distance']:.4f}")
        print("-" * 50)
        print(item["text"])


if __name__ == "__main__":
    main()