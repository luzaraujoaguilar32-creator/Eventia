# Eventia: Avance 3 (10 %)
**Materia:** Programación Lógica y Funcional, Tema 4  
**Grupo / Equipo:** PLYF  
**Docente:** Alvarez Aspeitia Mauricio Alberto  
**Integrantes:** Luz Karina Araujo Aguilar (22480994) y Carlos Emanuel Lopez Villanueva (22480943)  
**Fecha de entrega:** lunes 7 de diciembre de 2026  
**Repositorio:** https://github.com/luzaraujoaguilar32-creator/Eventia

En este documento incluimos lo solicitado en el avance # 3, es la versión previa al final del proyecto **Eventia** que se entregará el día jueves, en este avance se incluye el despliegue activo en Render, las seis herramientas MCP conectadas al contexto real autorizado por rol, el flujo completo de suscripciones en modo prueba (`sandbox` / Stripe), las medidas de seguridad básica, las pruebas automatizadas con `pytest` y la guía paso a paso para revisión y evidencia. Los documentos anteriores se conservan en PROPUESTA EVENTIA PROYECTO INTEGRADOR-AVANCE 1.pdf que está en el primer correo solicitado y en [`docs/Avance 2.md`](docs/Avance%202.md) que se encuentra en el apartado de docs.



## 1. Enlaces del despliegue (Render) y repositorio

* **Repositorio GitHub:** https://github.com/luzaraujoaguilar32-creator/Eventia
* **Aplicación Web (Frontend Streamlit):** https://eventia-frontend-5jhb.onrender.com
* **API Backend (FastAPI):** https://eventia-jgy3.onrender.com
* **Documentación Interactiva (Swagger UI):** https://eventia-jgy3.onrender.com/docs
* **Documentación general:** [`README.md`](README.md)



## 2. Checklist de requisitos del Avance 3

| Requisito | Estado | Evidencia / Ubicación en el repo |
|---|---|---|
| Versión casi final desplegada en staging/producción (Render) | Desplegado y operativo | [`README.md`](README.md), [`requirements.txt`](requirements.txt), [`database/mongodb/db.py`](database/mongodb/db.py), [`frontend/app.py`](frontend/app.py) |
| Al menos seis herramientas MCP conectadas y operativas | Implementado y probado | [`mcp_server/server.py`](mcp_server/server.py), [`mcp_client/client.py`](mcp_client/client.py), [`scripts/test_mcp_tools.py`](scripts/test_mcp_tools.py), [`docs/mcp-tools.md`](docs/mcp-tools.md) |
| Chatbot que usa contexto real autorizado del usuario y de la aplicación | Implementado y probado | [`ai/provider.py`](ai/provider.py), [`backend/main.py`](backend/main.py), [`frontend/app.py`](frontend/app.py), [`mcp_client/client.py`](mcp_client/client.py) |
| Flujo completo de pagos en modo prueba (`sandbox` / Stripe) | Implementado y probado | [`payments/stripe_service.py`](payments/stripe_service.py), [`payments/webhook.py`](payments/webhook.py), [`docs/payments.md`](docs/payments.md) |
| Seguridad básica (JWT, hash de contraseñas, roles y aislamiento por usuario) | Implementado y probado | [`backend/auth/router.py`](backend/auth/router.py), [`backend/auth/security.py`](backend/auth/security.py), [`backend/services/authorization.py`](backend/services/authorization.py), [`payments/webhook.py`](payments/webhook.py) |
| Pruebas automatizadas y evidencia reproducible | Implementado | [`tests/test_avance3.py`](tests/test_avance3.py), [`tests/test_health.py`](tests/test_health.py), [`scripts/test_mcp_tools.py`](scripts/test_mcp_tools.py), [`docs/testing-and-evidence.md`](docs/testing-and-evidence.md) |
| Documentación técnica y guía de revisión | Actualizado | [`README.md`](README.md), [`Avance 3.md`](Avance%203.md), [`docs/architecture.md`](docs/architecture.md), [`docs/team-work.md`](docs/team-work.md) |



## 3. Arquitectura desplegada y ajustes realizados para Render

Eventia opera con una arquitectura distribuida conectando el frontend en Streamlit (`https://eventia-frontend-5jhb.onrender.com`), el backend en FastAPI (`https://eventia-jgy3.onrender.com`), el servidor/cliente MCP, PostgreSQL (`eventia_users`), MongoDB (`eventia_management`) y Stripe en modo prueba. Para su funcionamiento estable en la nube se implementaron los siguientes ajustes:

* **Compatibilidad de dependencias en Linux ([`requirements.txt`](requirements.txt)):** se excluyó `pywin32` en entornos Linux para evitar fallos durante la instalación en los contenedores de Render.
* **Conexión segura TLS a MongoDB Atlas ([`database/mongodb/db.py`](database/mongodb/db.py)):** se integró `certifi`, se configuraron timeouts de selección/conexión (`serverSelectionTimeoutMS=20000`, `connectTimeoutMS=20000`) y validación TLS automática cuando `MONGODB_URL` utiliza `mongodb+srv://` o `tls=true` según `APP_ENV`.
* **Tolerancia a arranque frío en Render ([`frontend/app.py`](frontend/app.py)):** se ampliaron los tiempos de espera HTTP desde Streamlit hacia el backend (`60s` para `/health`, `/auth/login`, `/auth/register` y `/payments/*`, y `90s` para `/chat/message`) y se alineó el payload de registro (`name`, `email`, `password`).
* **Sincronización dual de suscripciones ([`payments/webhook.py`](payments/webhook.py)):** las confirmaciones de pago registran la transacción en MongoDB y actualizan automáticamente la tabla `subscriptions` (`plan`, `status = "active"`, `stripe_subscription_id`) en PostgreSQL mediante `_record_subscription_in_sql`.


## 4. Herramientas MCP y chatbot con contexto real autorizado

### 4.1 Las 6 herramientas MCP
Implementadas en [`mcp_server/server.py`](mcp_server/server.py), orquestadas según la intención del mensaje y el rol en [`mcp_client/client.py`](mcp_client/client.py), y documentadas en [`docs/mcp-tools.md`](docs/mcp-tools.md):

| # | Herramienta MCP | Función | Contexto autorizado y fuente de datos |
|---|---|---|---|
| 1 | `get_packages` | Consulta el catálogo de paquetes disponibles, precios, descripciones y servicios adicionales | MongoDB (`packages`, `services`) — acceso autenticado |
| 2 | `check_availability` | Verifica si una fecha (`YYYY-MM-DD`) o salón está libre u ocupado | MongoDB (`events`, `reservations`) — acceso autenticado |
| 3 | `create_quotation` | Calcula y registra cotizaciones con desglose por paquete/servicios y número de invitados | MongoDB (`quotations`, `services`) — vinculada al usuario |
| 4 | `get_reservations` | Lista reservaciones aplicando aislamiento por rol: `client` ve solo las suyas (`user_id`); `staff` y `admin` consultan reservaciones globales (`user_id=""`) | PostgreSQL + MongoDB (`reservations`) — filtrado en backend |
| 5 | `create_reservation` | Registra una reservación asociando fecha, espacio (`salon_principal` o indicado) y datos del cliente autenticado | PostgreSQL + MongoDB (`reservations`) — validación en backend |
| 6 | `get_event_details` | Busca y muestra el detalle de un evento específico (`name`, `event_date`, `space_name`/`space_id`) | PostgreSQL + MongoDB (`events`) — validación de acceso |

### 4.2 Flujo del chatbot con contexto autorizado y respaldo local
1. El usuario inicia sesión en [`frontend/app.py`](frontend/app.py) y recibe su JWT desde [`backend/auth/router.py`](backend/auth/router.py).
2. Al enviar un mensaje a `POST /chat/message` en [`backend/main.py`](backend/main.py), el backend obtiene `user_id` y `user_role = current_user.get("role", "client")` del token validado.
3. [`mcp_client/client.py`](mcp_client/client.py) (`run_mcp_flow_for_message`) selecciona y ejecuta las herramientas MCP pertinentes inyectando `user_id` y `user_role` para aplicar reglas de visibilidad y propiedad.
4. [`ai/provider.py`](ai/provider.py) (`AIProvider.answer`) recibe los resultados reales de las herramientas y el rol del usuario (`user_role`) para generar una respuesta fundamentada exclusivamente en datos reales. Si no hay clave externa de IA configurada (`API_KEY`), `_fallback_response` formatea directamente los resultados reales de las 6 herramientas.
5. El turno de conversación se almacena en MongoDB (`chat_history`) y en Streamlit se visualizan tanto la respuesta como las herramientas MCP ejecutadas.




## 5. Flujo completo de pagos en modo prueba (`sandbox` / Stripe)

Implementado en [`payments/stripe_service.py`](payments/stripe_service.py) y [`payments/webhook.py`](payments/webhook.py) (detalle técnico en [`docs/payments.md`](docs/payments.md)):

1. **Generación de sesión de pago (`POST /payments/create-checkout-session`):** crea una sesión de prueba (`sk_test_`) vinculada al usuario autenticado.
2. **Confirmación en modo prueba (`POST /payments/sandbox/confirm`):** protegido mediante `Depends(get_current_user)` y validación `ensure_owner_or_staff(current_user, str(payload.user_id))`. Registra el evento en MongoDB y ejecuta `_record_subscription_in_sql` para activar la suscripción (`plan = "premium_monthly"`, `status = "active"`) en PostgreSQL (`subscriptions`) sin cargos reales.
3. **Recepción de webhook (`POST /payments/stripe/webhook`):** valida la firma criptográfica (`STRIPE_WEBHOOK_SECRET`) y sincroniza el estado de suscripción entre Stripe, MongoDB y PostgreSQL.



## 6. Seguridad básica implementada

* **Autenticación con JWT ([`backend/auth/security.py`](backend/auth/security.py)):** generación y verificación de tokens firmados para proteger `/auth/me`, `/chat/message` y `/payments/*`.
* **Hash seguro de contraseñas ([`backend/auth/router.py`](backend/auth/router.py)):** almacenamiento cifrado en PostgreSQL (nunca en texto plano).
* **Control de acceso basado en roles (`client`, `staff`, `admin`) ([`backend/services/authorization.py`](backend/services/authorization.py)):**
  * En `get_reservations`, los usuarios `client` solo pueden consultar sus propias reservaciones, mientras que `staff` y `admin` tienen visibilidad global.
  * En `POST /payments/sandbox/confirm`, `ensure_owner_or_staff` impide que un cliente confirme pagos o suscripciones a nombre de otro `user_id` (respondiendo `401`/`403` si no está autenticado o autorizado).
* **Gestión segura de secretos ([`.gitignore`](.gitignore), [`.env.example`](.env.example)):** credenciales de PostgreSQL, MongoDB, JWT, IA y Stripe inyectadas mediante variables de entorno en Render y excluidas del control de versiones.


## 7. Pruebas automatizadas y pasos para revisar

### 7.1 Suite de pruebas automatizadas (`pytest`)
Ubicada en [`tests/test_avance3.py`](tests/test_avance3.py) y [`tests/test_health.py`](tests/test_health.py):

* `test_health_endpoint`: verifica que `GET /health` responda `HTTP 200` con `{"status": "ok"}`.
* `test_mcp_flow_packages_and_reservations`: valida que `run_mcp_flow_for_message` invoque `get_packages` y `get_reservations` respetando `user_id="1"` y `user_role="client"`.
* `test_sandbox_payment_requires_auth`: comprueba que una petición sin token a `POST /payments/sandbox/confirm` sea rechazada con código `401` o `403`.

### 7.2 Pasos para que se revise: en producción/staging (Render)
1. Abrir el frontend desplegado: https://eventia-frontend-5jhb.onrender.com (esperar unos segundos si el servicio estaba en reposo hasta ver **API conectada** en el panel lateral).
2. Registrar un usuario nuevo desde la pestaña **Registrarse** e iniciar sesión en **Iniciar sesión**.
3. En la pestaña del **Asistente Inteligente**, enviar mensajes que activen las 6 herramientas MCP:
   * `"Muéstrame los paquetes disponibles"` → ejecuta `get_packages`
   * `"¿Hay disponibilidad para el 2026-12-20?"` → ejecuta `check_availability`
   * `"Cotízame un evento para 100 personas con Paquete Esencial"` → ejecuta `create_quotation`
   * `"Reserva el salon_principal para el 2026-12-20"` → ejecuta `create_reservation`
   * `"Consulta mis reservaciones"` → ejecuta `get_reservations` (filtrado por tu usuario si eres `client`)
   * `"Dame detalles del evento Gala Anual"` → ejecuta `get_event_details`
4. Ir a la pestaña de **Suscripción / Pagos**, generar una sesión de prueba y confirmar el pago en modo sandbox para verificar la activación de la suscripción `premium_monthly`.
5. Revisar los endpoints interactivos en https://eventia-jgy3.onrender.com/docs.

### 7.3 Pasos para ejecutar las pruebas en local (Windows / PowerShell)
```powershell
git clone [https://github.com/luzaraujoaguilar32-creator/Eventia.git](https://github.com/luzaraujoaguilar32-creator/Eventia.git)
cd Eventia
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
pytest -v
python scripts/test_mcp_tools.py
```


## 8. Bitácora de cambios (en comparación entre avance 2  a avance 3)

| Módulo / Archivo | Cambio realizado en Avance 3 |
|---|---|
| [`mcp_client/client.py`](mcp_client/client.py) | Se incorporó `user_role` en `run_mcp_flow_for_message` y se completó la detección e invocación de las 6 herramientas MCP (`create_quotation`, `check_availability`, `get_reservations`, `create_reservation`, `get_event_details`, `get_packages`). |
| [`ai/provider.py`](ai/provider.py) y [`backend/main.py`](backend/main.py) | Se integró `user_role` en el prompt de IA y se añadió formateo en `_fallback_response` para `get_reservations`, `create_reservation` y `get_event_details`. |
| [`payments/webhook.py`](payments/webhook.py) | Se protegió `POST /payments/sandbox/confirm` con JWT y `ensure_owner_or_staff`, y se añadió `_record_subscription_in_sql` para persistir suscripciones activas también en PostgreSQL. |
| [`database/mongodb/db.py`](database/mongodb/db.py), [`frontend/app.py`](frontend/app.py) y [`requirements.txt`](requirements.txt) | Se configuró TLS/`certifi` en MongoDB, timeouts de 60–90s en Streamlit, cabecera JWT en confirmación sandbox, ajuste de campo `name` en registro y compatibilidad Linux en Render. |
| [`tests/test_avance3.py`](tests/test_avance3.py), [`README.md`](README.md) y [`Avance 3.md`](Avance%203.md) | Se creó la suite de pruebas automatizadas del Avance 3 y se publicaron los enlaces activos de Render y la documentación técnica. |

## 9. Capturas de funcionamiento


<img width="957" height="503" alt="image" src="https://github.com/user-attachments/assets/b332d6b8-aab4-4423-b4c0-4a424f30afa7" />
<img width="959" height="499" alt="image" src="https://github.com/user-attachments/assets/bfac4cba-5f15-45c8-9764-929e3da7914c" />
<img width="958" height="497" alt="image" src="https://github.com/user-attachments/assets/f56cdc92-8712-418e-acac-fac476d695f3" />
<img width="950" height="438" alt="image" src="https://github.com/user-attachments/assets/d3384ecf-0862-4a57-8d1a-3520ef1ab456" />
<img width="959" height="370" alt="image" src="https://github.com/user-attachments/assets/ff2316c2-1344-46f8-8e5a-2f59b905a6e9" />
<img width="959" height="449" alt="image" src="https://github.com/user-attachments/assets/d58802b7-293d-4310-b0ce-a5fb16719915" />
<br>
vista del chatbot e inicio de sesion:
<br>
<img width="579" height="141" alt="image" src="https://github.com/user-attachments/assets/8bda2b3c-01d8-424a-9622-fb9ea96d5fdb" />
<img width="947" height="438" alt="image" src="https://github.com/user-attachments/assets/2ccc0339-4d43-4e7e-812f-cb716dbfbb09" />
<img width="945" height="419" alt="image" src="https://github.com/user-attachments/assets/e7e0a37f-6487-4638-99fb-769c2f156d9b" />

Funcionamiento del chatbot:
<img width="1600" height="751" alt="image" src="https://github.com/user-attachments/assets/b2018038-482e-4496-90eb-3f4fe38a67ac" />

Método de pago: 
<img width="955" height="447" alt="image" src="https://github.com/user-attachments/assets/4ad914de-f3c1-488b-8d72-17999365af5a" />
<img width="1600" height="660" alt="image" src="https://github.com/user-attachments/assets/6841fe9f-d80b-442d-8dbe-9608a579382b" />




