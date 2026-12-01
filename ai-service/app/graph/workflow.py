
import argparse
import asyncio
import json
from typing import Any, TypedDict

from langgraph.graph import START, END, StateGraph

from app.mcp.mcp_client import get_shipment_impact
from app.rag.retrieval import search_documents


class InvestigationState(TypedDict, total=False):
    shipment_id: int
    question: str
    top_k: int

    shipment: dict[str, Any]
    inventory_analysis: dict[str, Any]
    production_analysis: dict[str, Any]
    financial_analysis: dict[str, Any]
    retrieved_knowledge: list[dict[str, Any]]
    investigation: dict[str, Any]


# -------------------------------------------------
# 1. Retrieve live shipment data through MCP
# -------------------------------------------------

async def shipment_node(state: InvestigationState) -> dict:

    print("[MCP] Retrieving shipment data...")

    shipment = await get_shipment_impact(
        state["shipment_id"]
    )

    return {"shipment": shipment}


# -------------------------------------------------
# 2. Inventory analysis
# -------------------------------------------------

def inventory_node(state: InvestigationState) -> dict:

    print("[Inventory] Assessing inventory position...")

    shipment = state["shipment"]

    available = shipment.get("AvailableStock", 0)
    safety = shipment.get("SafetyStock", 0)
    shortage = shipment.get("Shortage", 0)

    analysis = {
        "available_stock": available,
        "safety_stock": safety,
        "gap_to_safety_stock": shortage,
        "assessment": (
            "Available stock is below the safety-stock target."
            if shortage > 0
            else "Available stock meets the safety-stock target."
        ),
        "physical_stockout_confirmed": False,
        "additional_checks_required": [
            "Inventory already allocated to production",
            "Expected component consumption",
            "Other incoming shipments",
            "Stock at other company locations"
        ]
    }

    return {"inventory_analysis": analysis}


# -------------------------------------------------
# 3. Production analysis
# -------------------------------------------------

def production_node(state: InvestigationState) -> dict:

    print("[Production] Assessing production exposure...")

    shipment = state["shipment"]

    affected_orders = shipment.get("AffectedOrders", 0)

    analysis = {
        "affected_order_count": affected_orders,
        "shipment_delay_days": shipment.get("DelayDays", 0),
        "assessment": (
            f"{affected_orders} production orders are associated "
            "with this delayed shipment."
        ),
        "individual_order_impact_confirmed": False,
        "additional_data_required": [
            "Production order IDs",
            "Component quantities required per order",
            "Production start dates",
            "Customer delivery commitments"
        ]
    }

    return {"production_analysis": analysis}


# -------------------------------------------------
# 4. Financial analysis
# -------------------------------------------------

def financial_node(state: InvestigationState) -> dict:

    print("[Financial] Assessing financial exposure...")

    shipment = state["shipment"]

    analysis = {
        "revenue_at_risk": shipment.get("RevenueAtRisk"),
        "expedite_cost_estimate": shipment.get("ExpediteCost"),
        "potential_avoided_exposure_estimate": (
            shipment.get("PotentialAvoidedExposure")
        ),
        "currency": "Not specified in source data",
        "revenue_at_risk_is_confirmed_loss": False,
        "expedite_cost_is_supplier_quote": False,
        "avoided_exposure_is_guaranteed": False,
        "validation_required": True
    }

    return {"financial_analysis": analysis}


# -------------------------------------------------
# 5. Retrieve company knowledge through RAG
# -------------------------------------------------

def knowledge_node(state: InvestigationState) -> dict:

    print("[RAG] Retrieving company policies and procedures...")

    shipment = state["shipment"]

    component = shipment.get(
        "Component",
        "supply-chain component"
    )

    query = (
        f"{state['question']} "
        f"Shipment disruption involving {component}. "
        "Inventory assessment, production impact, recovery options, "
        "financial assessment and approval requirements."
    )

    knowledge = search_documents(
        query,
        top_k=state.get("top_k", 3)
    )

    return {"retrieved_knowledge": knowledge}


# -------------------------------------------------
# 6. Supervisor: consolidate all analysis branches
# -------------------------------------------------

def supervisor_node(state: InvestigationState) -> dict:

    print("[Supervisor] Consolidating investigation...")

    shipment = state["shipment"]

    investigation = {
        "shipment_overview": {
            "shipment_id": shipment.get("ShipmentId"),
            "tracking_number": shipment.get("TrackingNumber"),
            "component": shipment.get("Component"),
            "delay_days": shipment.get("DelayDays"),
            "recommendation": shipment.get("Recommendation")
        },
        "inventory_analysis": state["inventory_analysis"],
        "production_analysis": state["production_analysis"],
        "financial_analysis": state["financial_analysis"],
        "company_knowledge": state["retrieved_knowledge"],
        "human_approval_required": True
    }

    return {"investigation": investigation}


# -------------------------------------------------
# Build the parallel LangGraph workflow
# -------------------------------------------------

def build_workflow():

    builder = StateGraph(InvestigationState)

    builder.add_node("shipment", shipment_node)
    builder.add_node("inventory", inventory_node)
    builder.add_node("production", production_node)
    builder.add_node("financial", financial_node)
    builder.add_node("knowledge", knowledge_node)
    builder.add_node("supervisor", supervisor_node)

    # First retrieve the shipment data.
    builder.add_edge(START, "shipment")

    # Run four independent branches after shipment retrieval.
    builder.add_edge("shipment", "inventory")
    builder.add_edge("shipment", "production")
    builder.add_edge("shipment", "financial")
    builder.add_edge("shipment", "knowledge")

    # Supervisor waits until all four branches finish.
    builder.add_edge(
        ["inventory", "production", "financial", "knowledge"],
        "supervisor"
    )

    builder.add_edge("supervisor", END)

    return builder.compile()


workflow = build_workflow()


async def run_investigation(
    shipment_id: int,
    question: str,
    top_k: int = 3
) -> dict:

    result = await workflow.ainvoke({
        "shipment_id": shipment_id,
        "question": question,
        "top_k": top_k
    })

    return result["investigation"]


async def main():

    parser = argparse.ArgumentParser(
        description="ChainSight parallel LangGraph investigation"
    )

    parser.add_argument("--shipment-id", type=int, default=1)

    parser.add_argument(
        "--question",
        default="How should we recover from this shipment delay?"
    )

    parser.add_argument("--top-k", type=int, default=3)

    args = parser.parse_args()

    result = await run_investigation(
        shipment_id=args.shipment_id,
        question=args.question,
        top_k=args.top_k
    )

    print("\n" + "=" * 65)
    print("CHAINSIGHT MULTI-DOMAIN INVESTIGATION")
    print("=" * 65)

    print(json.dumps(result, indent=2, ensure_ascii=False))

    print("\nLangGraph investigation completed.")
    print("No OpenAI API calls were made.")


if __name__ == "__main__":
    asyncio.run(main())