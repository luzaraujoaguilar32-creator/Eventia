"""Servidor MCP de Eventia conectado a MongoDB."""

import os
import re
import sys
import unicodedata
from datetime import datetime, timezone

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from mcp.server.fastmcp import FastMCP
from database.mongodb.db import (
    packages_col,
    services_col,
    events_col,
    quotations_col,
    reservations_col,
)

mcp = FastMCP("Eventia MCP")

DEFAULT_SPACES = [
    {"space_id": "salon_principal", "space_name": "Salón Principal", "schedule": "09:00 - 23:00"},
    {"space_id": "salon_jardin", "space_name": "Salón Jardín", "schedule": "10:00 - 22:00"},
    {"space_id": "salon_ejecutivo", "space_name": "Salón Ejecutivo", "schedule": "08:00 - 21:00"},
]


def _calculate_items_breakdown(items: list[dict] | None, fallback_package: str) -> tuple[list[dict], float]:
    source_items = items if items else [{"name": fallback_package, "quantity": 1}]
    total = 0.0
    breakdown = []

    for item in source_items:
        name = str(item.get("name", "")).strip()
        qty = int(item.get("quantity", 1))
        if not name or qty <= 0:
            continue

        pkg = packages_col.find_one({"name": {"$regex": name, "$options": "i"}}, {"_id": 0})
        if pkg:
            subtotal = float(pkg["price"]) * qty
            total += subtotal
            breakdown.append({"type": "package", "name": pkg["name"], "quantity": qty, "subtotal": subtotal})
            continue

        srv = services_col.find_one({"name": {"$regex": name, "$options": "i"}}, {"_id": 0})
        if srv:
            subtotal = float(srv["cost"]) * qty
            total += subtotal
            breakdown.append({"type": "service", "name": srv["name"], "quantity": qty, "subtotal": subtotal})

    return breakdown, total


@mcp.tool()
def get_packages() -> dict:
    """Consultar salones, paquetes y servicios adicionales publicados en MongoDB."""
    packages = list(packages_col.find({}, {"_id": 0}))
    services = list(services_col.find({"available": True}, {"_id": 0}))
    spaces = [s["space_name"] for s in DEFAULT_SPACES]
    return {
        "status": "ok",
        "spaces": spaces,
        "items": packages,
        "additional_services": services,
    }


@mcp.tool()
def check_availability(
    event_date: str,
    start_time: str = "",
    end_time: str = "",
    space_id: str = "",
) -> dict:
    """Consultar disponibilidad de salones y horarios en una fecha (YYYY-MM-DD)."""
    clean_date = event_date.strip()
    clean_space = space_id.strip()

    query = {"event_date": clean_date}
    if clean_space:
        query["space_id"] = clean_space

    occupied = list(events_col.find(query, {"_id": 0}))
    occupied_spaces = {str(ev.get("space_id", "")).strip() for ev in occupied if ev.get("space_id")}

    candidate_spaces = (
        [s for s in DEFAULT_SPACES if s["space_id"] == clean_space]
        or [{"space_id": clean_space, "space_name": clean_space.replace("_", " ").title(), "schedule": "09:00 - 23:00"}]
        if clean_space
        else DEFAULT_SPACES
    )
    available_spaces = [s for s in candidate_spaces if s["space_id"] not in occupied_spaces]

    if not occupied:
        return {
            "status": "ok",
            "available": True,
            "event_date": clean_date,
            "space_id": clean_space or "todos",
            "available_spaces": available_spaces,
            "message": f"La fecha {clean_date} está disponible.",
        }

    return {
        "status": "ok",
        "available": len(available_spaces) > 0,
        "event_date": clean_date,
        "occupied_events": occupied,
        "available_spaces": available_spaces,
        "message": f"Ya existen {len(occupied)} evento(s) registrado(s) en {clean_date}.",
    }


@mcp.tool()
def create_quotation(
    items: list[dict],
    user_id: str = "guest",
    event_date: str = "",
    save_quotation: bool = True,
    detailed: bool = True,
) -> dict:
    """
    Calcular una cotización con paquetes o servicios y cantidades, y guardarla en MongoDB.
    Cada elemento de items debe tener formato: {"name": "Paquete Ejecutivo", "quantity": 1}.
    """
    breakdown, total = _calculate_items_breakdown(items, "Paquete Ejecutivo")

    if save_quotation:
        quotation_doc = {
            "user_id": user_id,
            "event_date": event_date,
            "items": breakdown,
            "total": total,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        quotations_col.insert_one(quotation_doc.copy())

    return {
        "status": "ok",
        "total": total,
        "breakdown": breakdown if detailed else [],
        "saved": save_quotation,
    }


@mcp.tool()
def get_reservations(user_id: str = "") -> dict:
    """Consultar reservaciones registradas (filtradas por user_id si se proporciona)."""
    query = {"user_id": user_id.strip()} if user_id.strip() else {}
    items = list(reservations_col.find(query, {"_id": 0}))
    return {"status": "ok", "items": items}


@mcp.tool()
def create_reservation(event_date: str, space_id: str, details: dict) -> dict:
    """Crear solicitud de reservación después de verificar disponibilidad en la fecha y espacio."""
    clean_date = event_date.strip()
    clean_space = space_id.strip()

    conflict = events_col.find_one({"event_date": clean_date, "space_id": clean_space})
    if conflict:
        return {
            "status": "conflict",
            "reservation_id": None,
            "message": f"El espacio {clean_space} ya está ocupado el {clean_date}.",
        }

    pkg_name = str(details.get("package", "") or "Paquete Ejecutivo").strip()
    custom_name = str(details.get("event_name", "")).strip()
    has_custom_name = bool(custom_name)
    event_name = custom_name or ""
    now_iso = datetime.now(timezone.utc).isoformat()
    breakdown, total = _calculate_items_breakdown(details.get("items"), pkg_name)

    reservation_doc = {
        "user_id": details.get("user_id", "guest"),
        "client_name": details.get("client_name", "Cliente"),
        "event_name": event_name,
        "event_date": clean_date,
        "space_id": clean_space,
        "package": pkg_name,
        "items": breakdown,
        "total": total,
        "status": "pending",
        "created_at": now_iso,
    }
    res = reservations_col.insert_one(reservation_doc)
    reservation_id = str(res.inserted_id)

    events_col.insert_one(
        {
            "name": event_name or f"Reservación {reservation_id[-6:]}",
            "event_date": clean_date,
            "space_id": clean_space,
            "space_name": clean_space.replace("_", " ").title(),
            "user_id": details.get("user_id", "guest"),
            "reservation_id": reservation_id,
            "package": pkg_name,
            "items": breakdown,
            "total": total,
            "status": "pending",
            "created_at": now_iso,
        }
    )

    return {
        "status": "ok",
        "reservation_id": reservation_id,
        "event_name": event_name,
        "has_custom_name": has_custom_name,
        "requires_event_name": not has_custom_name,
        "event_date": clean_date,
        "space_id": clean_space,
        "space_name": clean_space.replace("_", " ").title(),
        "package": pkg_name,
        "breakdown": breakdown,
        "total": total,
        "message": (
            f"Reservación registrada el {clean_date} en {clean_space.replace('_', ' ').title()} "
            f"con {pkg_name} por un total de ${total}."
        ),
    }


def has_pending_nameless_reservation(user_id: str = "") -> bool:
    """Indica si la reservación más reciente del usuario aún no tiene nombre asignado."""
    query = {"user_id": user_id.strip()} if user_id.strip() and user_id != "guest" else {}
    latest = reservations_col.find_one(query, sort=[("created_at", -1)])
    if not latest:
        return False
    return not bool(str(latest.get("event_name", "")).strip())


def set_reservation_event_name(event_name: str, user_id: str = "") -> dict:
    """Asigna o actualiza el nombre del evento/reservación más reciente del usuario."""
    clean_name = event_name.strip()
    if not clean_name:
        return {"status": "error", "message": "El nombre del evento es obligatorio y no puede estar vacío."}

    query = {"user_id": user_id.strip()} if user_id.strip() and user_id != "guest" else {}
    latest = reservations_col.find_one(query, sort=[("created_at", -1)])
    if not latest:
        return {"status": "not_found", "message": "No encontré una reservación reciente para asignarle nombre."}

    reservations_col.update_one(
        {"_id": latest["_id"]},
        {"$set": {"event_name": clean_name}},
    )

    res_id = str(latest["_id"])
    updated_events = events_col.update_many(
        {"reservation_id": res_id},
        {"$set": {"name": clean_name}},
    )
    if updated_events.matched_count == 0:
        events_col.insert_one(
            {
                "name": clean_name,
                "event_date": latest.get("event_date", ""),
                "space_id": latest.get("space_id", ""),
                "space_name": str(latest.get("space_id", "")).replace("_", " ").title(),
                "user_id": latest.get("user_id", user_id),
                "reservation_id": res_id,
                "package": latest.get("package", ""),
                "status": latest.get("status", "pending"),
                "created_at": latest.get("created_at", datetime.now(timezone.utc).isoformat()),
            }
        )

    return {
        "status": "ok",
        "reservation_id": res_id,
        "event_name": clean_name,
        "event_date": latest.get("event_date", ""),
        "space_id": latest.get("space_id", ""),
        "total": latest.get("total", 0),
        "message": f"Nombre '{clean_name}' asignado a tu reservación.",
    }


def _normalize_search_text(text: str) -> str:
    without_accents = "".join(
        ch for ch in unicodedata.normalize("NFD", text or "") if unicodedata.category(ch) != "Mn"
    )
    return re.sub(r"\s+", " ", without_accents).strip().lower()


@mcp.tool()
def get_event_details(event_name: str) -> dict:
    """Consultar detalles de un evento registrado en MongoDB por su nombre."""
    cleaned = re.sub(r"[.!?]+$", "", event_name.strip()).strip()
    norm_target = _normalize_search_text(cleaned)
    if not norm_target:
        return {"status": "not_found", "event": None}

    pattern = {"$regex": re.escape(cleaned), "$options": "i"}
    event = events_col.find_one(
        {"$or": [{"name": pattern}, {"event_name": pattern}]},
        {"_id": 0},
    )

    if not event:
        for doc in events_col.find({}, {"_id": 0}):
            candidate = _normalize_search_text(str(doc.get("name") or doc.get("event_name") or ""))
            if candidate and (norm_target == candidate or norm_target in candidate or candidate in norm_target):
                event = doc
                break

    if not event:
        res_doc = reservations_col.find_one(
            {"$or": [{"event_name": pattern}, {"name": pattern}]},
            {"_id": 0},
        )
        if not res_doc:
            for doc in reservations_col.find({}, {"_id": 0}):
                candidate = _normalize_search_text(str(doc.get("event_name") or doc.get("name") or ""))
                if candidate and (norm_target == candidate or norm_target in candidate or candidate in norm_target):
                    res_doc = doc
                    break
        if res_doc:
            event = {
                "name": res_doc.get("event_name") or res_doc.get("name"),
                "event_date": res_doc.get("event_date"),
                "space_id": res_doc.get("space_id"),
                "package": res_doc.get("package"),
                "total": res_doc.get("total"),
                "status": res_doc.get("status"),
            }

    if not event:
        return {"status": "not_found", "event": None}
    return {"status": "ok", "event": event}


if __name__ == "__main__":
    mcp.run()