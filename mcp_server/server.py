"""Servidor MCP de Eventia conectado a MongoDB."""

import os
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
    conflict = events_col.find_one({"event_date": event_date.strip(), "space_id": space_id.strip()})
    if conflict:
        return {
            "status": "conflict",
            "reservation_id": None,
            "message": f"El espacio {space_id} ya está ocupado el {event_date}.",
        }

    reservation_doc = {
        "user_id": details.get("user_id", "guest"),
        "client_name": details.get("client_name", "Cliente"),
        "event_date": event_date.strip(),
        "space_id": space_id.strip(),
        "package": details.get("package", ""),
        "status": "pending",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    res = reservations_col.insert_one(reservation_doc)
    return {
        "status": "ok",
        "reservation_id": str(res.inserted_id),
        "message": "Solicitud de reservación creada correctamente.",
    }


@mcp.tool()
def get_event_details(event_name: str) -> dict:
    """Consultar detalles de un evento registrado en MongoDB por su nombre."""
    event = events_col.find_one({"name": {"$regex": event_name.strip(), "$options": "i"}}, {"_id": 0})
    if not event:
        return {"status": "not_found", "event": None}
    return {"status": "ok", "event": event}


if __name__ == "__main__":
    mcp.run()