# Eventia: Avance 3
**Materia:** Programación Lógica y Funcional, Tema 4  
**Grupo / Equipo:** PLYF  
**Docente:** Alvarez Aspeitia Mauricio Alberto  
**Integrantes:** Luz Karina Araujo Aguilar (22480994) y Carlos Emanuel Lopez Villanueva (22480943)  
**Fecha de entrega:** lunes 7  de diciembre de 2026  
**Repositorio:** https://github.com/luzaraujoaguilar32-creator/Eventia

Este documento describe el estado real de la versión casi final del proyecto **Eventia** correspondiente al **Avance 3**, incluyendo el despliegue en Render, las herramientas MCP conectadas al contexto autorizado, el flujo completo de pagos en modo prueba, la seguridad básica, las pruebas automatizadas y la guía de demostración. Los documentos anteriores se conservan en [`PROPUESTA EVENTIA PROYECTO INTEGRADOR-AVANCE 1.pdf`](../PROPUESTA%20EVENTIA%20PROYECTO%20INTEGRADOR-AVANCE%201.pdf) y [`docs/Avance 2.md`](../Avance%202.md).

---

## 1. Enlaces del despliegue (Render) y repositorio

> **Nota:** Verifica en [`README.md`](../README.md) que las URLs activas de Render coincidan con los servicios desplegados al momento de la revisión.

* **Repositorio GitHub:** https://github.com/luzaraujoaguilar32-creator/Eventia
* **Documentación principal y enlaces de Render:** [`README.md`](../README.md)
* **Backend desplegado (FastAPI + Swagger `/docs`):** consultar URL de Render en [`README.md`](../README.md)
* **Frontend desplegado (Streamlit):** consultar URL de Render en [`README.md`](../README.md)

---

## 2. Checklist de requisitos del Avance 3

| Requisito | Estado | Evidencia / Ubicación en el repo |
|---|---|---|
| Versión casi final desplegada en staging/producción (Render) | Implementado y desplegado | [`README.md`](../README.md), [`requirements.txt`](../requirements.txt), [`database/mongodb/db.py`](../database/mongodb/db.py), [`frontend/app.py`](../frontend/app.py) |
| Al menos seis herramientas MCP conectadas y operativas | Implementado y probado | [`mcp_server/server.py`](../mcp_server/server.py), [`mcp_client/client.py`](../mcp_client/client.py), [`scripts/test_mcp_tools.py`](../scripts/test_mcp_tools.py), [`docs/mcp-tools.md`](mcp-tools.md) |
| Chatbot que usa contexto real autorizado del usuario y de la aplicación | Implementado y probado | [`ai/provider.py`](../ai/provider.py), [`backend/main.py`](../backend/main.py), [`frontend/app.py`](../frontend/app.py), [`mcp_client/client.py`](../mcp_client/client.py) |
| Flujo completo de pagos en modo prueba (Stripe Checkout + Sandbox + Webhook) | Implementado y probado | [`payments/stripe_service.py`](../payments/stripe_service.py), [`payments/webhook.py`](../payments/webhook.py), [`docs/payments.md`](payments.md) |
| Seguridad básica (JWT, hash de contraseñas, control por roles y aislamiento de datos) | Implementado y probado | [`backend/auth/router.py`](../backend/auth/router.py), [`backend/auth/security.py`](../backend/auth/security.py), [`backend/services/authorization.py`](../backend/services/authorization.py) |
| Pruebas automatizadas y evidencia reproducible | Implementado | [`tests/test_avance3.py`](../tests/test_avance3.py), [`tests/test_health.py`](../tests/test_health.py), [`scripts/test_mcp_tools.py`](../scripts/test_mcp_tools.py), [`docs/testing-and-evidence.md`](testing-and-evidence.md) |
| Documentación técnica y guía de demostración | Actualizado | [`README.md`](../README.md), [`docs/Avance 3.md`](Avance%203.md), [`docs/architecture.md`](architecture.md), [`docs/team-work.md`](team-work.md) |

---

## 3. Arquitectura desplegada y ajustes para nube (Render)

Para operar en entorno desplegado en Render (Linux) conectando la interfaz web, la API, MCP, las dos bases de datos en la nube y Stripe en modo prueba, se realizaron los siguientes ajustes en el código:

* **Compatibilidad de dependencias en Linux ([`requirements.txt`](../requirements.txt)):** se excluyó `pywin32` en entornos Linux para evitar fallos de compilación/instalación durante el build en Render.
* **Conexión segura TLS a MongoDB Atlas ([`database/mongodb/db.py`](../database/mongodb/db.py)):** se configuró `certifi` y TLS en `MongoClient` para asegurar certificados válidos desde los contenedores de Render hacia MongoDB (`eventia_management`).
* **Conexión a PostgreSQL ([`database/postgres/db.py`](../database/postgres/db.py) y [`backend/database.py`](../backend/database.py)):** gestión de sesiones y esquema (`roles`, `users`, `subscriptions`) para identidad, roles y suscripciones en `eventia_users`.
* **Tolerancia a latencia en arranque frío ([`frontend/app.py`](../frontend/app.py)):** se incrementaron los timeouts de peticiones HTTP desde Streamlit hacia el backend en Render para soportar el tiempo de activación del servicio.

---

## 4. Herramientas MCP y chatbot con contexto real autorizado

### 4.1 Las 6 herramientas MCP
Expuestas en [`mcp_server/server.py`](../mcp_server/server.py), invocadas mediante [`mcp_client/client.py`](../mcp_client/client.py) y documentadas en [`docs/mcp-tools.md`](mcp-tools.md):

| Herramienta MCP | Función | Fuente de datos y control |
|---|---|---|
| `get_packages` | Consulta paquetes disponibles, precios y servicios incluidos | MongoDB (`packages`) — acceso autenticado |
| `check_availability` | Verifica disponibilidad de espacios y horarios en una fecha | MongoDB (`events` y `reservations`) — acceso autenticado |
| `create_quotation` | Calcula y registra cotizaciones según servicios y cantidades | MongoDB (`quotations` y `services`) — asociado al usuario |
| `get_reservations` | Lista reservaciones filtradas según identidad y rol del usuario | PostgreSQL + MongoDB (`reservations`) — filtrado por usuario/rol |
| `create_reservation` | Registra una nueva reservación tras validar disponibilidad y permisos | PostgreSQL + MongoDB (`reservations`) — validación en backend |
| `get_event_details` | Obtiene el detalle completo de un evento autorizado | PostgreSQL + MongoDB (`events`) — validación de propiedad/rol |

### 4.2 Flujo del chatbot con contexto autorizado
1. El usuario inicia sesión en [`frontend/app.py`](../frontend/app.py) y obtiene su token JWT desde [`backend/auth/router.py`](../backend/auth/router.py).
2. Cada mensaje enviado al endpoint de chat en [`backend/main.py`](../backend/main.py) valida la sesión y el rol mediante [`backend/services/authorization.py`](../backend/services/authorization.py).
3. El proveedor de IA ([`ai/provider.py`](../ai/provider.py)) interpreta la intención del usuario y solicita las herramientas MCP correspondientes a través de [`mcp_client/client.py`](../mcp_client/client.py).
4. El backend inyecta el contexto real del usuario autenticado (`user_id`, rol y estado de suscripción) para que las herramientas consulten o modifiquen únicamente información autorizada y guarden el historial en MongoDB (`chat_history`).

---

## 5. Flujo completo de pagos en modo prueba (Stripe)

Implementado en [`payments/stripe_service.py`](../payments/stripe_service.py) y [`payments/webhook.py`](../payments/webhook.py) (detalle técnico en [`docs/payments.md`](payments.md)):

1. **Creación de sesión de pago (`POST /payments/create-checkout-session`):** genera una sesión de Stripe Checkout en modo prueba (`sk_test_`) vinculada al usuario autenticado.
2. **Confirmación en entorno sandbox (`POST /payments/sandbox/confirm`):** permite simular y verificar la activación de la suscripción Premium en pruebas controladas.
3. **Procesamiento de webhook (`POST /payments/stripe/webhook`):** valida la firma del evento recibido desde Stripe (`STRIPE_WEBHOOK_SECRET`) y actualiza el estado de la suscripción en PostgreSQL (`subscriptions`), reflejando el cambio en la sesión del usuario dentro de Streamlit.

---

## 6. Seguridad básica implementada

* **Autenticación con JWT:** emisión y validación de tokens firmados en [`backend/auth/security.py`](../backend/auth/security.py) para proteger rutas privadas (`/auth/me`, chat, herramientas MCP y pagos).
* **Protección de contraseñas:** almacenamiento mediante hash seguro (nunca en texto plano).
* **Autorización en servidor por roles (`client`, `staff`, `admin`):** validada en [`backend/services/authorization.py`](../backend/services/authorization.py); ni el frontend ni el modelo de IA pueden saltarse las restricciones de rol ni consultar registros de otros usuarios.
* **Protección de credenciales:** todas las claves (`POSTGRES_URL`, `MONGODB_URL`, `JWT_SECRET`, llaves de IA y Stripe) se cargan por variables de entorno (`.env` en local o Environment Variables en Render) y están excluidas del repositorio mediante [`.gitignore`](../.gitignore).

---

## 7. Cómo revisar y reproducir las pruebas

### Opción A: Revisión directa en despliegue (Render)
1. Abre la URL del Frontend en Streamlit indicada en [`README.md`](../README.md) y verifica en la barra lateral el estado **API conectada**.
2. Registra un usuario nuevo desde la pestaña **Registrarse** (o inicia sesión con una cuenta existente).
3. En el **Asistente Inteligente de Eventos**, prueba consultas reales:
   * `"Muéstrame los paquetes disponibles"` (`get_packages`)
   * `"Revisa disponibilidad para 120 personas el 2026-12-20"` (`check_availability`)
   * `"Crea una cotización para 100 invitados"` (`create_quotation`)
   * `"Consulta mis reservaciones"` (`get_reservations`)
   * `"Crea una reservación para el 2026-12-20"` (`create_reservation`)
   * `"Dame los detalles del evento"` (`get_event_details`)
4. Verifica la sección de **Suscripción y Pagos (Sandbox)** para probar la actualización de plan a Premium y comprobar el reflejo en la cuenta.
5. Opcionalmente, inspecciona los endpoints documentados en `<URL_BACKEND_RENDER>/docs`.

### Opción B: Ejecución local y pruebas automatizadas (Windows / PowerShell)
1. **Clonar e instalar dependencias:**
   ```powershell
   git clone [https://github.com/luzaraujoaguilar32-creator/Eventia.git](https://github.com/luzaraujoaguilar32-creator/Eventia.git)
   cd Eventia
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   Copy-Item .env.example .env
   ```
2. **Ejecutar pruebas automatizadas del Avance 3 y salud del sistema:**
   ```powershell
   pytest
   ```
   Ejecuta [`tests/test_health.py`](../tests/test_health.py) y [`tests/test_avance3.py`](../tests/test_avance3.py).
3. **Ejecutar prueba directa de las herramientas MCP:**
   ```powershell
   python scripts/test_mcp_tools.py
   ```

---

## 8. Guion sugerido para presentación y demostración

1. **Problema y arquitectura (1 min):** explicar el objetivo de Eventia y la separación entre PostgreSQL (`eventia_users`), MongoDB (`eventia_management`), FastAPI, Streamlit, MCP y Stripe ([`docs/architecture.md`](architecture.md)).
2. **Despliegue en vivo y autenticación (1.5 min):** mostrar la app desplegada en Render, registro/inicio de sesión con JWT y validación de rol.
3. **Demostración del chatbot con herramientas MCP (2.5 min):** ejecutar consultas en lenguaje natural que disparen las 6 herramientas MCP sobre datos reales y demostrar que cada usuario solo accede a sus propios datos autorizados.
4. **Flujo de suscripción con Stripe Sandbox (1.5 min):** iniciar flujo de pago de prueba, confirmar webhook/estado en PostgreSQL y mostrar la actualización del plan en la interfaz.
5. **Pruebas y cierre (1 min):** mostrar la ejecución de [`tests/test_avance3.py`](../tests/test_avance3.py) y [`scripts/test_mcp_tools.py`](../scripts/test_mcp_tools.py), destacando el avance respecto a las entregas previas.

---

## 9. Bitácora de evolución (Avance 2 → Avance 3)

| Hito / Commit | Qué se hizo | Evidencia / Archivos |
|---|---|---|
| Avance 2 | Base funcional de autenticación, PostgreSQL, MongoDB, estructura MCP, chat inicial y documentación | [`docs/Avance 2.md`](Avance%202.md) |
| Flujo completo Avance 3 | Implementación de roles completos, integración de las 6 herramientas MCP con contexto autorizado, pagos sandbox y pruebas | [`ai/provider.py`](../ai/provider.py), [`backend/`](../backend), [`mcp_client/client.py`](../mcp_client/client.py), [`payments/`](../payments), [`tests/test_avance3.py`](../tests/test_avance3.py) |
| Preparación para Render | Exclusión de `pywin32` en Linux, configuración TLS/`certifi` en MongoDB y ampliación de timeouts HTTP en Streamlit | [`requirements.txt`](../requirements.txt), [`database/mongodb/db.py`](../database/mongodb/db.py), [`frontend/app.py`](../frontend/app.py) |
| Despliegue y documentación final | Actualización de enlaces de Render en `README.md`, guía de seguridad/pruebas y documento de Avance 3 | [`README.md`](../README.md), [`docs/Avance 3.md`](Avance%203.md), [`docs/testing-and-evidence.md`](testing-and-evidence.md) |
