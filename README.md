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
| IA | API de un modelo de lenguaje | Interpretar solicitudes y redactar respuestas |
| Base de datos 1 | PostgreSQL (`eventia_users`) | Usuarios, roles y suscripciones |
| Base de datos 2 | MongoDB (`eventia_management`) | Eventos, reservaciones, paquetes, servicios, cotizaciones y chat |
| Pagos | Stripe | Suscripciones de prueba y webhooks |

## Estructura
- `frontend/`: interfaz Streamlit.
- `backend/`: API FastAPI, autenticación y servicios.
- `mcp_server/`: servidor y herramientas MCP.
- `mcp_client/`: cliente MCP.
- `ai/`: integración del modelo de IA.
- `database/`: conexiones, esquema SQL e índices/documentos MongoDB.
- `payments/`: integración Stripe y webhooks.
- `tests/`: pruebas iniciales.
- `docs/`: arquitectura, datos, MCP, pagos y evidencias.
- `scripts/`: inicialización y utilidades.

## Instalación y ejecución local
1. Crear y activar entorno virtual (`venv`) e instalar dependencias:
   ```bash
   python -m venv venv
   .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Configurar variables de entorno en `.env` (basado en `.env.example`, **sin publicar contraseñas, llaves ni secretos en GitHub**):
   - Conexión a PostgreSQL (`eventia_users`) y MongoDB Atlas (`eventia_management`).
   - JWT (`JWT_SECRET_KEY`), proveedor de IA (`AI_API_KEY`, `AI_MODEL`) y Stripe sandbox (`STRIPE_SECRET_KEY`, `STRIPE_PRICE_ID_PREMIUM`, `STRIPE_WEBHOOK_SECRET`, `FRONTEND_URL`).
3. Levantar el servidor FastAPI:
   ```bash
   uvicorn backend.main:app --reload
   ```
   Documentación interactiva disponible en `http://127.0.0.1:8000/docs`.

## Avance 2 — Evidencia y pruebas reproducibles

- **Autenticación:** endpoints `/auth/register`, `/auth/login` y `/auth/me` con emisión de token JWT.
- **Dos bases de datos conectadas:** PostgreSQL (`eventia_users`) para identidad/cuentas y MongoDB Atlas (`eventia_management`) para paquetes, eventos, cotizaciones, historial de chat y pagos/suscripciones.
- **Herramientas MCP:** servidor MCP en `mcp_server/` probado con `python scripts/test_mcp_tools.py` (`get_packages`, `check_availability`, `create_quotation`, `get_reservations`, `create_reservation`, `get_event_details`).
- **Primer flujo del chatbot:** endpoint `POST /chat/message` integrado con `mcp_client/client.py` y `ai/provider.py`, registrando turnos en `chat_history`.
- **Pagos en modo sandbox:** endpoints `POST /payments/create-checkout-session`, `POST /payments/sandbox/confirm` y `POST /payments/stripe/webhook` en `payments/`.

## Enlaces
- **Repositorio GitHub:** `https://github.com/luzaraujoaguilar32-creator/Eventia`
- **Despliegue:** pendiente / en preparación para Avance 3 y Entrega Final.