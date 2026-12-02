# Eventia: Avance 2
**Materia:** Programación Lógica y Funcional, Tema 4  
**Grupo / Equipo:** PLYF  
**Docente:** Alvarez Aspeitia Mauricio Alberto  
**Integrantes:** Luz Karina Araujo Aguilar (22480994) y Carlos Emanuel Lopez Villanueva (22480943)  
**Fecha de entrega:** martes 1 de diciembre de 2026  
**Repositorio:** https://github.com/luzaraujoaguilar32-creator/Eventia[cite: 22, 23, 25, 29]

Este documento describe el estado real del proyecto **Eventia** en el Avance 2, reflejando la estructura del repositorio, los módulos implementados y las pruebas/ajustes realizados. El diseño inicial está en `PROPUESTA EVENTIA PROYECTO INTEGRADOR-AVANCE 1.pdf` (que no se modifica)[cite: 16, 17, 18, 19, 20, 21, 22].

---

## 1. Checklist de requisitos del Avance 2

| Requisito | Estado | Evidencia / Ubicación en el repo |
|---|---|---|
| Autenticación y roles (`/auth/register`, `/auth/login`, `/auth/me`) con JWT | Implementado y en pruebas | `backend/auth/router.py`, `backend/auth/security.py`, `backend/services/authorization.py`[cite: 17, 25, 26] |
| PostgreSQL (`eventia_users`) conectado y usado | Implementado y ajustado | `database/postgres/db.py`, `database/postgres/schema.sql`, `backend/database.py`[cite: 14, 15, 18, 25] |
| MongoDB (`eventia_management`) conectado y usado | Implementado y ajustado | `database/mongodb/db.py`, `database/mongodb/README.md`, `backend/database.py`[cite: 14, 15, 18, 25] |
| Servidor MCP y herramientas (`mcp_server/`) | Implementado y con script de prueba | `mcp_server/server.py`, `scripts/test_mcp_tools.py`, `docs/mcp-tools.md`[cite: 18, 19, 20, 25] |
| Cliente MCP dentro del backend (`mcp_client/`) | Implementado | `mcp_client/client.py`, `mcp_client/README.md`[cite: 18, 19, 25] |
| Integración de IA y flujo del chatbot (`ai/` + Streamlit) | Implementado | `ai/provider.py`, `ai/README.md`, `frontend/app.py`[cite: 16, 18, 25] |
| Pagos en modo de prueba (Stripe) | Implementado | `payments/stripe_service.py`, `payments/webhook.py`, `docs/payments.md`[cite: 18, 19, 20, 25] |
| Documentación y pruebas | En actualización | `README.md`, `docs/architecture.md`, `docs/testing-and-evidence.md`, `docs/team-work.md`, `tests/test_health.py`[cite: 18, 20, 25] |

---

## 2. Roles y permisos
La autorización y validación de sesiones se realizan en el backend (`backend/auth/` y `backend/services/authorization.py`), evitando que el frontend o el modelo de IA ejecuten operaciones sin validación[cite: 17, 24, 26].

* **Cliente (`client`):** consulta paquetes y servicios, verifica disponibilidad, solicita cotizaciones, consulta sus reservaciones y gestiona su suscripción.
* **Personal administrativo (`staff`):** gestiona información operativa de clientes, cotizaciones, eventos, reservaciones, servicios y pagos permitidos por su rol.
* **Administrador (`admin`):** acceso general a la administración de la aplicación, usuarios, roles, configuraciones y permisos del sistema[cite: 24].

---

## 3. Las dos bases de datos

### 3.1 PostgreSQL (`eventia_users`): identidad, roles y suscripciones
* **Propósito:** almacenar cuentas de usuario, roles y suscripciones contratadas.
* **Tablas principales:** `roles`, `users` y `subscriptions` (definidas en `database/postgres/schema.sql` y mapeadas con SQLAlchemy en `database/postgres/db.py`).
* **Ajuste de contingencia en desarrollo local:** en `backend/database.py` y `database/postgres/db.py` se configuró manejo de conexión para que, si PostgreSQL (`localhost:5432`) no está activo o no responde en el equipo de prueba, no bloquee indefinidamente las peticiones de autenticación (`POST /auth/register` / `POST /auth/login`)[cite: 14, 15, 25, 26, 27].

### 3.2 MongoDB (`eventia_management`): datos operativos y chat
* **Propósito:** almacenar datos operativos del negocio y del asistente conversacional.
* **Colecciones principales:** `events`, `reservations`, `packages`, `services`, `quotations` y `chat_history` (configuradas en `database/mongodb/db.py`).
* **Ajuste de contingencia en desarrollo local:** se añadió timeout corto en `MongoClient` (`serverSelectionTimeoutMS`) para evitar esperas prolongadas cuando no hay instancia de MongoDB levantada en local[cite: 15, 25].

### 3.3 Relación entre ambas bases
PostgreSQL gestiona la identidad, rol y estado de suscripción del usuario, mientras MongoDB almacena los registros operativos y el historial de chat referenciando el identificador de usuario validado por el backend[cite: 27, 28].

---

## 4. Cómo reproducir lo que existe hoy

### Requisitos
* Python 3.13 / 3.14 (entorno virtual `venv`)[cite: 16, 17, 19, 25]
* Credenciales/conexiones configuradas según el entorno (PostgreSQL, MongoDB, proveedor de IA y Stripe en modo prueba)[cite: 25, 29, 30]

### Pasos de ejecución (Windows / PowerShell)

1. **Clonar y entrar al repositorio:**
   ```powershell
   git clone [https://github.com/luzaraujoaguilar32-creator/Eventia.git](https://github.com/luzaraujoaguilar32-creator/Eventia.git)
   cd Eventia
   ```[cite: 25]

2. **Crear y activar el entorno virtual e instalar dependencias:**
   ```powershell
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```[cite: 25]

3. **Variables de entorno (`.env`):**
   ```powershell
   if (!(Test-Path .env) -and (Test-Path .env.example)) { Copy-Item .env.example .env }
   ```
   Configura en `.env` (sin subir `.env` a GitHub): variables de PostgreSQL (`eventia_users`), MongoDB (`eventia_management`), JWT, modelo/API de IA y Stripe en modo prueba (`STRIPE_SECRET_KEY`, `STRIPE_PRICE_ID_PREMIUM`, `STRIPE_WEBHOOK_SECRET`, `FRONTEND_URL`)[cite: 25].

4. **Levantar el Backend (FastAPI — Terminal 1):**
   ```powershell
   .\venv\Scripts\Activate.ps1
   uvicorn backend.main:app --reload
   ```
   Disponible en `http://127.0.0.1:8000` y documentación en `http://127.0.0.1:8000/docs`[cite: 25].

5. **Levantar el Frontend (Streamlit — Terminal 2):**
   ```powershell
   .\venv\Scripts\Activate.ps1
   streamlit run frontend/app.py
   ```
   Disponible en `http://localhost:8501`[cite: 25].

6. **Scripts y pruebas:**
   * Carga de datos semilla: `python scripts/seed_data.py`[cite: 20, 25]
   * Prueba de herramientas MCP: `python scripts/test_mcp_tools.py`[cite: 20, 25]
   * Pruebas base: `pytest` o revisión de `tests/test_health.py`[cite: 20, 25]

---

## 5. Herramientas MCP
* **Servidor MCP (`mcp_server/server.py`):** expone las herramientas autorizadas del sistema hacia el asistente[cite: 19, 25, 31].
* **Cliente MCP (`mcp_client/client.py`):** se integra con el backend y el flujo del asistente para descubrir e invocar herramientas[cite: 19, 25, 26].
* **Herramientas contempladas en la arquitectura:**
  * `get_packages`: consulta paquetes disponibles, precios y servicios en MongoDB[cite: 31, 32].
  * `check_availability`: consulta disponibilidad de espacios y horarios para una fecha[cite: 31, 32].
  * `create_quotation`: genera cotizaciones con total estimado a partir de servicios y cantidades[cite: 31, 32].
  * `get_reservations`: consulta reservaciones filtradas por usuario y permisos[cite: 31, 32].
  * `create_reservation`: registra solicitudes de reservación validando disponibilidad y permisos[cite: 31, 32].
  * `get_event_details`: consulta detalle de un evento validando autorización[cite: 31, 32].

---

## 6. Chatbot con IA
* Implementado mediante la interfaz Streamlit (`frontend/app.py`), el backend FastAPI (`backend/main.py`), el módulo de IA (`ai/provider.py`) y el cliente/servidor MCP (`mcp_client/client.py` y `mcp_server/server.py`)[cite: 16, 18, 19, 25].
* Permite consultar paquetes, verificar disponibilidad, gestionar cotizaciones/reservaciones y registrar el historial de conversación en MongoDB (`chat_history`) respetando la sesión y permisos del usuario[cite: 23, 25, 28].

---

## 7. Pagos (Stripe, modo de prueba)
* Implementado en `payments/stripe_service.py` y `payments/webhook.py`, documentado en `docs/payments.md`[cite: 18, 19, 20, 25].
* Soporta suscripción en entorno de prueba de Stripe, actualización del estado en PostgreSQL (`subscriptions`) y recepción/validación de eventos mediante webhook[cite: 19, 25, 29, 30].

---

## 8. Cambios respecto al Avance 1
El Avance 1 (`PROPUESTA EVENTIA PROYECTO INTEGRADOR-AVANCE 1.pdf`) permanece como propuesta base sin modificar[cite: 21, 22]. Durante el desarrollo del Avance 2 se realizaron:

* **Resiliencia de conexión a bases de datos en entornos locales (`backend/database.py`, `database/postgres/db.py`, `database/mongodb/db.py`):** prevención de bloqueos/timeouts cuando PostgreSQL o MongoDB no están activos localmente durante pruebas[cite: 14, 15, 18, 25].
* **Organización modular del código y documentación:** separación en `ai/`, `backend/`, `database/`, `frontend/`, `mcp_client/`, `mcp_server/`, `payments/`, `scripts/`, `tests/` y `docs/`[cite: 16, 17, 18, 19, 20, 25].
* **Sincronización y resolución de conflictos en Git:** integración de cambios entre equipos en la rama `main` del repositorio `Eventia`[cite: 18, 25].

---

## 9. Limitaciones conocidas
* La ejecución local sin servicios externos levantados (PostgreSQL, MongoDB, API de IA o Stripe CLI/claves de prueba) limita la prueba de extremo a extremo de los flujos que dependen de dichos servicios[cite: 25].
* El despliegue en producción está pendiente para etapas posteriores (Avance 3 / Entrega final)[cite: 25].
* Los archivos de evidencia detallados deben consolidarse en `docs/` (`docs/testing-and-evidence.md`, `docs/architecture.md`, `docs/mcp-tools.md`, `docs/payments.md`, `docs/team-work.md`) conforme se ejecuten y capturen las pruebas finales[cite: 18, 25].

---

## 10. Bitácora

| Etapa / Hito | Qué se hizo | Evidencia / Archivos |
|---|---|---|
| Propuesta inicial (Avance 1) | Definición de arquitectura, roles, dos bases de datos, flujo MCP, pagos con Stripe y herramientas | `PROPUESTA EVENTIA PROYECTO INTEGRADOR-AVANCE 1.pdf`[cite: 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33] |
| Estructura base del proyecto | Creación de módulos `frontend`, `backend`, `mcp_server`, `mcp_client`, `ai`, `database`, `payments`, `scripts` y `tests` | Repositorio `Eventia` (rama `main`)[cite: 16, 17, 18, 19, 20, 25] |
| Autenticación y bases de datos | Configuración de rutas de auth, esquema SQL en PostgreSQL, colecciones en MongoDB y ajustes de conexión/timeout | `backend/auth/`, `backend/database.py`, `database/postgres/`, `database/mongodb/`[cite: 14, 15, 17, 18, 25] |
| MCP, IA y pagos | Implementación de servidor/cliente MCP, proveedor de IA, chat en Streamlit y flujo de pagos con Stripe | `mcp_server/`, `mcp_client/`, `ai/`, `frontend/app.py`, `payments/`[cite: 16, 18, 19, 25] |
| Documentación y pruebas | Redacción de documentación técnica y ejecución de scripts de prueba y verificación | `README.md`, `docs/`, `scripts/seed_data.py`, `scripts/test_mcp_tools.py`, `tests/test_health.py`[cite: 18, 20, 25] |
