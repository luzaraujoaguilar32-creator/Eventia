# Eventia: Entrega Final (70 %)
**Materia:** Programación Lógica y Funcional, Tema 4  
**Grupo / Equipo:** PLYF  
**Docente:** Alvarez Aspeitia Mauricio Alberto  
**Integrantes:** Luz Karina Araujo Aguilar (22480994) y Carlos Emanuel Lopez Villanueva (22480943)  
**Fecha de entrega:** miércoles 9 de diciembre de 2026  
**Repositorio:** https://github.com/luzaraujoaguilar32-creator/Eventia

Este documento presenta la **Entrega Final (70 %)** del proyecto **Eventia**, consolidando la aplicación web desplegada en producción y funcional, la integración central mediante MCP, el chatbot con contexto real autorizado por usuario, rol y plan (`free` / `premium`), la administración de roles, las dos bases de datos (`PostgreSQL` y `MongoDB`), el flujo completo de suscripciones en modo prueba (`sandbox` / Stripe) junto con la configuración requerida para operar con el proveedor real, las medidas de seguridad básica, las pruebas automatizadas con `pytest` y las capturas de funcionamiento. Los documentos de etapas previas se conservan en `PROPUESTA EVENTIA PROYECTO INTEGRADOR-AVANCE 1.pdf`, [`docs/Avance 2.md`](Avance%202.md) y [`docs/Avance 3.md`](Avance%203.md).



## 1. Enlaces de producción y repositorio

- **Repositorio GitHub:** https://github.com/luzaraujoaguilar32-creator/Eventia
- **Aplicación Web en Producción (Frontend Streamlit):** https://eventia-frontend-5jhb.onrender.com
- **API Backend en Producción (FastAPI):** https://eventia-jgy3.onrender.com
- **Documentación Interactiva (Swagger UI):** https://eventia-jgy3.onrender.com/docs
- **Documentación general:** [`README.md`](../README.md)



## 2. Checklist de requisitos obligatorios (Unidad 4 — Entrega Final 70 %)

| # | Requisito obligatorio | Estado | Evidencia / Ubicación en el repo |
|---|---|---|---|
| 1 | Repositorio GitHub con código, historial de avances y acceso para revisión | Cumplido | Repositorio `Eventia`, [`README.md`](../README.md), [`docs/Avance 2.md`](Avance%202.md), [`docs/Avance 3.md`](Avance%203.md) |
| 2 | Aplicación web funcional con URL de producción disponible | Desplegado y activo | [`frontend/app.py`](../frontend/app.py), [`backend/main.py`](../backend/main.py) |
| 3 | Al menos dos bases de datos conectadas, documentadas y relacionadas | Implementado | [`database/postgres/schema.sql`](../database/postgres/schema.sql), [`database/postgres/db.py`](../database/postgres/db.py), [`database/mongodb/db.py`](../database/mongodb/db.py), [`backend/database.py`](../backend/database.py) |
| 4 | Chatbot / IA como interfaz principal con datos reales autorizados | Implementado | [`frontend/app.py`](../frontend/app.py), [`backend/main.py`](../backend/main.py), [`ai/provider.py`](../ai/provider.py) |
| 5 | Servidor y cliente MCP como integración central con al menos 6 herramientas | Implementado (6 herramientas) | [`mcp_server/server.py`](../mcp_server/server.py), [`mcp_client/client.py`](../mcp_client/client.py), [`docs/mcp-tools.md`](mcp-tools.md), [`scripts/test_mcp_tools.py`](../scripts/test_mcp_tools.py) |
| 6 | Autenticación, administración de roles y autorización en servidor | Implementado | [`backend/auth/router.py`](../backend/auth/router.py), [`backend/auth/security.py`](../backend/auth/security.py), [`backend/services/authorization.py`](../backend/services/authorization.py) |
| 7 | Sistema de pago/suscripción en modo prueba y configuración para proveedor real | Implementado en sandbox + guía real | [`payments/stripe_service.py`](../payments/stripe_service.py), [`payments/webhook.py`](../payments/webhook.py), [`docs/payments.md`](payments.md) |
| 8 | Despliegue en producción justificado y accesible | Desplegado en Render | [`README.md`](../README.md), [`requirements.txt`](../requirements.txt), [`docs/architecture.md`](architecture.md) |
| 9 | README y documentación completa (arquitectura, bases, variables, despliegue, MCP, roles, pagos, pruebas, limitaciones, enlaces) | Actualizado | [`README.md`](../README.md), [`docs/architecture.md`](architecture.md), [`docs/team-work.md`](team-work.md), [`docs/testing-and-evidence.md`](testing-and-evidence.md) |
| 10 | Seguridad básica (validación, roles, HTTPS, manejo de errores, secretos en `.env`, mínimos privilegios MCP) | Implementado | [`backend/auth/security.py`](../backend/auth/security.py), [`backend/services/authorization.py`](../backend/services/authorization.py), [`.env.example`](../.env.example), [`.gitignore`](../.gitignore) |
| 11 | Pruebas de flujos principales y casos de error + evidencia reproducible | Implementado | [`tests/test_avance3.py`](../tests/test_avance3.py), [`tests/test_health.py`](../tests/test_health.py), [`scripts/seed_data.py`](../scripts/seed_data.py) |



## 3. Arquitectura en producción y dos bases de datos

### 3.1 Diagrama de arquitectura
```text
[Usuario (Navegador / HTTPS)]
         │
         ▼
[Frontend Streamlit — Render] ──(JWT + REST JSON)──► [Backend FastAPI — Render]
                                                               │
                        ┌──────────────────────────────────────┼──────────────────────────────────────┐
                        ▼                                      ▼                                      ▼
            [MCP Client / MCP Server]              [PostgreSQL (eventia_users)]        [Stripe (Sandbox / Webhook)]
                        │                          (roles, users, subscriptions)                   │
                        ▼                                      │                                      │
          [MongoDB (eventia_management)] ◄──── vinculación por user_id autenticado ◄─────────────────┘
   (events, reservations, packages, services,
         quotations, chat_history)
```

### 3.2 Justificación del despliegue en producción (Render)
Se desplegaron en **Render** tanto el frontend en Streamlit (`https://eventia-frontend-5jhb.onrender.com`) como el backend en FastAPI (`https://eventia-jgy3.onrender.com`) porque brindan despliegue continuo desde GitHub, HTTPS administrado, variables de entorno aisladas del código fuente y acceso directo a Swagger UI (`/docs`). Para operar de forma estable en Render se incorporaron:
- Dependencias compatibles con Linux en [`requirements.txt`](../requirements.txt).
- Conexión TLS con `certifi` y tiempos de espera en [`database/mongodb/db.py`](../database/mongodb/db.py).
- Tiempos de espera configurados para arranque en frío en [`frontend/app.py`](../frontend/app.py) (`60s` para autenticación, suscripciones y salud; `90s` para `/chat/message`).

### 3.3 Dos bases de datos: propósito, estructura, relación y acceso
1. **PostgreSQL (`eventia_users` — [`database/postgres/schema.sql`](../database/postgres/schema.sql), [`database/postgres/db.py`](../database/postgres/db.py)):**
   - **Propósito:** almacenar usuarios, roles (`client`, `staff`, `admin`) y suscripciones.
   - **Estructura y acceso:** tablas `roles`, `users` y `subscriptions`, consultadas y actualizadas mediante SQLAlchemy (`SessionLocal`) desde autenticación, gestión de roles y pagos.
2. **MongoDB (`eventia_management` — [`database/mongodb/db.py`](../database/mongodb/db.py), [`database/mongodb/README.md`](../database/mongodb/README.md)):**
   - **Propósito:** administrar catálogo de paquetes y servicios, salones, disponibilidad/eventos, cotizaciones, reservaciones y el historial de chat.
   - **Estructura y acceso:** colecciones `events`, `reservations`, `packages`, `services`, `quotations` y `chat_history` (con índices como `user_id` y `event_date`), accedidas mediante `pymongo` (`mongo_db`) desde el backend y el servidor MCP.
3. **Relación entre ambas bases:** PostgreSQL concentra la identidad, el rol y el estado de suscripción (`_get_user_plan` verifica primero PostgreSQL y respalda en MongoDB), mientras MongoDB asocia cada cotización, reservación y mensaje de chat con el `user_id` autenticado.



## 4. Chatbot como interfaz principal y 6 herramientas MCP

La interfaz en [`frontend/app.py`](../frontend/app.py) envía los mensajes a `POST /chat/message` ([`backend/main.py`](../backend/main.py)). El backend obtiene `user_id`, `user_role` y `user_plan` (`_get_user_plan`), ejecuta `run_mcp_flow_for_message` en [`mcp_client/client.py`](../mcp_client/client.py) sobre las herramientas de [`mcp_server/server.py`](../mcp_server/server.py), genera la respuesta mediante `AIProvider.answer` en [`ai/provider.py`](../ai/provider.py) (con respaldo `_fallback_response` si no hay clave de LLM o ocurre un error de red) y guarda la interacción en `chat_history`.

| # | Herramienta MCP | Entradas principales | Salida / Efecto | Permisos, plan y origen de datos |
|---|---|---|---|---|
| 1 | `get_packages` | Sin parámetros obligatorios (`{}`) | `spaces`, `items` (paquetes) y `additional_services` | Sesión válida; lee `packages` y `services` en MongoDB junto con salones (`Salón Principal`, `Salón Jardín`, `Salón Ejecutivo`) |
| 2 | `check_availability` | `event_date` (`YYYY-MM-DD`, numérica o en español) y `space_id` opcional | `available`, `available_spaces` (con horario) y `occupied_events` | Sesión válida; consulta `events` en MongoDB y calcula salones libres vs. ocupados |
| 3 | `create_quotation` | `items`, `user_id`, `event_date`, `save_quotation`, `detailed` | `total`, `breakdown` (si `detailed`) y `saved` | Guarda en `quotations` cuando `save_quotation=True` (plan Premium); en plan Gratis entrega estimación básica |
| 4 | `get_reservations` | `user_id` (`""` para `staff`/`admin`; `user_id` del token para `client`) | Lista `items` de reservaciones | Aislamiento por rol: `client` solo ve sus reservaciones; `staff`/`admin` consultan reservaciones globales |
| 5 | `create_reservation` | `event_date`, `space_id`, `details` (`user_id`, `client_name`, `package`, `items`, `event_name`) | `reservation_id`, `breakdown`, `total`, `has_custom_name`, `requires_event_name` | Requiere plan Premium o rol `staff`/`admin` en el chat; exige fecha (`needs_date`) y solicita nombre del evento si falta |
| 6 | `get_event_details` | `event_name` | `status` (`ok`/`not_found`) y `event` | Busca por coincidencia normalizada sin acentos en `events` y `reservations` en MongoDB |



## 5. Autenticación, roles, planes y seguridad básica

- **Autenticación y administración de roles ([`backend/auth/router.py`](../backend/auth/router.py), [`backend/auth/security.py`](../backend/auth/security.py)):**
  - Endpoints `/auth/register`, `/auth/login` y `/auth/me` con contraseñas hasheadas y tokens JWT.
  - Endpoints administrativos `GET /auth/users` y `POST /auth/users/role` protegidos con `require_roles(current_user, {"admin"})` y `UpdateRoleRequest`, que validan el rol (`client`, `staff`, `admin`) y el ID de usuario (UUID o entero) en PostgreSQL y exponen la pestaña `Admin Roles` en [`frontend/app.py`](../frontend/app.py).
- **Autorización y reglas por plan/rol ([`backend/services/authorization.py`](../backend/services/authorization.py), `backend/main.py`, [`mcp_client/client.py`](../mcp_client/client.py)):**
  - `_get_user_plan` otorga acceso `premium` a `staff`/`admin` y consulta el estado de suscripción del usuario en PostgreSQL/MongoDB.
  - En el chat, funciones como crear reservaciones (`create_reservation`), comparar paquetes (`compare_packages`) y recomendaciones personalizadas (`recommend_event`) están restringidas a plan Premium / `staff` / `admin` (`plan_restriction` / `premium_required`).
  - `get_reservations` filtra por `user_id` para `client`, y `POST /payments/sandbox/confirm` exige sesión válida y `ensure_owner_or_staff`.
- **Seguridad básica:** validación de entradas con Pydantic, códigos de error HTTP (`400`, `401`, `403`, `404`), HTTPS en producción y secretos gestionados por variables de entorno ([`.gitignore`](../.gitignore), [`.env.example`](../.env.example)).



## 6. Flujo de pagos en modo prueba y configuración del proveedor real

El módulo de suscripciones opera con **Stripe** en [`payments/stripe_service.py`](../payments/stripe_service.py) y [`payments/webhook.py`](../payments/webhook.py) (ver [`docs/payments.md`](payments.md)):

1. **Sesión en modo prueba (`POST /payments/create-checkout-session`):** crea una sesión de prueba (`sk_test_`) vinculada al usuario autenticado.
2. **Confirmación en modo sandbox (`POST /payments/sandbox/confirm`):** exige autenticación JWT y `ensure_owner_or_staff`, guarda el registro y sincroniza la suscripción activa (`plan = "premium_monthly"`, `status = "active"`) en MongoDB y PostgreSQL (`_record_subscription_in_sql` con soporte UUID/entero).
3. **Cancelación (`POST /payments/cancel-subscription`):** cancela la suscripción activa del usuario autenticado y devuelve su plan a `free` (`status = "canceled"`).
4. **Webhook (`POST /payments/stripe/webhook`):** verifica la firma con `STRIPE_WEBHOOK_SECRET` cuando está configurado (exigiendo `stripe-signature` si existe secreto real) y actualiza el estado ante eventos como `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated` o `customer.subscription.deleted`.

### Configuración para pasar a operación real (proveedor real en producción)
- **Cuenta verificada y llaves productivas:** completar la verificación de comercio en Stripe y sustituir en Render las llaves de prueba (`sk_test_`) por las productivas (`sk_live_`), junto con `STRIPE_PRICE_ID_PREMIUM` del plan real.
- **Webhook en modo real:** configurar el endpoint `https://eventia-jgy3.onrender.com/payments/stripe/webhook` en Stripe (modo *Live*) para los eventos de checkout y suscripción, y establecer el `STRIPE_WEBHOOK_SECRET` de producción.
- **Sincronización completa en cancelaciones y fallos:** asegurar que tanto las cancelaciones (`customer.subscription.deleted` / `/payments/cancel-subscription`) como los eventos de fallo de cobro actualicen de forma consistente el estado de suscripción en PostgreSQL y MongoDB.



## 7. Variables de entorno, ejecución, pruebas y demostración

### 7.1 Variables de entorno (sin valores secretos)
Definir en `.env` (local) o en Render (producción), sin subir secretos al repositorio:
- `APP_ENV`, `FRONTEND_URL`
- Conexión a PostgreSQL (`eventia_users`)
- `MONGODB_URL`, `MONGODB_DATABASE` (`eventia_management`)
- Secreto y parámetros JWT
- Credenciales del proveedor de IA (opcionales; si no se configuran, se usa el respaldo integrado)
- `STRIPE_SECRET_KEY`, `STRIPE_PRICE_ID_PREMIUM`, `STRIPE_WEBHOOK_SECRET`

### 7.2 Instalación y ejecución local
```powershell
git clone [https://github.com/luzaraujoaguilar32-creator/Eventia.git](https://github.com/luzaraujoaguilar32-creator/Eventia.git)
cd Eventia
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn backend.main:app --reload
```
En otra terminal (con el entorno virtual activo):
```powershell
streamlit run frontend/app.py
```

### 7.3 Pruebas automatizadas y casos de error
Con [`tests/test_avance3.py`](../tests/test_avance3.py), [`tests/test_health.py`](../tests/test_health.py) y [`scripts/test_mcp_tools.py`](../scripts/test_mcp_tools.py) se comprueban:
- Salud del backend (`GET /health` → `200` con `status == "ok"`).
- Ejecución de herramientas MCP (`get_packages`, `get_reservations`, etc.) aplicando contexto de usuario, rol y plan.
- Casos de error: rechazo de `POST /payments/sandbox/confirm` sin token (`401`/`403`), rechazo de roles inválidos o usuarios inexistentes en `POST /auth/users/role` (`400`/`404`) y restricción de funciones exclusivas de plan Premium en el chat.

```powershell
pytest -v
python scripts/test_mcp_tools.py
```

### 7.4 Guion para demostración y revisión
1. Mostrar el repositorio, los enlaces en producción en Render (`https://eventia-frontend-5jhb.onrender.com`, `https://eventia-jgy3.onrender.com` y `/docs`) y la arquitectura con PostgreSQL y MongoDB.
2. Iniciar sesión con usuarios de distintos roles (`client`, `staff`, `admin`) y mostrar la gestión de roles (`Admin Roles`) y el aislamiento de datos.
3. Probar el chatbot en Streamlit con las 6 herramientas MCP (`get_packages`, `check_availability`, `create_quotation`, `create_reservation`, `get_reservations`, `get_event_details`), incluyendo fechas en español, asignación de nombre de evento y diferencias entre planes `free` y `premium`.
4. Demostrar el flujo de suscripción en modo prueba (`sandbox`) y cancelación, explicando cómo se configura el proveedor real.
5. Ejecutar `pytest -v` y revisar las limitaciones actuales.



## 8. Cambios respecto al avance anterior y limitaciones

### 8.1 Cambios del Avance final respecto al Avance 3 (`8 archivos modificados`, `956+` / `191-`)
| Archivo / Módulo | Cambios principales registrados en el diff |
|---|---|
| [`backend/auth/router.py`](../backend/auth/router.py) | Se añadieron `UpdateRoleRequest`, `GET /auth/users` y `POST /auth/users/role` con `require_roles(current_user, {"admin"})` y validación de roles (`client`, `staff`, `admin`) e IDs (UUID o entero). |
| [`backend/main.py`](../backend/main.py) | Se incorporó `_get_user_plan` para determinar el plan efectivo (`free` o `premium`) desde el rol o las tablas/colecciones de suscripciones y pasarlo a `run_mcp_flow_for_message` y `ai_provider.answer`. |
| [`mcp_client/client.py`](../mcp_client/client.py) | Se añadieron parsers de fechas en español (`_MONTHS_ES`) y años de 2 dígitos, extracción de ítems (`_extract_selected_items`), reglas de plan Premium (`plan_restriction`), soporte de `needs_date`, respuesta directa para nombre de evento (`allow_direct_reply`), `compare_packages`, `recommend_event` y `ai_assistant`. |
| [`mcp_server/server.py`](../mcp_server/server.py) | Se agregaron `DEFAULT_SPACES`, `_calculate_items_breakdown`, `available_spaces` en `check_availability`, opciones `save_quotation` y `detailed` en `create_quotation`, `requires_event_name` y desglose en `create_reservation`, `has_pending_nameless_reservation` y búsqueda normalizada sin acentos en `get_event_details`. |
| [`ai/provider.py`](../ai/provider.py) | Se adaptaron `_fallback_response` y `answer` según `user_plan` (`free` vs `premium`) y se agregaron formatos específicos para `plan_restriction`, `compare_packages`, `recommend_event`, `ai_assistant`, `check_availability` y `create_reservation`. |
| [`frontend/app.py`](../frontend/app.py) | Se agregaron borradores de chat (`chat_draft` / `pending_draft`), límite visual de historial en plan Gratis, botón de cancelar suscripción (`POST /payments/cancel-subscription`) y la pestaña `Admin Roles` para usuarios `admin`. |
| [`payments/stripe_service.py`](../payments/stripe_service.py) y [`payments/webhook.py`](../payments/webhook.py) | Se homologó la zona horaria `UTC-6`, se añadió `_parse_pg_user_id` en `_record_subscription_in_sql`, se creó `POST /payments/cancel-subscription`, se exigió firma cuando hay `STRIPE_WEBHOOK_SECRET` real y se manejó `customer.subscription.deleted`. |

### 8.2 Limitaciones actuales del sistema
- **Arranque en frío en plan gratuito de Render:** tras periodos de inactividad, la primera petición al frontend o al backend puede tardar varios segundos en levantar el contenedor, lo que motiva los timeouts ampliados (`60s` y `90s`) en el cliente.
- **Sincronización en cancelaciones por SQL:** `POST /payments/cancel-subscription` actualiza el estado en MongoDB (`_record_subscription_in_mongo`); para dejarlo unificado en ambos motores cuando se cancela fuera del flujo de confirmación SQL, conviene invocar también `_record_subscription_in_sql(..., status="canceled")`.
- **Simulación de pagos en entorno de prueba:** los cobros se validan en modo `sandbox` sin cargos reales ni verificación comercial en vivo, requiriendo los ajustes descritos en la Sección 6 para producción.



## 9. Capturas de funcionamiento
