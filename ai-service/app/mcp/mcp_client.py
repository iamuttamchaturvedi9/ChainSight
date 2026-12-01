
import json
from mcp import Client


async def get_shipment_impact(
    shipment_id: int,
    server_url: str = "http://localhost:5000/mcp"
) -> dict:

    if not isinstance(shipment_id, int) or isinstance(shipment_id, bool):
        raise ValueError("Shipment ID must be an integer.")

    if shipment_id <= 0:
        raise ValueError("Shipment ID must be greater than zero.")

    async with Client(server_url) as client:
        result = await client.call_tool(
            "get_shipment_impact",
            {"shipmentId": shipment_id}
        )

    if getattr(result, "isError", False):
        raise RuntimeError("MCP tool returned an error.")

    text_parts = [
        item.text
        for item in result.content
        if hasattr(item, "text")
    ]

    if not text_parts:
        raise RuntimeError("MCP returned no readable data.")

    try:
        return json.loads("\n".join(text_parts))
    except json.JSONDecodeError as exc:
        raise RuntimeError("MCP returned invalid JSON.") from exc
