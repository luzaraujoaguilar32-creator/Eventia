# Eventia
**Aplicación web para la gestión inteligente de eventos y reservaciones mediante IA y MCP.**

## Datos del equipo
- **Asignatura:** Programación Lógica y Funcional
- **Grupo/equipo:** PLYF
- **Docente:** Alvarez Aspeitia Mauricio Alberto
- **Integrantes:**
  - Luz Karina Araujo Aguilar
  - Carlos Emanuel Lopez Villanueva

## Objetivo
Desarrollar una aplicación web para administrar clientes, eventos, espacios, paquetes, servicios, cotizaciones y reservaciones. El asistente de IA será la interfaz principal para consultar y ejecutar operaciones autorizadas mediante un cliente MCP y un servidor MCP.

## Arquitectura y tecnologías
| Componente | Tecnología | Responsabilidad |
|---|---|---|
| Interfaz web | Streamlit | Pantallas y chat |
| API | FastAPI | Autenticación, autorización y lógica de negocio |
| Cliente MCP | Python + SDK oficial MCP | Descubrir e invocar herramientas |
| Servidor MCP | Python + SDK oficial MCP | Exponer herramientas autorizadas |
| IA | API de un modelo de lenguaje / lógica interna | Interpretar solicitudes y redactar respuestas |
| Base de datos 1 | PostgreSQL (`eventia_users`) | Usuarios, roles y suscripciones |
| Base de datos 2 | MongoDB (`eventia_management`) | Eventos, reservaciones, paquetes, servicios, cotizaciones y chat |
| Pagos | Stripe | Suscripciones de prueba y webhooks |

## Estructura
- `frontend/`: interfaz Streamlit.
- `backend/`: API FastAPI, autenticación y servicios.
- `mcp_server/`: servidor y herramientas MCP.
- `mcp_client/`: cliente MCP.
- `ai/`: integración del modelo de IA y lógica del asistente.
- `database/`: conexiones, esquema SQL e índices/documentos MongoDB.
- `payments/`: integración Stripe y webhooks.
- `tests/`: pruebas iniciales.
- `docs/`: arquitectura, datos, MCP, pagos y evidencias.
- `scripts/`: inicialización y utilidades.

## Instalación y ejecución local

1. **Clonar el repositorio y entrar a la carpeta:**
   ```bash
   git clone [https://github.com/luzaraujoaguilar32-creator/Eventia.git](https://github.com/luzaraujoaguilar32-creator/Eventia.git)
   cd Eventia
   ```

2. **Crear y activar entorno virtual (`venv`) e instalar dependencias:**
   ```bash
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

3. **Configurar variables de entorno (`.env`):**
   Crea un archivo `.env` a partir de `.env.example` (**nunca subas secretos ni claves reales a GitHub**):
   ```powershell
   Copy-Item .env.example .env
   ```
   Revisa y ajusta en `.env` las variables según tu entorno:
   - **PostgreSQL (`eventia_users`):** cadena de conexión (`POSTGRES_URL`) para usuarios, roles y suscripciones.
   - **MongoDB (`eventia_management`):** cadena de conexión (`MONGODB_URL`) y nombre de base (`MONGODB_DATABASE`) para eventos, reservaciones, paquetes, servicios, cotizaciones y chat.
   - **JWT e IA:** clave secreta/configuración de token JWT y variables del proveedor de IA / modelo de lenguaje.
   - **Stripe en modo prueba:** `STRIPE_SECRET_KEY`, `STRIPE_PRICE_ID_PREMIUM`, `STRIPE_WEBHOOK_SECRET` y `FRONTEND_URL`.

4. **Levantar el servidor Backend (FastAPI — Terminal 1):**
   ```bash
   uvicorn backend.main:app --reload
   ```
   Documentación interactiva disponible en `http://127.0.0.1:8000/docs`.

5. **Levantar la interfaz Frontend (Streamlit — Terminal 2):**
   Abre otra terminal en la carpeta del proyecto, activa el entorno virtual y ejecuta:
   ```bash
   .\venv\Scripts\Activate.ps1
   streamlit run frontend/app.py
   ```
   Aplicación web disponible en `http://localhost:8501`.

## Avance 2 — Evidencia y pruebas reproducibles

- **Autenticación:** endpoints `/auth/register`, `/auth/login` y `/auth/me` con emisión de token JWT.
- **Dos bases de datos conectadas:** PostgreSQL (`eventia_users`) para identidad/cuentas y MongoDB (`eventia_management`) para paquetes, eventos, cotizaciones, historial de chat y pagos/suscripciones.
- **Herramientas MCP:** servidor MCP en `mcp_server/` probado con `python scripts/test_mcp_tools.py` (`get_packages`, `check_availability`, `create_quotation`, `get_reservations`, `create_reservation`, `get_event_details`).
- **Primer flujo del chatbot:** endpoint `POST /chat/message` integrado con `mcp_client/client.py` y `ai/provider.py`, registrando turnos en `chat_history`.
- **Pagos en modo sandbox:** endpoints `POST /payments/create-checkout-session`, `POST /payments/sandbox/confirm` y `POST /payments/stripe/webhook` en `payments/`.


## Avance 3 — Roles, pagos sandbox y pruebas automatizadas

- **Roles y control de acceso:** soporte para roles `client`, `staff` y `admin` desde PostgreSQL, con validación de identidad mediante JWT, control de propiedad/permisos en el backend y filtrado de reservaciones según el rol del usuario autenticado (`client` consulta solo lo propio; `staff` y `admin` consultan reservaciones globales).
- **Herramientas MCP y flujo del chat:** integración de las 6 herramientas MCP (`get_packages`, `check_availability`, `create_quotation`, `get_reservations`, `create_reservation` y `get_event_details`) con cálculo de cotizaciones según cantidad de personas y servicios, respaldo local cuando no hay clave externa de IA configurada y visualización de herramientas ejecutadas en Streamlit.
- **Suscripciones y pagos en modo prueba (`sandbox`):** generación de sesión de prueba (`POST /payments/create-checkout-session`) y confirmación de pago (`POST /payments/sandbox/confirm`) que activa el estado de suscripción (`paid` / `active`) sin realizar cargos reales. El bloqueo o restricción de funciones exclusivas del plan Premium frente al plan gratuito queda previsto para etapas posteriores.
- **Pruebas automatizadas (`pytest`):** ejecución de la suite de pruebas desde la raíz del proyecto con:
  ```bash
  pytest -v

  ## Enlaces
- **Repositorio GitHub:** https://github.com/luzaraujoaguilar32-creator/Eventia
- **Aplicación Web (Frontend Streamlit):** https://eventia-frontend-5jhb.onrender.com
- **API Backend (FastAPI):** https://eventia-jgy3.onrender.com
- **Documentación Interactiva (Swagger UI):** https://eventia-jgy3.onrender.com/docs