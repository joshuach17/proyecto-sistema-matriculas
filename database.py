import os
import hashlib
import re
import psycopg2
from psycopg2 import Error
import streamlit as st

DB_CONFIG = {
    "host": "localhost",
    "database": "matriculas_db",
    "user": "postgres",
    "password": "SA",
    "port": "5432"
}


def _obtener_database_url():
    if "DATABASE_URL" in os.environ and os.environ["DATABASE_URL"]:
        return os.environ["DATABASE_URL"]
    try:
        return st.secrets["DATABASE_URL"]
    except Exception:
        return None


def obtener_conexion():
    db_url = _obtener_database_url()
    if db_url:
        return psycopg2.connect(db_url)
    return psycopg2.connect(**DB_CONFIG)

ARANCEL_CURSO_DEFAULT = 46900
ARANCEL_CARRERA_DEFAULT = 51600
ARANCEL_MATRICULA_BASE = 17293
MAX_CREDITOS_PERIODO = 16
PERIODOS_DISPONIBLES = [
    "I Cuatrimestre 2027",
    "II Cuatrimestre 2027",
    "III Cuatrimestre 2027"
]


def obtener_conexion():
    return psycopg2.connect(**DB_CONFIG)


def _encriptar_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def hora_a_minutos(hora_str):
    """Convierte horas en formato 12h ('6:00 p.m.') o 24h ('18:00') a minutos."""
    if not hora_str:
        return 0
    s = hora_str.strip().lower()
    match_12 = re.match(r"^(\d{1,2}):(\d{2})\s*(a\.?m\.?|p\.?m\.?)$", s)
    if match_12:
        h = int(match_12.group(1))
        m = int(match_12.group(2))
        periodo = match_12.group(3).replace(".", "")
        if periodo == "pm" and h != 12:
            h += 12
        elif periodo == "am" and h == 12:
            h = 0
        return h * 60 + m

    match_24 = re.match(r"^(\d{1,2}):(\d{2})$", s)
    if match_24:
        return int(match_24.group(1)) * 60 + int(match_24.group(2))
    return 0


def formatear_hora_12h(hora_str):
    """Asegura que cualquier hora almacenada se muestre en formato 12h (a.m. / p.m.)."""
    if not hora_str:
        return "6:00 p.m."
    s = hora_str.strip().lower()
    if "a.m." in s or "p.m." in s:
        return hora_str.strip()
    minutos = hora_a_minutos(hora_str)
    h24 = (minutos // 60) % 24
    m = minutos % 60
    sufijo = "a.m." if h24 < 12 else "p.m."
    h12 = h24 % 12
    if h12 == 0:
        h12 = 12
    return f"{h12}:{m:02d} {sufijo}"


def inicializar_tablas():
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS estudiantes (
                id SERIAL PRIMARY KEY,
                identificacion VARCHAR(50) UNIQUE NOT NULL,
                nombre VARCHAR(100) NOT NULL,
                apellidos VARCHAR(100) NOT NULL,
                correo VARCHAR(100) UNIQUE NOT NULL
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS usuarios (
                id SERIAL PRIMARY KEY,
                usuario VARCHAR(50) UNIQUE NOT NULL,
                nombre_completo VARCHAR(120) NOT NULL,
                password_hash VARCHAR(64) NOT NULL,
                rol VARCHAR(20) NOT NULL DEFAULT 'Administrador',
                estudiante_id INTEGER REFERENCES estudiantes(id) ON DELETE SET NULL,
                correo VARCHAR(120),
                foto_perfil TEXT
            );
        """)

        cursor.execute("ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS rol VARCHAR(20) NOT NULL DEFAULT 'Administrador';")
        cursor.execute("ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS estudiante_id INTEGER REFERENCES estudiantes(id) ON DELETE SET NULL;")
        cursor.execute("ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS correo VARCHAR(120);")
        cursor.execute("ALTER TABLE usuarios ADD COLUMN IF NOT EXISTS foto_perfil TEXT;")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS carreras (
                id SERIAL PRIMARY KEY,
                codigo VARCHAR(20) UNIQUE NOT NULL,
                nombre VARCHAR(150) UNIQUE NOT NULL,
                duracion VARCHAR(50) NOT NULL DEFAULT '10 cuatrimestres',
                arancel INTEGER NOT NULL DEFAULT 51600
            );
        """)
        cursor.execute("ALTER TABLE carreras ADD COLUMN IF NOT EXISTS arancel INTEGER NOT NULL DEFAULT 51600;")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS cursos (
                id SERIAL PRIMARY KEY,
                codigo VARCHAR(20) UNIQUE NOT NULL,
                nombre VARCHAR(100) NOT NULL,
                creditos INTEGER NOT NULL,
                cupo_maximo INTEGER NOT NULL DEFAULT 30,
                arancel INTEGER NOT NULL DEFAULT 46900,
                dia VARCHAR(20) NOT NULL DEFAULT 'Lunes',
                hora_inicio VARCHAR(15) NOT NULL DEFAULT '6:00 p.m.',
                hora_fin VARCHAR(15) NOT NULL DEFAULT '9:00 p.m.',
                modalidad VARCHAR(20) NOT NULL DEFAULT 'Virtual',
                profesor VARCHAR(100) NOT NULL DEFAULT 'Por asignar'
            );
        """)

        cursor.execute("ALTER TABLE cursos ADD COLUMN IF NOT EXISTS cupo_maximo INTEGER NOT NULL DEFAULT 30;")
        cursor.execute("ALTER TABLE cursos ADD COLUMN IF NOT EXISTS arancel INTEGER NOT NULL DEFAULT 46900;")
        cursor.execute("ALTER TABLE cursos ADD COLUMN IF NOT EXISTS dia VARCHAR(20) NOT NULL DEFAULT 'Lunes';")
        cursor.execute("ALTER TABLE cursos ADD COLUMN IF NOT EXISTS hora_inicio VARCHAR(15) NOT NULL DEFAULT '6:00 p.m.';")
        cursor.execute("ALTER TABLE cursos ADD COLUMN IF NOT EXISTS hora_fin VARCHAR(15) NOT NULL DEFAULT '9:00 p.m.';")
        cursor.execute("ALTER TABLE cursos ALTER COLUMN hora_inicio TYPE VARCHAR(15);")
        cursor.execute("ALTER TABLE cursos ALTER COLUMN hora_fin TYPE VARCHAR(15);")
        cursor.execute("ALTER TABLE cursos ADD COLUMN IF NOT EXISTS modalidad VARCHAR(20) NOT NULL DEFAULT 'Virtual';")
        cursor.execute("ALTER TABLE cursos ADD COLUMN IF NOT EXISTS profesor VARCHAR(100) NOT NULL DEFAULT 'Por asignar';")

        # Actualizar horarios previos en formato 24h a formato 12h vespertino/nocturno
        cursor.execute("SELECT id, hora_inicio, hora_fin FROM cursos")
        for cid, h_ini, h_fin in cursor.fetchall():
            n_ini = formatear_hora_12h(h_ini)
            n_fin = formatear_hora_12h(h_fin)
            if n_ini != h_ini or n_fin != h_fin:
                cursor.execute(
                    "UPDATE cursos SET hora_inicio = %s, hora_fin = %s WHERE id = %s",
                    (n_ini, n_fin, cid)
                )

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS matriculas (
                id SERIAL PRIMARY KEY,
                estudiante_id INTEGER REFERENCES estudiantes(id) ON DELETE CASCADE,
                curso_id INTEGER REFERENCES cursos(id) ON DELETE CASCADE,
                periodo VARCHAR(30) NOT NULL DEFAULT 'I Cuatrimestre 2027',
                estado_pago VARCHAR(20) NOT NULL DEFAULT 'Pendiente',
                nota NUMERIC(5,2) DEFAULT NULL,
                estado_academico VARCHAR(20) NOT NULL DEFAULT 'En curso',
                fecha_matricula TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(estudiante_id, curso_id)
            );
        """)
        cursor.execute("ALTER TABLE matriculas ADD COLUMN IF NOT EXISTS periodo VARCHAR(30) NOT NULL DEFAULT 'I Cuatrimestre 2027';")
        cursor.execute("ALTER TABLE matriculas ADD COLUMN IF NOT EXISTS estado_pago VARCHAR(20) NOT NULL DEFAULT 'Pendiente';")
        cursor.execute("ALTER TABLE matriculas ADD COLUMN IF NOT EXISTS nota NUMERIC(5,2) DEFAULT NULL;")
        cursor.execute("ALTER TABLE matriculas ADD COLUMN IF NOT EXISTS estado_academico VARCHAR(20) NOT NULL DEFAULT 'En curso';")

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS solicitudes_beca (
                id SERIAL PRIMARY KEY,
                estudiante_id INTEGER REFERENCES estudiantes(id) ON DELETE CASCADE,
                tipo_solicitud VARCHAR(80) NOT NULL,
                motivo TEXT NOT NULL,
                documento_adjunto VARCHAR(150) DEFAULT 'No adjuntado',
                categoria_asignada VARCHAR(60) DEFAULT 'Sin asignar',
                estado VARCHAR(20) NOT NULL DEFAULT 'En Revisión',
                fecha_solicitud TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pagos (
                id SERIAL PRIMARY KEY,
                estudiante_id INTEGER REFERENCES estudiantes(id) ON DELETE CASCADE,
                tipo_beca VARCHAR(60) NOT NULL DEFAULT 'Sin Beca',
                monto_cursos INTEGER NOT NULL,
                descuento INTEGER NOT NULL DEFAULT 0,
                monto_matricula INTEGER NOT NULL DEFAULT 17293,
                monto_total INTEGER NOT NULL,
                metodo_pago VARCHAR(50) NOT NULL,
                referencia VARCHAR(100),
                fecha_pago TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)
        cursor.execute("ALTER TABLE pagos ADD COLUMN IF NOT EXISTS tipo_beca VARCHAR(60) NOT NULL DEFAULT 'Sin Beca';")
        cursor.execute("ALTER TABLE pagos ADD COLUMN IF NOT EXISTS descuento INTEGER NOT NULL DEFAULT 0;")

        carreras_iniciales = [
            ("CAR-SW", "Ingeniería en Software", "10 cuatrimestres", ARANCEL_CARRERA_DEFAULT),
            ("CAR-CD", "Ingeniería en Ciencia de Datos", "10 cuatrimestres", ARANCEL_CARRERA_DEFAULT),
            ("CAR-IND", "Ingeniería Industrial", "10 cuatrimestres", ARANCEL_CARRERA_DEFAULT),
            ("CAR-ADM-GP", "Administración de Empresas con énfasis en Gerencia de Proyectos", "10 cuatrimestres", ARANCEL_CARRERA_DEFAULT),
            ("CAR-ADM-RH", "Administración de Empresas con énfasis en Recursos Humanos", "10 cuatrimestres", ARANCEL_CARRERA_DEFAULT),
        ]
        cursor.executemany("""
            INSERT INTO carreras (codigo, nombre, duracion, arancel)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (codigo) DO NOTHING;
        """, carreras_iniciales)

        cursos_iniciales = [
            ("CUR-DA", "Data Analyst", 4, 20, ARANCEL_CURSO_DEFAULT, "Lunes", "6:00 p.m.", "9:00 p.m.", "Virtual", "Prof. Carlos Méndez"),
            ("CUR-DE", "Data Engineer", 4, 20, ARANCEL_CURSO_DEFAULT, "Martes", "6:00 p.m.", "9:00 p.m.", "Virtual", "Prof. Laura Vargas"),
            ("CUR-BI", "Business Intelligence Expert", 4, 20, ARANCEL_CURSO_DEFAULT, "Miércoles", "5:00 p.m.", "8:00 p.m.", "Híbrido", "Prof. Andrés Solís"),
            ("CUR-MD", "Minería de Datos", 4, 20, ARANCEL_CURSO_DEFAULT, "Jueves", "6:00 p.m.", "9:00 p.m.", "Virtual", "Prof. Sofía Rojas"),
            ("CUR-PY", "Python Developer", 4, 20, ARANCEL_CURSO_DEFAULT, "Viernes", "5:00 p.m.", "8:00 p.m.", "Presencial", "Prof. Diego Morales"),
            ("CUR-BD", "Big Data Analyst", 4, 20, ARANCEL_CURSO_DEFAULT, "Sábado", "2:00 p.m.", "5:00 p.m.", "Virtual", "Prof. Elena Castro"),
        ]
        cursor.executemany("""
            INSERT INTO cursos (codigo, nombre, creditos, cupo_maximo, arancel, dia, hora_inicio, hora_fin, modalidad, profesor)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (codigo) DO NOTHING;
        """, cursos_iniciales)

        conn.commit()
        return True, "Base de datos conectada y lista."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al inicializar la base de datos: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# --- Usuarios, Roles y Perfil ---
def registrar_usuario(usuario, nombre_completo, password, rol="Administrador",
                      identificacion=None, apellidos=None, correo=None):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        estudiante_id = None

        if rol == "Estudiante":
            cursor.execute("SELECT id FROM estudiantes WHERE identificacion = %s", (identificacion,))
            est_existente = cursor.fetchone()
            if est_existente:
                estudiante_id = est_existente[0]
            else:
                cursor.execute(
                    "INSERT INTO estudiantes (identificacion, nombre, apellidos, correo) VALUES (%s, %s, %s, %s) RETURNING id",
                    (identificacion, nombre_completo, apellidos, correo)
                )
                estudiante_id = cursor.fetchone()[0]
            nombre_mostrar = f"{nombre_completo} {apellidos}".strip()
        else:
            nombre_mostrar = nombre_completo

        password_hash = _encriptar_password(password)
        cursor.execute(
            """
            INSERT INTO usuarios (usuario, nombre_completo, password_hash, rol, estudiante_id, correo)
            VALUES (%s, %s, %s, %s, %s, %s)
            """,
            (usuario, nombre_mostrar, password_hash, rol, estudiante_id, correo)
        )
        conn.commit()
        return True, f"Cuenta de {rol} registrada exitosamente. Ahora puede iniciar sesión."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al registrar usuario: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def verificar_usuario(usuario, password):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        password_hash = _encriptar_password(password)
        cursor.execute(
            """
            SELECT u.id, u.usuario, u.nombre_completo, u.rol, u.estudiante_id,
                   COALESCE(e.correo, u.correo, '') AS correo,
                   u.foto_perfil
            FROM usuarios u
            LEFT JOIN estudiantes e ON u.estudiante_id = e.id
            WHERE u.usuario = %s AND u.password_hash = %s
            """,
            (usuario, password_hash)
        )
        return cursor.fetchone(), None
    except Error as e:
        return None, f"Error al validar credenciales: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_perfil_usuario(usuario_id):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute(
            """
            SELECT u.id, u.usuario, u.nombre_completo, u.rol, u.estudiante_id,
                   COALESCE(e.correo, u.correo, '') AS correo,
                   u.foto_perfil
            FROM usuarios u
            LEFT JOIN estudiantes e ON u.estudiante_id = e.id
            WHERE u.id = %s
            """,
            (usuario_id,)
        )
        return cursor.fetchone(), None
    except Error as e:
        return None, f"Error al consultar perfil: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def actualizar_foto_perfil(usuario_id, foto_base64):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("UPDATE usuarios SET foto_perfil = %s WHERE id = %s", (foto_base64, usuario_id))
        conn.commit()
        return True, "Foto de perfil actualizada." if foto_base64 else "Foto eliminada. Se restauró el ícono por defecto."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al actualizar foto de perfil: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def actualizar_correo_usuario(usuario_id, estudiante_id, nuevo_correo):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("UPDATE usuarios SET correo = %s WHERE id = %s", (nuevo_correo, usuario_id))
        if estudiante_id:
            cursor.execute("UPDATE estudiantes SET correo = %s WHERE id = %s", (nuevo_correo, estudiante_id))
        conn.commit()
        return True, "Correo electrónico actualizado exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al actualizar correo (verifique que no esté en uso): {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def cambiar_password_usuario(usuario_id, password_actual, password_nueva):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        hash_actual = _encriptar_password(password_actual)
        cursor.execute("SELECT id FROM usuarios WHERE id = %s AND password_hash = %s", (usuario_id, hash_actual))
        if not cursor.fetchone():
            return False, "La contraseña actual es incorrecta."

        hash_nueva = _encriptar_password(password_nueva)
        cursor.execute("UPDATE usuarios SET password_hash = %s WHERE id = %s", (hash_nueva, usuario_id))
        conn.commit()
        return True, "Contraseña actualizada exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al cambiar contraseña: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# --- Estudiantes ---
def registrar_estudiante(identificacion, nombre, apellidos, correo):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO estudiantes (identificacion, nombre, apellidos, correo) VALUES (%s, %s, %s, %s)",
            (identificacion, nombre, apellidos, correo)
        )
        conn.commit()
        return True, "Estudiante registrado exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al registrar estudiante: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_estudiantes():
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id, identificacion, nombre, apellidos, correo
            FROM estudiantes
            ORDER BY id DESC
        """)
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar estudiantes: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def actualizar_estudiante(estudiante_id, identificacion, nombre, apellidos, correo):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE estudiantes
            SET identificacion = %s, nombre = %s, apellidos = %s, correo = %s
            WHERE id = %s
        """, (identificacion, nombre, apellidos, correo, estudiante_id))
        conn.commit()
        return True, "Estudiante actualizado exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al actualizar estudiante: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def eliminar_estudiante(estudiante_id):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM matriculas WHERE estudiante_id = %s", (estudiante_id,))
        if cursor.fetchone()[0] > 0:
            return False, "No se puede eliminar: el estudiante tiene matrículas activas. Anúlelas primero."

        cursor.execute("DELETE FROM estudiantes WHERE id = %s", (estudiante_id,))
        conn.commit()
        return True, "Estudiante eliminado exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al eliminar estudiante: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# --- Carreras ---
def registrar_carrera(codigo, nombre, duracion, arancel=ARANCEL_CARRERA_DEFAULT):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO carreras (codigo, nombre, duracion, arancel) VALUES (%s, %s, %s, %s)",
            (codigo, nombre, duracion, arancel)
        )
        conn.commit()
        return True, "Carrera registrada exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al registrar carrera: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_carreras():
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT id, codigo, nombre, duracion, arancel FROM carreras ORDER BY id ASC")
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar carreras: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def actualizar_carrera(carrera_id, codigo, nombre, duracion, arancel=ARANCEL_CARRERA_DEFAULT):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("""
            UPDATE carreras
            SET codigo = %s, nombre = %s, duracion = %s, arancel = %s
            WHERE id = %s
        """, (codigo, nombre, duracion, arancel, carrera_id))
        conn.commit()
        return True, "Carrera actualizada exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al actualizar carrera: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def eliminar_carrera(carrera_id):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM carreras WHERE id = %s", (carrera_id,))
        conn.commit()
        return True, "Carrera eliminada exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al eliminar carrera: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# --- Cursos ---
def registrar_curso(codigo, nombre, creditos, cupo_maximo=30, arancel=ARANCEL_CURSO_DEFAULT,
                    dia="Lunes", hora_inicio="6:00 p.m.", hora_fin="9:00 p.m.", modalidad="Virtual", profesor="Por asignar"):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO cursos (codigo, nombre, creditos, cupo_maximo, arancel, dia, hora_inicio, hora_fin, modalidad, profesor)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            (codigo, nombre, creditos, cupo_maximo, arancel, dia, hora_inicio, hora_fin, modalidad, profesor)
        )
        conn.commit()
        return True, "Curso creado exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al crear curso: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_cursos():
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                c.id,
                c.codigo,
                c.nombre,
                c.creditos,
                c.cupo_maximo,
                COUNT(m.id) AS matriculados,
                (c.cupo_maximo - COUNT(m.id)) AS disponibles,
                c.arancel,
                c.dia,
                c.hora_inicio,
                c.hora_fin,
                c.modalidad,
                c.profesor
            FROM cursos c
            LEFT JOIN matriculas m ON c.id = m.curso_id
            GROUP BY c.id
            ORDER BY c.id DESC
        """)
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar cursos: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def actualizar_curso(curso_id, codigo, nombre, creditos, cupo_maximo, arancel=ARANCEL_CURSO_DEFAULT,
                     dia="Lunes", hora_inicio="6:00 p.m.", hora_fin="9:00 p.m.", modalidad="Virtual", profesor="Por asignar"):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM matriculas WHERE curso_id = %s", (curso_id,))
        matriculados = cursor.fetchone()[0]
        if cupo_maximo < matriculados:
            return False, f"El cupo máximo ({cupo_maximo}) no puede ser menor a los estudiantes ya matriculados ({matriculados})."

        cursor.execute("""
            UPDATE cursos
            SET codigo = %s, nombre = %s, creditos = %s, cupo_maximo = %s, arancel = %s,
                dia = %s, hora_inicio = %s, hora_fin = %s, modalidad = %s, profesor = %s
            WHERE id = %s
        """, (codigo, nombre, creditos, cupo_maximo, arancel, dia, hora_inicio, hora_fin, modalidad, profesor, curso_id))
        conn.commit()
        return True, "Curso actualizado exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al actualizar curso: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def eliminar_curso(curso_id):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM matriculas WHERE curso_id = %s", (curso_id,))
        if cursor.fetchone()[0] > 0:
            return False, "No se puede eliminar: el curso tiene estudiantes matriculados. Anule esas matrículas primero."

        cursor.execute("DELETE FROM cursos WHERE id = %s", (curso_id,))
        conn.commit()
        return True, "Curso eliminado exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al eliminar curso: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# --- Matrículas ---
def registrar_matricula(estudiante_id, curso_id, periodo="I Cuatrimestre 2027"):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT c.cupo_maximo, COUNT(m.id), c.creditos, c.dia, c.hora_inicio, c.hora_fin, c.nombre
            FROM cursos c
            LEFT JOIN matriculas m ON c.id = m.curso_id
            WHERE c.id = %s
            GROUP BY c.id
        """, (curso_id,))
        resultado = cursor.fetchone()

        if not resultado:
            return False, "El curso seleccionado no existe."

        cupo_maximo, matriculados, creditos_nuevo, dia_nuevo, ini_nuevo, fin_nuevo, nom_nuevo = resultado
        if matriculados >= cupo_maximo:
            return False, "No hay cupos disponibles en este curso."

        cursor.execute("""
            SELECT COALESCE(SUM(c.creditos), 0)
            FROM matriculas m
            JOIN cursos c ON m.curso_id = c.id
            WHERE m.estudiante_id = %s AND m.periodo = %s
        """, (estudiante_id, periodo))
        creditos_actuales = cursor.fetchone()[0]

        if creditos_actuales + creditos_nuevo > MAX_CREDITOS_PERIODO:
            return False, (
                f"Límite de créditos excedido para {periodo}. "
                f"Actualmente tiene {creditos_actuales} créditos y este curso suma {creditos_nuevo} "
                f"(Máximo permitido: {MAX_CREDITOS_PERIODO})."
            )

        cursor.execute("""
            SELECT c.codigo, c.nombre, c.dia, c.hora_inicio, c.hora_fin
            FROM matriculas m
            JOIN cursos c ON m.curso_id = c.id
            WHERE m.estudiante_id = %s AND m.periodo = %s AND c.dia = %s
        """, (estudiante_id, periodo, dia_nuevo))
        cursos_mismo_dia = cursor.fetchall()

        nuevo_ini_min = hora_a_minutos(ini_nuevo)
        nuevo_fin_min = hora_a_minutos(fin_nuevo)

        for cod_ex, nom_ex, dia_ex, ini_ex, fin_ex in cursos_mismo_dia:
            ex_ini_min = hora_a_minutos(ini_ex)
            ex_fin_min = hora_a_minutos(fin_ex)
            if nuevo_ini_min < ex_fin_min and ex_ini_min < nuevo_fin_min:
                return False, (
                    f"⚠️ Choque de horario detectado en {periodo}: "
                    f"'{nom_nuevo}' ({dia_nuevo} {ini_nuevo} - {fin_nuevo}) choca con "
                    f"'{cod_ex} - {nom_ex}' ({dia_ex} {ini_ex} - {fin_ex})."
                )

        cursor.execute(
            "INSERT INTO matriculas (estudiante_id, curso_id, periodo, estado_pago) VALUES (%s, %s, %s, 'Pendiente')",
            (estudiante_id, curso_id, periodo)
        )
        conn.commit()
        return True, f"Matrícula realizada exitosamente en {periodo} (Estado: Pendiente de pago)."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al realizar matrícula (puede que ya esté matriculado en este curso): {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_matriculas(estudiante_id=None):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        query = """
            SELECT
                m.id,
                e.identificacion,
                e.nombre || ' ' || e.apellidos AS estudiante,
                c.codigo,
                c.nombre AS curso,
                c.creditos,
                m.periodo,
                c.arancel,
                m.estado_pago,
                TO_CHAR(m.fecha_matricula, 'YYYY-MM-DD HH24:MI') AS fecha
            FROM matriculas m
            JOIN estudiantes e ON m.estudiante_id = e.id
            JOIN cursos c ON m.curso_id = c.id
        """
        params = ()
        if estudiante_id is not None:
            query += " WHERE m.estudiante_id = %s"
            params = (estudiante_id,)
        query += " ORDER BY m.fecha_matricula DESC"
        cursor.execute(query, params)
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar matrículas: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def eliminar_matricula(matricula_id):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("DELETE FROM matriculas WHERE id = %s", (matricula_id,))
        conn.commit()
        return True, "Matrícula anulada exitosamente."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al anular matrícula: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# --- Horario y Expediente Académico ---
def obtener_expediente_estudiante(estudiante_id, periodo=None):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        query = """
            SELECT
                m.id,
                m.periodo,
                c.codigo,
                c.nombre,
                c.creditos,
                c.dia,
                c.hora_inicio,
                c.hora_fin,
                c.modalidad,
                c.profesor,
                m.nota,
                m.estado_academico,
                m.estado_pago
            FROM matriculas m
            JOIN cursos c ON m.curso_id = c.id
            WHERE m.estudiante_id = %s
        """
        params = [estudiante_id]
        if periodo and periodo != "Todos":
            query += " AND m.periodo = %s"
            params.append(periodo)
        query += " ORDER BY m.periodo DESC, c.dia ASC, c.hora_inicio ASC"
        cursor.execute(query, tuple(params))
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar el expediente del estudiante: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def actualizar_nota_matricula(matricula_id, nota):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        estado_acad = "Aprobado" if nota >= 70 else "Reprobado"
        cursor.execute("""
            UPDATE matriculas
            SET nota = %s, estado_academico = %s
            WHERE id = %s
        """, (nota, estado_acad, matricula_id))
        conn.commit()
        return True, f"Calificación registrada ({nota:.1f} — {estado_acad})."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al registrar calificación: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# --- Becas ---
def registrar_solicitud_beca(estudiante_id, tipo_solicitud, motivo, documento_adjunto="No adjuntado"):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()

        cursor.execute("""
            SELECT COUNT(*) FROM solicitudes_beca
            WHERE estudiante_id = %s AND estado = 'En Revisión'
        """, (estudiante_id,))
        if cursor.fetchone()[0] > 0:
            return False, "Este estudiante ya tiene una solicitud de beca en revisión."

        cursor.execute("""
            INSERT INTO solicitudes_beca (estudiante_id, tipo_solicitud, motivo, documento_adjunto)
            VALUES (%s, %s, %s, %s)
        """, (estudiante_id, tipo_solicitud, motivo, documento_adjunto))
        conn.commit()
        return True, "Solicitud de beca enviada exitosamente. Estado actual: En Revisión."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al registrar solicitud de beca: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_solicitudes_beca(estudiante_id=None):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        query = """
            SELECT
                s.id,
                e.identificacion,
                e.nombre || ' ' || e.apellidos AS estudiante,
                s.tipo_solicitud,
                s.motivo,
                s.documento_adjunto,
                s.categoria_asignada,
                s.estado,
                TO_CHAR(s.fecha_solicitud, 'YYYY-MM-DD HH24:MI') AS fecha
            FROM solicitudes_beca s
            JOIN estudiantes e ON s.estudiante_id = e.id
        """
        params = ()
        if estudiante_id is not None:
            query += " WHERE s.estudiante_id = %s"
            params = (estudiante_id,)
        query += " ORDER BY s.fecha_solicitud DESC"
        cursor.execute(query, params)
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar solicitudes de beca: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def resolver_solicitud_beca(solicitud_id, estado, categoria_asignada):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        if estado != "Aprobada":
            categoria_asignada = "Sin asignar"

        cursor.execute("""
            UPDATE solicitudes_beca
            SET estado = %s, categoria_asignada = %s
            WHERE id = %s
        """, (estado, categoria_asignada, solicitud_id))
        conn.commit()
        return True, f"Solicitud #{solicitud_id} actualizada a '{estado}' ({categoria_asignada})."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al resolver solicitud de beca: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_beca_aprobada_estudiante(estudiante_id):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT categoria_asignada
            FROM solicitudes_beca
            WHERE estudiante_id = %s AND estado = 'Aprobada'
            ORDER BY fecha_solicitud DESC
            LIMIT 1
        """, (estudiante_id,))
        fila = cursor.fetchone()
        return fila[0] if fila else None, None
    except Error as e:
        return None, f"Error al consultar beca aprobada: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# --- Pagos ---
def obtener_estudiantes_con_pendientes(estudiante_id=None):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        query = """
            SELECT DISTINCT e.id, e.identificacion, e.nombre, e.apellidos
            FROM estudiantes e
            JOIN matriculas m ON e.id = m.estudiante_id
            WHERE m.estado_pago = 'Pendiente'
        """
        params = ()
        if estudiante_id is not None:
            query += " AND e.id = %s"
            params = (estudiante_id,)
        query += " ORDER BY e.nombre ASC"
        cursor.execute(query, params)
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar estudiantes pendientes de pago: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_matriculas_pendientes_estudiante(estudiante_id):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                m.id,
                m.periodo,
                c.codigo,
                c.nombre,
                c.arancel,
                TO_CHAR(m.fecha_matricula, 'YYYY-MM-DD HH24:MI') AS fecha
            FROM matriculas m
            JOIN cursos c ON m.curso_id = c.id
            WHERE m.estudiante_id = %s AND m.estado_pago = 'Pendiente'
            ORDER BY m.fecha_matricula ASC
        """, (estudiante_id,))
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar matrículas pendientes: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def registrar_pago(estudiante_id, tipo_beca, monto_cursos, descuento, monto_matricula, metodo_pago, referencia):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        monto_total = (monto_cursos - descuento) + monto_matricula

        cursor.execute("""
            INSERT INTO pagos (estudiante_id, tipo_beca, monto_cursos, descuento, monto_matricula, monto_total, metodo_pago, referencia)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (estudiante_id, tipo_beca, monto_cursos, descuento, monto_matricula, monto_total, metodo_pago, referencia))

        cursor.execute("""
            UPDATE matriculas
            SET estado_pago = 'Pagado'
            WHERE estudiante_id = %s AND estado_pago = 'Pendiente'
        """, (estudiante_id,))

        conn.commit()
        return True, f"Pago por ₡{monto_total:,.0f} ({tipo_beca}) registrado exitosamente. Matrículas actualizadas a 'Pagado'."
    except Error as e:
        if conn:
            conn.rollback()
        return False, f"Error al registrar pago: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_pagos(estudiante_id=None):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        query = """
            SELECT
                p.id,
                p.estudiante_id,
                e.identificacion,
                e.nombre || ' ' || e.apellidos AS estudiante,
                p.tipo_beca,
                p.monto_cursos,
                p.descuento,
                p.monto_matricula,
                p.monto_total,
                p.metodo_pago,
                COALESCE(p.referencia, '-') AS referencia,
                TO_CHAR(p.fecha_pago, 'YYYY-MM-DD HH24:MI') AS fecha
            FROM pagos p
            JOIN estudiantes e ON p.estudiante_id = e.id
        """
        params = ()
        if estudiante_id is not None:
            query += " WHERE p.estudiante_id = %s"
            params = (estudiante_id,)
        query += " ORDER BY p.fecha_pago DESC"
        cursor.execute(query, params)
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar historial de pagos: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def obtener_cursos_para_comprobante(estudiante_id):
    conn = None
    cursor = None
    try:
        conn = obtener_conexion()
        cursor = conn.cursor()
        cursor.execute("""
            SELECT
                c.codigo,
                c.nombre,
                c.creditos,
                m.periodo,
                c.dia,
                c.hora_inicio,
                c.hora_fin,
                c.modalidad,
                c.arancel
            FROM matriculas m
            JOIN cursos c ON m.curso_id = c.id
            WHERE m.estudiante_id = %s AND m.estado_pago = 'Pagado'
            ORDER BY m.periodo DESC, c.codigo ASC
        """, (estudiante_id,))
        return cursor.fetchall(), None
    except Error as e:
        return [], f"Error al consultar cursos para comprobante: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()