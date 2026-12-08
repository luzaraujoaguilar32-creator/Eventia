"""Servidor MCP de Eventia conectado a MongoDB."""

import os
import re
import sys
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


@mcp.tool()
def get_packages() -> dict:
    """Consultar paquetes y servicios adicionales publicados en MongoDB."""
    packages = list(packages_col.find({}, {"_id": 0}))
    services = list(services_col.find({"available": True}, {"_id": 0}))
    return {
        "status": "ok",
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
    """Consultar disponibilidad de un espacio y horario en una fecha (YYYY-MM-DD)."""
    query = {"event_date": event_date.strip()}
    if space_id.strip():
        query["space_id"] = space_id.strip()

    occupied = list(events_col.find(query, {"_id": 0}))
    if not occupied:
        return {
            "status": "ok",
            "available": True,
            "event_date": event_date,
            "space_id": space_id or "todos",
            "message": f"El espacio está disponible el {event_date}.",
        }

    return {
        "status": "ok",
        "available": False,
        "event_date": event_date,
        "occupied_events": occupied,
        "message": f"Ya existen {len(occupied)} evento(s) registrado(s) en esa fecha.",
    }


@mcp.tool()
def create_quotation(
    items: list[dict],
    user_id: str = "guest",
    event_date: str = "",
) -> dict:
    """
    Calcular una cotización con paquetes o servicios y cantidades, y guardarla en MongoDB.
    Cada elemento de items debe tener formato: {"name": "Paquete Ejecutivo", "quantity": 1}.
    """
    total = 0.0
    breakdown = []

    for item in items:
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
        "breakdown": breakdown,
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
    has_custom_name = bool(str(details.get("event_name", "")).strip())
    event_name = str(details.get("event_name", "")).strip() or f"Evento - {pkg_name}"
    now_iso = datetime.now(timezone.utc).isoformat()

    reservation_doc = {
        "user_id": details.get("user_id", "guest"),
        "client_name": details.get("client_name", "Cliente"),
        "event_name": event_name,
        "event_date": clean_date,
        "space_id": clean_space,
        "package": pkg_name,
        "status": "pending",
        "created_at": now_iso,
    }
    res = reservations_col.insert_one(reservation_doc)
    reservation_id = str(res.inserted_id)

    events_col.insert_one(
        {
            "name": event_name,
            "event_date": clean_date,
            "space_id": clean_space,
            "space_name": clean_space.replace("_", " ").title(),
            "user_id": details.get("user_id", "guest"),
            "reservation_id": reservation_id,
            "package": pkg_name,
            "status": "pending",
            "created_at": now_iso,
        }
    )

    return {
        "status": "ok",
        "reservation_id": reservation_id,
        "event_name": event_name,
        "has_custom_name": has_custom_name,
        "event_date": clean_date,
        "space_id": clean_space,
        "message": (
            f"Solicitud de reservación creada correctamente para '{event_name}' "
            f"el {clean_date} en {clean_space}."
        ),
    }


def set_reservation_event_name(event_name: str, user_id: str = "") -> dict:
    """Asigna o actualiza el nombre del evento/reservación más reciente del usuario."""
    clean_name = event_name.strip()
    if not clean_name:
        return {"status": "error", "message": "El nombre del evento no puede estar vacío."}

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
        "message": f"Nombre '{clean_name}' asignado a tu reservación.",
    }


@mcp.tool()
def get_event_details(event_name: str) -> dict:
    """Consultar detalles de un evento registrado en MongoDB por su nombre."""
    cleaned = re.sub(r"[.!?]+$", "", event_name.strip()).strip()
    event = events_col.find_one({"name": {"$regex": cleaned, "$options": "i"}}, {"_id": 0})
    if not event:
        res_doc = reservations_col.find_one({"event_name": {"$regex": cleaned, "$options": "i"}}, {"_id": 0})
        if res_doc:
            event = {
                "name": res_doc.get("event_name"),
                "event_date": res_doc.get("event_date"),
                "space_id": res_doc.get("space_id"),
                "package": res_doc.get("package"),
                "status": res_doc.get("status"),
            }
    if not event:
        return {"status": "not_found", "event": None}
    return {"status": "ok", "event": event}


if __name__ == "__main__":
    mcp.run()