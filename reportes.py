import io
import os
from fpdf import FPDF


def _limpiar_texto(texto):
    """Convierte texto a latin-1 seguro para FPDF reemplazando símbolos no soportados."""
    if texto is None:
        return ""
    s = str(texto).replace("₡", "CRC ").replace("—", "-").replace("→", "->")
    return s.encode("latin-1", "replace").decode("latin-1")


def generar_excel(df):
    buffer = io.BytesIO()
    df.to_excel(buffer, index=False, engine="openpyxl")
    buffer.seek(0)
    return buffer.getvalue()


def generar_pdf_tabla(titulo, df):
    pdf = FPDF(orientation="L", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=12)

    pdf.set_font("Arial", "B", 14)
    pdf.set_text_color(0, 74, 152)
    pdf.cell(0, 10, _limpiar_texto(titulo), ln=True, align="C")
    pdf.ln(3)

    columnas = list(df.columns)
    ancho_util = 277
    ancho_col = ancho_util / max(len(columnas), 1)

    pdf.set_fill_color(0, 74, 152)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", "B", 8)
    for col in columnas:
        pdf.cell(ancho_col, 8, _limpiar_texto(col)[:24], border=1, align="C", fill=True)
    pdf.ln()

    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Arial", "", 8)
    for _, fila in df.iterrows():
        for col in columnas:
            pdf.cell(ancho_col, 7, _limpiar_texto(fila[col])[:26], border=1, align="L")
        pdf.ln()

    salida = pdf.output(dest="S")
    return bytes(salida) if isinstance(salida, (bytes, bytearray)) else salida.encode("latin-1")


def generar_comprobante_pago_pdf(pago_info, cursos_pagados, ruta_logo=None):
    """
    Genera el Comprobante Oficial de Matrícula y Pago en PDF.
    pago_info: tupla (id, est_id, ident, estudiante, tipo_beca, monto_cursos,
                      descuento, monto_matricula, monto_total, metodo, referencia, fecha)
    cursos_pagados: lista de tuplas (codigo, nombre, creditos, periodo, dia, ini, fin, modalidad, arancel)
    """
    (
        pago_id, _, identificacion, estudiante, tipo_beca,
        monto_cursos, descuento, monto_matricula, monto_total,
        metodo_pago, referencia, fecha_pago
    ) = pago_info

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Encabezado institucional
    pdf.set_fill_color(0, 74, 152)
    pdf.rect(0, 0, 210, 32, style="F")

    if ruta_logo and os.path.exists(ruta_logo):
        try:
            pdf.image(ruta_logo, x=12, y=6, h=20)
        except Exception:
            pass

    pdf.set_xy(55, 8)
    pdf.set_font("Arial", "B", 15)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(145, 8, _limpiar_texto("COMPROBANTE OFICIAL DE MATRÍCULA Y PAGO"), ln=True, align="R")

    pdf.set_xy(55, 17)
    pdf.set_font("Arial", "", 10)
    pdf.cell(145, 6, _limpiar_texto("Universidad CENFOTEC - Portal Estudiantil"), ln=True, align="R")

    pdf.ln(14)

    # Datos del comprobante y estudiante
    pdf.set_text_color(0, 74, 152)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 8, _limpiar_texto(f"Comprobante N° #{pago_id:05d}"), ln=True)

    pdf.set_draw_color(200, 210, 225)
    pdf.set_fill_color(245, 248, 252)
    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Arial", "", 10)

    datos_izq = [
        ("Estudiante:", estudiante),
        ("Identificación:", identificacion),
        ("Fecha de Pago:", fecha_pago),
    ]
    datos_der = [
        ("Método de Pago:", metodo_pago),
        ("Referencia:", referencia),
        ("Beca Aplicada:", tipo_beca),
    ]

    for (k1, v1), (k2, v2) in zip(datos_izq, datos_der):
        pdf.set_font("Arial", "B", 9)
        pdf.cell(28, 7, _limpiar_texto(k1), border="LTB", fill=True)
        pdf.set_font("Arial", "", 9)
        pdf.cell(67, 7, _limpiar_texto(v1)[:34], border="TB", fill=True)
        pdf.set_font("Arial", "B", 9)
        pdf.cell(30, 7, _limpiar_texto(k2), border="TB", fill=True)
        pdf.set_font("Arial", "", 9)
        pdf.cell(65, 7, _limpiar_texto(v2)[:32], border="RTB", fill=True, ln=True)

    pdf.ln(6)

    # Detalle de cursos matriculados
    pdf.set_text_color(0, 74, 152)
    pdf.set_font("Arial", "B", 11)
    pdf.cell(0, 8, _limpiar_texto("Detalle de Cursos Matriculados"), ln=True)

    pdf.set_fill_color(0, 74, 152)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", "B", 8)
    pdf.cell(22, 8, "Codigo", border=1, align="C", fill=True)
    pdf.cell(52, 8, "Curso", border=1, align="C", fill=True)
    pdf.cell(50, 8, "Horario (12h)", border=1, align="C", fill=True)
    pdf.cell(24, 8, "Modalidad", border=1, align="C", fill=True)
    pdf.cell(14, 8, "Cred.", border=1, align="C", fill=True)
    pdf.cell(28, 8, "Arancel", border=1, align="C", fill=True, ln=True)

    pdf.set_text_color(30, 30, 30)
    pdf.set_font("Arial", "", 8)
    if cursos_pagados:
        for cod, nom, cred, per, dia, h_ini, h_fin, mod, ara in cursos_pagados:
            horario = f"{dia} {h_ini} - {h_fin}"
            pdf.cell(22, 7, _limpiar_texto(cod), border=1, align="C")
            pdf.cell(52, 7, _limpiar_texto(nom)[:28], border=1)
            pdf.cell(50, 7, _limpiar_texto(horario)[:28], border=1, align="C")
            pdf.cell(24, 7, _limpiar_texto(mod), border=1, align="C")
            pdf.cell(14, 7, str(cred), border=1, align="C")
            pdf.cell(28, 7, _limpiar_texto(f"CRC {ara:,.0f}"), border=1, align="R", ln=True)
    else:
        pdf.cell(190, 8, _limpiar_texto("Sin detalle de cursos registrados en este comprobante."), border=1, align="C", ln=True)

    pdf.ln(6)

    # Resumen financiero
    pdf.set_x(110)
    pdf.set_font("Arial", "B", 10)
    pdf.set_text_color(0, 74, 152)
    pdf.cell(90, 8, _limpiar_texto("Resumen Financiero"), ln=True)

    resumen = [
        ("Subtotal Cursos:", f"CRC {monto_cursos:,.0f}"),
        ("Descuento por Beca:", f"-CRC {descuento:,.0f}"),
        ("Matrícula Cuatrimestral Base:", f"CRC {monto_matricula:,.0f}"),
    ]
    pdf.set_text_color(30, 30, 30)
    for etiqueta, valor in resumen:
        pdf.set_x(110)
        pdf.set_font("Arial", "", 9)
        pdf.cell(55, 7, _limpiar_texto(etiqueta), border=1)
        pdf.cell(35, 7, _limpiar_texto(valor), border=1, align="R", ln=True)

    pdf.set_x(110)
    pdf.set_fill_color(0, 74, 152)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Arial", "B", 10)
    pdf.cell(55, 9, _limpiar_texto("TOTAL PAGADO:"), border=1, fill=True)
    pdf.cell(35, 9, _limpiar_texto(f"CRC {monto_total:,.0f}"), border=1, align="R", fill=True, ln=True)

    pdf.ln(12)
    pdf.set_text_color(110, 110, 110)
    pdf.set_font("Arial", "I", 8)
    pdf.multi_cell(
        0, 5,
        _limpiar_texto(
            "Este documento constituye un comprobante electrónico oficial emitido por el Sistema de Gestión de Matrículas. "
            "Conserve este PDF para cualquier trámite ante Registro o Tesorería."
        ),
        align="C"
    )

    salida = pdf.output(dest="S")
    return bytes(salida) if isinstance(salida, (bytes, bytearray)) else salida.encode("latin-1")
