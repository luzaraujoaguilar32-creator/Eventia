"""Cliente MCP de Eventia para orquestar herramientas desde el flujo del chatbot."""

import json
import os
import re
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_server.server import mcp, set_reservation_event_name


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


def _normalize_date(text: str) -> str:
    """Extrae y normaliza fechas en formato YYYY-MM-DD (soporta DD-MM-YYYY o DD/MM/YYYY)."""
    iso_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if iso_match:
        return iso_match.group(1)

    latam_match = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/](20\d{2})\b", text)
    if latam_match:
        day, month, year = latam_match.groups()
        try:
            return datetime(int(year), int(month), int(day)).strftime("%Y-%m-%d")
        except ValueError:
            return ""
    return ""


def _detect_package_name(text_lower: str) -> str:
    if "esencial" in text_lower:
        return "Paquete Esencial"
    if "gala" in text_lower or "premium" in text_lower:
        return "Paquete Gala Premium"
    return "Paquete Ejecutivo"


def _normalize_space_id(text_lower: str) -> str:
    space_match = re.search(
        r"\b(salon[_ -]?[a-z0-9]+|salón[_ -]?[a-z0-9]+|space[_ -]?[a-z0-9]+)\b",
        text_lower,
    )
    if not space_match:
        return "salon_principal"
    normalized = space_match.group(1).replace("ó", "o").strip().replace(" ", "_")
    return re.sub(r"_+", "_", normalized)


def _extract_event_name_for_reservation(message: str) -> str:
    match = re.search(
        r"(?:nombre(?:\s+del\s+evento|\s+de\s+la\s+reservaci[oó]n)?|llamar(?:lo)?|ponerle\s+de\s+nombre)\s*[:\-]?\s*[\"']?([^\"'\n.,]+)",
        message,
        flags=re.IGNORECASE,
    )
    return match.group(1).strip() if match else ""


def _extract_name_assignment(message: str) -> str:
    patterns = [
        r"(?:el\s+nombre\s+(?:de\s+la\s+reservaci[oó]n|del\s+evento)\s+(?:es|ser[aá])\s+)[\"']?([^\"'\n.!?]+)",
        r"(?:ponle\s+(?:de\s+nombre|el\s+nombre)\s+)[\"']?([^\"'\n.!?]+)",
        r"(?:cambiar\s+nombre\s+(?:a|por)\s+)[\"']?([^\"'\n.!?]+)",
        r"(?:asignar\s+nombre\s+)[\"']?([^\"'\n.!?]+)",
    ]
    for pat in patterns:
        m = re.search(pat, message, flags=re.IGNORECASE)
        if m:
            candidate = m.group(1).strip()
            candidate = re.sub(r"\s+(?:a\s+mi\s+reservaci[oó]n|al\s+evento)$", "", candidate, flags=re.IGNORECASE)
            if candidate:
                return candidate.strip()
    return ""


async def run_mcp_flow_for_message(
    message: str,
    user_id: str = "guest",
    user_role: str = "client",
) -> list[dict]:
    """Selecciona y ejecuta herramientas MCP pertinentes según el mensaje del usuario."""
    text_lower = message.lower()
    tool_calls: list[tuple[str, dict]] = []
    direct_results: list[dict] = []
    event_date = _normalize_date(message)
    package_name = _detect_package_name(text_lower)
    space_id = _normalize_space_id(text_lower)

    # 0. Asignar o cambiar nombre a la reservación/evento reciente
    assigned_name = _extract_name_assignment(message)
    if assigned_name:
        res_name = set_reservation_event_name(assigned_name, user_id=user_id)
        direct_results.append(
            {
                "tool": "set_event_name",
                "arguments": {"event_name": assigned_name, "user_id": user_id},
                "result": res_name,
            }
        )

    # 1. Cotizaciones
    if any(k in text_lower for k in ("cotiz", "cotízame", "cotizme", "cotizame", "precio", "costo", "cuanto", "cuánto", "presupuesto")):
        items = [{"name": package_name, "quantity": 1}]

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

    # 2. Disponibilidad
    if event_date or any(k in text_lower for k in ("disponib", "libre", "ocupad", "fecha", "salon", "salón")):
        tool_calls.append(
            (
                "check_availability",
                {
                    "event_date": event_date or "2026-12-12",
                    "start_time": "",
                    "end_time": "",
                    "space_id": space_id if ("salon" in text_lower or "salón" in text_lower) else "",
                },
            )
        )

    # 3. Consultar reservaciones (si no es staff/admin, solo ve las suyas)
    if any(k in text_lower for k in ("reservacion", "reservas", "mis reservas", "mis reservaciones")) and not assigned_name:
        filtro_usuario = "" if user_role in {"staff", "admin"} else user_id
        tool_calls.append(
            (
                "get_reservations",
                {"user_id": filtro_usuario},
            )
        )

    # 4. Crear reservación
    if any(k in text_lower for k in ("reservar", "apartar", "hacer reserva", "crear reservacion", "crear reservación")):
        event_name = _extract_event_name_for_reservation(message)
        tool_calls.append(
            (
                "create_reservation",
                {
                    "event_date": event_date or "2026-12-15",
                    "space_id": space_id,
                    "details": {
                        "user_id": user_id,
                        "client_name": f"Usuario {user_id}",
                        "package": package_name,
                        "event_name": event_name,
                    },
                },
            )
        )

    # 5. Detalles de un evento específico
    if any(k in text_lower for k in ("detalles del evento", "info del evento", "buscar evento", "nombre del evento")) and not assigned_name:
        llamado_match = re.search(r"(?:llamado|denominado)\s+[\"']?([^\"'\n.!?]+)", message, flags=re.IGNORECASE)
        if llamado_match:
            nombre_evento = llamado_match.group(1).strip()
        else:
            nombre_evento = re.sub(
                r"^(?:dame\s+|mu[eé]strame\s+|ver\s+|consulta\s+los\s+)?(?:detalles del evento|info del evento|buscar evento|nombre del evento)\s*(?:registrado\s+)?",
                "",
                message.strip(),
                flags=re.IGNORECASE,
            ).strip().rstrip(".!?")
        if nombre_evento:
            tool_calls.append(
                (
                    "get_event_details",
                    {"event_name": nombre_evento},
                )
            )

    # 6. Catálogo de paquetes y servicios
    if not tool_calls and not direct_results or any(k in text_lower for k in ("paquete", "servicio", "catalogo", "catálogo", "menu", "menú")):
        tool_calls.append(("get_packages", {}))

    results = list(direct_results)
    for tool_name, args in tool_calls:
        raw = await mcp.call_tool(tool_name, args)
        results.append(
            {
                "tool": tool_name,
                "arguments": args,
                "result": _extract_tool_payload(raw),
            }
        )
    return results