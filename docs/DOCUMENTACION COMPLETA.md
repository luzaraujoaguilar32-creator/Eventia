# Documentación Técnica y Arquitectura del Proyecto Integrador — Eventia
**Asignatura:** Programación Lógica y Funcional — Unidad 4  
**Proyecto:** Eventia (Plataforma inteligente de gestión y cotización de eventos con IA y MCP)  
**Docente:** Alvarez Aspeitia Mauricio Alberto  
**Integrantes (Equipo PLYF):** Luz Karina Araujo Aguilar (22480994) y Carlos Emanuel Lopez Villanueva (22480943)  
**Fecha de entrega:** 9 de diciembre de 2026  

---

## Índice de consulta rápida
1. [Enlaces del proyecto y vista general](#1-enlaces-del-proyecto-y-vista-general)
2. [11 requisitos obligatorios](#2-trazabilidad-de-los-11-requisitos-obligatorios)
3. [Arquitectura del sistema y despliegue en producción](#3-arquitectura-del-sistema-y-despliegue-en-producción)
4. [Bases de datos: propósito, estructura, relación y acceso](#4-bases-de-datos-propósito-estructura-relación-y-acceso)
5. [Interfaz conversacional (IA) y servidor/cliente MCP](#5-interfaz-conversacional-ia-y-servidorcliente-mcp)
6. [Autenticación, roles, planes y control de acceso](#6-autenticación-roles-planes-y-control-de-acceso)
7. [Sistema de suscripciones y pagos (Sandbox y operación real)](#7-sistema-de-suscripciones-y-pagos-sandbox-y-operación-real)
8. [Seguridad básica y manejo de errores](#8-seguridad-básica-y-manejo-de-errores)
9. [Entorno, ejecución, pruebas, cambios y limitaciones](#9-entorno-ejecución-pruebas-cambios-y-limitaciones)
10. [Evidencia visual de funcionamiento (11 capturas)](#10-evidencia-visual-de-funcionamiento-11-capturas)



## 1. Enlaces del proyecto y vista general

**Eventia** es una aplicación web tipo SaaS orientada a la consulta de salones, paquetes y servicios adicionales, verificación de disponibilidad, cálculo y guardado de cotizaciones, registro y seguimiento de reservaciones, administración de roles y gestión de suscripciones. La interfaz principal es un **chatbot con Inteligencia Artificial** articulado mediante el **Protocolo de Contexto de Modelo (MCP)** sobre datos reales y reglas de autorización en servidor.

- **Repositorio GitHub:** https://github.com/luzaraujoaguilar32-creator/Eventia
- **Vista web en producción (Frontend Streamlit):** https://eventia-frontend-5jhb.onrender.com
- **API Backend en producción (FastAPI):** https://eventia-jgy3.onrender.com
- **Documentación interactiva de la API (Swagger UI):** https://eventia-jgy3.onrender.com/docs
- **PostgreSQL ([schema.sql](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/schema.sql) / [db.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py)):** https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/schema.sql y https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py
- **MongoDB ([database/mongodb/db.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py)):** https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py



## 2. Trazabilidad de los 11 requisitos obligatorios

| # | Requisito obligatorio (Unidad 4) | Archivos clave en el repositorio | Endpoints / Funciones / Módulos principales |
|---|---|---|---|
| 1 | Repositorio GitHub del equipo con código, historial de avances y acceso para revisión | [README.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/README.md), [docs/Avance 2.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/Avance%202.md), [docs/Avance 3.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/Avance%203.md), [docs/Entrega Final.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/Entrega%20Final.md), [docs/documentacion-proyecto-integrador.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/documentacion-proyecto-integrador.md) | Repositorio `Eventia` con historial de versiones y documentación por etapa |
| 2 | Aplicación web funcional con URL de producción disponible | [frontend/app.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/frontend/app.py), [backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py) | `https://eventia-frontend-5jhb.onrender.com` y `https://eventia-jgy3.onrender.com` |
| 3 | Al menos dos bases de datos conectadas, documentadas y relacionadas | [database/postgres/schema.sql](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/schema.sql), [database/postgres/db.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py), [database/mongodb/db.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py), [backend/database.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/database/py) | [PostgreSQL (`eventia_users`)](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py) + [MongoDB (`eventia_management`)](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py) vinculados por `user_id` |
| 4 | Chatbot / IA como interfaz principal con datos reales autorizados | [frontend/app.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/frontend/app.py), [backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py), [ai/provider.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/ai/provider.py) | `POST /chat/message`, `AIProvider.answer()`, `_fallback_response()` |
| 5 | Servidor y cliente MCP como integración central con al menos 6 herramientas | [mcp_server/server.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_server/server.py), [mcp_client/client.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_client/client.py), [docs/mcp-tools.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/mcp-tools.md), [scripts/test_mcp_tools.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/scripts/test_mcp_tools.py) | 6 herramientas MCP + orquestación en `run_mcp_flow_for_message()` |
| 6 | Autenticación y roles con autorización en servidor | [backend/auth/router.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/router.py), [backend/auth/security.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/security.py), [backend/services/authorization.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/services/authorization.py) | `/auth/register`, `/auth/login`, `/auth/me`, `/auth/users`, `/auth/users/role` |
| 7 | Sistema de pago/suscripción en prueba + configuración para operación real | [payments/stripe_service.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/stripe_service.py), [payments/webhook.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/webhook.py), [docs/payments.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/payments.md) | `/payments/create-checkout-session`, `/payments/sandbox/confirm`, `/payments/cancel-subscription`, `/payments/stripe/webhook` |
| 8 | Despliegue en producción justificado y accesible | [README.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/README.md), [requirements.txt](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/requirements.txt), [backend/config.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/config.py), [docs/architecture.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/architecture.md) | Frontend y Backend desplegados en Render sobre HTTPS |
| 9 | README y documentación completa | [README.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/README.md), [docs/architecture.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/architecture.md), [docs/team-work.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/team-work.md), [docs/testing-and-evidence.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/testing-and-evidence.md) y este documento | Cobertura de arquitectura, bases, variables, despliegue, MCP, roles, pagos, pruebas y limitaciones |
| 10 | Seguridad básica y mínimos privilegios | [backend/auth/security.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/security.py), [backend/services/authorization.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/services/authorization.py), [.env.example](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/.env.example), [.gitignore](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/.gitignore) | Hashing de contraseñas, JWT, `require_roles()`, `ensure_owner_or_staff()`, secretos en `.env` |
| 11 | Pruebas de flujos principales y casos de error + evidencia reproducible | [tests/test_health.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/tests/test_health.py), [tests/test_avance3.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/tests/test_avance3.py), [scripts/test_mcp_tools.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/scripts/test_mcp_tools.py), [scripts/seed_data.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/scripts/seed_data.py) | `pytest -v`, `python scripts/test_mcp_tools.py` y 11 capturas de funcionamiento |



## 3. Arquitectura del sistema y despliegue en producción

### 3.1 Diagrama de arquitectura

```text
[Usuario (Navegador Web / HTTPS)]
               │
               ▼
[Frontend Streamlit (Render)] ───(JWT + REST JSON)───► [Backend FastAPI (Render)]
  • Barra lateral: Auth/JWT/Plan                          │
  • Pestaña 1: Asistente IA & MCP                         ├─► [MCP Client / MCP Server] ──► [MongoDB (eventia_management)]
  • Pestaña 2: Suscripción y Pagos (Sandbox)              │                                 (events, reservations, packages,
  • Pestaña 3: Admin Roles (solo admin)                   ├─► [PostgreSQL (eventia_users)]   services, quotations, chat_history)
                                                          │   (roles, users, subscriptions)
                                                          └─► [Stripe Sandbox / Webhook] ──► sincronización por user_id
```

### 3.2 Justificación de la infraestructura en producción
- **Backend en FastAPI ([backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py)) sobre Render (`https://eventia-jgy3.onrender.com`):** proporciona validación estricta de datos con Pydantic, inyección de dependencias para sesiones y autenticación, rutas asíncronas y documentación interactiva automática en `/docs`.
- **Frontend en Streamlit ([frontend/app.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/frontend/app.py)) sobre Render (`https://eventia-frontend-5jhb.onrender.com`):** permite presentar el chat conversacional, los accesos rápidos a herramientas MCP, el historial filtrado por plan, la gestión de suscripciones y el panel de administración de roles en una interfaz web ágil.
- **Elección de Render y ajustes operativos:** brinda despliegue continuo desde GitHub, certificados HTTPS gestionados y separación de secretos mediante variables de entorno. Para absorber arranques en frío en la nube y conexiones TLS estables, se configuró `certifi` en [MongoDB (`database/mongodb/db.py`)](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py) y tiempos de espera en [frontend/app.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/frontend/app.py) (`60s` para auth, suscripciones y salud; `90s` para `/chat/message`).



## 4. Bases de datos: propósito, estructura, relación y acceso

El proyecto opera con **dos bases de datos** ([PostgreSQL](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py) y [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py)) configuradas en [backend/database.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/database.py):

### 4.1 Base de datos relacional: PostgreSQL (`eventia_users`)
- **Enlaces en el repositorio:** [database/postgres/schema.sql](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/schema.sql), [database/postgres/db.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py), [backend/database.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/database.py).
- **Propósito:** administrar identidad de usuarios, asignación de roles y estado de suscripciones con integridad relacional.
- **Estructura principal:**
  - `roles`: catálogo de roles (`client`, `staff`, `admin`).
  - `users`: cuentas de usuario, contraseña hasheada y clave foránea a `roles`.
  - `subscriptions`: planes (`free` o `premium_monthly`), estados (`active`, `canceled`, etc.) e identificadores de suscripción/cliente asociados al usuario.
- **Acceso:** mediante SQLAlchemy (`SessionLocal` y `get_pg_session`) en [backend/auth/router.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/router.py), [backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py) (`_get_user_plan`) y [payments/webhook.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/webhook.py) (`_record_subscription_in_sql`).

### 4.2 Base de datos documental: MongoDB (`eventia_management`)
- **Enlaces en el repositorio:** [database/mongodb/db.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py), [database/mongodb/README.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/README.md), [mcp_server/server.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_server/server.py).
- **Propósito:** almacenar información operativa flexible de eventos, paquetes, servicios, disponibilidad, cotizaciones, reservaciones e historial conversacional.
- **Colecciones principales:**
  - `packages` y `services`: paquetes base y servicios adicionales con precios y descripciones.
  - `events` y `reservations`: eventos agendados por fecha y salón, junto con reservaciones, desgloses, montos y estados.
  - `quotations`: cotizaciones calculadas y guardadas por los usuarios.
  - `chat_history`: mensajes del usuario, herramientas MCP invocadas y respuestas generadas.
  - `subscriptions` y `payments`: registro documental de suscripciones y movimientos en modo prueba.
- **Acceso:** mediante `pymongo` (`mongo_db` y colecciones configuradas en [database/mongodb/db.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py) con TLS/`certifi`).

### 4.3 Relación entre ambas bases de datos
La vinculación entre [PostgreSQL (`eventia_users`)](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py) y [MongoDB (`eventia_management`)](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py) se realiza mediante el **`user_id`** del usuario autenticado:
1. [PostgreSQL](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/schema.sql) valida las credenciales en `/auth/login`, emite el JWT con `id` y `role`, y resuelve el plan en `_get_user_plan()` en [backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py) (con respaldo en [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py)).
2. Las colecciones operativas y de historial en [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py) (`quotations`, `reservations`, `chat_history`, `subscriptions`) asocian los registros al `user_id` verificado en servidor, respetando los permisos del rol y el plan activo.



## 5. Interfaz conversacional (IA) y servidor/cliente MCP

### 5.1 Flujo del chatbot con datos reales autorizados
1. En [frontend/app.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/frontend/app.py), la pestaña **Asistente IA & MCP** envía el mensaje del usuario a `POST /chat/message` ([backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py)) con el token JWT en `Authorization: Bearer <token>`.
2. [backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py) obtiene `user_role` y `user_plan` (`_get_user_plan`) e invoca `run_mcp_flow_for_message()` ([mcp_client/client.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_client/client.py)).
3. El cliente MCP ([mcp_client/client.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_client/client.py)) normaliza fechas (ISO `YYYY-MM-DD`, `DD/MM/YYYY`, años de 2 dígitos y fechas en español como `"15 de diciembre de 2026"`), valida permisos por rol/plan y llama a las herramientas del servidor `FastMCP("Eventia MCP")` ([mcp_server/server.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_server/server.py)).
4. `AIProvider.answer()` en [ai/provider.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/ai/provider.py) redacta la respuesta en español usando los resultados de las herramientas (o recurre a `_fallback_response()` en [ai/provider.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/ai/provider.py) si no hay clave de proveedor LLM configurada o falla la red) y el turno queda guardado en `chat_history` en [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py).

### 5.2 Las 6 herramientas MCP ([mcp_server/server.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_server/server.py))

| # | Herramienta | Entradas | Salida | Permisos, plan y manejo de errores |
|---|---|---|---|---|
| 1 | `get_packages` | `{}` (sin parámetros) | `status`, `spaces`, `items` (paquetes), `additional_services` | Requiere sesión JWT; lee `packages` y `services` en [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py) junto con los salones (`Salón Principal`, `Salón Jardín`, `Salón Ejecutivo`) |
| 2 | `check_availability` | `event_date` (`YYYY-MM-DD`), `start_time`, `end_time`, `space_id` | `available`, `available_spaces` (con horario), `occupied_events`, `message` | Requiere sesión JWT; consulta `events` en [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py) y separa espacios disponibles de ocupados en la fecha |
| 3 | `create_quotation` | `items` (`[{"name", "quantity"}]`), `user_id`, `event_date`, `save_quotation`, `detailed` | `status`, `total`, `breakdown`, `saved` | Calcula costos contra [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py); guarda en `quotations` y muestra desglose completo en plan Premium; en plan Gratis entrega estimación básica |
| 4 | `get_reservations` | `user_id` (`str`) | `status`, `items` (reservaciones) | Aislamiento por rol: `client` solo consulta sus propias reservas (`user_id`); `staff` y `admin` consultan todas (`""`) |
| 5 | `create_reservation` | `event_date`, `space_id`, `details` (`user_id`, `client_name`, `package`, `items`, `event_name`) | `reservation_id`, `breakdown`, `total`, `has_custom_name`, `requires_event_name`, `message` | Exige plan Premium o rol `staff`/`admin` en el chat (`plan_restriction`); pide fecha si falta (`needs_date`), guarda en `reservations`/`events` ([MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py)) y solicita nombre obligatorio del evento si no se proporcionó |
| 6 | `get_event_details` | `event_name` (`str`) | `status` (`ok` / `not_found`), `event` | Busca por coincidencia normalizada (sin acentos ni mayúsculas) en `events` y `reservations` en [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py); devuelve `not_found` si no existe |



## 6. Autenticación, roles, planes y control de acceso

- **Autenticación ([backend/auth/router.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/router.py), [backend/auth/security.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/security.py)):**
  - `POST /auth/register`: crea cuenta con contraseña hasheada y rol inicial `client` en [PostgreSQL](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py).
  - `POST /auth/login`: autentica al usuario y entrega el token JWT.
  - `GET /auth/me`: devuelve datos del usuario autenticado, rol y plan.
- **Administración de roles ([backend/auth/router.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/router.py), [frontend/app.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/frontend/app.py)):**
  - `GET /auth/users`: exclusivo para `admin` (`require_roles(current_user, {"admin"})`); devuelve usuarios de [PostgreSQL](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py) (`id`, `name`, `email`, `role`).
  - `POST /auth/users/role`: exclusivo para `admin`; valida que el rol sea `client`, `staff` o `admin` (`400` si es inválido), parsea `user_id` como UUID o entero (`400` si es inválido), verifica existencia (`404` si no existe) y actualiza `role_id` en [PostgreSQL](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py). En [frontend/app.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/frontend/app.py) se habilita la pestaña **Admin Roles** únicamente para `admin`.
- **Autorización y reglas por plan ([backend/services/authorization.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/services/authorization.py), [backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py), [mcp_client/client.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_client/client.py)):**
  - `require_roles` y `ensure_owner_or_staff` en [backend/services/authorization.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/services/authorization.py) imponen control de acceso en servidor.
  - `_get_user_plan` en [backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py) otorga acceso `premium` a `staff`/`admin` y consulta el estado de suscripción en [PostgreSQL](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py)/[MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py) (regresando a `"free"` si está `canceled` o `inactive`).
  - En el chat ([mcp_client/client.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_client/client.py)), reservar (`create_reservation`), comparar paquetes (`compare_packages`) y recibir recomendaciones personalizadas (`recommend_event`) están restringidos a plan Premium / `staff` / `admin` (`plan_restriction` / `premium_required`).



## 7. Sistema de suscripciones y pagos (Sandbox y operación real)

Implementado en [payments/stripe_service.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/stripe_service.py) y [payments/webhook.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/webhook.py) (ver [docs/payments.md](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/docs/payments.md)):

1. **Crear sesión de pago (`POST /payments/create-checkout-session`):** crea una sesión de prueba en Stripe (`sk_test_`) vinculada al `user_id` autenticado desde [payments/stripe_service.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/stripe_service.py).
2. **Confirmar en modo prueba (`POST /payments/sandbox/confirm`):** valida token JWT y `ensure_owner_or_staff`, registra el movimiento y activa `plan = "premium_monthly"`, `status = "active"` en [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py) y [PostgreSQL](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py) (`_record_subscription_in_sql` en [payments/webhook.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/webhook.py)).
3. **Cancelar suscripción (`POST /payments/cancel-subscription`):** cancela la suscripción activa del usuario y lo regresa a plan `free` (`status = "canceled"`).
4. **Webhook (`POST /payments/stripe/webhook`):** cuando hay `STRIPE_WEBHOOK_SECRET` real configurado, exige el encabezado `stripe-signature` y valida la firma con `stripe.Webhook.construct_event`; procesa `checkout.session.completed`, `customer.subscription.created`, `customer.subscription.updated` y `customer.subscription.deleted`.

### Configuración y requisitos para operación real
- **Cuenta verificada y llaves en vivo:** completar la verificación de cuenta en Stripe y reemplazar las llaves de prueba (`sk_test_`) por las llaves productivas (`sk_live_`) y el `STRIPE_PRICE_ID_PREMIUM` correspondiente en Render.
- **Webhook en modo *Live*:** registrar `https://eventia-jgy3.onrender.com/payments/stripe/webhook` en Stripe en modo productivo con los eventos de checkout y suscripción, y guardar el `STRIPE_WEBHOOK_SECRET` de producción en el backend.
- **Gestión de impagos y cancelaciones:** asegurar que los eventos de fallo de cobro (`invoice.payment_failed`) y cancelación (`customer.subscription.deleted`) actualicen el estado del plan en [PostgreSQL](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py) y [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py).



## 8. Seguridad básica y manejo de errores

- **Secretos protegidos:** `.env` está excluido en [.gitignore](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/.gitignore) y el repositorio solo documenta nombres de variables en [.env.example](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/.env.example) y en esta guía, sin contraseñas, llaves privadas ni tokens reales.
- **HTTPS y JWT:** el servicio en Render se sirve por HTTPS y los endpoints privados exigen token JWT válido (`get_current_user` en [backend/auth/security.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/security.py)).
- **Validación y códigos HTTP:** validación con Pydantic y respuestas explícitas de error (`400`, `401`, `403`, `404`).
- **Mínimos privilegios:** las consultas de reservaciones de un `client` se filtran por su propio `user_id`, las rutas administrativas exigen rol `admin` y las acciones sensibles en el chat verifican plan y rol.


## 9. Entorno, ejecución, pruebas, cambios y limitaciones

### 9.1 Variables de entorno requeridas (sin valores secretos)
- `APP_ENV`, `FRONTEND_URL`, `BACKEND_URL` (ver [backend/config.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/config.py))
- Conexión a [PostgreSQL (`eventia_users`)](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py)
- `MONGODB_URL`, `MONGODB_DATABASE` (`eventia_management` — [database/mongodb/db.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py))
- `JWT_SECRET_KEY` (y configuración del token en [backend/auth/security.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/security.py))
- Credenciales del proveedor de IA (opcionales; opera con respaldo determinista en [ai/provider.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/ai/provider.py) si no están configuradas)
- `STRIPE_SECRET_KEY`, `STRIPE_PRICE_ID_PREMIUM`, `STRIPE_WEBHOOK_SECRET` (ver [payments/stripe_service.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/stripe_service.py) y [payments/webhook.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/webhook.py))

### 9.2 Ejecución local
```powershell
git clone https://github.com/luzaraujoaguilar32-creator/Eventia.git
cd Eventia
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn backend.main:app --reload
```
En otra terminal (con el entorno virtual activado):
```powershell
streamlit run frontend/app.py
```

### 9.3 Pruebas automatizadas y casos de error
En [tests/test_health.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/tests/test_health.py), [tests/test_avance3.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/tests/test_avance3.py) y [scripts/test_mcp_tools.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/scripts/test_mcp_tools.py) (con apoyo de [scripts/seed_data.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/scripts/seed_data.py)):
- **Flujos principales:** `GET /health` retorna `200` (`{"status": "ok"}`), las herramientas MCP responden con datos reales y se valida la orquestación del asistente.
- **Casos de error:** rechazo de confirmación de pago sin token JWT (`401`/`403`), rechazo de roles inválidos o IDs inexistentes en `POST /auth/users/role` (`400`/`404`) y restricción de funciones exclusivas de Premium en plan Gratis.

```powershell
pytest -v
python scripts/test_mcp_tools.py
```

### 9.4 Resumen de cambios recientes (`Avance 3` → `Avance final`)
Comparación entre carpetas (`8 archivos modificados`, `956 adiciones` y `191 eliminaciones`):
- [backend/auth/router.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/auth/router.py): `UpdateRoleRequest`, `GET /auth/users` y `POST /auth/users/role` con `require_roles(current_user, {"admin"})` y validación de roles/IDs (UUID o entero).
- [backend/main.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/backend/main.py): `_get_user_plan` para resolver el plan efectivo (`free` / `premium`) según rol o suscripción en [PostgreSQL](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/postgres/db.py)/[MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py).
- [mcp_client/client.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_client/client.py) y [mcp_server/server.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/mcp_server/server.py): fechas en español y 2 dígitos, desglose de ítems, reglas de plan Premium (`plan_restriction`), `needs_date`, nombre obligatorio del evento (`requires_event_name` / `has_pending_nameless_reservation` / `allow_direct_reply`), `DEFAULT_SPACES`, `available_spaces`, búsqueda sin acentos en `get_event_details`, `compare_packages`, `recommend_event` y `ai_assistant`.
- [ai/provider.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/ai/provider.py) y [frontend/app.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/frontend/app.py): respuestas adaptadas a `user_plan`, límite de historial en plan Gratis, borradores de chat, botón de cancelar suscripción (`POST /payments/cancel-subscription`) y pestaña `Admin Roles`.
- [payments/stripe_service.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/stripe_service.py) y [payments/webhook.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/webhook.py): zona horaria `UTC-6`, `_parse_pg_user_id` (UUID o entero), `POST /payments/cancel-subscription`, exigencia de `stripe-signature` cuando hay `STRIPE_WEBHOOK_SECRET` real y manejo de `customer.subscription.deleted`.

### 9.5 Limitaciones actuales
- **Arranque en frío en Render:** el primer request tras inactividad puede demorar mientras levanta el servicio en la nube.
- **Simulación en modo prueba:** los pagos operan en entorno `sandbox` sin cargos reales y requieren la configuración productiva de la Sección 7 para cobros reales.
- **Sincronización SQL al cancelar:** `POST /payments/cancel-subscription` actualiza [MongoDB](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/database/mongodb/db.py); conviene invocar también `_record_subscription_in_sql(..., status="canceled")` en [payments/webhook.py](https://github.com/luzaraujoaguilar32-creator/Eventia/blob/main/payments/webhook.py) para mantener ambos motores alineados en cancelaciones directas.



## 10. Evidencia visual de funcionamiento 
