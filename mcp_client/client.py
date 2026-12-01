"""Cliente MCP de Eventia para orquestar herramientas desde el flujo del chatbot."""

import json
import os
import re
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_server.server import mcp


def _extract_tool_payload(raw_result) -> dict:
    if isinstance(raw_result, dict):
        return raw_result
    if isinstance(raw_result, (list, tuple)) and raw_result:
        first = raw_result[0]
        text = getattr(first, "text", None)
        if text:
            try:
                return json.loads(text)
            except json.JSONDecodeError:
                return {"raw": text}
    return {"raw": str(raw_result)}


async def run_mcp_flow_for_message(message: str, user_id: str = "guest") -> list[dict]:
    """Selecciona y ejecuta herramientas MCP pertinentes según el mensaje del usuario."""
    text_lower = message.lower()
    tool_calls: list[tuple[str, dict]] = []

    date_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", message)
    event_date = date_match.group(1) if date_match else ""

    if any(k in text_lower for k in ("cotiz", "precio", "costo", "cuanto", "cuánto", "presupuesto")):
        items = []
        if "esencial" in text_lower:
            items.append({"name": "Paquete Esencial", "quantity": 1})
        elif "gala" in text_lower or "premium" in text_lower:
            items.append({"name": "Paquete Gala Premium", "quantity": 1})
        else:
            items.append({"name": "Paquete Ejecutivo", "quantity": 1})

        if "dj" in text_lower or "ilumin" in text_lower:
            items.append({"name": "DJ e iluminación", "quantity": 1})
        if "flor" in text_lower or "decor" in text_lower:
            items.append({"name": "Decoración floral", "quantity": 1})
        if "foto" in text_lower or "video" in text_lower:
            items.append({"name": "Fotografía y video", "quantity": 1})

        invitados_match = re.search(r"(\d+)\s*(?:personas|invitados)", text_lower)
        if invitados_match:
            items.append({"name": "Banquete por persona", "quantity": int(invitados_match.group(1))})

        tool_calls.append(
            (
                "create_quotation",
                {
                    "items": items,
                    "user_id": user_id,
                    "event_date": event_date,
                },
            )
        )

    if event_date or any(k in text_lower for k in ("disponib", "libre", "ocupad", "fecha", "salon", "salón")):
        tool_calls.append(
            (
                "check_availability",
                {
                    "event_date": event_date or "2026-12-12",
                    "start_time": "",
                    "end_time": "",
                    "space_id": "",
                },
            )
        )

    if not tool_calls or any(k in text_lower for k in ("paquete", "servicio", "catalogo", "catálogo", "menu", "menú")):
        tool_calls.append(("get_packages", {}))

    results = []
    for tool_name, args in tool_calls:
        raw = await mcp.call_tool(tool_name, args)
        results.append({
            "tool": tool_name,
            "arguments": args,
            "result": _extract_tool_payload(raw),
        })
    return results