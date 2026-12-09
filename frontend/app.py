import os
import re
import requests
import streamlit as st


API_BASE_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")

st.set_page_config(
    page_title="Eventia — Asistente de Eventos",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
        .stApp {
            background: radial-gradient(circle at top right, #231914 0%, #111012 52%, #0c0c0e 100%);
            color: #f5efe8;
        }
        [data-testid="stSidebar"] {
            background-color: #171413;
            border-right: 1px solid #2b231e;
        }
        .eventia-hero {
            background: linear-gradient(135deg, rgba(217, 119, 6, 0.16), rgba(180, 83, 9, 0.06));
            border: 1px solid rgba(245, 158, 11, 0.28);
            border-radius: 16px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
        }
        .eventia-hero h1 {
            margin: 0;
            font-size: 1.9rem;
            color: #fff8f0;
            letter-spacing: -0.02em;
        }
        .eventia-hero p {
            margin: 0.35rem 0 0 0;
            color: #d6c7b8;
            font-size: 0.96rem;
        }
        .tool-pill {
            display: inline-block;
            background: rgba(245, 158, 11, 0.14);
            border: 1px solid rgba(245, 158, 11, 0.35);
            color: #fbbf24;
            padding: 0.18rem 0.6rem;
            border-radius: 999px;
            font-size: 0.78rem;
            margin-right: 0.35rem;
            margin-top: 0.35rem;
            font-family: monospace;
        }
        .status-card {
            background: #181514;
            border: 1px solid #2c241f;
            border-radius: 14px;
            padding: 1rem 1.15rem;
            margin-bottom: 0.75rem;
        }
        .stButton > button {
            border-radius: 10px;
            border: 1px solid rgba(245, 158, 11, 0.35);
            font-weight: 600;
        }
        .stButton > button[kind="primary"] {
            background: linear-gradient(135deg, #d97706, #b45309);
            color: #ffffff;
            border: none;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

for key, default in {
    "token": None,
    "user": None,
    "messages": [],
    "last_session_id": None,
    "last_checkout": None,
    "last_payment_confirmation": None,
    "chat_draft": "",
    "pending_draft": None,
}.items():
    if key not in st.session_state:
        st.session_state[key] = default


def _is_valid_email(email_str: str) -> bool:
    return bool(re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email_str.strip()))


def api_headers() -> dict:
    if not st.session_state.token:
        return {}
    return {"Authorization": f"Bearer {st.session_state.token}"}


def check_api_health() -> bool:
    try:
        res = requests.get(f"{API_BASE_URL}/health", timeout=60)
        return res.status_code == 200
    except requests.RequestException:
        return False


def fetch_current_user() -> None:
    if not st.session_state.token:
        st.session_state.user = None
        return
    prev_plan = (st.session_state.user or {}).get("plan")
    prev_status = (st.session_state.user or {}).get("subscription_status")
    try:
        res = requests.get(f"{API_BASE_URL}/auth/me", headers=api_headers(), timeout=6)
        if res.status_code == 200:
            user_data = res.json()
            if prev_plan and "premium" in str(prev_plan).lower() and str(user_data.get("plan", "free")).lower() == "free":
                user_data["plan"] = prev_plan
                if prev_status:
                    user_data["subscription_status"] = prev_status
            st.session_state.user = user_data
        else:
            st.session_state.token = None
            st.session_state.user = None
    except requests.RequestException:
        st.session_state.user = None


def send_chat_prompt(prompt_text: str) -> None:
    cleaned = (prompt_text or "").strip()
    if not cleaned:
        return
    if not st.session_state.token:
        st.warning("Inicia sesión en la barra lateral para consultar al asistente.")
        return

    st.session_state.messages.append({"role": "user", "content": cleaned, "tools": []})
    try:
        res = requests.post(
            f"{API_BASE_URL}/chat/message",
            json={"message": cleaned},
            headers=api_headers(),
            timeout=90,
        )
        if res.status_code == 200:
            data = res.json()
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": data.get("reply", "Sin respuesta."),
                    "tools": data.get("tools_used", []),
                }
            )
        else:
            detail = res.json().get("detail", res.text)
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": f"⚠️ Error del servidor ({res.status_code}): {detail}",
                    "tools": [],
                }
            )
    except requests.RequestException as exc:
        st.session_state.messages.append(
            {
                "role": "assistant",
                "content": f"⚠️ No se pudo conectar con FastAPI en `{API_BASE_URL}`: {exc}",
                "tools": [],
            }
        )


with st.sidebar:
    st.markdown("### ✨ Eventia")
    api_ok = check_api_health()
    if api_ok:
        st.success(f"API conectada · `{API_BASE_URL}`")
    else:
        st.error(f"API sin conexión en `{API_BASE_URL}`")

    st.divider()

    if st.session_state.token and not st.session_state.user:
        fetch_current_user()

    if st.session_state.user:
        user_info = st.session_state.user
        display_name = user_info.get("full_name") or user_info.get("email") or "Usuario"
        user_email = user_info.get("email", "")
        user_id = user_info.get("id", "")
        user_role = user_info.get("role", "client")
        user_plan = user_info.get("plan", "free")
        plan_label = "✨ Premium" if "premium" in str(user_plan).lower() else f"Plan: {user_plan}"
        st.markdown(
            f"""
            <div class="status-card">
                <div style="font-size:0.78rem;color:#fbbf24;font-weight:600;">SESIÓN ACTIVA · {user_role.upper()}</div>
                <div style="font-size:1.05rem;font-weight:700;color:#fff8f0;margin-top:0.2rem;">{display_name}</div>
                <div style="font-size:0.84rem;color:#c7b8a9;">{user_email}</div>
                <div style="font-size:0.82rem;color:#fbbf24;margin-top:0.25rem;">{plan_label} ({user_plan})</div>
                <div style="font-size:0.75rem;color:#9e8f82;margin-top:0.35rem;">ID: <code>{user_id}</code></div>
            </div>
            """,
            unsafe_allow_html=True,
        )
        if st.button("Cerrar sesión", use_container_width=True):
            st.session_state.token = None
            st.session_state.user = None
            st.session_state.messages = []
            st.session_state.last_payment_confirmation = None
            st.session_state["pending_draft"] = ""
            st.rerun()
    else:
        auth_tab1, auth_tab2 = st.tabs(["Iniciar sesión", "Registrarse"])
        with auth_tab1:
            with st.form("login_form"):
                email = st.text_input("Correo electrónico", placeholder="usuario@eventia.com")
                password = st.text_input("Contraseña", type="password")
                submitted = st.form_submit_button("Entrar", type="primary", use_container_width=True)
                if submitted:
                    if not email.strip() or not password:
                        st.error("Ingresa tu correo y contraseña.")
                    else:
                        try:
                            res = requests.post(
                                f"{API_BASE_URL}/auth/login",
                                json={"email": email.strip(), "password": password},
                                timeout=60,
                            )
                            if res.status_code == 200:
                                token_val = res.json().get("access_token")
                                st.session_state.token = token_val
                                fetch_current_user()
                                st.success("Sesión iniciada.")
                                st.rerun()
                            else:
                                st.error(res.json().get("detail", "Credenciales inválidas."))
                        except requests.RequestException as exc:
                            st.error(f"Error de red: {exc}")

        with auth_tab2:
            with st.form("register_form"):
                reg_name = st.text_input("Nombre completo", placeholder="Carlos López")
                reg_email = st.text_input("Correo", placeholder="nuevo@eventia.com")
                reg_password = st.text_input("Contraseña", type="password")
                reg_submit = st.form_submit_button("Crear cuenta", use_container_width=True)
                if reg_submit:
                    clean_name = reg_name.strip()
                    clean_email = reg_email.strip()
                    if not clean_name:
                        st.error("Escribe tu nombre completo.")
                    elif not clean_email or not _is_valid_email(clean_email):
                        st.error("Ingresa un correo electrónico válido.")
                    elif not reg_password or len(reg_password) < 4:
                        st.error("Ingresa una contraseña de al menos 4 caracteres.")
                    else:
                        try:
                            res = requests.post(
                                f"{API_BASE_URL}/auth/register",
                                json={
                                    "name": clean_name,
                                    "email": clean_email,
                                    "password": reg_password,
                                },
                                timeout=60,
                            )
                            if res.status_code in (200, 201):
                                st.success("Cuenta creada. Ahora inicia sesión en la pestaña anterior.")
                            else:
                                st.error(res.json().get("detail", "No se pudo registrar."))
                        except requests.RequestException as exc:
                            st.error(f"Error de red: {exc}")


st.markdown(
    """
    <div class="eventia-hero">
        <h1>Eventia · Asistente Inteligente de Eventos</h1>
        <p>Consulta paquetes, revisa disponibilidad, gestiona reservaciones mediante MCP y administra suscripciones en modo sandbox.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

is_admin_user = (st.session_state.user or {}).get("role") == "admin"
tab_names = ["💬 Asistente IA & MCP", "💳 Suscripción y Pagos (Sandbox)"]
if is_admin_user:
    tab_names.append("🛡️ Admin Roles")

tabs = st.tabs(tab_names)
tab_chat, tab_payments = tabs[0], tabs[1]
tab_admin = tabs[2] if is_admin_user else None
with tab_chat:
    if st.session_state.get("pending_draft") is not None:
        st.session_state["chat_draft"] = st.session_state["pending_draft"]
        st.session_state["pending_draft"] = None

    st.caption("Herramientas MCP rápidas (6 herramientas activas + limpieza de vista)")

    row1_c1, row1_c2, row1_c3, row1_c4 = st.columns(4)
    with row1_c1:
        if st.button("📦 Paquetes", help="get_packages", use_container_width=True):
            st.session_state["pending_draft"] = "Muéstrame los paquetes y servicios adicionales disponibles."
            st.rerun()
    with row1_c2:
        if st.button("🗓️ Disponibilidad", help="check_availability", use_container_width=True):
            st.session_state["pending_draft"] = "Quiero checar la disponibilidad de "
            st.rerun()
    with row1_c3:
        if st.button("🧾 Cotizar", help="create_quotation", use_container_width=True):
            st.session_state["pending_draft"] = "Cotízame un evento con "
            st.rerun()
    with row1_c4:
        if st.button("📋 Mis reservas", help="get_reservations", use_container_width=True):
            st.session_state["pending_draft"] = "Consulta mis reservaciones registradas."
            st.rerun()

    row2_c1, row2_c2, row2_c3 = st.columns(3)
    with row2_c1:
        if st.button("➕ Reservar", help="create_reservation", use_container_width=True):
            st.session_state["pending_draft"] = "Quiero reservar "
            st.rerun()
    with row2_c2:
        if st.button("🔎 Detalle evento", help="get_event_details", use_container_width=True):
            st.session_state["pending_draft"] = "Muéstrame los detalles del evento "
            st.rerun()
    with row2_c3:
        if st.button("🧹 Limpiar vista del chat", use_container_width=True):
            st.session_state.messages = []
            st.session_state["pending_draft"] = ""
            st.rerun()

    st.divider()



    if not st.session_state.token:
        st.info("Inicia sesión desde la barra lateral izquierda para chatear con el asistente y usar las herramientas MCP.")

    is_premium_ui = "premium" in str((st.session_state.user or {}).get("plan", "free")).lower()
    visible_messages = st.session_state.messages if is_premium_ui else st.session_state.messages[-4:]
    if st.session_state.token and not is_premium_ui and len(st.session_state.messages) > 4:
        st.caption("Historial limitado en plan Gratis (últimos mensajes). Activa Premium para historial completo.")

    for msg in visible_messages:
        with st.chat_message(msg["role"]):
            st.write(msg["content"])
            tools = msg.get("tools") or []
            if tools:
                pills = "".join(f'<span class="tool-pill">🔧 {t}</span>' for t in tools)
                st.markdown(pills, unsafe_allow_html=True)

    col_input, col_btn = st.columns([6, 1])
    with col_input:
        current_prompt = st.text_input(
            "Mensaje",
            key="chat_draft",
            placeholder="Escribe tu consulta (ej. 'Quiero checar la disponibilidad de 15 de diciembre de 2026')...",
            label_visibility="collapsed",
        )
    with col_btn:
        if st.button("Enviar", type="primary", use_container_width=True):
            text_to_send = current_prompt
            st.session_state["pending_draft"] = ""
            send_chat_prompt(text_to_send)
            st.rerun()

with tab_payments:
    st.subheader("Plan Premium · Modo Sandbox / Pruebas")
    st.caption("Genera una sesión de prueba y confírmala para activar el estado de suscripción sin usar tarjetas reales.")

    if not st.session_state.token:
        st.warning("Inicia sesión primero para crear y confirmar sesiones de pago.")
    else:
        col_p1, col_p2 = st.columns(2)

        with col_p1:
            st.markdown("#### 1. Crear sesión de checkout")
            if st.button("Generar sesión de pago (Sandbox)", type="primary", use_container_width=True):
                try:
                    res = requests.post(
                        f"{API_BASE_URL}/payments/create-checkout-session",
                        headers=api_headers(),
                        timeout=60,
                    )
                    if res.status_code == 200:
                        checkout = res.json().get("checkout_session", {})
                        st.session_state.last_checkout = checkout
                        st.session_state.last_session_id = checkout.get("id")
                        st.success("Sesión sandbox creada.")
                    else:
                        st.error(res.json().get("detail", "Error al crear sesión."))
                except requests.RequestException as exc:
                    st.error(f"Error de red: {exc}")

            if st.session_state.last_checkout:
                st.json(st.session_state.last_checkout)

        with col_p2:
            st.markdown("#### 2. Confirmar pago en sandbox")
            default_uid = (st.session_state.user or {}).get("id", "")
            session_input = st.text_input(
                "Session ID",
                value=st.session_state.last_session_id or "",
                placeholder="cs_test_sandbox_...",
            )
            uid_input = st.text_input("User ID", value=default_uid)
            plan_input = st.selectbox("Plan", ["premium_monthly", "premium_annual"], index=0)

            if st.button("Confirmar pago y activar suscripción", use_container_width=True):
                try:
                    res = requests.post(
                        f"{API_BASE_URL}/payments/sandbox/confirm",
                        json={
                            "session_id": session_input.strip(),
                            "user_id": uid_input.strip(),
                            "plan_code": plan_input,
                        },
                        headers=api_headers(),
                        timeout=60,
                    )
                    if res.status_code == 200:
                        confirm_data = res.json()
                        st.session_state.last_payment_confirmation = confirm_data
                        if st.session_state.user is not None:
                            st.session_state.user["plan"] = confirm_data.get(
                                "plan_code", plan_input
                            )
                            st.session_state.user["subscription_status"] = confirm_data.get(
                                "subscription_status", "active"
                            )
                        fetch_current_user()
                        st.rerun()
                    else:
                        st.error(res.json().get("detail", "No se pudo confirmar el pago."))
                except requests.RequestException as exc:
                    st.error(f"Error de red: {exc}")

            if st.session_state.last_payment_confirmation:
                st.success("Pago confirmado y suscripción activada.")
                st.json(st.session_state.last_payment_confirmation)
            st.divider()
            st.markdown("#### 3. Cancelar suscripción")
            current_plan_val = str((st.session_state.user or {}).get("plan", "free")).lower()
            if "premium" in current_plan_val:
                if st.button("Cancelar suscripción actual", use_container_width=True):
                    try:
                        res = requests.post(
                            f"{API_BASE_URL}/payments/cancel-subscription",
                            headers=api_headers(),
                            timeout=60,
                        )
                        if res.status_code == 200:
                            st.session_state.last_payment_confirmation = None
                            if st.session_state.user is not None:
                                st.session_state.user["plan"] = "free"
                                st.session_state.user["subscription_status"] = "canceled"
                            fetch_current_user()
                            st.success("Suscripción cancelada; volviste al plan free.")
                            st.rerun()
                        else:
                            st.error(res.json().get("detail", "No se pudo cancelar."))
                    except requests.RequestException as exc:
                        st.error(f"Error de red: {exc}")
            else:
                st.caption("Tu cuenta actualmente está en plan `free`.")    
if tab_admin is not None:
    with tab_admin:
        st.subheader("Administración de roles (solo admin)")
        try:
            res = requests.get(f"{API_BASE_URL}/auth/users", headers=api_headers(), timeout=60)
            users_list = res.json() if res.status_code == 200 else []
        except requests.RequestException:
            users_list = []

        if users_list:
            st.dataframe(users_list, use_container_width=True)
            user_map = {f"{u['name']} ({u['email']}) — actual: {u['role']}": u["id"] for u in users_list}
            selected_label = st.selectbox("Selecciona usuario", list(user_map.keys()))
            new_role = st.selectbox("Nuevo rol", ["client", "staff", "admin"])
            if st.button("Actualizar rol", type="primary"):
                try:
                    upd = requests.post(
                        f"{API_BASE_URL}/auth/users/role",
                        json={"user_id": user_map[selected_label], "role": new_role},
                        headers=api_headers(),
                        timeout=60,
                    )
                    if upd.status_code == 200:
                        st.success("Rol actualizado correctamente.")
                        st.rerun()
                    else:
                        st.error(upd.json().get("detail", "Error al actualizar rol."))
                except requests.RequestException as exc:
                    st.error(f"Error de red: {exc}")
        else:
            st.info("No se pudieron cargar los usuarios.")    

        