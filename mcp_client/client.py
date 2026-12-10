"""Cliente MCP de Eventia para orquestar herramientas desde el flujo del chatbot."""

import json
import os
import re
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp_server.server import (
    mcp,
    set_reservation_event_name,
    has_pending_nameless_reservation,
)

_MONTHS_ES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "setiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}


def _is_premium_plan(user_plan: str) -> bool:
    return "premium" in (user_plan or "").strip().lower()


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
    """Extrae y normaliza fechas en formato YYYY-MM-DD (numéricas o escritas en español)."""
    iso_match = re.search(r"\b(20\d{2}-\d{2}-\d{2})\b", text)
    if iso_match:
        return iso_match.group(1)

    latam_4y = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/](20\d{2})\b", text)
    if latam_4y:
        day, month, year = latam_4y.groups()
        try:
            return datetime(int(year), int(month), int(day)).strftime("%Y-%m-%d")
        except ValueError:
            return ""

    latam_2y = re.search(r"\b(\d{1,2})[-/](\d{1,2})[-/](\d{2})\b", text)
    if latam_2y:
        day, month, yy = latam_2y.groups()
        year = 2000 + int(yy)
        try:
            return datetime(year, int(month), int(day)).strftime("%Y-%m-%d")
        except ValueError:
            return ""

    text_date_match = re.search(
        r"\b(\d{1,2})\s+de\s+(enero|febrero|marzo|abril|mayo|junio|julio|agosto|septiembre|setiembre|octubre|noviembre|diciembre)(?:\s+(?:de|del)\s+(20\d{2}|\d{2}))?\b",
        text.lower(),
    )
    if text_date_match:
        day_s, month_name, year_s = text_date_match.groups()
        month_num = _MONTHS_ES.get(month_name)
        if month_num:
            if year_s:
                year_num = int(year_s) if len(year_s) == 4 else 2000 + int(year_s)
            else:
                now = datetime.now()
                year_num = now.year if datetime(now.year, month_num, int(day_s)) >= now else now.year + 1
            try:
                return datetime(year_num, month_num, int(day_s)).strftime("%Y-%m-%d")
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


def _extract_selected_items(text_lower: str, package_name: str) -> list[dict]:
    items = [{"name": package_name, "quantity": 1}]
    if "dj" in text_lower or "ilumin" in text_lower:
        items.append({"name": "DJ e iluminación", "quantity": 1})
    if "flor" in text_lower or "decor" in text_lower:
        items.append({"name": "Decoración floral", "quantity": 1})
    if "foto" in text_lower or "video" in text_lower:
        items.append({"name": "Fotografía y video", "quantity": 1})

    invitados_match = re.findall(r"(\d+)\s*(?:personas|invitados)", text_lower)
    cambio_personas = re.search(r"(?:personas|invitados)\s+(?:a|por)\s+(\d+)", text_lower)
    if cambio_personas:
        items.append({"name": "Banquete por persona", "quantity": int(cambio_personas.group(1))})
    elif invitados_match:
        items.append({"name": "Banquete por persona", "quantity": int(invitados_match[-1])})
    return items


def _extract_event_name_for_reservation(message: str) -> str:
    match = re.search(
        r"(?:nombre(?:\s+del\s+evento|\s+de\s+la\s+reservaci[oó]n)?|llamar(?:lo)?|ponerle\s+de\s+nombre)\s*[:\-]?\s*[\"']?([^\"'\n.,]+)",
        message,
        flags=re.IGNORECASE,
    )
    return match.group(1).strip() if match else ""


def _extract_name_assignment(message: str, allow_direct_reply: bool = False) -> str:
    patterns = [
        r"(?:el\s+nombre\s+(?:de\s+la\s+reservaci[oó]n|del\s+evento)\s+(?:es|ser[aá])\s+)[\"']?([^\"'\n.!?]+)",
        r"(?:ponle\s+(?:de\s+nombre|el\s+nombre)?\s+)[\"']?([^\"'\n.!?]+)",
        r"(?:cambiar\s+nombre\s+(?:a|por)\s+)[\"']?([^\"'\n.!?]+)",
        r"(?:asignar\s+nombre\s+)[\"']?([^\"'\n.!?]+)",
    ]
    for pat in patterns:
        m = re.search(pat, message, flags=re.IGNORECASE)
        if m:
            candidate = m.group(1).strip()
            candidate = re.sub(
                r"\s+(?:a\s+mi\s+reservaci[oó]n|a\s+la\s+reservaci[oó]n|al\s+evento)$",
                "",
                candidate,
                flags=re.IGNORECASE,
            )
            if candidate:
                return candidate.strip()

    if allow_direct_reply:
        cleaned = message.strip().strip("\"'")
        lowered = cleaned.lower()
        command_words = (
            "reservar",
            "cotiz",
            "paquete",
            "servicio",
            "disponib",
            "reserva",
            "evento",
            "salon",
            "salón",
            "mostrar",
            "muéstrame",
            "consulta",
            "ver ",
        )
        if cleaned and len(cleaned) <= 80 and not any(w in lowered for w in command_words):
            return cleaned

    return ""


async def run_mcp_flow_for_message(
    message: str,
    user_id: str = "guest",
    user_role: str = "client",
    user_plan: str = "free",
    history: list[dict] | None = None,
) -> list[dict]:
    """Selecciona y ejecuta herramientas MCP pertinentes según el mensaje y el plan del usuario."""
    is_premium = _is_premium_plan(user_plan)
    role = (user_role or "client").strip().lower()
    is_admin = role == "admin"
    is_staff_or_admin = role in {"staff", "admin"}
    has_premium_access = is_premium or is_staff_or_admin

    effective_message = message
    if history:
        prev_user_msgs = [
            h.get("content", "")
            for h in history
            if h.get("role") == "user" and h.get("content")
        ]
        is_followup_edit = any(
            k in message.lower()
            for k in ("cambia", "cambiar", "modifica", "mejor", "agrega", "quita", "ponle", "ahora con", "ahora para")
        )
        if prev_user_msgs and is_followup_edit:
            effective_message = f"{prev_user_msgs[-1]} {message}"

    text_lower = effective_message.lower()
    tool_calls: list[tuple[str, dict]] = []
    direct_results: list[dict] = []
    event_date = _normalize_date(effective_message)
    package_name = _detect_package_name(text_lower)
    space_id = _normalize_space_id(text_lower)

    is_reservation_intent = any(
        k in text_lower for k in ("reservar", "apartar", "hacer reserva", "crear reservacion", "crear reservación")
    )
    is_quotation_intent = any(
        k in text_lower for k in ("cotiz", "cotíz", "cuanto", "cuánto", "presupuesto")
    )
    is_compare_intent = any(k in text_lower for k in ("comparar", "compara", "diferencia entre paquetes"))
    is_recommend_intent = any(
        k in text_lower for k in ("recomiend", "recomiénd", "recomend", "suger")
    )
    is_packages_intent = any(
        k in text_lower for k in ("paquete", "servicio", "catalogo", "catálogo", "menu", "menú")
    )
    is_availability_intent = (
        not is_packages_intent
        and not is_reservation_intent
        and not is_quotation_intent
        and not is_compare_intent
        and not is_recommend_intent
        and (
            bool(event_date)
            or any(k in text_lower for k in ("disponib", "libre", "ocupad", "fecha", "horario"))
        )
    )
    is_event_details_intent = any(
        k in text_lower for k in ("detalles del evento", "detalle del evento", "info del evento", "buscar evento", "nombre del evento")
    )

    # Restricciones exclusivas de plan Premium en el chat
    if is_reservation_intent and not has_premium_access:
        direct_results.append(
            {
                "tool": "plan_restriction",
                "arguments": {"feature": "create_reservation_chat", "plan": user_plan},
                "result": {
                    "status": "premium_required",
                    "feature": "Registrar reservaciones desde el chat",
                    "message": (
                        "Registrar reservaciones desde el chat es una función exclusiva del plan Premium. "
                        "Activa tu suscripción en la pestaña 'Suscripción y Pagos (Sandbox)' para reservar desde aquí."
                    ),
                },
            }
        )
        return direct_results

    if is_compare_intent and not has_premium_access:
        direct_results.append(
            {
                "tool": "plan_restriction",
                "arguments": {"feature": "compare_packages", "plan": user_plan},
                "result": {
                    "status": "premium_required",
                    "feature": "Comparar paquetes",
                    "message": (
                        "Comparar paquetes es una función exclusiva del plan Premium. "
                        "En el plan Gratis puedes consultar los paquetes disponibles y sus precios."
                    ),
                },
            }
        )
        return direct_results

    if is_recommend_intent and not has_premium_access:
        direct_results.append(
            {
                "tool": "plan_restriction",
                "arguments": {"feature": "personalized_recommendations", "plan": user_plan},
                "result": {
                    "status": "premium_required",
                    "feature": "Recomendaciones personalizadas",
                    "message": (
                        "Las recomendaciones personalizadas son exclusivas del plan Premium. "
                        "En el plan Gratis puedes consultar paquetes y servicios disponibles."
                    ),
                },
            }
        )
        return direct_results

    # 0. Asignar nombre a una reservación pendiente de nombre (Premium)
    pending_nameless = has_pending_nameless_reservation(user_id=user_id)
    assigned_name = _extract_name_assignment(
        message,
        allow_direct_reply=pending_nameless and not is_reservation_intent and not is_quotation_intent and not is_packages_intent,
    )
    if assigned_name:
        res_name = set_reservation_event_name(assigned_name, user_id=user_id)
        direct_results.append(
            {
                "tool": "set_event_name",
                "arguments": {"event_name": assigned_name, "user_id": user_id},
                "result": res_name,
            }
        )

    # 1. Cotizaciones (básica en Gratis, detallada y guardada en Premium)
    if is_quotation_intent:
        items = _extract_selected_items(text_lower, package_name)
        tool_calls.append(
            (
                "create_quotation",
                {
                    "items": items,
                    "user_id": user_id,
                    "event_date": event_date,
                    "save_quotation": is_premium,
                    "detailed": is_premium,
                },
            )
        )

    # 2. Crear reservación (Premium)
    if is_reservation_intent:
        if not event_date:
            direct_results.append(
                {
                    "tool": "create_reservation",
                    "arguments": {"event_date": "", "space_id": space_id},
                    "result": {
                        "status": "needs_date",
                        "space_id": space_id,
                        "message": (
                            f"¿Para qué fecha deseas reservar el espacio {space_id.replace('_', ' ')}? "
                            "Indícala en formato YYYY-MM-DD, DD/MM/YYYY o en texto (por ejemplo: '31 de diciembre de 2026')."
                        ),
                    },
                }
            )
        else:
            event_name = _extract_event_name_for_reservation(message)
            selected_items = _extract_selected_items(text_lower, package_name)
            tool_calls.append(
                (
                    "create_reservation",
                    {
                        "event_date": event_date,
                        "space_id": space_id,
                        "details": {
                            "user_id": user_id,
                            "client_name": f"Usuario {user_id}",
                            "package": package_name,
                            "items": selected_items,
                            "event_name": event_name,
                        },
                    },
                )
            )

    # 3. Disponibilidad
    if is_availability_intent:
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

    # 4. Consultar reservaciones / seguimiento de eventos
    if (
        any(k in text_lower for k in ("reservacion", "reservación", "reservas", "mis reservas", "mis reservaciones"))
        and not assigned_name
        and not is_reservation_intent
    ):
        filtro_usuario = "" if user_role in {"staff", "admin"} else user_id
        tool_calls.append(
            (
                "get_reservations",
                {"user_id": filtro_usuario},
            )
        )

    # 5. Detalles de un evento específico
    if is_event_details_intent and not assigned_name:
        llamado_match = re.search(r"(?:llamado|denominado)\s+[\"']?([^\"'\n.!?]+)", message, flags=re.IGNORECASE)
        if llamado_match:
            nombre_evento = llamado_match.group(1).strip()
        else:
            nombre_evento = re.sub(
                r"^(?:dame\s+|mu[eé]strame\s+|ver\s+|consulta\s+los\s+)?(?:detalles?\s+(?:del|de)\s+(?:even?to|reservaci[oó]n)|info\s+(?:del|de)\s+even?to|buscar\s+even?to|nombre\s+(?:del|de)\s+even?to)\s*(?:registrado\s+)?",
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

    # 6. Comparar paquetes (Premium)
    if is_compare_intent and has_premium_access:
        raw_pkgs = await mcp.call_tool("get_packages", {})
        payload_pkgs = _extract_tool_payload(raw_pkgs)
        if isinstance(payload_pkgs, dict):
            payload_pkgs["_plan_tier"] = "premium"
        direct_results.append(
            {
                "tool": "compare_packages",
                "arguments": {"plan": user_plan},
                "result": payload_pkgs,
            }
        )

    # 7. Recomendaciones personalizadas (Premium)
    if is_recommend_intent and has_premium_access:
        raw_pkgs = await mcp.call_tool("get_packages", {})
        payload_pkgs = _extract_tool_payload(raw_pkgs)
        if isinstance(payload_pkgs, dict):
            payload_pkgs["_plan_tier"] = "premium"
        direct_results.append(
            {
                "tool": "recommend_event",
                "arguments": {"message": message, "plan": user_plan},
                "result": payload_pkgs,
            }
        )

    # 8. Saludos y consultas generales de IA (sin disparar catálogo completo)
    saludos = (
        "hola",
        "buenos dias",
        "buenos días",
        "buenas tardes",
        "buenas noches",
        "buenas",
        "que tal",
        "qué tal",
        "ey",
        "hey",
        "en que me puedes ayudar",
        "en qué me puedes ayudar",
    )
    is_greeting = (
        not is_packages_intent
        and not is_quotation_intent
        and not is_reservation_intent
        and not is_availability_intent
        and not is_event_details_intent
        and not is_compare_intent
        and not is_recommend_intent
        and any(s in text_lower for s in saludos)
        and len(text_lower.split()) <= 12
    )

    is_general_ai_query = (
        not tool_calls
        and not direct_results
        and not is_packages_intent
        and not is_compare_intent
        and not is_recommend_intent
        and not is_greeting
    )

    if is_greeting or is_general_ai_query:
        direct_results.append(
            {
                "tool": "ai_assistant",
                "arguments": {"mode": "greeting" if is_greeting else "general", "plan": user_plan},
                "result": {
                    "status": "ok",
                    "mode": "greeting" if is_greeting else "general",
                    "plan_tier": "premium" if is_premium else "free",
                    "user_message": message,
                },
            }
        )

    # 9. Catálogo de salones, paquetes y servicios (solo cuando se pide explícitamente)
    if is_packages_intent and not is_quotation_intent and not is_reservation_intent and not is_compare_intent and not is_recommend_intent:
        tool_calls.append(("get_packages", {}))

    results = list(direct_results)
    for tool_name, args in tool_calls:
        raw = await mcp.call_tool(tool_name, args)
        payload = _extract_tool_payload(raw)
        if isinstance(payload, dict):
            payload["_plan_tier"] = "premium" if is_premium else "free"
        results.append(
            {
                "tool": tool_name,
                "arguments": args,
                "result": payload,
            }
        )
    return results