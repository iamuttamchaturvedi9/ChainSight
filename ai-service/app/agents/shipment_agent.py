
import argparse
import asyncio
import json

from app.mcp.mcp_client import get_shipment_impact
from app.rag.retrieval import search_documents


async def investigate_shipment(
    shipment_id: int,
    question: str,
    top_k: int = 3
) -> dict:
    """
    Combine live shipment data from MCP with
    relevant supply-chain knowledge from local RAG.

    No OpenAI API calls are made here.
    """

    # 1. Retrieve actual shipment information through MCP.
    print("Step 1: Retrieving shipment data through MCP...")

    shipment = await get_shipment_impact(shipment_id)

    # 2. Build a contextual search query.
    component = shipment.get("Component", "shipment component")
    tracking = shipment.get("TrackingNumber", "")

    retrieval_query = (
        f"{question} "
        f"Supplier shipment disruption involving {component}. "
        f"Tracking number {tracking}. "
        "Inventory assessment, production impact, recovery options, "
        "expedited shipment and approval requirements."
    )

    # 3. Retrieve relevant company knowledge from local ChromaDB.
    print("Step 2: Retrieving company knowledge through RAG...")

    knowledge = search_documents(
        retrieval_query,
        top_k=top_k
    )

    # 4. Combine both sources into one investigation context.
    return {
        "shipment": shipment,
        "question": question,
        "retrieved_knowledge": knowledge
    }


async def main():

    parser = argparse.ArgumentParser(
        description="ChainSight shipment investigation"
    )

    parser.add_argument(
        "--shipment-id",
        type=int,
        default=1
    )

    parser.add_argument(
        "--question",
        default="How should we recover from this shipment delay?"
    )

    parser.add_argument(
        "--top-k",
        type=int,
        default=3
    )

    args = parser.parse_args()

    result = await investigate_shipment(
        shipment_id=args.shipment_id,
        question=args.question,
        top_k=args.top_k
    )

    print("\n" + "=" * 60)
    print("CHAINSIGHT SHIPMENT INVESTIGATION")
    print("=" * 60)

    print("\nLIVE SHIPMENT DATA")
    print(json.dumps(result["shipment"], indent=2))

    print("\nRETRIEVED COMPANY KNOWLEDGE")

    for index, item in enumerate(
        result["retrieved_knowledge"],
        start=1
    ):
        print(f"\nKnowledge reference {index}")
        print(f"Source: {item['source']}")
        print(f"Chunk: {item['chunk_index']}")
        print(f"Distance: {item['distance']:.4f}")
        print(item["text"])

    print("\nInvestigation context assembled successfully.")
    print("No OpenAI API calls were made.")


if __name__ == "__main__":
    asyncio.run(main())