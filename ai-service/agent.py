
import asyncio
import json
import os

from dotenv import load_dotenv
from openai import AsyncOpenAI
from mcp import Client

from pathlib import Path

load_dotenv(
    Path(__file__).with_name(".env"),
    override=True
)

API_KEY = os.getenv("OPENAI_API_KEY")
MODEL = os.getenv("OPENAI_MODEL", "gpt-6.2-astra")
MCP_SERVER_URL = os.getenv(
    "MCP_SERVER_URL",
    "http://localhost:5000/mcp"
)

TOOL_DEFINITION = [
    {
        "type": "function",
        "name": "get_shipment_impact",
        "description": (
            "Retrieve operational and financial impact "
            "for a shipment using the ChainSight business system."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "shipmentId": {
                    "type": "integer",
                    "description": "The database ID of the shipment."
                }
            },
            "required": ["shipmentId"],
            "additionalProperties": False
        },
        "strict": True
    }
]

INSTRUCTIONS = """
You are ChainSight, an AI-powered supply-chain analyst.

Your responsibilities:
1. Use the shipment impact tool to retrieve actual business data.
2. Explain operational impact and financial exposure.
3. Identify risks and explain possible recovery options.
4. Clearly distinguish facts from recommendations.
5. Never invent financial numbers or recalculate values
   returned by the business system.
6. The Shortage field represents the gap between available
   inventory and safety stock, not necessarily a physical stockout.
7. Never approve procurement or execute operational actions.
   A human manager must approve important decisions.
"""


async def main():

    if not API_KEY:
        raise RuntimeError(
            "OPENAI_API_KEY is missing. Check your .env file."
        )

    openai_client = AsyncOpenAI(api_key=API_KEY)

    question = (
        "Analyze the operational and financial impact of "
        "shipment ID 1. Explain the risks and recommend "
        "suitable recovery actions."
    )

    async with Client(MCP_SERVER_URL) as mcp_client:

        print("ChainSight AI agent started.")
        print("Sending question to OpenAI...")

        # Ask the model to select and call the available tool.
        response = await openai_client.responses.create(
            model=MODEL,
            instructions=INSTRUCTIONS,
            input=question,
            tools=TOOL_DEFINITION,
            tool_choice="required"
        )

        # Preserve the model's response for the next API request.
        input_items = [
            {"role": "user", "content": question}
        ]
        input_items.extend(response.output)

        # Execute the requested MCP tool.
        function_calls = [
            item for item in response.output
            if item.type == "function_call"
        ]

        if not function_calls:
            raise RuntimeError("The model did not request a tool call.")

        for call in function_calls:

            if call.name != "get_shipment_impact":
                raise RuntimeError(
                    f"Unsupported tool requested: {call.name}"
                )

            arguments = json.loads(call.arguments)
            shipment_id = arguments["shipmentId"]

            if not isinstance(shipment_id, int) or isinstance(
                shipment_id, bool
            ) or shipment_id <= 0:
                raise ValueError("Invalid shipment ID.")

            print(f"Calling MCP tool for shipment {shipment_id}...")

            tool_result = await mcp_client.call_tool(
                call.name,
                {"shipmentId": shipment_id}
            )

            tool_output = "\n".join(
                item.text
                for item in tool_result.content
                if hasattr(item, "text")
            )

            if not tool_output:
                raise RuntimeError("MCP returned no readable result.")

            # Send the actual business data back to the AI model.
            input_items.append(
                {
                    "type": "function_call_output",
                    "call_id": call.call_id,
                    "output": tool_output
                }
            )

        print("Generating AI analysis...\n")

        # Ask the model to interpret the tool result.
        final_response = await openai_client.responses.create(
            model=MODEL,
            instructions=INSTRUCTIONS,
            input=input_items
        )

        print("=" * 60)
        print("CHAINSIGHT AI ANALYSIS")
        print("=" * 60)
        print(final_response.output_text)


if __name__ == "__main__":
    asyncio.run(main())
