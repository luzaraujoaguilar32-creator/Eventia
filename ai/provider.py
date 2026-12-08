"""Proveedor de respuestas del asistente de Eventia."""

import json
import urllib.error
import urllib.request


class AIProvider:
    def __init__(self, api_key: str = "", model: str = "gemini-2.5-flash"):
        self.api_key = (api_key or "").strip()
        self.model = (model or "gemini-2.5-flash").strip()

    def _fallback_response(self, message: str, tool_results: list[dict] | None = None) -> str:
        if not tool_results:
            return (
                "Hola, soy el asistente de Eventia. Puedo ayudarte a consultar paquetes y servicios, "
                "verificar disponibilidad de fechas (ej. 2026-12-12), ver reservaciones o calcular una cotización."
            )

        partes = []
        for entry in tool_results:
            tool = entry.get("tool", "")
            data = entry.get("result", {})

            if tool == "get_packages":
                paquetes = data.get("items", [])
                servicios = data.get("additional_services", [])
                lineas_p = [f"- {p.get('name')}: ${p.get('price')} ({p.get('description')})" for p in paquetes]
                lineas_s = [f"- {s.get('name')}: ${s.get('cost')}" for s in servicios]
                if lineas_p:
                    partes.append("Paquetes disponibles:\n" + "\n".join(lineas_p))
                if lineas_s:
                    partes.append("Servicios adicionales:\n" + "\n".join(lineas_s))

            elif tool == "check_availability":
                fecha = data.get("event_date", "")
                if data.get("available"):
                    partes.append(f"La fecha {fecha} está disponible para reservar.")
                else:
                    ocupados = data.get("occupied_events", [])
                    detalles = ", ".join(
                        f"{ev.get('name')} ({ev.get('space_name')}, {ev.get('schedule')})" for ev in ocupados
                    )
                    partes.append(f"La fecha {fecha} ya tiene eventos registrados: {detalles}.")

            elif tool == "create_quotation":
                total = data.get("total", 0)
                desglose = data.get("breakdown", [])
                lineas = [f"- {b.get('name')} x{b.get('quantity')}: ${b.get('subtotal')}" for b in desglose]
                if lineas:
                    partes.append(f"Cotización calculada por un total de ${total}:\n" + "\n".join(lineas))
                else:
                    partes.append(f"Cotización registrada por un total de ${total}.")

            elif tool == "get_reservations":
                reservas = data.get("items", [])
                if not reservas:
                    partes.append("No hay reservaciones registradas para mostrar.")
                else:
                    lineas_r = [
                        f"- Nombre: {r.get('event_name', 'Sin nombre')} | Fecha: {r.get('event_date')} | "
                        f"Espacio: {r.get('space_id')} | Estado: {r.get('status')}"
                        for r in reservas
                    ]
                    partes.append("Reservaciones encontradas:\n" + "\n".join(lineas_r))

            elif tool == "create_reservation":
                if data.get("status") == "ok":
                    ev_name = data.get("event_name", "Evento")
                    msg = (
                        f"{data.get('message', 'Reservación creada.')} "
                        f"(ID: {data.get('reservation_id')} | Nombre actual: {ev_name})"
                    )
                    if not data.get("has_custom_name"):
                        msg += (
                            "\nIngresa el nombre que deseas ponerle a tu reservación/evento "
                            "(por ejemplo: 'Ponle de nombre Boda López a mi reservación')."
                        )
                    partes.append(msg)
                else:
                    partes.append(data.get("message", "No se pudo crear la reservación."))

            elif tool == "set_event_name":
                if data.get("status") == "ok":
                    partes.append(
                        f"{data.get('message')} Fecha: {data.get('event_date')} | Espacio: {data.get('space_id')}."
                    )
                else:
                    partes.append(data.get("message", "No se pudo asignar el nombre."))

            elif tool == "get_event_details":
                ev = data.get("event")
                if not ev:
                    partes.append("No encontré un evento con ese nombre.")
                else:
                    partes.append(
                        f"Evento: {ev.get('name')} | Fecha: {ev.get('event_date')} | "
                        f"Espacio: {ev.get('space_name', ev.get('space_id', ''))}"
                    )

        return "\n\n".join(partes) if partes else "Consulta procesada correctamente."

    async def answer(
        self,
        message: str,
        tool_results: list[dict] | None = None,
        user_role: str = "client",
    ) -> str:
        if not self.api_key:
            return self._fallback_response(message, tool_results)

        contexto = json.dumps(tool_results or [], ensure_ascii=False, indent=2)
        prompt = (
            "Eres el asistente virtual de Eventia (gestión de eventos, paquetes, reservaciones y cotizaciones). "
            f"El usuario autenticado tiene el rol '{user_role}'. "
            "Responde en español de forma clara y útil usando únicamente los datos reales de las herramientas. "
            "Si el resultado incluye 'create_reservation' con 'status': 'ok' y 'has_custom_name': false, "
            "confirma la reservación y pídele al usuario que ingrese el nombre que quiere darle a su reservación/evento.\n\n"
            f"Mensaje del usuario: {message}\n"
            f"Resultados de herramientas MCP:\n{contexto}"
        )

        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/"
            f"{self.model}:generateContent?key={self.api_key}"
        )
        payload = {
            "contents": [{"parts": [{"text": prompt}]}]
        }

        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                candidates = body.get("candidates", [])
                if candidates:
                    parts = candidates[0].get("content", {}).get("parts", [])
                    if parts and "text" in parts[0]:
                        return parts[0]["text"].strip()
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
            pass

        return self._fallback_response(message, tool_results)