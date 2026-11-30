
import asyncio
from mcp import Client


async def main():
    async with Client("http://localhost:5000/mcp") as client:

        print("Connected to ChainSight MCP!")

        tools = await client.list_tools()

        print("\nAvailable tools:")
        for tool in tools.tools:
            print(f"- {tool.name}")

        print("\nRequesting shipment impact...")

        result = await client.call_tool(
            "get_shipment_impact",
            {"shipmentId": 1}
        )

        print("\nResult:")
        for item in result.content:
            if hasattr(item, "text"):
                print(item.text)


if __name__ == "__main__":
    asyncio.run(main())
