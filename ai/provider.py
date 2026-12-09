"""Proveedor de respuestas del asistente de Eventia."""

import json
import urllib.error
import urllib.request


class AIProvider:
    def __init__(self, api_key: str = "", model: str = "gemini-2.5-flash"):
        self.api_key = (api_key or "").strip()
        self.model = (model or "gemini-2.5-flash").strip()

    def _is_premium(self, user_plan: str) -> bool:
        return "premium" in (user_plan or "").strip().lower()

    def _fallback_response(
        self,
        message: str,
        tool_results: list[dict] | None = None,
        user_plan: str = "free",
    ) -> str:
        is_premium = self._is_premium(user_plan)
        if not tool_results:
            return (
                "Hola, soy el asistente de Eventia. Puedo ayudarte a consultar salones, paquetes y servicios, "
                "verificar disponibilidad de fechas (ej. 2026-12-12 o 15 de diciembre de 2026), "
                "ver reservaciones o calcular una cotización."
            )

        partes = []
        for entry in tool_results:
            tool = entry.get("tool", "")
            data = entry.get("result", {})

            if tool == "plan_restriction":
                partes.append(data.get("message", "Función disponible en el plan Premium."))

            elif tool == "get_packages":
                salones = data.get("spaces", [])
                paquetes = data.get("items", [])
                servicios = data.get("additional_services", [])
                if salones:
                    lineas_sp = [f"- {sp}" for sp in salones]
                    partes.append("Salones disponibles:\n" + "\n".join(lineas_sp))
                if paquetes:
                    lineas_p = [f"- {p.get('name')}: ${p.get('price')} ({p.get('description')})" for p in paquetes]
                    partes.append("Paquetes disponibles:\n" + "\n".join(lineas_p))
                if servicios:
                    lineas_s = [f"- {s.get('name')}: ${s.get('cost')}" for s in servicios]
                    partes.append("Servicios adicionales:\n" + "\n".join(lineas_s))

            elif tool == "check_availability":
                fecha = data.get("event_date", "")
                disponibles = data.get("available_spaces", [])
                ocupados = data.get("occupied_events", [])
                ocupados_ids = {
                    str(ev.get("space_id", "")).strip().lower()
                    for ev in ocupados
                    if ev.get("space_id")
                }

                lineas_av = [f"Disponibilidad para la fecha {fecha}:"]
                for sp in disponibles:
                    lineas_av.append(
                        f"- {sp.get('space_name', sp.get('space_id', 'Espacio'))} "
                        f"(Horario: {sp.get('schedule', '09:00 - 23:00')})"
                    )

                for sp_id in sorted(ocupados_ids):
                    nombre_sp = sp_id.replace("_", " ").title()
                    lineas_av.append(f"- {nombre_sp}: Ocupado")

                if len(lineas_av) == 1:
                    lineas_av.append(data.get("message", f"Consulta de disponibilidad para {fecha}."))

                partes.append("\n".join(lineas_av))

            elif tool == "create_quotation":
                total = data.get("total", 0)
                desglose = data.get("breakdown", [])
                if is_premium:
                    lineas = [f"- {b.get('name')} x{b.get('quantity')}: ${b.get('subtotal')}" for b in desglose]
                    if lineas:
                        partes.append(
                            "Cotización detallada y guardada por un total de "
                            f"${total}:\n" + "\n".join(lineas)
                        )
                    else:
                        partes.append(f"Cotización detallada y guardada por un total de ${total}.")
                else:
                    partes.append(
                        f"Cotización básica estimada: ${total} "
                        "(con plan Premium obtienes cotización detallada y guardada)."
                    )

            elif tool == "get_reservations":
                reservas = data.get("items", [])
                if not reservas:
                    partes.append("No hay reservaciones registradas para mostrar.")
                else:
                    if is_premium:
                        lineas_r = [
                            f"- Nombre: {r.get('event_name', 'Sin nombre')} | Fecha: {r.get('event_date')} | "
                            f"Espacio: {r.get('space_id')} | Total: ${r.get('total', 0)} | Estado: {r.get('status')}"
                            for r in reservas
                        ]
                        partes.append("Seguimiento completo de reservaciones:\n" + "\n".join(lineas_r))
                    else:
                        lineas_r = [
                            f"- {r.get('event_name', 'Evento')} ({r.get('event_date')}): {r.get('status')}"
                            for r in reservas
                        ]
                        partes.append("Seguimiento básico de eventos:\n" + "\n".join(lineas_r))

            elif tool == "create_reservation":
                if data.get("status") == "needs_date":
                    partes.append(data.get("message", "¿Para qué fecha deseas hacer la reservación?"))
                elif data.get("status") == "ok":
                    espacio_txt = data.get("space_name") or data.get("space_id", "")
                    fecha_txt = data.get("event_date", "")
                    total_txt = data.get("total", 0)
                    desglose = data.get("breakdown", [])
                    lineas_b = [
                        f"  • {b.get('name')} x{b.get('quantity')}: ${b.get('subtotal')}"
                        for b in desglose
                    ]
                    resumen = (
                        f"Resumen de tu reservación (ID: {data.get('reservation_id')}):\n"
                        f"- Salón: {espacio_txt}\n"
                        f"- Fecha: {fecha_txt}\n"
                        f"- Paquete base: {data.get('package', 'Paquete Ejecutivo')}"
                    )
                    if lineas_b:
                        resumen += "\n- Detalle de conceptos:\n" + "\n".join(lineas_b)
                    resumen += f"\n- Total estimado: ${total_txt}"

                    if data.get("requires_event_name"):
                        pregunta_nombre = (
                            "Nombre del evento obligatorio: ¿qué nombre le quieres poner a tu evento? "
                            "Escríbelo aquí (por ejemplo: 'Boda López' o 'Guadalupe')."
                        )
                        partes.append(f"{resumen}\n\n{pregunta_nombre}")
                    else:
                        partes.append(f"{resumen}\n- Nombre del evento: {data.get('event_name')}")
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
                    if is_premium:
                        partes.append(
                            f"Evento: {ev.get('name')} | Fecha: {ev.get('event_date')} | "
                            f"Espacio: {ev.get('space_name', ev.get('space_id', ''))} | "
                            f"Paquete: {ev.get('package', 'N/A')} | Total: ${ev.get('total', 0)} | "
                            f"Estado: {ev.get('status', 'pending')}"
                        )
                    else:
                        partes.append(
                            f"Evento: {ev.get('name')} | Fecha: {ev.get('event_date')} | "
                            f"Espacio: {ev.get('space_name', ev.get('space_id', ''))}"
                        )
            elif tool == "compare_packages":
                paquetes = data.get("items", [])
                if paquetes:
                    lineas_cmp = [
                        f"- **{p.get('name')}** (${p.get('price')}): {p.get('description')}"
                        for p in paquetes
                    ]
                    partes.append(
                        "Comparativa de paquetes disponibles (Plan Premium):\n"
                        + "\n".join(lineas_cmp)
                        + "\n\nDiferencia clave: el Paquete Esencial cubre reuniones íntimas, "
                        "el Paquete Ejecutivo está orientado a graduaciones/XV años/corporativos "
                        "y el Paquete Gala Premium incluye la experiencia completa para bodas y grandes eventos."
                    )

            elif tool == "recommend_event":
                paquetes = data.get("items", [])
                salones = data.get("spaces", [])
                msg_low = message.lower()
                if "boda" in msg_low or "gala" in msg_low:
                    rec_pkg = "Paquete Gala Premium ($55,000)"
                    rec_salon = "Salón Principal o Salón Jardín"
                elif "gradu" in msg_low or "xv" in msg_low or "corporat" in msg_low:
                    rec_pkg = "Paquete Ejecutivo ($28,500)"
                    rec_salon = "Salón Ejecutivo o Salón Principal"
                else:
                    rec_pkg = "Paquete Esencial ($12,000)"
                    rec_salon = salones[0] if salones else "Salón Principal"

                partes.append(
                    f"Recomendación personalizada (Plan Premium):\n"
                    f"- Salón sugerido: {rec_salon}\n"
                    f"- Paquete recomendado: {rec_pkg}\n"
                    f"- Complementos sugeridos: Banquete por persona ($220 c/u), DJ e iluminación ($4,500) y Fotografía y video ($6,000)."
                )

            elif tool == "ai_assistant":
                mode = data.get("mode", "general")
                if mode == "greeting":
                    if is_premium:
                        partes.append(
                            "¡Hola! Soy el asistente avanzado de Eventia (Plan Premium). "
                            "Puedo ayudarte a consultar salones, paquetes y servicios, comparar paquetes, "
                            "darte recomendaciones personalizadas, generar cotizaciones detalladas y guardadas, "
                            "revisar disponibilidad y registrar reservaciones desde aquí."
                        )
                    else:
                        partes.append(
                            "¡Hola! Soy el asistente de Eventia (Plan Gratis). "
                            "Puedo ayudarte a consultar salones, paquetes y servicios, verificar disponibilidad de fechas, "
                            "calcular cotizaciones básicas y consultar el estado básico de tus eventos."
                        )
                else:
                    if is_premium:
                        partes.append(
                            "Sugerencias ampliadas de logística para tu evento (Plan Premium):\n"
                            "1. Confirma primero fecha, aforo exacto y salón (Principal, Jardín o Ejecutivo).\n"
                            "2. Define el paquete base y calcula banquetes por persona más servicios (DJ, decoración, foto/video).\n"
                            "3. Reserva con anticipación y asigna un nombre identificador al evento para dar seguimiento completo."
                        )
                    else:
                        partes.append(
                            "Sugerencia básica de logística (Plan Gratis): revisa disponibilidad de fecha, "
                            "elige un paquete base y calcula una cotización estimada. "
                            "(En Plan Premium obtienes asesoría ampliada, comparativas y reserva directa)."
                        )

        return "\n\n".join(partes) if partes else "Consulta procesada correctamente."

    async def answer(
        self,
        message: str,
        tool_results: list[dict] | None = None,
        user_role: str = "client",
        user_plan: str = "free",
    ) -> str:
        if not self.api_key:
            return self._fallback_response(message, tool_results, user_plan=user_plan)

        is_premium = self._is_premium(user_plan)
        contexto = json.dumps(tool_results or [], ensure_ascii=False, indent=2)
        plan_reglas = (
            "El usuario tiene plan PREMIUM: entrega cotizaciones detalladas y guardadas, seguimiento completo de eventos "
            "y permite comparar paquetes, recomendaciones personalizadas y reservaciones desde el chat."
            if is_premium
            else "El usuario tiene plan GRATIS: entrega cotizaciones básicas y seguimiento básico de eventos; "
            "si algún resultado tiene 'status': 'premium_required', informa claramente que es exclusivo de Premium."
        )
        prompt = (
            "Eres el asistente virtual de Eventia (gestión de eventos, salones, paquetes, reservaciones y cotizaciones). "
            f"El usuario autenticado tiene el rol '{user_role}' y plan '{user_plan}'. {plan_reglas} "
            "Responde en español de forma clara y útil usando únicamente los datos reales de las herramientas. "
            "Cuando el resultado incluya 'get_packages', muestra únicamente los salones (solo sus nombres, sin fechas ni horarios), "
            "los paquetes disponibles y los servicios adicionales; no muestres fechas ni eventos registrados de otros clientes. "
            "Si el resultado incluye 'compare_packages', compara los paquetes disponibles y sus diferencias de forma clara. "
            "Si el resultado incluye 'recommend_event', da una recomendación personalizada de salón, paquete y complementos según el mensaje del usuario. "
            "Si el resultado incluye 'ai_assistant', responde al saludo o consulta general de logística según el nivel del plan sin listar todo el catálogo. "
            "Si el resultado incluye 'check_availability', muestra los salones disponibles con su horario en viñetas "
            "y cada salón ocupado en su propia viñeta en el siguiente renglón como '- <Nombre del salón>: Ocupado'. "
            "Si el resultado incluye 'create_reservation' con 'status': 'ok' y 'requires_event_name': true, "
            "muestra primero el resumen y el total y en un párrafo separado pide de forma obligatoria el nombre del evento.\n\n"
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

        return self._fallback_response(message, tool_results, user_plan=user_plan)