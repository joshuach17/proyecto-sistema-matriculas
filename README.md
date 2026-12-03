<div align="center">

# Sistema de Gestión de Matrículas — Portal Universitario

**Plataforma web integral de administración académica, matrícula en línea, becas, pagos y notificaciones automatizadas.**

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-Cloud-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon_Serverless-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Status](https://img.shields.io/badge/Estado-En_Producción-10B981?style=for-the-badge)

### [Ver Aplicación en Vivo]([https://tu-app.streamlit.app](https://proyecto-sistema-matriculas.streamlit.app/)

*Proyecto Final — Módulo Fundamentos de Python | Universidad CENFOTEC*

</div>

---

## Acerca del Proyecto

Este proyecto nació como la entrega final del módulo **Fundamentos de Python** en la **Universidad CENFOTEC**, cuyo objetivo académico consistía en desarrollar un sistema web funcional para la gestión de matrículas universitarias.

Con el propósito de convertir un ejercicio académico en una solución realista y lista para producción, decidí **llevar el alcance mucho más allá de los requerimientos iniciales del proyecto**. En lugar de limitarme a un registro básico en consola o a un CRUD local, diseñé y desplegué una **aplicación web full-stack en la nube** con arquitectura modular, base de datos relacional serverless, seguridad criptográfica para control de accesos, automatización de correos corporativos en HTML, emisión de comprobantes oficiales en PDF y una experiencia visual inspirada en portales universitarios modernos de Costa Rica.

---

## Arquitectura y Stack Tecnológico

| Capa | Tecnología | Uso en el Sistema |
| :--- | :--- | :--- |
| **Frontend e Interfaz** | **Streamlit + CSS personalizado** | Interfaz responsiva en modo oscuro corporativo (`.streamlit/config.toml`), diálogos modales (`@st.dialog`), caché de recursos (`@st.cache_resource`) y cuadrícula de tarjetas para cursos. |
| **Base de Datos** | **PostgreSQL (Neon Serverless)** | Persistencia relacional en la nube mediante `psycopg2`, con soporte automático de conexión híbrida (local o nube vía `DATABASE_URL`) y `connect_timeout`. |
| **Seguridad y Accesos** | **`hashlib` (SHA-256) + `secrets`** | Cifrado de contraseñas, tokens criptográficos de un solo uso para invitación de administradores y códigos OTP de 6 dígitos con expiración de 15 minutos. |
| **Notificaciones** | **SMTP (`smtplib` + `ssl`)** | Envío automatizado de correos institucionales en HTML con logotipo embebido (`CID`) a través de Gmail y Contraseñas de Aplicación. |
| **Reportes y Datos** | **Pandas, FPDF y OpenPyXL** | Análisis de promedios ponderados, filtrado dinámico, exportación de tablas a Excel (`.xlsx`) y PDF, y generación de comprobantes oficiales de pago en PDF. |
| **Despliegue** | **Streamlit Community Cloud + GitHub** | Despliegue continuo en línea 24/7 con gestión segura de credenciales mediante `st.secrets`. |

---

## Funcionalidades Principales

### 1. Seguridad, Roles y Control de Accesos
* **Control de acceso basado en roles (RBAC):** Vistas, menús y permisos diferenciados para **Administrador** y **Estudiante**.
* **Invitaciones de un solo uso para Administradores:** Módulo exclusivo **Gestión de Accesos** que genera códigos alfanuméricos aleatorios (`ADM-XXXX-XXXX`) mediante `secrets`, invalidándolos automáticamente tras su primer uso o permitiendo revocarlos manualmente.
* **Recuperación de contraseña por correo:** Flujo en dos pasos que genera un código numérico aleatorio de 6 dígitos válido por **15 minutos**, enviado directamente al correo registrado del usuario.
* **Perfil de usuario:** Gestión de correo electrónico, cambio de contraseña y carga de foto de perfil almacenada en Base64 (con avatar SVG corporativo por defecto).

### 2. Motor Académico y Portal del Estudiante
* **Vista "Mis cursos":** Panel visual en formato de tarjetas con encabezados geométricos institucionales, filtros por estado académico, buscador en tiempo real, ordenamiento dinámico, modal de detalle (**Ver curso**) y estado vacío elegante.
* **Validación inteligente de matrícula:**
  * Control automático de cupos disponibles por curso.
  * Límite reglamentario de **16 créditos por cuatrimestre**.
  * Detección automática de **choques de horario** con soporte y normalización a formato de 12 horas (`a.m.` / `p.m.`).
* **Horario Semanal y Expediente Académico:** Consulta de horarios, registro de calificaciones (administrador), cálculo automático de **promedio ponderado** y detección de elegibilidad para **Beca Estudiante de Honor** (promedio $\ge 90$ y $\ge 12$ créditos aprobados).
* **Centro de Documentos:** Detección y descarga automática de reglamentos o guías (`.pdf`, `.docx`, `.xlsx`) alojados en la carpeta `documentos/`.

### 3. Finanzas, Becas y Documentación Oficial
* **Programa de Becas:** Flujo completo de solicitud estudiantil con carga de comprobantes y resolución por comité (Categorías **A, B, C, D, E** y **Estudiante de Honor**).
* **Módulo de Pagos automatizado:** Detecta la beca aprobada del estudiante, calcula automáticamente el porcentaje de exoneración sobre cursos y matrícula base (₡17,293), y registra pagos por SINPE Móvil, tarjeta, transferencia o exoneración total.
* **Comprobantes y Reportes (`reportes.py`):** Emisión de **Comprobante Oficial de Matrícula y Pago en PDF** con encabezado institucional y desglose financiero, además de exportación administrativa a Excel y PDF.

### 4. Correo Institucional Automatizado (`notificaciones.py`)
Envío automático de correos en formato HTML corporativo con el sello oficial (`assets/logo.png`) incrustado en el pie de página para:
1. **Bienvenida:** Confirmación de creación de cuenta (Estudiante o Administrador).
2. **Recuperación de contraseña:** Entrega del código de verificación temporal de 6 dígitos.
3. **Confirmación de matrícula:** Resumen con período, código, horario, modalidad, créditos y docente asignado.

---

## Estructura del Proyecto

```text
proyecto-sistema-matriculas/
├── .streamlit/
│   └── config.toml         # Configuración del tema oscuro corporativo
├── assets/
│   └── logo.png            # Logotipo institucional (interfaz, PDF y correos)
├── documentos/             # Reglamentos y guías descargables desde el portal
├── app.py                  # Aplicación principal, vistas, CSS y flujo por roles
├── database.py             # Capa de datos PostgreSQL, reglas de negocio y seguridad
├── notificaciones.py       # Motor SMTP y plantillas HTML de correos automáticos
├── reportes.py             # Generación de comprobantes PDF y exportaciones Excel/PDF
├── requirements.txt        # Dependencias del proyecto
└── README.md               # Documentación del proyecto
```

---

## Instalación y Despliegue

### Ejecución Local
1. Clona el repositorio e instala las dependencias:
   ```bash
   git clone [https://github.com/joshuach17/proyecto-sistema-matriculas.git](https://github.com/joshuach17/proyecto-sistema-matriculas.git)
   cd proyecto-sistema-matriculas
   pip install -r requirements.txt
   ```
2. Configura tus variables de entorno o crea el archivo `.streamlit/secrets.toml` (ver plantilla abajo).
3. Ejecuta la aplicación:
   ```bash
   streamlit run app.py
   ```

### Configuración de `Secrets` (Local o Streamlit Community Cloud)
Para habilitar la conexión a Neon PostgreSQL, el alta del primer administrador y el envío de correos vía Gmail, agrega las siguientes claves en `.streamlit/secrets.toml` o en **Settings → Secrets** de Streamlit Cloud:

```toml
DATABASE_URL = "postgresql://usuario:password@host.neon.tech/neondb?sslmode=require"

# Clave maestra inicial para registrar el primer Administrador
ADMIN_MASTER_CODE = "TU-CLAVE-MAESTRA"

# Configuración SMTP (requiere Contraseña de Aplicación de Google)
SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 465
SMTP_USER = "tu_correo@gmail.com"
SMTP_PASSWORD = "tu_contrasena_de_aplicacion_de_16_caracteres"
SMTP_FROM_NAME = "Universidad CENFOTEC - Portal de Matrículas"
```

---

## Autor

**Joshua Chacón** — [@joshuach17](https://github.com/joshuach17)  
Estudiante del programa Técnico en Análisis de Datos — **Universidad CENFOTEC**
