import asyncio
import os
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_server.server import mcp


async def main():
    tools = await mcp.list_tools()
    print(f"Herramientas MCP activas ({len(tools)}):")
    for t in tools:
        print(f" - {t.name}: {t.description.splitlines()[0]}")

    print("\n1. Probando get_packages:")
    print(await mcp.call_tool("get_packages", {}))

    print("\n2. Probando check_availability (fecha ocupada 2026-12-12):")
    print(await mcp.call_tool("check_availability", {"event_date": "2026-12-12"}))

    print("\n3. Probando create_quotation:")
    print(
        await mcp.call_tool(
            "create_quotation",
            {
                "items": [
                    {"name": "Paquete Ejecutivo", "quantity": 1},
                    {"name": "DJ e iluminación", "quantity": 1},
                    {"name": "Banquete por persona", "quantity": 100},
                ],
                "user_id": "c99c4a2e-add2-4e5a-8685-030cd8cec33b",
                "event_date": "2026-12-20",
            },
        )
    )


if __name__ == "__main__":
    asyncio.run(main())