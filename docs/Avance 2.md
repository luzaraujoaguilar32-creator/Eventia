# Eventia: Avance 2
**Materia:** Programación Lógica y Funcional, Tema 4  
**Grupo / Equipo:** PLYF  
**Docente:** Alvarez Aspeitia Mauricio Alberto  
**Integrantes:** Luz Karina Araujo Aguilar (22480994) y Carlos Emanuel Lopez Villanueva (22480943)  
**Fecha de entrega:** martes 1 de diciembre de 2026  
**Repositorio:** https://github.com/luzaraujoaguilar32-creator/Eventia

Este documento nos ayuda a reflejar el avance del proyecto EVENTIA, exactamente el avance #2, reflejando la estructura del repositorio, los módulos implementados y las pruebas/ajustes realizados. El diseño inicial está en [`PROPUESTA EVENTIA PROYECTO INTEGRADOR-AVANCE 1.pdf`] el cual fue enviado al correo en el avance numero 1, enviado el martes  24 de noviembre (que no se modifica).

---

## 1. Checklist de requisitos del Avance 2

| Requisito | Estado | Evidencia / Ubicación en el repo |
|---|---|---|
| Autenticación y roles (`/auth/register`, `/auth/login`, `/auth/me`) con JWT | Implementado y en pruebas | [`backend/auth/router.py`](../backend/auth/router.py), [`backend/auth/security.py`](../backend/auth/security.py), [`backend/services/authorization.py`](../backend/services/authorization.py) |
| PostgreSQL (`eventia_users`) conectado y usado | Implementado y ajustado | [`database/postgres/db.py`](../database/postgres/db.py), [`database/postgres/schema.sql`](../database/postgres/schema.sql), [`backend/database.py`](../backend/database.py) |
| MongoDB (`eventia_management`) conectado y usado | Implementado y ajustado | [`database/mongodb/db.py`](../database/mongodb/db.py), [`database/mongodb/README.md`](../database/mongodb/README.md), [`backend/database.py`](../backend/database.py) |
| Servidor MCP y herramientas (`mcp_server/`) | Implementado y con script de prueba | [`mcp_server/server.py`](../mcp_server/server.py), [`scripts/test_mcp_tools.py`](../scripts/test_mcp_tools.py), [`docs/mcp-tools.md`](mcp-tools.md) |
| Cliente MCP dentro del backend (`mcp_client/`) | Implementado | [`mcp_client/client.py`](../mcp_client/client.py), [`mcp_client/README.md`](../mcp_client/README.md) |
| Integración de IA y flujo del chatbot (`ai/` + Streamlit) | Implementado | [`ai/provider.py`](../ai/provider.py), [`frontend/app.py`](../frontend/app.py), [`backend/main.py`](../backend/main.py) |
| Pagos en modo de prueba (Stripe) | Implementado | [`payments/stripe_service.py`](../payments/stripe_service.py), [`payments/webhook.py`](../payments/webhook.py), [`docs/payments.md`](payments.md) |
| Documentación y pruebas | En actualización | [`README.md`](../README.md), [`docs/architecture.md`](architecture.md), [`docs/testing-and-evidence.md`](testing-and-evidence.md), [`docs/team-work.md`](team-work.md), [`scripts/seed_data.py`](../scripts/seed_data.py), [`tests/test_health.py`](../tests/test_health.py) |

---

## 2. Roles y permisos
La autorización y validación de sesiones se realizan en el backend ([`backend/auth/router.py`](../backend/auth/router.py), [`backend/auth/security.py`](../backend/auth/security.py) y [`backend/services/authorization.py`](../backend/services/authorization.py)), evitando que el frontend o el modelo de IA ejecuten operaciones sin validación.

* **Cliente (`client`):** consulta paquetes y servicios, verifica disponibilidad, solicita cotizaciones, consulta sus reservaciones y gestiona su suscripción.
* **Personal administrativo (`staff`):** gestiona información operativa de clientes, cotizaciones, eventos, reservaciones, servicios y pagos permitidos por su rol.
* **Administrador (`admin`):** acceso general a la administración de la aplicación, usuarios, roles, configuraciones y permisos del sistema.

---

## 3. Las dos bases de datos

### 3.1 PostgreSQL (`eventia_users`): identidad, roles y suscripciones
* **Propósito:** almacenar cuentas de usuario, roles y suscripciones contratadas.
* **Tablas principales:** `roles`, `users` y `subscriptions` (definidas en [`database/postgres/schema.sql`](../database/postgres/schema.sql) y mapeadas con SQLAlchemy en [`database/postgres/db.py`](../database/postgres/db.py)).
* **Ajuste de contingencia en desarrollo local:** en [`backend/database.py`](../backend/database.py) y [`database/postgres/db.py`](../database/postgres/db.py) se configuró manejo de conexión para que, si PostgreSQL (`localhost:5432`) no está activo o no responde en el equipo de prueba, no bloquee indefinidamente las peticiones de autenticación (`POST /auth/register` / `POST /auth/login`).

### 3.2 MongoDB (`eventia_management`): datos operativos y chat
* **Propósito:** almacenar datos operativos del negocio y del asistente conversacional.
* **Colecciones principales:** `events`, `reservations`, `packages`, `services`, `quotations` y `chat_history` (configuradas en [`database/mongodb/db.py`](../database/mongodb/db.py)).
* **Ajuste de contingencia en desarrollo local:** se añadió timeout corto en `MongoClient` (`serverSelectionTimeoutMS`) para evitar esperas prolongadas cuando no hay instancia de MongoDB levantada en local.

### 3.3 Relación entre ambas bases
PostgreSQL gestiona la identidad, rol y estado de suscripción del usuario, mientras MongoDB almacena los registros operativos y el historial de chat referenciando el identificador de usuario validado por el backend.

---

## 4. Cómo reproducir lo que existe hoy

### Requisitos
* Python 3.13 / 3.14 (entorno virtual `venv`)
* Credenciales/conexiones configuradas según el entorno (PostgreSQL, MongoDB, proveedor de IA y Stripe en modo prueba)

### Pasos de ejecución (Windows / PowerShell)

1. **Clonar y entrar al repositorio:**
   ```powershell
   git clone [https://github.com/luzaraujoaguilar32-creator/Eventia.git](https://github.com/luzaraujoaguilar32-creator/Eventia.git)
   cd Eventia
   ```

2. **Crear y activar el entorno virtual e instalar dependencias:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. **Variables de entorno (`.env`):**
   ```powershell
   if (!(Test-Path .env) -and (Test-Path .env.example)) { Copy-Item .env.example .env }
   ```
   Configura en `.env` (sin subir `.env` a GitHub): variables de PostgreSQL (`eventia_users`), MongoDB (`eventia_management`), JWT, modelo/API de IA y Stripe en modo prueba (`STRIPE_SECRET_KEY`, `STRIPE_PRICE_ID_PREMIUM`, `STRIPE_WEBHOOK_SECRET`, `FRONTEND_URL`).

4. **Levantar el Backend (FastAPI — Terminal 1):**
   ```powershell
   .\venv\Scripts\Activate.ps1
   uvicorn backend.main:app --reload
   ```
   Disponible en `http://127.0.0.1:8000` y documentación en `http://127.0.0.1:8000/docs`.

5. **Levantar el Frontend (Streamlit — Terminal 2):**
   ```powershell
   .\venv\Scripts\Activate.ps1
   streamlit run frontend/app.py
   ```
   Disponible en `http://localhost:8501`.

6. **Scripts y pruebas:**
   * Carga de datos semilla: `python scripts/seed_data.py`
   * Prueba de herramientas MCP: `python scripts/test_mcp_tools.py`
   * Pruebas base: `pytest` o revisión de [`tests/test_health.py`](../tests/test_health.py)

---

## 5. Herramientas MCP
* **Servidor MCP ([`mcp_server/server.py`](../mcp_server/server.py)):** expone las herramientas autorizadas del sistema hacia el asistente.
* **Cliente MCP ([`mcp_client/client.py`](../mcp_client/client.py)):** se integra con el backend y el flujo del asistente para descubrir e invocar herramientas.
* **Herramientas contempladas en la arquitectura:**
  * `get_packages`: consulta paquetes disponibles, precios y servicios en MongoDB.
  * `check_availability`: consulta disponibilidad de espacios y horarios para una fecha.
  * `create_quotation`: genera cotizaciones con total estimado a partir de servicios y cantidades.
  * `get_reservations`: consulta reservaciones filtradas por usuario y permisos.
  * `create_reservation`: registra solicitudes de reservación validando disponibilidad y permisos.
  * `get_event_details`: consulta detalle de un evento validando autorización.

---

## 6. Chatbot con IA
* Implementado mediante la interfaz Streamlit ([`frontend/app.py`](../frontend/app.py)), el backend FastAPI ([`backend/main.py`](../backend/main.py)), el módulo de IA ([`ai/provider.py`](../ai/provider.py)) y el cliente/servidor MCP ([`mcp_client/client.py`](../mcp_client/client.py) y [`mcp_server/server.py`](../mcp_server/server.py)).
* Permite consultar paquetes, verificar disponibilidad, gestionar cotizaciones/reservaciones y registrar el historial de conversación en MongoDB (`chat_history`) respetando la sesión y permisos del usuario.

---

## 7. Pagos (Stripe, modo de prueba)
* Implementado en [`payments/stripe_service.py`](../payments/stripe_service.py) y [`payments/webhook.py`](../payments/webhook.py), documentado en [`docs/payments.md`](payments.md).
* Soporta suscripción en entorno de prueba de Stripe, actualización del estado en PostgreSQL (`subscriptions`) y recepción/validación de eventos mediante webhook.

---

## 8. Cambios respecto al Avance 1
El Avance 1 ([`PROPUESTA EVENTIA PROYECTO INTEGRADOR-AVANCE 1.pdf`](../PROPUESTA%20EVENTIA%20PROYECTO%20INTEGRADOR-AVANCE%201.pdf)) permanece como propuesta base sin modificar. Durante el desarrollo del Avance 2 se realizaron:

* **Resiliencia de conexión a bases de datos en entornos locales ([`backend/database.py`](../backend/database.py), [`database/postgres/db.py`](../database/postgres/db.py), [`database/mongodb/db.py`](../database/mongodb/db.py)):** prevención de bloqueos/timeouts cuando PostgreSQL o MongoDB no están activos localmente durante pruebas.
* **Organización modular del código y documentación:** separación en `ai/`, `backend/`, `database/`, `frontend/`, `mcp_client/`, `mcp_server/`, `payments/`, `scripts/`, `tests/` y `docs/`.
* **Sincronización y resolución de conflictos en Git:** integración de cambios entre equipos en la rama `main` del repositorio `Eventia`.

---

## 9. Limitaciones conocidas
* La ejecución local sin servicios externos levantados (PostgreSQL, MongoDB, API de IA o Stripe CLI/claves de prueba) limita la prueba de extremo a extremo de los flujos que dependen de dichos servicios.
* El despliegue en producción está pendiente para etapas posteriores (Avance 3 / Entrega final).
* Los archivos de evidencia detallados deben consolidarse en `docs/` ([`docs/testing-and-evidence.md`](testing-and-evidence.md), [`docs/architecture.md`](architecture.md), [`docs/mcp-tools.md`](mcp-tools.md), [`docs/payments.md`](payments.md), [`docs/team-work.md`](team-work.md)) conforme se ejecuten y capturen las pruebas finales.

---

## 10. Bitácora

| Etapa / Hito | Qué se hizo | Evidencia / Archivos |
|---|---|---|
| Propuesta inicial (Avance 1) | Definición de arquitectura, roles, dos bases de datos, flujo MCP, pagos con Stripe y herramientas | [`PROPUESTA EVENTIA PROYECTO INTEGRADOR-AVANCE 1.pdf`](../PROPUESTA%20EVENTIA%20PROYECTO%20INTEGRADOR-AVANCE%201.pdf) |
| Estructura base del proyecto | Creación de módulos `frontend`, `backend`, `mcp_server`, `mcp_client`, `ai`, `database`, `payments`, `scripts` y `tests` | Repositorio `Eventia` (rama `main`) |
| Autenticación y bases de datos | Configuración de rutas de auth, esquema SQL en PostgreSQL, colecciones en MongoDB y ajustes de conexión/timeout | [`backend/auth/router.py`](../backend/auth/router.py), [`backend/database.py`](../backend/database.py), [`database/postgres/db.py`](../database/postgres/db.py), [`database/mongodb/db.py`](../database/mongodb/db.py) |
| MCP, IA y pagos | Implementación de servidor/cliente MCP, proveedor de IA, chat en Streamlit y flujo de pagos con Stripe | [`mcp_server/server.py`](../mcp_server/server.py), [`mcp_client/client.py`](../mcp_client/client.py), [`ai/provider.py`](../ai/provider.py), [`frontend/app.py`](../frontend/app.py), [`payments/stripe_service.py`](../payments/stripe_service.py) |
| Documentación y pruebas | Redacción de documentación técnica y ejecución de scripts de prueba y verificación | [`README.md`](../README.md), [`docs/testing-and-evidence.md`](testing-and-evidence.md), [`scripts/seed_data.py`](../scripts/seed_data.py), [`scripts/test_mcp_tools.py`](../scripts/test_mcp_tools.py), [`tests/test_health.py`](../tests/test_health.py) |

## 11. Capturas de funcionamiento:
vista del chatbot e inicio de sesion:
<img width="579" height="141" alt="image" src="https://github.com/user-attachments/assets/8bda2b3c-01d8-424a-9622-fb9ea96d5fdb" />
<img width="947" height="438" alt="image" src="https://github.com/user-attachments/assets/2ccc0339-4d43-4e7e-812f-cb716dbfbb09" />
<img width="945" height="419" alt="image" src="https://github.com/user-attachments/assets/e7e0a37f-6487-4638-99fb-769c2f156d9b" />

Funcionamiento del chatbot:
<img width="1600" height="751" alt="image" src="https://github.com/user-attachments/assets/b2018038-482e-4496-90eb-3f4fe38a67ac" />


Método de pago: 
<img width="955" height="447" alt="image" src="https://github.com/user-attachments/assets/4ad914de-f3c1-488b-8d72-17999365af5a" />
<img width="1600" height="660" alt="image" src="https://github.com/user-attachments/assets/6841fe9f-d80b-442d-8dbe-9608a579382b" />





