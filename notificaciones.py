import os
import html
import smtplib
import ssl
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from email.utils import formataddr
import streamlit as st


def _obtener_secreto(clave, default=None):
    if clave in os.environ and os.environ[clave]:
        return os.environ[clave]
    try:
        if clave in st.secrets:
            return st.secrets[clave]
    except Exception:
        pass
    return default


def _obtener_config_smtp():
    host = _obtener_secreto("SMTP_HOST", "smtp.gmail.com")
    puerto = int(_obtener_secreto("SMTP_PORT", 587))
    usuario = _obtener_secreto("SMTP_USER")
    password = _obtener_secreto("SMTP_PASSWORD")
    remitente_nombre = _obtener_secreto(
        "SMTP_FROM_NAME",
        "Universidad CENFOTEC - Portal de Matrículas"
    )
    return host, puerto, usuario, password, remitente_nombre


def _construir_html_institucional(titulo, cuerpo_html, incluir_logo=False):
    bloque_logo = ""
    if incluir_logo:
        bloque_logo = """
            <div style="margin-bottom: 10px;">
                <img src="cid:logo_institucional" alt="Universidad CENFOTEC" style="height: 44px; width: auto; opacity: 0.92;" />
            </div>
        """

    return f"""<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
</head>
<body style="margin: 0; padding: 24px 12px; background-color: #F1F5F9; font-family: 'Segoe UI', Arial, Helvetica, sans-serif; color: #1E293B;">
    <table role="presentation" width="100%" cellspacing="0" cellpadding="0" style="max-width: 600px; margin: 0 auto; background-color: #FFFFFF; border-radius: 10px; overflow: hidden; border: 1px solid #E2E8F0;">
        <tr>
            <td style="background-color: #0E152B; padding: 22px 28px; border-bottom: 4px solid #3574D4;">
                <div style="font-size: 12px; text-transform: uppercase; letter-spacing: 1px; color: #93C5FD; font-weight: 600;">
                    Universidad CENFOTEC
                </div>
                <div style="font-size: 19px; font-weight: 700; color: #FFFFFF; margin-top: 4px;">
                    {html.escape(titulo)}
                </div>
            </td>
        </tr>
        <tr>
            <td style="padding: 28px 28px 22px 28px; font-size: 14px; line-height: 1.65; color: #334155;">
                {cuerpo_html}
            </td>
        </tr>
        <tr>
            <td style="background-color: #F8FAFC; padding: 20px 28px; border-top: 1px solid #E2E8F0;">
                {bloque_logo}
                <div style="font-size: 12px; font-weight: 600; color: #0E152B;">
                    Dirección de Registro y Matrícula — Portal Estudiantil
                </div>
                <div style="font-size: 11px; color: #64748B; margin-top: 4px; line-height: 1.5;">
                    Este correo ha sido generado de forma automática por el Sistema de Gestión de Matrículas.
                    Por favor, no responda directamente a este mensaje.
                </div>
            </td>
        </tr>
    </table>
</body>
</html>"""


def _enviar_correo(destinatario, asunto, titulo_html, cuerpo_html, texto_plano, ruta_logo=None):
    if not destinatario or "@" not in destinatario:
        return False, "Correo de destino no válido."

    host, puerto, usuario, password, remitente_nombre = _obtener_config_smtp()
    if not usuario or not password:
        return False, "El envío de correos aún no está configurado en Secrets (SMTP_USER / SMTP_PASSWORD)."

    tiene_logo = bool(ruta_logo and os.path.exists(ruta_logo))

    msg_raiz = MIMEMultipart("related")
    msg_raiz["Subject"] = asunto
    msg_raiz["From"] = formataddr((remitente_nombre, usuario))
    msg_raiz["To"] = destinatario

    msg_alt = MIMEMultipart("alternative")
    msg_raiz.attach(msg_alt)

    msg_alt.attach(MIMEText(texto_plano, "plain", "utf-8"))
    html_final = _construir_html_institucional(titulo_html, cuerpo_html, incluir_logo=tiene_logo)
    msg_alt.attach(MIMEText(html_final, "html", "utf-8"))

    if tiene_logo:
        try:
            with open(ruta_logo, "rb") as f:
                img = MIMEImage(f.read())
                img.add_header("Content-ID", "<logo_institucional>")
                img.add_header("Content-Disposition", "inline", filename=os.path.basename(ruta_logo))
                msg_raiz.attach(img)
        except Exception:
            pass

    try:
        contexto = ssl.create_default_context()
        if puerto == 465:
            with smtplib.SMTP_SSL(host, puerto, context=contexto, timeout=15) as server:
                server.login(usuario, password)
                server.sendmail(usuario, [destinatario], msg_raiz.as_string())
        else:
            with smtplib.SMTP(host, puerto, timeout=15) as server:
                server.starttls(context=contexto)
                server.login(usuario, password)
                server.sendmail(usuario, [destinatario], msg_raiz.as_string())
        return True, "Correo enviado correctamente."
    except Exception as e:
        return False, f"No se pudo enviar el correo: {e}"


def enviar_correo_bienvenida(destinatario, nombre, usuario, rol, ruta_logo=None):
    nombre_seg = html.escape(nombre)
    usuario_seg = html.escape(usuario)
    rol_seg = html.escape(rol)

    cuerpo = f"""
        <p style="margin-top: 0;">Estimado(a) <strong>{nombre_seg}</strong>,</p>
        <p>Le damos la bienvenida al Portal de Gestión de Matrículas de la Universidad CENFOTEC. Su cuenta ha sido creada satisfactoriamente y ya se encuentra habilitada para acceder al sistema.</p>
        <table role="presentation" width="100%" cellspacing="0" cellpadding="8" style="background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; margin: 18px 0; font-size: 13px;">
            <tr>
                <td style="color: #64748B; width: 38%; border-bottom: 1px solid #E2E8F0;">Nombre registrado</td>
                <td style="color: #0F172A; font-weight: 600; border-bottom: 1px solid #E2E8F0;">{nombre_seg}</td>
            </tr>
            <tr>
                <td style="color: #64748B; border-bottom: 1px solid #E2E8F0;">Usuario de acceso</td>
                <td style="color: #0F172A; font-weight: 600; border-bottom: 1px solid #E2E8F0;">{usuario_seg}</td>
            </tr>
            <tr>
                <td style="color: #64748B;">Perfil asignado</td>
                <td style="color: #0F172A; font-weight: 600;">{rol_seg}</td>
            </tr>
        </table>
        <p style="margin-bottom: 0;">Por seguridad, nunca compartimos su contraseña por correo electrónico. Si necesita actualizar sus datos de contacto o cambiar su clave, puede hacerlo en cualquier momento desde el módulo <strong>Mi Perfil</strong>.</p>
    """
    texto_plano = (
        f"Estimado(a) {nombre},\n\n"
        f"Su cuenta en el Portal de Gestión de Matrículas ha sido creada exitosamente.\n"
        f"Usuario: {usuario}\n"
        f"Perfil: {rol}\n\n"
        f"Universidad CENFOTEC - Dirección de Registro y Matrícula"
    )
    return _enviar_correo(
        destinatario=destinatario,
        asunto="Bienvenido al Portal de Gestión de Matrículas",
        titulo_html="Confirmación de Registro de Cuenta",
        cuerpo_html=cuerpo,
        texto_plano=texto_plano,
        ruta_logo=ruta_logo
    )


def enviar_correo_recuperacion(destinatario, nombre, codigo, minutos_validez=15, ruta_logo=None):
    nombre_seg = html.escape(nombre)
    codigo_seg = html.escape(str(codigo))

    cuerpo = f"""
        <p style="margin-top: 0;">Estimado(a) <strong>{nombre_seg}</strong>,</p>
        <p>Recibimos una solicitud para restablecer la contraseña de su cuenta en el Portal de Gestión de Matrículas. Utilice el siguiente código de verificación para completar el proceso:</p>
        <div style="text-align: center; margin: 22px 0;">
            <div style="display: inline-block; background-color: #EFF6FF; border: 1px solid #BFDBFE; border-radius: 8px; padding: 14px 32px; font-size: 28px; font-weight: 700; letter-spacing: 6px; color: #1E3A8A;">
                {codigo_seg}
            </div>
        </div>
        <p style="font-size: 13px; color: #475569;">Este código es de un solo uso y tiene una validez de <strong>{minutos_validez} minutos</strong> a partir de su emisión.</p>
        <p style="font-size: 13px; color: #475569; margin-bottom: 0;">Si usted no realizó esta solicitud, puede ignorar este mensaje con tranquilidad; su contraseña actual permanecerá sin cambios.</p>
    """
    texto_plano = (
        f"Estimado(a) {nombre},\n\n"
        f"Su código de verificación para restablecer la contraseña es: {codigo}\n"
        f"Este código es de un solo uso y expira en {minutos_validez} minutos.\n\n"
        f"Si usted no solicitó este cambio, ignore este mensaje."
    )
    return _enviar_correo(
        destinatario=destinatario,
        asunto="Código de verificación para restablecer su contraseña",
        titulo_html="Recuperación de Contraseña",
        cuerpo_html=cuerpo,
        texto_plano=texto_plano,
        ruta_logo=ruta_logo
    )


def enviar_correo_confirmacion_matricula(destinatario, nombre_estudiante, codigo_curso, nombre_curso,
                                         periodo, horario, modalidad, profesor, creditos, ruta_logo=None):
    est_seg = html.escape(nombre_estudiante)
    cod_seg = html.escape(codigo_curso)
    nom_seg = html.escape(nombre_curso)
    per_seg = html.escape(periodo)
    hor_seg = html.escape(horario)
    mod_seg = html.escape(modalidad)
    prof_seg = html.escape(profesor)

    cuerpo = f"""
        <p style="margin-top: 0;">Estimado(a) <strong>{est_seg}</strong>,</p>
        <p>Le confirmamos que su inscripción académica ha sido registrada correctamente en nuestro sistema con el siguiente detalle:</p>
        <table role="presentation" width="100%" cellspacing="0" cellpadding="8" style="background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 6px; margin: 18px 0; font-size: 13px;">
            <tr>
                <td style="color: #64748B; width: 35%; border-bottom: 1px solid #E2E8F0;">Período académico</td>
                <td style="color: #0F172A; font-weight: 600; border-bottom: 1px solid #E2E8F0;">{per_seg}</td>
            </tr>
            <tr>
                <td style="color: #64748B; border-bottom: 1px solid #E2E8F0;">Curso</td>
                <td style="color: #0F172A; font-weight: 600; border-bottom: 1px solid #E2E8F0;">{cod_seg} — {nom_seg}</td>
            </tr>
            <tr>
                <td style="color: #64748B; border-bottom: 1px solid #E2E8F0;">Créditos</td>
                <td style="color: #0F172A; font-weight: 600; border-bottom: 1px solid #E2E8F0;">{creditos}</td>
            </tr>
            <tr>
                <td style="color: #64748B; border-bottom: 1px solid #E2E8F0;">Horario</td>
                <td style="color: #0F172A; font-weight: 600; border-bottom: 1px solid #E2E8F0;">{hor_seg}</td>
            </tr>
            <tr>
                <td style="color: #64748B; border-bottom: 1px solid #E2E8F0;">Modalidad</td>
                <td style="color: #0F172A; font-weight: 600; border-bottom: 1px solid #E2E8F0;">{mod_seg}</td>
            </tr>
            <tr>
                <td style="color: #64748B;">Docente asignado</td>
                <td style="color: #0F172A; font-weight: 600;">{prof_seg}</td>
            </tr>
        </table>
        <p style="margin-bottom: 0;">Puede consultar este curso en cualquier momento desde la sección <strong>Mis cursos</strong> o verificar su horario semanal en el portal estudiantil.</p>
    """
    texto_plano = (
        f"Estimado(a) {nombre_estudiante},\n\n"
        f"Se ha confirmado su matrícula en el curso {codigo_curso} - {nombre_curso}.\n"
        f"Período: {periodo}\n"
        f"Horario: {horario}\n"
        f"Modalidad: {modalidad}\n"
        f"Docente: {profesor}\n"
        f"Créditos: {creditos}\n\n"
        f"Universidad CENFOTEC - Dirección de Registro y Matrícula"
    )
    return _enviar_correo(
        destinatario=destinatario,
        asunto=f"Confirmación de matrícula: {codigo_curso} - {nombre_curso}",
        titulo_html="Confirmación de Matrícula",
        cuerpo_html=cuerpo,
        texto_plano=texto_plano,
        ruta_logo=ruta_logo
    )