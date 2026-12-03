import base64
import html
import os
import streamlit as st
import pandas as pd
import database as db
import notificaciones as notif

try:
    import reportes as rep
    REPORTES_DISPONIBLE = True
except ImportError:
    REPORTES_DISPONIBLE = False

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CARPETA_ASSETS = os.path.join(BASE_DIR, "assets")
CARPETA_DOCS = os.path.join(BASE_DIR, "documentos")
logo_encontrado = None

for ext in ["png", "jpg", "jpeg", "webp"]:
    ruta = os.path.join(CARPETA_ASSETS, f"logo.{ext}")
    if os.path.exists(ruta):
        logo_encontrado = ruta
        break

st.set_page_config(
    page_title="Sistema de Gestión de Matrículas",
    page_icon=logo_encontrado if logo_encontrado else None,
    layout="wide"
)

REGLAS_BECAS = {
    "Sin Beca": (0.0, False),
    "Beca E (25%)": (0.25, False),
    "Beca D (50%)": (0.50, False),
    "Beca C (75%)": (0.75, False),
    "Beca B (100% cursos)": (1.0, False),
    "Beca A (100% cursos + Matrícula Base)": (1.0, True),
    "Beca Estudiante de Honor (100% cursos)": (1.0, False),
}

DIAS_SEMANA = ["Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"]
HORAS_CLASE = [
    "1:00 p.m.", "2:00 p.m.", "3:00 p.m.", "4:00 p.m.", "5:00 p.m.",
    "6:00 p.m.", "7:00 p.m.", "8:00 p.m.", "9:00 p.m.", "10:00 p.m.",
    "8:00 a.m.", "9:00 a.m.", "10:00 a.m.", "11:00 a.m.", "12:00 p.m."
]
MODALIDADES = ["Virtual", "Presencial", "Híbrido"]

DEFAULT_AVATAR_SVG = """
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128">
  <circle cx="64" cy="64" r="64" fill="#1E293B"/>
  <circle cx="64" cy="48" r="22" fill="#94A3B8"/>
  <path d="M24 114c6-24 22-36 40-36s34 12 40 36" fill="#94A3B8"/>
</svg>
"""
DEFAULT_AVATAR_B64 = base64.b64encode(DEFAULT_AVATAR_SVG.encode("utf-8")).decode("utf-8")


def obtener_src_avatar(foto_b64):
    if foto_b64:
        return f"data:image/png;base64,{foto_b64}"
    return f"data:image/svg+xml;base64,{DEFAULT_AVATAR_B64}"


def ir_a_modulo(nombre_modulo):
    st.session_state["modulo_activo"] = nombre_modulo


@st.cache_resource
def inicializar_bd_una_vez():
    return db.inicializar_tablas()


@st.dialog("Detalle del Curso")
def mostrar_detalle_curso(curso_row):
    st.subheader(f"{curso_row['Código']} — {curso_row['Curso']}")
    st.caption(f"Período: {curso_row['Período']} | Modalidad: {curso_row['Modalidad']}")
    st.markdown("---")
    c1, c2 = st.columns(2)
    with c1:
        st.write(f"**Docente:** {curso_row['Profesor']}")
        st.write(f"**Horario:** {curso_row['Día']} {curso_row['Inicio']} - {curso_row['Fin']}")
        st.write(f"**Créditos:** {curso_row['Créditos']}")
    with c2:
        nota_txt = f"{float(curso_row['Nota']):.1f}" if pd.notna(curso_row["Nota"]) else "Pendiente"
        st.write(f"**Estado Académico:** {curso_row['Estado Académico']}")
        st.write(f"**Calificación:** {nota_txt}")
        st.write(f"**Estado de Pago:** {curso_row['Estado Pago']}")


# Estilos CSS Institucionales
st.markdown("""
    <style>
        .block-container {
            padding-top: 1.8rem;
            padding-bottom: 2rem;
        }

        [data-testid="stSidebar"] {
            background-color: #0E152B;
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] p,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] span {
            color: #FFFFFF !important;
        }
        [data-testid="stSidebar"] hr {
            border-color: rgba(255, 255, 255, 0.25);
        }

        .hero-banner {
            background: linear-gradient(135deg, #0E152B 0%, #1D4ED8 55%, #0F172A 100%);
            border: 1px solid rgba(96, 165, 250, 0.35);
            border-radius: 16px;
            padding: 2rem 2.2rem;
            margin-bottom: 1.5rem;
            box-shadow: 0 10px 25px rgba(0, 0, 0, 0.35);
        }
        .hero-badge {
            display: inline-block;
            background-color: rgba(255, 255, 255, 0.16);
            color: #E0F2FE;
            padding: 5px 14px;
            border-radius: 999px;
            font-size: 0.82rem;
            font-weight: 700;
            letter-spacing: 0.5px;
            margin-bottom: 0.75rem;
        }
        .hero-banner h1 {
            margin: 0 0 0.45rem 0;
            color: #FFFFFF;
            font-size: 2rem;
        }
        .hero-banner p {
            margin: 0;
            color: #DBEAFE;
            font-size: 1.02rem;
        }

        .promo-card {
            background-color: #161F38;
            border: 1px solid #263354;
            border-top: 4px solid #3574D4;
            border-radius: 12px;
            padding: 1.25rem 1.35rem;
            height: 100%;
            box-shadow: 0 4px 12px rgba(0, 0, 0, 0.22);
        }
        .promo-tag {
            display: inline-block;
            background-color: rgba(53, 116, 212, 0.22);
            color: #93C5FD;
            font-size: 0.75rem;
            font-weight: 700;
            padding: 3px 10px;
            border-radius: 6px;
            margin-bottom: 0.5rem;
        }
        .promo-card h4 {
            margin: 0.2rem 0 0.5rem 0;
            color: #FFFFFF;
        }
        .promo-card p {
            color: #CBD5E1;
            font-size: 0.92rem;
            margin-bottom: 0;
        }

        .info-card {
            background-color: #161F38;
            border: 1px solid #263354;
            border-left: 5px solid #3574D4;
            border-radius: 10px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1rem;
        }
        .info-card h4 {
            margin-top: 0;
            color: #60A5FA;
        }

        /* Tarjetas de Mis Cursos */
        .course-card {
            background-color: #161F38;
            border: 1px solid #263354;
            border-radius: 12px;
            overflow: hidden;
            margin-bottom: 0.65rem;
            box-shadow: 0 4px 14px rgba(0, 0, 0, 0.28);
        }
        .course-banner {
            height: 118px;
            position: relative;
        }
        .course-pattern-0 {
            background-color: #0D47A1;
            background-image:
                radial-gradient(circle at 20% 30%, rgba(59, 130, 246, 0.55) 0%, transparent 45%),
                radial-gradient(circle at 80% 70%, rgba(29, 78, 216, 0.65) 0%, transparent 50%),
                repeating-linear-gradient(60deg, rgba(255,255,255,0.06) 0px, rgba(255,255,255,0.06) 18px, transparent 18px, transparent 36px);
        }
        .course-pattern-1 {
            background-color: #15438B;
            background-image:
                linear-gradient(90deg, rgba(96,165,250,0.16) 50%, transparent 50%),
                linear-gradient(rgba(96,165,250,0.16) 50%, transparent 50%);
            background-size: 28px 28px;
        }
        .course-pattern-2 {
            background-color: #103A7A;
            background-image:
                repeating-linear-gradient(45deg, rgba(147,197,253,0.12) 0, rgba(147,197,253,0.12) 10px, transparent 10px, transparent 22px),
                repeating-linear-gradient(-45deg, rgba(37,99,235,0.22) 0, rgba(37,99,235,0.22) 10px, transparent 10px, transparent 22px);
        }
        .course-badge {
            position: absolute;
            left: 14px;
            bottom: 10px;
            background-color: #1E293B;
            color: #E2E8F0;
            font-size: 0.72rem;
            font-weight: 700;
            letter-spacing: 0.4px;
            padding: 4px 10px;
            border-radius: 4px;
            text-transform: uppercase;
            border: 1px solid rgba(148, 163, 184, 0.3);
        }
        .course-body {
            padding: 14px 16px 16px 16px;
            min-height: 138px;
        }
        .course-code {
            font-size: 0.78rem;
            color: #94A3B8;
            letter-spacing: 0.3px;
            margin-bottom: 4px;
        }
        .course-title {
            font-size: 1.05rem;
            font-weight: 700;
            color: #FFFFFF;
            margin-bottom: 8px;
            line-height: 1.3;
        }
        .course-meta {
            font-size: 0.84rem;
            color: #CBD5E1;
            margin-bottom: 4px;
        }
        .course-status {
            display: inline-block;
            margin-top: 6px;
            font-size: 0.74rem;
            font-weight: 600;
            padding: 2px 9px;
            border-radius: 999px;
            background-color: rgba(53, 116, 212, 0.22);
            color: #93C5FD;
        }
        .empty-courses-box {
            background-color: #161F38;
            border: 1px dashed #334155;
            border-radius: 14px;
            padding: 3rem 1.5rem;
            text-align: center;
            margin: 1.5rem 0;
        }
        .empty-courses-box h3 {
            color: #FFFFFF;
            margin-bottom: 0.4rem;
        }
        .empty-courses-box p {
            color: #94A3B8;
            margin-bottom: 0;
        }

        [data-testid="stMetric"] {
            background-color: #161F38;
            border: 1px solid #263354;
            border-left: 5px solid #3574D4;
            border-radius: 10px;
            padding: 16px 20px;
            box-shadow: 0 4px 10px rgba(0, 0, 0, 0.25);
        }
        [data-testid="stMetricLabel"] p {
            font-weight: 600;
            color: #CBD5E1 !important;
        }
        [data-testid="stMetricValue"] {
            color: #FFFFFF !important;
            font-weight: 700 !important;
        }

        [data-testid="stForm"] {
            background-color: #161F38;
            border: 1px solid #263354;
            border-radius: 10px;
            padding: 1.25rem;
        }

        .stButton > button,
        [data-testid="stFormSubmitButton"] > button {
            background-color: #3574D4;
            color: #FFFFFF !important;
            border: none;
            border-radius: 8px;
            font-weight: 600;
        }
        .stButton > button:hover,
        [data-testid="stFormSubmitButton"] > button:hover {
            background-color: #2563EB;
            color: #FFFFFF !important;
        }

        .avatar-sidebar {
            display: flex;
            align-items: center;
            gap: 12px;
            background: rgba(255, 255, 255, 0.1);
            padding: 10px 12px;
            border-radius: 12px;
            margin-bottom: 0.75rem;
        }
        .avatar-sidebar img {
            width: 46px;
            height: 46px;
            border-radius: 50%;
            object-fit: cover;
            border: 2px solid #93C5FD;
        }
        .avatar-perfil-box {
            display: flex;
            flex-direction: column;
            align-items: center;
            background-color: #161F38;
            border: 1px solid #263354;
            border-radius: 14px;
            padding: 1.5rem;
            text-align: center;
        }
        .avatar-perfil-box img {
            width: 135px;
            height: 135px;
            border-radius: 50%;
            object-fit: cover;
            border: 4px solid #3574D4;
            margin-bottom: 0.85rem;
        }
    </style>
""", unsafe_allow_html=True)

conectado, mensaje_bd = inicializar_bd_una_vez()

if not conectado:
    inicializar_bd_una_vez.clear()
    st.error("Sin conexión a PostgreSQL")
    st.error(mensaje_bd)
    st.stop()

if "usuario_actual" not in st.session_state:
    st.session_state["usuario_actual"] = None


# --- Pantalla de Login, Registro y Recuperación ---
if st.session_state["usuario_actual"] is None:
    if logo_encontrado:
        st.sidebar.image(logo_encontrado, width="stretch")
    st.sidebar.title("Gestión de Matrículas")
    st.sidebar.markdown("---")
    st.sidebar.info("Inicie sesión o cree una cuenta para acceder al sistema.")
    st.sidebar.success("Conectado a PostgreSQL")

    _, col_centro, _ = st.columns([1, 1.6, 1])
    with col_centro:
        st.title("Acceso al Sistema")
        st.write("Universidad CENFOTEC — Portal de Gestión de Matrículas")

        tab_login, tab_registro, tab_recuperar = st.tabs([
            "Iniciar Sesión", "Crear Cuenta", "Recuperar Contraseña"
        ])

        with tab_login:
            with st.form("form_login"):
                st.subheader("Ingrese sus credenciales")
                user_login = st.text_input("Usuario", placeholder="ej. jchacon")
                pass_login = st.text_input("Contraseña", type="password")
                btn_login = st.form_submit_button("Acceder", width="stretch")

                if btn_login:
                    if user_login.strip() and pass_login:
                        usuario_db, err = db.verificar_usuario(user_login.strip(), pass_login)
                        if err:
                            st.error(err)
                        elif usuario_db:
                            st.session_state["usuario_actual"] = {
                                "id": usuario_db[0],
                                "usuario": usuario_db[1],
                                "nombre": usuario_db[2],
                                "rol": usuario_db[3],
                                "estudiante_id": usuario_db[4],
                                "correo": usuario_db[5],
                                "foto_perfil": usuario_db[6]
                            }
                            st.session_state["modulo_activo"] = "Inicio"
                            st.rerun()
                        else:
                            st.error("Usuario o contraseña incorrectos.")
                    else:
                        st.warning("Por favor, ingrese su usuario y contraseña.")

        with tab_registro:
            rol_reg = st.radio("Tipo de cuenta:", ["Estudiante", "Administrador"], horizontal=True)
            with st.form("form_registro", clear_on_submit=True):
                st.subheader(f"Registrar cuenta de {rol_reg}")
                reg_codigo_inv = None

                if rol_reg == "Estudiante":
                    col_r1, col_r2 = st.columns(2)
                    with col_r1:
                        reg_ident = st.text_input("Identificación (Cédula / ID)", placeholder="ej. 2-0845-0123")
                        reg_nombre = st.text_input("Nombre", placeholder="ej. María")
                    with col_r2:
                        reg_apellidos = st.text_input("Apellidos", placeholder="ej. Pérez Rojas")
                        reg_correo = st.text_input("Correo Electrónico", placeholder="ej. maria@correo.com")
                else:
                    reg_ident, reg_apellidos = None, None
                    reg_nombre = st.text_input("Nombre completo", placeholder="ej. Joshua Chacón")
                    reg_correo = st.text_input("Correo Electrónico", placeholder="ej. admin@ucenfotec.ac.cr")
                    reg_codigo_inv = st.text_input(
                        "Código de invitación de Administrador",
                        placeholder="ej. ADM-7K4M-9P2X",
                        help="Solicite un código de un solo uso a un administrador activo."
                    )

                reg_usuario = st.text_input("Nombre de usuario", placeholder="ej. mperez (sin espacios)")
                reg_pass = st.text_input("Contraseña (mínimo 6 caracteres)", type="password")
                reg_pass2 = st.text_input("Confirmar contraseña", type="password")
                btn_reg = st.form_submit_button("Crear Cuenta", width="stretch")

                if btn_reg:
                    u_limpio = reg_usuario.strip()
                    n_limpio = reg_nombre.strip()
                    c_limpio = reg_correo.strip() if reg_correo else ""

                    campos_ok = bool(n_limpio and u_limpio and reg_pass and reg_pass2 and c_limpio)
                    if rol_reg == "Estudiante":
                        campos_ok = campos_ok and bool(reg_ident.strip() and reg_apellidos.strip())
                    else:
                        campos_ok = campos_ok and bool(reg_codigo_inv and reg_codigo_inv.strip())

                    if not campos_ok:
                        st.warning("Complete todos los campos obligatorios para registrarse.")
                    elif "@" not in c_limpio:
                        st.warning("Ingrese un correo electrónico válido.")
                    elif " " in u_limpio:
                        st.warning("El nombre de usuario no puede contener espacios.")
                    elif len(u_limpio) < 4:
                        st.warning("El nombre de usuario debe tener al menos 4 caracteres.")
                    elif len(reg_pass) < 6:
                        st.warning("La contraseña debe tener al menos 6 caracteres.")
                    elif reg_pass != reg_pass2:
                        st.error("Las contraseñas no coinciden.")
                    else:
                        exito, msg = db.registrar_usuario(
                            u_limpio,
                            n_limpio,
                            reg_pass,
                            rol=rol_reg,
                            identificacion=reg_ident.strip() if reg_ident else None,
                            apellidos=reg_apellidos.strip() if reg_apellidos else None,
                            correo=c_limpio,
                            codigo_invitacion=reg_codigo_inv.strip() if reg_codigo_inv else None
                        )
                        if exito:
                            st.success(msg)
                            nombre_completo_mail = f"{n_limpio} {reg_apellidos.strip()}".strip() if rol_reg == "Estudiante" else n_limpio
                            enviado, msg_mail = notif.enviar_correo_bienvenida(
                                c_limpio, nombre_completo_mail, u_limpio, rol_reg, ruta_logo=logo_encontrado
                            )
                            if enviado:
                                st.info("Se envió un correo de bienvenida a su dirección registrada.")
                            else:
                                st.caption(f"Nota de correo: {msg_mail}")
                        else:
                            if "unique" in msg.lower() or "duplicate" in msg.lower():
                                st.error("El nombre de usuario o correo ya está registrado. Intente con otro.")
                            else:
                                st.error(msg)

        with tab_recuperar:
            st.subheader("Paso 1: Solicitar código de verificación")
            with st.form("form_solicitar_codigo"):
                ident_rec = st.text_input(
                    "Usuario o correo electrónico registrado",
                    placeholder="ej. mperez o maria@correo.com"
                )
                btn_enviar_cod = st.form_submit_button("Enviar código al correo", width="stretch")

                if btn_enviar_cod:
                    if not ident_rec.strip():
                        st.warning("Ingrese su usuario o correo electrónico.")
                    else:
                        ok_cod, datos_rec, msg_cod = db.generar_codigo_recuperacion(ident_rec.strip())
                        if not ok_cod:
                            st.error(msg_cod)
                        else:
                            enviado, msg_mail = notif.enviar_correo_recuperacion(
                                destinatario=datos_rec["correo"],
                                nombre=datos_rec["nombre"],
                                codigo=datos_rec["codigo"],
                                minutos_validez=15,
                                ruta_logo=logo_encontrado
                            )
                            if enviado:
                                st.session_state["rec_ident_sugerido"] = ident_rec.strip()
                                st.success(
                                    f"Se envió un código aleatorio de 6 dígitos a {datos_rec['correo']}. "
                                    "Tiene una validez de 15 minutos."
                                )
                            else:
                                st.error(msg_mail)

            st.markdown("---")
            st.subheader("Paso 2: Ingresar código y definir nueva contraseña")
            with st.form("form_confirmar_recuperacion", clear_on_submit=True):
                ident_conf = st.text_input(
                    "Usuario o correo electrónico",
                    value=st.session_state.get("rec_ident_sugerido", ""),
                    placeholder="ej. mperez o maria@correo.com"
                )
                codigo_ing = st.text_input("Código de 6 dígitos recibido por correo", max_chars=6)
                nueva_p1 = st.text_input("Nueva contraseña (mínimo 6 caracteres)", type="password")
                nueva_p2 = st.text_input("Confirmar nueva contraseña", type="password")
                btn_restablecer = st.form_submit_button("Restablecer Contraseña", width="stretch")

                if btn_restablecer:
                    if not (ident_conf.strip() and codigo_ing.strip() and nueva_p1 and nueva_p2):
                        st.warning("Complete todos los campos.")
                    elif len(nueva_p1) < 6:
                        st.warning("La nueva contraseña debe tener al menos 6 caracteres.")
                    elif nueva_p1 != nueva_p2:
                        st.error("Las contraseñas no coinciden.")
                    else:
                        ok_res, msg_res = db.restablecer_password_con_codigo(
                            ident_conf.strip(), codigo_ing.strip(), nueva_p1
                        )
                        if ok_res:
                            st.session_state.pop("rec_ident_sugerido", None)
                            st.success(msg_res)
                        else:
                            st.error(msg_res)

    st.stop()


# --- Sesión Activa y Menú según Rol ---
usuario_actual = st.session_state["usuario_actual"]
es_admin = usuario_actual["rol"] == "Administrador"
mi_est_id = usuario_actual.get("estudiante_id")

if logo_encontrado:
    st.sidebar.image(logo_encontrado, width="stretch")
else:
    st.sidebar.warning(f"No se encontró logo.(png/jpg) en: {CARPETA_ASSETS}")

avatar_src = obtener_src_avatar(usuario_actual.get("foto_perfil"))
st.sidebar.markdown(f"""
    <div class="avatar-sidebar">
        <img src="{avatar_src}" alt="Avatar"/>
        <div>
            <div style="font-weight:700; font-size:0.95rem; color:#FFFFFF;">{html.escape(usuario_actual['nombre'])}</div>
            <div style="font-size:0.78rem; color:#DBEAFE;">@{html.escape(usuario_actual['usuario'])} • {html.escape(usuario_actual['rol'])}</div>
        </div>
    </div>
""", unsafe_allow_html=True)

if es_admin:
    menu_opciones = [
        "Inicio", "Estudiantes", "Carreras", "Cursos",
        "Matrículas", "Horario y Expediente", "Aranceles",
        "Becas", "Pagos", "Gestión de Accesos", "Mi Perfil"
    ]
else:
    menu_opciones = [
        "Inicio", "Mis cursos", "Carreras", "Cursos", "Matrículas",
        "Horario y Expediente", "Aranceles", "Becas", "Pagos", "Mi Perfil"
    ]

if "modulo_activo" not in st.session_state or st.session_state["modulo_activo"] not in menu_opciones:
    st.session_state["modulo_activo"] = "Inicio"

opcion = st.sidebar.radio("Navegación:", menu_opciones, key="modulo_activo")

st.sidebar.markdown("---")
st.sidebar.success("Conectado a PostgreSQL")

if st.sidebar.button("Cerrar Sesión", width="stretch"):
    st.session_state["usuario_actual"] = None
    st.rerun()


# ==============================================================================
# MÓDULO: INICIO
# ==============================================================================
if opcion == "Inicio":
    if not es_admin and mi_est_id:
        pendientes, _ = db.obtener_matriculas_pendientes_estudiante(mi_est_id)
        beca_activa, _ = db.obtener_beca_aprobada_estudiante(mi_est_id)

        if pendientes:
            subtotal_pend = sum(p[4] for p in pendientes)
            st.warning(
                f"Tienes {len(pendientes)} curso(s) pendiente(s) de pago "
                f"(Subtotal cursos: ₡{subtotal_pend:,.0f}). Recuerda formalizar tu pago en el módulo Pagos."
            )
        if beca_activa:
            st.success(f"Beca activa aprobada: cuentas con {beca_activa}. Tu descuento se aplicará automáticamente al pagar.")
    elif es_admin:
        solicitudes_all, _ = db.obtener_solicitudes_beca()
        en_revision = [s for s in solicitudes_all if s[7] == "En Revisión"]
        if en_revision:
            st.info(f"Aviso Administrativo: Hay {len(en_revision)} solicitud(es) de beca esperando revisión del comité.")

    primer_nombre = html.escape(usuario_actual["nombre"].split()[0])
    subtitulo_hero = (
        "Gestiona tu matrícula, revisa tus cursos activos, consulta horarios vespertinos y controla tu expediente académico en un solo lugar."
        if not es_admin else
        "Panel institucional de gestión académica, oferta de carreras, cursos, comité de becas, control de accesos y matrículas."
    )
    st.markdown(f"""
        <div class="hero-banner">
            <span class="hero-badge">MATRÍCULA ABIERTA • I CUATRIMESTRE 2027</span>
            <h1>Hola, {primer_nombre}. Bienvenido al Portal Universitario</h1>
            <p>{subtitulo_hero}</p>
        </div>
    """, unsafe_allow_html=True)

    st.subheader("Accesos Rápidos")
    qa1, qa2, qa3, qa4 = st.columns(4)
    if es_admin:
        with qa1:
            st.button("Matricular Cursos", width="stretch", on_click=ir_a_modulo, args=("Matrículas",))
        with qa2:
            st.button("Horario y Expediente", width="stretch", on_click=ir_a_modulo, args=("Horario y Expediente",))
        with qa3:
            st.button("Gestión de Accesos", width="stretch", on_click=ir_a_modulo, args=("Gestión de Accesos",))
        with qa4:
            st.button("Gestión de Becas", width="stretch", on_click=ir_a_modulo, args=("Becas",))
    else:
        with qa1:
            st.button("Mis cursos", width="stretch", on_click=ir_a_modulo, args=("Mis cursos",))
        with qa2:
            st.button("Matricular Cursos", width="stretch", on_click=ir_a_modulo, args=("Matrículas",))
        with qa3:
            st.button("Ver Mi Horario", width="stretch", on_click=ir_a_modulo, args=("Horario y Expediente",))
        with qa4:
            st.button("Solicitar Beca", width="stretch", on_click=ir_a_modulo, args=("Becas",))

    st.markdown("---")

    st.subheader("Destacados Académicos y Novedades")
    p1, p2, p3 = st.columns(3)
    with p1:
        st.markdown("""
            <div class="promo-card">
                <span class="promo-tag">TÉCNICO DESTACADO</span>
                <h4>Especialista en Data Analyst</h4>
                <p>Domina SQL, Python y visualización de datos en modalidad <strong>100% Virtual</strong>. Horario nocturno ideal para estudiantes que trabajan (6:00 p.m. - 9:00 p.m.).</p>
            </div>
        """, unsafe_allow_html=True)
    with p2:
        st.markdown("""
            <div class="promo-card">
                <span class="promo-tag">CARRERA DE ALTA DEMANDA</span>
                <h4>Ingeniería en Software y Ciencia de Datos</h4>
                <p>Planes actualizados de 10 cuatrimestres con laboratorios prácticos, acompañamiento docente y bolsa de empleo con empresas tecnológicas líderes.</p>
            </div>
        """, unsafe_allow_html=True)
    with p3:
        st.markdown("""
            <div class="promo-card">
                <span class="promo-tag">EVENTO GRATUITO</span>
                <h4>Feria de Empleo y Talleres Tech 2027</h4>
                <p>Participa en sesiones de preparación de CV, entrevistas técnicas y charlas con reclutadores. Exclusivo para estudiantes activos con matrícula al día.</p>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("---")

    col_cal, col_docs = st.columns([1.2, 1])

    with col_cal:
        st.subheader("Fechas Clave — I Cuatrimestre 2027")
        df_fechas = pd.DataFrame([
            {"Hito Académico": "Matrícula Ordinaria (Web)", "Fecha": "11 al 22 de enero, 2027"},
            {"Hito Académico": "Recepción de Solicitudes de Beca", "Fecha": "Hasta el 20 de enero, 2027"},
            {"Hito Académico": "Inicio de Lecciones", "Fecha": "Lunes 25 de enero, 2027"},
            {"Hito Académico": "Fecha Límite de Pago Ordinario", "Fecha": "Viernes 29 de enero, 2027"},
            {"Hito Académico": "Retiro de Materias sin Penalización", "Fecha": "Hasta el 5 de febrero, 2027"},
        ])
        st.dataframe(df_fechas, width="stretch", hide_index=True)

    with col_docs:
        st.subheader("Centro de Documentos y Reglamentos")
        st.caption("Descarga reglamentos oficiales, guías de matrícula y formularios.")

        mime_map = {
            ".pdf": "application/pdf",
            ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ".doc": "application/msword",
            ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        }

        archivos_encontrados = []
        if os.path.exists(CARPETA_DOCS):
            for nombre_arch in sorted(os.listdir(CARPETA_DOCS)):
                ext = os.path.splitext(nombre_arch)[1].lower()
                if ext in mime_map:
                    archivos_encontrados.append((nombre_arch, ext))

        if archivos_encontrados:
            for nombre_arch, ext in archivos_encontrados:
                ruta_arch = os.path.join(CARPETA_DOCS, nombre_arch)
                with open(ruta_arch, "rb") as f:
                    st.download_button(
                        label=f"Descargar {nombre_arch}",
                        data=f.read(),
                        file_name=nombre_arch,
                        mime=mime_map[ext],
                        width="stretch"
                    )
        else:
            st.info(
                "Aún no hay documentos cargados en la carpeta documentos/. "
                "Coloca ahí cualquier archivo .pdf o .docx y aparecerá aquí automáticamente para descarga."
            )

    st.markdown("---")

    st.subheader("Preguntas Frecuentes y Soporte")
    with st.expander("¿Cómo realizo el pago de mi matrícula por SINPE Móvil?"):
        st.write(
            "Una vez matriculados tus cursos, ingresa al módulo Pagos, verifica el monto total "
            "(con tu descuento de beca aplicado si corresponde), realiza la transferencia al SINPE institucional "
            "e ingresa el número de comprobante para registrar tu pago y descargar tu boleta oficial en PDF."
        )
    with st.expander("¿Cuántos créditos puedo matricular por cuatrimestre?"):
        st.write(
            f"El bloque máximo permitido es de {db.MAX_CREDITOS_PERIODO} créditos por período "
            "(equivalente a 4 cursos regulares de 4 créditos). Además, el sistema bloquea automáticamente "
            "cualquier choque de horario."
        )
    with st.expander("¿Cómo solicito una beca socioeconómica o de honor?"):
        st.write(
            "Dirígete al módulo Becas -> Solicitar Beca, completa la justificación y adjunta tus comprobantes digitales. "
            "Cuando el comité apruebe tu categoría (A, B, C, D, E o Honor), el descuento se aplicará de forma automática en tus pagos."
        )
    with st.expander("¿Dónde contacto a Registro o Soporte Estudiantil?"):
        st.write(
            "Correo de Registro: registro@ucenfotec.ac.cr  |  "
            "Tesorería y Pagos: cobros@ucenfotec.ac.cr  |  "
            "Horario de atención: Lunes a Viernes de 8:00 a.m. a 7:00 p.m."
        )


# ==============================================================================
# MÓDULO: MIS CURSOS (Panel de Estudiante estilo Portal Universitario)
# ==============================================================================
elif opcion == "Mis cursos" and not es_admin:
    st.title("Mis cursos")
    st.subheader("Vista general de curso")

    if not mi_est_id:
        st.warning("Tu usuario no está vinculado a un expediente de estudiante.")
        st.stop()

    expediente, err_exp = db.obtener_expediente_estudiante(mi_est_id, "Todos")
    if err_exp:
        st.error(err_exp)
        st.stop()

    if not expediente:
        st.markdown("""
            <div class="empty-courses-box">
                <h3>Ningún curso activo</h3>
                <p>Actualmente no tienes cursos matriculados en el sistema. Puedes inscribir tus materias desde el módulo de Matrículas.</p>
            </div>
        """, unsafe_allow_html=True)
        _, col_btn, _ = st.columns([1.2, 1, 1.2])
        with col_btn:
            st.button("Ir a Matrículas", width="stretch", on_click=ir_a_modulo, args=("Matrículas",))
    else:
        df_cursos = pd.DataFrame(
            expediente,
            columns=[
                "ID Mat", "Período", "Código", "Curso", "Créditos", "Día",
                "Inicio", "Fin", "Modalidad", "Profesor", "Nota",
                "Estado Académico", "Estado Pago"
            ]
        )
        df_cursos["Inicio"] = df_cursos["Inicio"].apply(db.formatear_hora_12h)
        df_cursos["Fin"] = df_cursos["Fin"].apply(db.formatear_hora_12h)

        col_f1, col_f2, col_f3 = st.columns([1.2, 1.4, 1.2])
        with col_f1:
            filtro_estado = st.selectbox(
                "Estado",
                ["Todos", "En curso", "Aprobado", "Reprobado"]
            )
        with col_f2:
            busqueda_curso = st.text_input(
                "Buscar",
                placeholder="Buscar por código, curso o docente"
            )
        with col_f3:
            orden = st.selectbox(
                "Ordenar por",
                ["Nombre del curso", "Código", "Período"]
            )

        df_filtrado = df_cursos.copy()
        if filtro_estado != "Todos":
            df_filtrado = df_filtrado[df_filtrado["Estado Académico"] == filtro_estado]

        if busqueda_curso.strip():
            q = busqueda_curso.strip().lower()
            df_filtrado = df_filtrado[
                df_filtrado.apply(
                    lambda r: q in f"{r['Código']} {r['Curso']} {r['Profesor']} {r['Período']}".lower(),
                    axis=1
                )
            ]

        if orden == "Nombre del curso":
            df_filtrado = df_filtrado.sort_values(by="Curso", ascending=True)
        elif orden == "Código":
            df_filtrado = df_filtrado.sort_values(by="Código", ascending=True)
        else:
            df_filtrado = df_filtrado.sort_values(by="Período", ascending=False)

        st.markdown("---")

        if df_filtrado.empty:
            st.markdown("""
                <div class="empty-courses-box">
                    <h3>Ningún curso activo</h3>
                    <p>No se encontraron cursos que coincidan con el filtro o búsqueda seleccionada.</p>
                </div>
            """, unsafe_allow_html=True)
        else:
            filas = df_filtrado.to_dict("records")
            for idx_fila in range(0, len(filas), 3):
                cols = st.columns(3)
                for col_idx, curso in enumerate(filas[idx_fila:idx_fila + 3]):
                    patron_idx = (idx_fila + col_idx) % 3
                    etiqueta_sup = f"{curso['Período']} • {curso['Modalidad']}"
                    with cols[col_idx]:
                        st.markdown(f"""
                            <div class="course-card">
                                <div class="course-banner course-pattern-{patron_idx}">
                                    <span class="course-badge">{html.escape(etiqueta_sup)}</span>
                                </div>
                                <div class="course-body">
                                    <div class="course-code">{html.escape(str(curso['Código']))}</div>
                                    <div class="course-title">{html.escape(str(curso['Curso']))}</div>
                                    <div class="course-meta">{html.escape(str(curso['Profesor']))}</div>
                                    <div class="course-meta">{html.escape(str(curso['Día']))} {html.escape(str(curso['Inicio']))} - {html.escape(str(curso['Fin']))}</div>
                                    <span class="course-status">{html.escape(str(curso['Estado Académico']))}</span>
                                </div>
                            </div>
                        """, unsafe_allow_html=True)
                        if st.button("Ver curso", key=f"ver_curso_{curso['ID Mat']}", width="stretch"):
                            mostrar_detalle_curso(curso)


# ==============================================================================
# MÓDULO: ESTUDIANTES (Solo Admin)
# ==============================================================================
elif opcion == "Estudiantes" and es_admin:
    st.title("Módulo de Estudiantes")
    tab_lista, tab_crear, tab_editar = st.tabs(["Consultar y Exportar", "Registrar Nuevo", "Editar / Eliminar"])

    with tab_lista:
        datos, error = db.obtener_estudiantes()
        if error:
            st.error(error)
        elif datos:
            df = pd.DataFrame(datos, columns=["ID", "Identificación", "Nombre", "Apellidos", "Correo"])
            busqueda = st.text_input("Buscar estudiante por cédula, nombre o correo:")
            if busqueda:
                filtro = df.apply(
                    lambda row: busqueda.lower() in f"{row['Identificación']} {row['Nombre']} {row['Apellidos']} {row['Correo']}".lower(),
                    axis=1
                )
                df_mostrar = df[filtro]
            else:
                df_mostrar = df

            st.dataframe(df_mostrar, width="stretch", hide_index=True)

            if not df_mostrar.empty and REPORTES_DISPONIBLE:
                col_exp1, col_exp2, _ = st.columns([1, 1, 3])
                with col_exp1:
                    st.download_button(
                        "Exportar Excel",
                        data=rep.generar_excel(df_mostrar),
                        file_name="Estudiantes.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        width="stretch"
                    )
                with col_exp2:
                    st.download_button(
                        "Exportar PDF",
                        data=rep.generar_pdf_tabla("Listado de Estudiantes", df_mostrar),
                        file_name="Estudiantes.pdf",
                        mime="application/pdf",
                        width="stretch"
                    )
        else:
            st.info("No hay estudiantes registrados todavía.")

    with tab_crear:
        with st.form("form_estudiante", clear_on_submit=True):
            st.subheader("Registrar Nuevo Estudiante")
            col1, col2 = st.columns(2)
            with col1:
                identificacion = st.text_input("Identificación (Cédula / ID)")
                nombre = st.text_input("Nombre")
            with col2:
                apellidos = st.text_input("Apellidos")
                correo = st.text_input("Correo Electrónico")

            if st.form_submit_button("Guardar Estudiante"):
                if identificacion and nombre and apellidos and correo:
                    exito, msg = db.registrar_estudiante(
                        identificacion.strip(), nombre.strip(), apellidos.strip(), correo.strip()
                    )
                    if exito:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Por favor, complete todos los campos.")

    with tab_editar:
        datos, _ = db.obtener_estudiantes()
        if not datos:
            st.info("No hay estudiantes para editar o eliminar.")
        else:
            opciones = {f"{e[1]} - {e[2]} {e[3]}": e for e in datos}
            sel = st.selectbox("Seleccione un estudiante:", list(opciones.keys()))
            est = opciones[sel]

            with st.form("form_editar_estudiante"):
                col1, col2 = st.columns(2)
                with col1:
                    ed_id = st.text_input("Identificación", value=est[1])
                    ed_nom = st.text_input("Nombre", value=est[2])
                with col2:
                    ed_ape = st.text_input("Apellidos", value=est[3])
                    ed_cor = st.text_input("Correo Electrónico", value=est[4])

                if st.form_submit_button("Actualizar Estudiante"):
                    if ed_id and ed_nom and ed_ape and ed_cor:
                        exito, msg = db.actualizar_estudiante(
                            est[0], ed_id.strip(), ed_nom.strip(), ed_ape.strip(), ed_cor.strip()
                        )
                        if exito:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    else:
                        st.warning("Complete todos los campos.")

            st.markdown("---")
            if st.button("Eliminar Estudiante Seleccionado", type="primary"):
                exito, msg = db.eliminar_estudiante(est[0])
                if exito:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)


# ==============================================================================
# MÓDULO: CARRERAS
# ==============================================================================
elif opcion == "Carreras":
    st.title("Oferta de Carreras Universitarias")
    if es_admin:
        tab_lista, tab_crear, tab_editar = st.tabs(["Consultar y Exportar", "Crear Nueva", "Editar / Eliminar"])
    else:
        tab_lista = st.container()
        tab_crear = None
        tab_editar = None

    with tab_lista:
        datos, error = db.obtener_carreras()
        if error:
            st.error(error)
        elif datos:
            df = pd.DataFrame(datos, columns=["ID", "Código", "Nombre de la Carrera", "Duración", "Arancel (₡)"])
            busqueda = st.text_input("Buscar carrera por código o nombre:")
            df_mostrar = df[df.apply(lambda r: busqueda.lower() in f"{r['Código']} {r['Nombre de la Carrera']}".lower(), axis=1)].copy() if busqueda else df.copy()
            df_vista = df_mostrar.copy()
            df_vista["Arancel (₡)"] = df_vista["Arancel (₡)"].apply(lambda x: f"₡{x:,.0f}")
            st.dataframe(df_vista[["Código", "Nombre de la Carrera", "Duración", "Arancel (₡)"]], width="stretch", hide_index=True)

            if es_admin and not df_mostrar.empty and REPORTES_DISPONIBLE:
                col_exp1, col_exp2, _ = st.columns([1, 1, 3])
                with col_exp1:
                    st.download_button(
                        "Exportar Excel",
                        data=rep.generar_excel(df_mostrar),
                        file_name="Ofertas_academicas.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        width="stretch"
                    )
                with col_exp2:
                    st.download_button(
                        "Exportar PDF",
                        data=rep.generar_pdf_tabla("Oferta de Carreras", df_mostrar),
                        file_name="Ofertas_academicas.pdf",
                        mime="application/pdf",
                        width="stretch"
                    )
        else:
            st.info("No hay carreras registradas todavía.")

    if es_admin and tab_crear:
        with tab_crear:
            with st.form("form_carrera", clear_on_submit=True):
                col1, col2, col3, col4 = st.columns([1, 2, 1, 1])
                with col1:
                    codigo = st.text_input("Código (ej. CAR-TI)")
                with col2:
                    nombre = st.text_input("Nombre de la Carrera")
                with col3:
                    duracion = st.text_input("Duración", value="10 cuatrimestres")
                with col4:
                    arancel = st.number_input("Arancel (₡)", min_value=0, value=db.ARANCEL_CARRERA_DEFAULT, step=500)

                if st.form_submit_button("Guardar Carrera"):
                    if codigo and nombre and duracion:
                        exito, msg = db.registrar_carrera(codigo.strip(), nombre.strip(), duracion.strip(), int(arancel))
                        if exito:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)
                    else:
                        st.warning("Complete todos los campos.")

    if es_admin and tab_editar:
        with tab_editar:
            datos, _ = db.obtener_carreras()
            if not datos:
                st.info("No hay carreras para editar o eliminar.")
            else:
                opciones = {f"{c[1]} - {c[2]}": c for c in datos}
                sel = st.selectbox("Seleccione una carrera:", list(opciones.keys()))
                car = opciones[sel]

                with st.form("form_editar_carrera"):
                    col1, col2, col3, col4 = st.columns([1, 2, 1, 1])
                    with col1:
                        ed_cod = st.text_input("Código", value=car[1])
                    with col2:
                        ed_nom = st.text_input("Nombre", value=car[2])
                    with col3:
                        ed_dur = st.text_input("Duración", value=car[3])
                    with col4:
                        ed_ara = st.number_input("Arancel (₡)", min_value=0, value=int(car[4]), step=500)

                    if st.form_submit_button("Actualizar Carrera"):
                        exito, msg = db.actualizar_carrera(car[0], ed_cod.strip(), ed_nom.strip(), ed_dur.strip(), int(ed_ara))
                        if exito:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

                st.markdown("---")
                if st.button("Eliminar Carrera Seleccionada", type="primary"):
                    exito, msg = db.eliminar_carrera(car[0])
                    if exito:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)


# ==============================================================================
# MÓDULO: CURSOS
# ==============================================================================
elif opcion == "Cursos":
    st.title("Oferta de Cursos y Horarios")
    if es_admin:
        tab_lista, tab_crear, tab_editar = st.tabs(["Consultar y Exportar", "Crear Nuevo", "Editar / Eliminar"])
    else:
        tab_lista = st.container()
        tab_crear = None
        tab_editar = None

    with tab_lista:
        datos, error = db.obtener_cursos()
        if error:
            st.error(error)
        elif datos:
            df = pd.DataFrame(
                datos,
                columns=["ID", "Código", "Curso", "Créditos", "Cupo", "Matriculados", "Disponibles", "Arancel (₡)", "Día", "Inicio", "Fin", "Modalidad", "Profesor"]
            )
            df["Inicio"] = df["Inicio"].apply(db.formatear_hora_12h)
            df["Fin"] = df["Fin"].apply(db.formatear_hora_12h)

            busqueda = st.text_input("Buscar curso por código, nombre, día o profesor:")
            if busqueda:
                filtro = df.apply(
                    lambda r: busqueda.lower() in f"{r['Código']} {r['Curso']} {r['Día']} {r['Modalidad']} {r['Profesor']}".lower(),
                    axis=1
                )
                df_mostrar = df[filtro].copy()
            else:
                df_mostrar = df.copy()

            df_vista = df_mostrar.copy()
            df_vista["Horario"] = df_vista["Día"] + " " + df_vista["Inicio"] + " - " + df_vista["Fin"]
            df_vista["Arancel (₡)"] = df_vista["Arancel (₡)"].apply(lambda x: f"₡{x:,.0f}")
            st.dataframe(
                df_vista[["Código", "Curso", "Créditos", "Horario", "Modalidad", "Profesor", "Disponibles", "Arancel (₡)"]],
                width="stretch",
                hide_index=True
            )

            if es_admin and not df_mostrar.empty and REPORTES_DISPONIBLE:
                col_exp1, col_exp2, _ = st.columns([1, 1, 3])
                with col_exp1:
                    st.download_button(
                        "Exportar Excel",
                        data=rep.generar_excel(df_mostrar),
                        file_name="Cursos.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        width="stretch"
                    )
                with col_exp2:
                    st.download_button(
                        "Exportar PDF",
                        data=rep.generar_pdf_tabla("Oferta de Cursos", df_mostrar),
                        file_name="Cursos.pdf",
                        mime="application/pdf",
                        width="stretch"
                    )
        else:
            st.info("No hay cursos registrados todavía.")

    if es_admin and tab_crear:
        with tab_crear:
            with st.form("form_curso", clear_on_submit=True):
                st.subheader("Crear Nuevo Curso")
                c1, c2, c3, c4, c5 = st.columns([1, 2, 1, 1, 1])
                with c1:
                    codigo = st.text_input("Código (ej. SOFT-645)")
                with c2:
                    nombre = st.text_input("Nombre del Curso")
                with c3:
                    creditos = st.number_input("Créditos", min_value=1, max_value=12, value=4, step=1)
                with c4:
                    cupo_maximo = st.number_input("Cupo Máximo", min_value=1, max_value=200, value=30, step=1)
                with c5:
                    arancel = st.number_input("Arancel (₡)", min_value=0, value=db.ARANCEL_CURSO_DEFAULT, step=500)

                h1, h2, h3, h4, h5 = st.columns([1, 1, 1, 1, 2])
                with h1:
                    dia = st.selectbox("Día", DIAS_SEMANA)
                with h2:
                    hora_ini = st.selectbox("Hora Inicio", HORAS_CLASE, index=HORAS_CLASE.index("6:00 p.m."))
                with h3:
                    hora_fin = st.selectbox("Hora Fin", HORAS_CLASE, index=HORAS_CLASE.index("9:00 p.m."))
                with h4:
                    modalidad = st.selectbox("Modalidad", MODALIDADES)
                with h5:
                    profesor = st.text_input("Profesor", value="Por asignar")

                if st.form_submit_button("Guardar Curso"):
                    if codigo and nombre:
                        if db.hora_a_minutos(hora_ini) >= db.hora_a_minutos(hora_fin):
                            st.error("La hora de fin debe ser posterior a la hora de inicio.")
                        else:
                            exito, msg = db.registrar_curso(
                                codigo.strip(), nombre.strip(), int(creditos), int(cupo_maximo),
                                int(arancel), dia, hora_ini, hora_fin, modalidad, profesor.strip()
                            )
                            if exito:
                                st.success(msg)
                                st.rerun()
                            else:
                                st.error(msg)
                    else:
                        st.warning("Por favor, complete el código y el nombre del curso.")

    if es_admin and tab_editar:
        with tab_editar:
            datos, _ = db.obtener_cursos()
            if not datos:
                st.info("No hay cursos para editar o eliminar.")
            else:
                opciones = {
                    f"{c[1]} - {c[2]} ({c[8]} {db.formatear_hora_12h(c[9])} - {db.formatear_hora_12h(c[10])})": c
                    for c in datos
                }
                sel = st.selectbox("Seleccione un curso:", list(opciones.keys()))
                cur = opciones[sel]

                with st.form("form_editar_curso"):
                    c1, c2, c3, c4, c5 = st.columns([1, 2, 1, 1, 1])
                    with c1:
                        ed_cod = st.text_input("Código", value=cur[1])
                    with c2:
                        ed_nom = st.text_input("Nombre", value=cur[2])
                    with c3:
                        ed_cred = st.number_input("Créditos", min_value=1, max_value=12, value=int(cur[3]), step=1)
                    with c4:
                        ed_cupo = st.number_input("Cupo Máximo", min_value=1, max_value=200, value=int(cur[4]), step=1)
                    with c5:
                        ed_ara = st.number_input("Arancel (₡)", min_value=0, value=int(cur[7]), step=500)

                    h1, h2, h3, h4, h5 = st.columns([1, 1, 1, 1, 2])
                    with h1:
                        idx_dia = DIAS_SEMANA.index(cur[8]) if cur[8] in DIAS_SEMANA else 0
                        ed_dia = st.selectbox("Día", DIAS_SEMANA, index=idx_dia)
                    with h2:
                        ini_fmt = db.formatear_hora_12h(cur[9])
                        idx_ini = HORAS_CLASE.index(ini_fmt) if ini_fmt in HORAS_CLASE else HORAS_CLASE.index("6:00 p.m.")
                        ed_ini = st.selectbox("Hora Inicio", HORAS_CLASE, index=idx_ini)
                    with h3:
                        fin_fmt = db.formatear_hora_12h(cur[10])
                        idx_fin = HORAS_CLASE.index(fin_fmt) if fin_fmt in HORAS_CLASE else HORAS_CLASE.index("9:00 p.m.")
                        ed_fin = st.selectbox("Hora Fin", HORAS_CLASE, index=idx_fin)
                    with h4:
                        idx_mod = MODALIDADES.index(cur[11]) if cur[11] in MODALIDADES else 0
                        ed_mod = st.selectbox("Modalidad", MODALIDADES, index=idx_mod)
                    with h5:
                        ed_prof = st.text_input("Profesor", value=cur[12])

                    if st.form_submit_button("Actualizar Curso"):
                        if ed_cod and ed_nom:
                            if db.hora_a_minutos(ed_ini) >= db.hora_a_minutos(ed_fin):
                                st.error("La hora de fin debe ser posterior a la hora de inicio.")
                            else:
                                exito, msg = db.actualizar_curso(
                                    cur[0], ed_cod.strip(), ed_nom.strip(), int(ed_cred), int(ed_cupo),
                                    int(ed_ara), ed_dia, ed_ini, ed_fin, ed_mod, ed_prof.strip()
                                )
                                if exito:
                                    st.success(msg)
                                    st.rerun()
                                else:
                                    st.error(msg)
                        else:
                            st.warning("Complete el código y el nombre.")

                st.markdown("---")
                if st.button("Eliminar Curso Seleccionado", type="primary"):
                    exito, msg = db.eliminar_curso(cur[0])
                    if exito:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)


# ==============================================================================
# MÓDULO: MATRÍCULAS
# ==============================================================================
elif opcion == "Matrículas":
    st.title("Módulo de Matrícula")
    st.caption(f"Reglas vigentes: Máximo {db.MAX_CREDITOS_PERIODO} créditos por cuatrimestre | Detección automática de choques de horario (formato 12h).")
    tab_nueva, tab_historial, tab_anular = st.tabs(["Nueva Matrícula", "Historial", "Anular Matrícula"])

    with tab_nueva:
        cursos, err_cur = db.obtener_cursos()
        if es_admin:
            estudiantes, err_est = db.obtener_estudiantes()
        else:
            estudiantes = [(mi_est_id, "", usuario_actual["nombre"], "", "")] if mi_est_id else []
            err_est = None

        if err_est or err_cur:
            st.error("Error al cargar los datos necesarios para matricular.")
        elif not estudiantes or not cursos:
            st.warning("Debe haber al menos un estudiante y un curso disponible para matricular.")
        else:
            with st.form("form_matricula"):
                st.subheader("Registrar Nueva Matrícula")
                periodo_sel = st.selectbox("Período Académico", db.PERIODOS_DISPONIBLES)

                opciones_cur = {
                    f"{c[1]} - {c[2]} | {c[8]} {db.formatear_hora_12h(c[9])} - {db.formatear_hora_12h(c[10])} ({c[11]}) | {c[3]} créd. | ₡{c[7]:,.0f} | {c[6]} cupos": c[0]
                    for c in cursos
                }

                if es_admin:
                    opciones_est = {f"{e[1]} - {e[2]} {e[3]}": e[0] for e in estudiantes}
                    est_seleccionado = st.selectbox("Estudiante", list(opciones_est.keys()))
                    id_est = opciones_est[est_seleccionado]
                else:
                    st.info(f"Matriculando como: {usuario_actual['nombre']}")
                    id_est = mi_est_id

                cur_seleccionado = st.selectbox("Curso y Horario", list(opciones_cur.keys()))

                if st.form_submit_button("Registrar Matrícula", width="stretch"):
                    id_cur = opciones_cur[cur_seleccionado]
                    exito, msg = db.registrar_matricula(id_est, id_cur, periodo_sel)
                    if exito:
                        st.success(msg)
                        datos_mail, _ = db.obtener_datos_confirmacion_matricula(id_est, id_cur)
                        if datos_mail and datos_mail[0]:
                            correo_est, nom_est, cod_c, nom_c, dia_c, ini_c, fin_c, mod_c, prof_c, cred_c = datos_mail
                            horario_str = f"{dia_c} {db.formatear_hora_12h(ini_c)} - {db.formatear_hora_12h(fin_c)}"
                            enviado, msg_mail = notif.enviar_correo_confirmacion_matricula(
                                destinatario=correo_est,
                                nombre_estudiante=nom_est,
                                codigo_curso=cod_c,
                                nombre_curso=nom_c,
                                periodo=periodo_sel,
                                horario=horario_str,
                                modalidad=mod_c,
                                profesor=prof_c,
                                creditos=cred_c,
                                ruta_logo=logo_encontrado
                            )
                            if enviado:
                                st.info(f"Se envió un correo de confirmación de matrícula a {correo_est}.")
                            else:
                                st.caption(f"Nota de correo: {msg_mail}")
                        st.info("Puede procesar el cobro en el módulo Pagos.")
                    else:
                        st.error(msg)

    with tab_historial:
        datos, error = db.obtener_matriculas(None if es_admin else mi_est_id)
        if error:
            st.error(error)
        elif datos:
            df = pd.DataFrame(
                datos,
                columns=["ID", "Identificación", "Estudiante", "Código", "Curso", "Créditos", "Período", "Arancel (₡)", "Estado Pago", "Fecha"]
            )
            busqueda = st.text_input("Buscar matrícula por estudiante, curso, período o estado:")
            if busqueda:
                filtro = df.apply(
                    lambda r: busqueda.lower() in f"{r['Identificación']} {r['Estudiante']} {r['Código']} {r['Curso']} {r['Período']} {r['Estado Pago']}".lower(),
                    axis=1
                )
                df_mostrar = df[filtro].copy()
            else:
                df_mostrar = df.copy()

            df_vista = df_mostrar.copy()
            df_vista["Arancel (₡)"] = df_vista["Arancel (₡)"].apply(lambda x: f"₡{x:,.0f}")
            st.dataframe(df_vista, width="stretch", hide_index=True)

            if es_admin and not df_mostrar.empty and REPORTES_DISPONIBLE:
                col_exp1, col_exp2, _ = st.columns([1, 1, 3])
                with col_exp1:
                    st.download_button(
                        "Exportar Excel",
                        data=rep.generar_excel(df_mostrar),
                        file_name="Matriculas.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        width="stretch"
                    )
                with col_exp2:
                    st.download_button(
                        "Exportar PDF",
                        data=rep.generar_pdf_tabla("Historial de Matrículas", df_mostrar),
                        file_name="Matriculas.pdf",
                        mime="application/pdf",
                        width="stretch"
                    )
        else:
            st.info("Aún no se han registrado matrículas.")

    with tab_anular:
        datos, _ = db.obtener_matriculas(None if es_admin else mi_est_id)
        if not datos:
            st.info("No hay matrículas registradas para anular.")
        else:
            opciones = {
                f"#{m[0]} | {m[2]} -> {m[3]} - {m[4]} ({m[6]} | {m[8]})": m[0]
                for m in datos
            }
            sel = st.selectbox("Seleccione la matrícula que desea anular:", list(opciones.keys()))
            st.warning("Al anular esta matrícula se liberará automáticamente 1 cupo en el curso correspondiente.")

            if st.button("Confirmar Anulación de Matrícula", type="primary"):
                exito, msg = db.eliminar_matricula(opciones[sel])
                if exito:
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)


# ==============================================================================
# MÓDULO: HORARIO Y EXPEDIENTE ACADÉMICO
# ==============================================================================
elif opcion == "Horario y Expediente":
    st.title("Horario Semanal y Expediente Académico")

    if es_admin:
        estudiantes, _ = db.obtener_estudiantes()
        if not estudiantes:
            st.info("No hay estudiantes registrados.")
            st.stop()
        opciones_est = {f"{e[1]} - {e[2]} {e[3]}": e[0] for e in estudiantes}
        est_sel = st.selectbox("Seleccione un estudiante:", list(opciones_est.keys()))
        id_est_ver = opciones_est[est_sel]
    else:
        id_est_ver = mi_est_id
        if not id_est_ver:
            st.warning("Tu usuario no está vinculado a un expediente de estudiante.")
            st.stop()

    periodo_filtro = st.selectbox("Filtrar por Período Académico:", ["Todos"] + db.PERIODOS_DISPONIBLES)
    expediente, err_exp = db.obtener_expediente_estudiante(id_est_ver, periodo_filtro)

    if err_exp:
        st.error(err_exp)
    elif not expediente:
        st.info("No hay cursos matriculados en el período seleccionado.")
    else:
        df_exp = pd.DataFrame(
            expediente,
            columns=["ID Mat", "Período", "Código", "Curso", "Créditos", "Día", "Inicio", "Fin", "Modalidad", "Profesor", "Nota", "Estado Académico", "Estado Pago"]
        )
        df_exp["Inicio"] = df_exp["Inicio"].apply(db.formatear_hora_12h)
        df_exp["Fin"] = df_exp["Fin"].apply(db.formatear_hora_12h)

        calificados = df_exp[df_exp["Nota"].notna()]
        creditos_aprobados = int(df_exp[df_exp["Estado Académico"] == "Aprobado"]["Créditos"].sum())
        creditos_totales = int(df_exp["Créditos"].sum())

        if not calificados.empty:
            prom_ponderado = float((calificados["Nota"].astype(float) * calificados["Créditos"]).sum() / calificados["Créditos"].sum())
        else:
            prom_ponderado = None

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Cursos en Vista", len(df_exp))
        c2.metric("Créditos Matriculados", creditos_totales)
        c3.metric("Créditos Aprobados", creditos_aprobados)
        c4.metric("Promedio Ponderado", f"{prom_ponderado:.1f}" if prom_ponderado is not None else "Sin notas")

        if prom_ponderado is not None and prom_ponderado >= 90 and creditos_aprobados >= 12:
            st.success("Elegible para Beca Estudiante de Honor: Cumple con promedio ponderado >= 90 y >= 12 créditos aprobados.")

        tab_hor, tab_notas = st.tabs(["Horario Semanal", "Expediente y Calificaciones"])

        with tab_hor:
            df_hor = df_exp[["Período", "Día", "Inicio", "Fin", "Código", "Curso", "Modalidad", "Profesor"]].copy()
            st.dataframe(df_hor, width="stretch", hide_index=True)

        with tab_notas:
            df_n = df_exp[["Período", "Código", "Curso", "Créditos", "Nota", "Estado Académico", "Estado Pago"]].copy()
            df_n["Nota"] = df_n["Nota"].apply(lambda x: f"{float(x):.1f}" if pd.notna(x) else "Pendiente")
            st.dataframe(df_n, width="stretch", hide_index=True)

            if es_admin:
                st.markdown("---")
                st.subheader("Registrar / Actualizar Calificación (Solo Administrador)")
                opciones_mat = {
                    f"#{row['ID Mat']} | {row['Período']} — {row['Código']} {row['Curso']} (Nota actual: {row['Nota'] if pd.notna(row['Nota']) else 'Pendiente'})": row["ID Mat"]
                    for _, row in df_exp.iterrows()
                }
                with st.form("form_calificar"):
                    col_n1, col_n2 = st.columns([2, 1])
                    with col_n1:
                        mat_cal_sel = st.selectbox("Curso a calificar", list(opciones_mat.keys()))
                    with col_n2:
                        nueva_nota = st.number_input("Nota final (0 - 100)", min_value=0.0, max_value=100.0, value=85.0, step=0.5)

                    if st.form_submit_button("Guardar Calificación"):
                        exito, msg = db.actualizar_nota_matricula(opciones_mat[mat_cal_sel], float(nueva_nota))
                        if exito:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)


# ==============================================================================
# MÓDULO: ARANCELES
# ==============================================================================
elif opcion == "Aranceles":
    st.title("Tarifario de Aranceles Cuatrimestrales")
    st.write("Referencia de aranceles vigentes para cursos técnicos, carreras universitarias y matrícula base.")

    col1, col2, col3 = st.columns(3)
    col1.metric("Arancel Cursos / Técnicos", f"₡{db.ARANCEL_CURSO_DEFAULT:,.0f}")
    col2.metric("Arancel Carreras / Bachillerato", f"₡{db.ARANCEL_CARRERA_DEFAULT:,.0f}")
    col3.metric("Matrícula Cuatrimestral Base", f"₡{db.ARANCEL_MATRICULA_BASE:,.0f}")

    st.markdown("---")
    st.subheader("Desglose de Matrícula Cuatrimestral Base")
    df_base = pd.DataFrame([
        {"Concepto": "Cuota de inscripción", "Monto": "₡11,600"},
        {"Concepto": "Cuota estudiantil (Federación de Estudiantes)", "Monto": "₡2,700"},
        {"Concepto": "Póliza estudiantil", "Monto": "₡2,463"},
        {"Concepto": "Fondo solidario", "Monto": "₡530"},
        {"Concepto": "TOTAL MATRÍCULA BASE", "Monto": "₡17,293"},
    ])
    st.dataframe(df_base, width="stretch", hide_index=True)

    st.markdown("---")
    col_t1, col_t2 = st.columns(2)
    with col_t1:
        st.subheader("Aranceles por Curso (Técnicos)")
        cursos, _ = db.obtener_cursos()
        if cursos:
            df_c = pd.DataFrame(cursos, columns=["ID", "Código", "Curso", "Créditos", "Cupo", "Mat.", "Disp.", "Arancel", "Día", "Ini", "Fin", "Mod", "Prof"])
            df_c["Arancel"] = df_c["Arancel"].apply(lambda x: f"₡{x:,.0f}")
            st.dataframe(df_c[["Código", "Curso", "Créditos", "Arancel"]], width="stretch", hide_index=True)
    with col_t2:
        st.subheader("Aranceles por Carrera (Bachillerato)")
        carreras, _ = db.obtener_carreras()
        if carreras:
            df_car = pd.DataFrame(carreras, columns=["ID", "Código", "Carrera", "Duración", "Arancel"])
            df_car["Arancel"] = df_car["Arancel"].apply(lambda x: f"₡{x:,.0f}")
            st.dataframe(df_car[["Código", "Carrera", "Arancel"]], width="stretch", hide_index=True)


# ==============================================================================
# MÓDULO: BECAS
# ==============================================================================
elif opcion == "Becas":
    st.title("Programa de Becas Estudiantiles")
    if es_admin:
        tab_info, tab_solicitar, tab_gestion = st.tabs([
            "Información General", "Solicitar Beca", "Gestión de Solicitudes"
        ])
    else:
        tab_info, tab_solicitar, tab_gestion = st.tabs([
            "Información General", "Solicitar Beca", "Mis Solicitudes"
        ])

    with tab_info:
        st.write(
            "La institución ofrece becas socioeconómicas, de participación estudiantil y de estudiante de honor "
            "para personas de nuevo ingreso y estudiantes regulares."
        )

        col_b1, col_b2 = st.columns(2)
        with col_b1:
            st.markdown("""
            <div class="info-card">
                <h4>Tipos principales de beca</h4>
                <ul>
                    <li><strong>Beca socioeconómica:</strong> Cubre distintos porcentajes de exoneración del pago de derechos de estudio (25%, 50%, 75% o 100%) y, en ciertos casos, apoyo económico adicional según condición socioeconómica.</li>
                    <li><strong>Beca de participación estudiantil:</strong> Reconoce la participación activa en arte, deporte, recreación, organización estudiantil o programas como Horas Estudiante y Estudiante Facilitador; se asigna en el período siguiente.</li>
                    <li><strong>Beca estudiante de honor:</strong> Otorga exoneración total por un cuatrimestre a quienes alcancen un promedio ponderado sin redondeo de al menos 90 en pregrado/grado, con 12 o más créditos y sin sanciones disciplinarias.</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

        with col_b2:
            st.markdown("""
            <div class="info-card">
                <h4>Requisitos y trámite clave</h4>
                <ul>
                    <li><strong>Admisión y empadronamiento:</strong> Debes contar con admisión y empadronamiento previos; no es necesario estar matriculado al momento de solicitar la beca socioeconómica.</li>
                    <li><strong>Documentos:</strong> Para la beca socioeconómica se exige declaración jurada y comprobantes de ingresos, gastos, vivienda o apoyos, cargados en formato digital según las indicaciones del proceso.</li>
                    <li><strong>Aplicación automática:</strong> Una vez que el comité aprueba tu solicitud y asigna una categoría, el descuento se aplica automáticamente al momento de pagar tu matrícula.</li>
                </ul>
            </div>
            """, unsafe_allow_html=True)

        st.subheader("Categorías de Beca y Descuentos Aplicables")
        df_cat_becas = pd.DataFrame([
            {"Categoría": "Sin Beca", "Exoneración Cursos": "0%", "Matrícula Base": "₡17,293", "Ejemplo Curso Técnico": "₡46,900", "Ejemplo Carrera": "₡51,600"},
            {"Categoría": "Beca E", "Exoneración Cursos": "25%", "Matrícula Base": "₡17,293", "Ejemplo Curso Técnico": "₡35,175", "Ejemplo Carrera": "₡38,700"},
            {"Categoría": "Beca D", "Exoneración Cursos": "50%", "Matrícula Base": "₡17,293", "Ejemplo Curso Técnico": "₡23,450", "Ejemplo Carrera": "₡25,800"},
            {"Categoría": "Beca C", "Exoneración Cursos": "75%", "Matrícula Base": "₡17,293", "Ejemplo Curso Técnico": "₡11,725", "Ejemplo Carrera": "₡12,900"},
            {"Categoría": "Beca B", "Exoneración Cursos": "100%", "Matrícula Base": "₡17,293", "Ejemplo Curso Técnico": "₡0", "Ejemplo Carrera": "₡0"},
            {"Categoría": "Beca A", "Exoneración Cursos": "100%", "Matrícula Base": "₡0 (Exonerada)", "Ejemplo Curso Técnico": "₡0", "Ejemplo Carrera": "₡0"},
        ])
        st.dataframe(df_cat_becas, width="stretch", hide_index=True)

    with tab_solicitar:
        if es_admin:
            estudiantes, err_est = db.obtener_estudiantes()
        else:
            estudiantes = [(mi_est_id, "", usuario_actual["nombre"], "", "")] if mi_est_id else []
            err_est = None

        if err_est:
            st.error(err_est)
        elif not estudiantes:
            st.warning("Debe haber un estudiante registrado para solicitar una beca.")
        else:
            with st.form("form_solicitud_beca", clear_on_submit=True):
                st.subheader("Formulario de Solicitud de Beca")
                if es_admin:
                    opciones_est = {f"{e[1]} - {e[2]} {e[3]}": e[0] for e in estudiantes}
                    est_sel = st.selectbox("Estudiante solicitante", list(opciones_est.keys()))
                    id_est_sol = opciones_est[est_sel]
                else:
                    st.info(f"Solicitante: {usuario_actual['nombre']}")
                    id_est_sol = mi_est_id

                tipo_beca_sol = st.selectbox(
                    "Tipo de beca que solicita",
                    ["Beca Socioeconómica", "Beca de Participación Estudiantil", "Beca Estudiante de Honor"]
                )
                motivo = st.text_area(
                    "Justificación / Declaración jurada breve",
                    placeholder="Indique su situación socioeconómica, participación en programas o promedio académico..."
                )
                archivo_adj = st.file_uploader(
                    "Comprobantes digitales (Declaración jurada, ingresos o constancias - Opcional)",
                    type=["pdf", "png", "jpg", "jpeg", "docx"]
                )

                if st.form_submit_button("Enviar Solicitud de Beca", width="stretch"):
                    if motivo.strip():
                        nombre_doc = archivo_adj.name if archivo_adj is not None else "No adjuntado"
                        exito, msg = db.registrar_solicitud_beca(id_est_sol, tipo_beca_sol, motivo.strip(), nombre_doc)
                        if exito:
                            st.success(msg)
                        else:
                            st.error(msg)
                    else:
                        st.warning("Por favor, ingrese una breve justificación para su solicitud.")

    with tab_gestion:
        solicitudes, err_sol = db.obtener_solicitudes_beca(None if es_admin else mi_est_id)
        if err_sol:
            st.error(err_sol)
        elif not solicitudes:
            st.info("No hay solicitudes de beca registradas.")
        else:
            df_sol = pd.DataFrame(
                solicitudes,
                columns=["ID", "Identificación", "Estudiante", "Tipo Solicitado", "Motivo", "Documento", "Categoría Asignada", "Estado", "Fecha"]
            )
            st.dataframe(df_sol, width="stretch", hide_index=True)

            if es_admin:
                st.markdown("---")
                st.subheader("Resolver Solicitud (Comité de Becas)")
                opciones_sol = {
                    f"#{s[0]} | {s[2]} ({s[1]}) — {s[3]} [Estado: {s[7]}]": s
                    for s in solicitudes
                }
                sol_sel = st.selectbox("Seleccione una solicitud para evaluar:", list(opciones_sol.keys()))
                datos_sol = opciones_sol[sol_sel]

                with st.form("form_resolver_beca"):
                    col_r1, col_r2 = st.columns(2)
                    with col_r1:
                        nuevo_estado = st.selectbox("Resolución", ["Aprobada", "Rechazada", "En Revisión"])
                    with col_r2:
                        categorias_aprobables = [k for k in REGLAS_BECAS.keys() if k != "Sin Beca"]
                        categoria_asig = st.selectbox("Categoría asignada (si se aprueba)", categorias_aprobables)

                    if st.form_submit_button("Guardar Resolución", width="stretch"):
                        exito, msg = db.resolver_solicitud_beca(datos_sol[0], nuevo_estado, categoria_asig)
                        if exito:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)


# ==============================================================================
# MÓDULO: PAGOS
# ==============================================================================
elif opcion == "Pagos":
    st.title("Módulo de Pagos")
    tab_cobro, tab_historial = st.tabs(["Registrar Pago", "Historial y Comprobantes PDF"])

    with tab_cobro:
        pendientes_est, err_p = db.obtener_estudiantes_con_pendientes(None if es_admin else mi_est_id)
        if err_p:
            st.error(err_p)
        elif not pendientes_est:
            st.success("No hay matrículas pendientes de pago en este momento.")
        else:
            opciones_est = {f"{e[1]} - {e[2]} {e[3]}": e[0] for e in pendientes_est}
            est_sel = st.selectbox("Estudiante a cobrar:", list(opciones_est.keys()))
            id_est = opciones_est[est_sel]

            beca_aprobada, err_beca = db.obtener_beca_aprobada_estudiante(id_est)
            if err_beca:
                st.error(err_beca)

            if beca_aprobada and beca_aprobada in REGLAS_BECAS:
                categoria_aplicada = beca_aprobada
                st.success(f"Beca aprobada detectada automáticamente: {categoria_aplicada}")
            else:
                categoria_aplicada = "Sin Beca"
                st.info("Este estudiante no cuenta con una beca aprobada activa. Se aplicará tarifa regular.")

            mat_pendientes, err_mp = db.obtener_matriculas_pendientes_estudiante(id_est)
            if err_mp:
                st.error(err_mp)
            elif mat_pendientes:
                df_pend = pd.DataFrame(mat_pendientes, columns=["ID Matrícula", "Período", "Código", "Curso", "Arancel", "Fecha"])
                subtotal_cursos = int(df_pend["Arancel"].sum())

                df_pend_vista = df_pend.copy()
                df_pend_vista["Arancel"] = df_pend_vista["Arancel"].apply(lambda x: f"₡{x:,.0f}")
                st.subheader("Cursos pendientes de pago")
                st.dataframe(df_pend_vista, width="stretch", hide_index=True)

                porcentaje_desc, exonera_base = REGLAS_BECAS[categoria_aplicada]
                descuento_cursos = int(round(subtotal_cursos * porcentaje_desc))

                if exonera_base:
                    st.info("Exoneración total (Beca A): El arancel de matrícula cuatrimestral base queda en ₡0.")
                    monto_base = 0
                else:
                    incluir_matricula_base = st.checkbox(
                        f"Incluir arancel de matrícula cuatrimestral base (₡{db.ARANCEL_MATRICULA_BASE:,.0f})",
                        value=True
                    )
                    monto_base = db.ARANCEL_MATRICULA_BASE if incluir_matricula_base else 0

                total_pagar = (subtotal_cursos - descuento_cursos) + monto_base

                col_m1, col_m2, col_m3, col_m4 = st.columns(4)
                col_m1.metric("Subtotal Cursos", f"₡{subtotal_cursos:,.0f}")
                col_m2.metric("Descuento Beca", f"-₡{descuento_cursos:,.0f}")
                col_m3.metric("Matrícula Base", f"₡{monto_base:,.0f}")
                col_m4.metric("Total a Pagar", f"₡{total_pagar:,.0f}")

                st.markdown("---")
                with st.form("form_pago"):
                    st.subheader("Confirmar Pago")
                    col_f1, col_f2 = st.columns(2)
                    with col_f1:
                        metodos = ["SINPE Móvil", "Tarjeta de Crédito / Débito", "Transferencia Bancaria", "Efectivo"]
                        if total_pagar == 0:
                            metodos.insert(0, "Exonerado (Beca 100%)")
                        metodo = st.selectbox("Método de Pago", metodos)
                    with col_f2:
                        referencia = st.text_input("Número de Referencia / Comprobante", placeholder="ej. SINPE-88412 o BECA-A")

                    if st.form_submit_button("Registrar Pago", width="stretch"):
                        exito, msg = db.registrar_pago(
                            id_est, categoria_aplicada, subtotal_cursos, descuento_cursos,
                            monto_base, metodo, referencia.strip() if referencia.strip() else "N/A"
                        )
                        if exito:
                            st.success(msg)
                            st.info("Puedes descargar tu Comprobante Oficial en PDF en la pestaña Historial y Comprobantes PDF.")
                            st.rerun()
                        else:
                            st.error(msg)

    with tab_historial:
        pagos, err_pagos = db.obtener_pagos(None if es_admin else mi_est_id)
        if err_pagos:
            st.error(err_pagos)
        elif pagos:
            df_pagos = pd.DataFrame(
                pagos,
                columns=[
                    "ID Pago", "Est_ID", "Identificación", "Estudiante", "Beca",
                    "Cursos (₡)", "Descuento (₡)", "Matrícula Base (₡)", "Total Pagado (₡)",
                    "Método", "Referencia", "Fecha"
                ]
            )
            df_tabla = df_pagos.drop(columns=["Est_ID"])
            busqueda = st.text_input("Buscar pago por estudiante, beca, método o referencia:")
            if busqueda:
                filtro = df_tabla.apply(
                    lambda r: busqueda.lower() in f"{r['Identificación']} {r['Estudiante']} {r['Beca']} {r['Método']} {r['Referencia']}".lower(),
                    axis=1
                )
                df_mostrar = df_tabla[filtro].copy()
            else:
                df_mostrar = df_tabla.copy()

            df_vista = df_mostrar.copy()
            for col_dinero in ["Cursos (₡)", "Descuento (₡)", "Matrícula Base (₡)", "Total Pagado (₡)"]:
                df_vista[col_dinero] = df_vista[col_dinero].apply(lambda x: f"₡{x:,.0f}")
            st.dataframe(df_vista, width="stretch", hide_index=True)

            if REPORTES_DISPONIBLE:
                st.markdown("---")
                st.subheader("Descargar Comprobante Oficial de Matrícula y Pago (PDF)")
                opciones_comp = {
                    f"Comprobante #{p[0]:05d} | {p[3]} ({p[2]}) — ₡{p[8]:,.0f} [{p[11]}]": p
                    for p in pagos
                }
                comp_sel = st.selectbox("Seleccione un pago para emitir su boleta oficial:", list(opciones_comp.keys()))
                pago_elegido = opciones_comp[comp_sel]
                cursos_comp, _ = db.obtener_cursos_para_comprobante(pago_elegido[1])
                pdf_boleta = rep.generar_comprobante_pago_pdf(pago_elegido, cursos_comp, logo_encontrado)

                st.download_button(
                    label=f"Descargar Comprobante #{pago_elegido[0]:05d} (PDF)",
                    data=pdf_boleta,
                    file_name=f"Comprobante_Pago_{pago_elegido[0]:05d}.pdf",
                    mime="application/pdf",
                    width="stretch"
                )

                if es_admin and not df_mostrar.empty:
                    st.markdown("---")
                    col_exp1, col_exp2, _ = st.columns([1, 1, 3])
                    with col_exp1:
                        st.download_button(
                            "Exportar Tabla Excel",
                            data=rep.generar_excel(df_mostrar),
                            file_name="Pagos.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            width="stretch"
                        )
                    with col_exp2:
                        st.download_button(
                            "Exportar Tabla PDF",
                            data=rep.generar_pdf_tabla("Historial de Pagos", df_mostrar),
                            file_name="Pagos.pdf",
                            mime="application/pdf",
                            width="stretch"
                        )
        else:
            st.info("Aún no se han registrado pagos.")


# ==============================================================================
# MÓDULO: GESTIÓN DE ACCESOS (Solo Admin — Códigos de Invitación)
# ==============================================================================
elif opcion == "Gestión de Accesos" and es_admin:
    st.title("Gestión de Accesos Administrativos")
    st.write(
        "Genere códigos aleatorios de un solo uso para autorizar el registro de nuevas cuentas de Administrador. "
        "Cada código queda invalidado automáticamente en cuanto se utiliza."
    )

    col_gen1, col_gen2 = st.columns([1, 2])
    with col_gen1:
        if st.button("Generar nuevo código de invitación", width="stretch"):
            nuevo_cod, msg_cod = db.generar_codigo_invitacion(usuario_actual["id"])
            if nuevo_cod:
                st.session_state["ultimo_codigo_generado"] = nuevo_cod
                st.success(msg_cod)
            else:
                st.error(msg_cod)

    if st.session_state.get("ultimo_codigo_generado"):
        st.info("Código generado (compártalo únicamente con la persona autorizada):")
        st.code(st.session_state["ultimo_codigo_generado"], language=None)

    st.markdown("---")
    st.subheader("Historial de Códigos de Invitación")
    codigos, err_cod = db.obtener_codigos_invitacion()
    if err_cod:
        st.error(err_cod)
    elif not codigos:
        st.info("Aún no se han generado códigos de invitación.")
    else:
        df_cod = pd.DataFrame(
            codigos,
            columns=["ID", "Código", "Creado por", "Estado", "Usado por", "Fecha de Creación", "Fecha de Uso"]
        )
        st.dataframe(df_cod, width="stretch", hide_index=True)

        disponibles = [c for c in codigos if c[3] == "Disponible"]
        if disponibles:
            st.markdown("---")
            st.subheader("Revocar Código Disponible")
            opciones_rev = {f"#{c[0]} | {c[1]} (Creado: {c[5]})": c[0] for c in disponibles}
            sel_rev = st.selectbox("Seleccione un código disponible para revocar:", list(opciones_rev.keys()))
            if st.button("Revocar Código Seleccionado", type="primary"):
                ok_rev, msg_rev = db.revocar_codigo_invitacion(opciones_rev[sel_rev])
                if ok_rev:
                    st.success(msg_rev)
                    st.rerun()
                else:
                    st.error(msg_rev)


# ==============================================================================
# MÓDULO: MI PERFIL
# ==============================================================================
elif opcion == "Mi Perfil":
    st.title("Mi Perfil")
    st.write("Administra tu foto de perfil, correo electrónico y contraseña de acceso.")

    col_izq, col_der = st.columns([1, 1.6])

    with col_izq:
        avatar_actual = obtener_src_avatar(usuario_actual.get("foto_perfil"))
        st.markdown(f"""
            <div class="avatar-perfil-box">
                <img src="{avatar_actual}" alt="Foto de Perfil"/>
                <h3 style="margin:0; color:#FFFFFF;">{html.escape(usuario_actual['nombre'])}</h3>
                <p style="margin:4px 0 0 0; color:#93C5FD;">@{html.escape(usuario_actual['usuario'])} • {html.escape(usuario_actual['rol'])}</p>
                <p style="margin:6px 0 0 0; color:#CBD5E1; font-size:0.88rem;">{html.escape(usuario_actual.get('correo') or 'Sin correo registrado')}</p>
            </div>
        """, unsafe_allow_html=True)

        st.markdown("")
        nueva_foto = st.file_uploader(
            "Subir o cambiar foto de perfil",
            type=["png", "jpg", "jpeg"],
            help="Formatos permitidos: PNG, JPG, JPEG"
        )
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            if st.button("Guardar Foto", width="stretch", disabled=nueva_foto is None):
                if nueva_foto is not None:
                    foto_b64 = base64.b64encode(nueva_foto.getvalue()).decode("utf-8")
                    exito, msg = db.actualizar_foto_perfil(usuario_actual["id"], foto_b64)
                    if exito:
                        st.session_state["usuario_actual"]["foto_perfil"] = foto_b64
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
        with col_f2:
            if st.button("Quitar Foto", width="stretch", disabled=not usuario_actual.get("foto_perfil")):
                exito, msg = db.actualizar_foto_perfil(usuario_actual["id"], None)
                if exito:
                    st.session_state["usuario_actual"]["foto_perfil"] = None
                    st.success(msg)
                    st.rerun()
                else:
                    st.error(msg)

    with col_der:
        with st.form("form_actualizar_correo"):
            st.subheader("Actualizar Correo Electrónico")
            nuevo_correo = st.text_input("Correo electrónico", value=usuario_actual.get("correo", ""))
            if st.form_submit_button("Guardar Correo", width="stretch"):
                if nuevo_correo.strip() and "@" in nuevo_correo:
                    exito, msg = db.actualizar_correo_usuario(
                        usuario_actual["id"], mi_est_id, nuevo_correo.strip()
                    )
                    if exito:
                        st.session_state["usuario_actual"]["correo"] = nuevo_correo.strip()
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)
                else:
                    st.warning("Ingrese un correo electrónico válido.")

        st.markdown("")
        with st.form("form_cambiar_pass", clear_on_submit=True):
            st.subheader("Cambiar Contraseña")
            pass_actual = st.text_input("Contraseña actual", type="password")
            pass_nueva = st.text_input("Nueva contraseña (mínimo 6 caracteres)", type="password")
            pass_conf = st.text_input("Confirmar nueva contraseña", type="password")

            if st.form_submit_button("Actualizar Contraseña", width="stretch"):
                if not (pass_actual and pass_nueva and pass_conf):
                    st.warning("Complete todos los campos.")
                elif len(pass_nueva) < 6:
                    st.warning("La nueva contraseña debe tener al menos 6 caracteres.")
                elif pass_nueva != pass_conf:
                    st.error("Las contraseñas nuevas no coinciden.")
                else:
                    exito, msg = db.cambiar_password_usuario(usuario_actual["id"], pass_actual, pass_nueva)
                    if exito:
                        st.success(msg)
                    else:
                        st.error(msg)
