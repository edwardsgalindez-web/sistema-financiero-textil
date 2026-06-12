"""
utils/pdf_export.py
-------------------
Genera un Reporte Ejecutivo en PDF con: portada, indicadores clave, estado de
resultados, balance, punto de equilibrio y comentarios del análisis inteligente.
Usa reportlab (sin dependencias externas a internet).
"""

import io
from datetime import date

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import (SimpleDocTemplate, Paragraph, Spacer, Table,
                                TableStyle)

import database as db
from . import finance, analysis

AZUL = colors.HexColor("#1F4E78")
GRIS = colors.HexColor("#D9E1F2")
ROJO = colors.HexColor("#C00000")
VERDE = colors.HexColor("#2E7D32")
AMBAR = colors.HexColor("#B8860B")


def _money(x):
    return f"${x:,.0f}"


def _tabla(data_rows, col_widths=None):
    t = Table(data_rows, colWidths=col_widths, hAlign="LEFT")
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), AZUL),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTNAME", (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


def generar_pdf(empresa="PYME Confección Textil") -> bytes:
    data = {t: db.fetch_df(t) for t in db.COLUMNS}
    tasa = db.get_parametro("tasa_impuesto", 0.35)
    efectivo = db.get_parametro("efectivo_inicial", 0.0)
    capital = db.get_parametro("capital_social", 0.0)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=2 * cm, bottomMargin=2 * cm,
                            leftMargin=2 * cm, rightMargin=2 * cm)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=styles["Title"], textColor=AZUL, fontSize=20)
    h2 = ParagraphStyle("h2", parent=styles["Heading2"], textColor=AZUL)
    normal = styles["Normal"]
    el = []

    el.append(Paragraph("Reporte Ejecutivo Financiero", h1))
    el.append(Paragraph(empresa, styles["Heading3"]))
    el.append(Paragraph(f"Fecha de generación: {date.today():%d/%m/%Y}", normal))
    el.append(Spacer(1, 0.6 * cm))

    # Indicadores
    ind = finance.indicadores(data, tasa, efectivo, capital)
    el.append(Paragraph("Indicadores Financieros", h2))
    rows = [["Indicador", "Valor"]]
    fmt_pct = {"Margen Bruto", "Margen Operacional", "Margen Neto", "ROA", "ROE",
               "Nivel de Endeudamiento"}
    for k, v in ind.items():
        if k in fmt_pct:
            val = f"{v*100:,.1f}%"
        elif k in ("EBITDA", "Capital de Trabajo"):
            val = _money(v)
        else:
            val = f"{v:,.2f}"
        rows.append([k, val])
    el.append(_tabla(rows, [8 * cm, 4 * cm]))
    el.append(Spacer(1, 0.5 * cm))

    # Estado de Resultados
    er = finance.estado_resultados(data, periodo=None, tasa_impuesto=tasa)
    el.append(Paragraph("Estado de Resultados", h2))
    rows = [["Concepto", "Valor"]] + [[k, _money(v)] for k, v in er.items()]
    el.append(_tabla(rows, [8 * cm, 4 * cm]))
    el.append(Spacer(1, 0.5 * cm))

    # Punto de equilibrio
    pe = finance.punto_equilibrio(data)
    el.append(Paragraph("Punto de Equilibrio", h2))
    rows = [["Concepto", "Valor"],
            ["Costos Fijos", _money(pe["Costos Fijos"])],
            ["Costos Variables", _money(pe["Costos Variables"])],
            ["Margen de Contribución", _money(pe["Margen de Contribución"])],
            ["Ventas de Equilibrio", _money(pe["Ventas de Equilibrio"])],
            ["Unidades de Equilibrio", f"{pe['Unidades de Equilibrio']:,.0f}"]]
    el.append(_tabla(rows, [8 * cm, 4 * cm]))
    el.append(Spacer(1, 0.5 * cm))

    # Análisis inteligente
    el.append(Paragraph("Análisis Ejecutivo Automático", h2))
    color_map = {"ok": VERDE, "warning": AMBAR, "danger": ROJO, "info": AZUL}
    for c in analysis.generar_comentarios(data, tasa, efectivo, capital):
        st = ParagraphStyle("c", parent=normal, textColor=color_map.get(c["nivel"], colors.black),
                            leftIndent=10, spaceAfter=4)
        el.append(Paragraph(f"• {c['texto']}", st))

    doc.build(el)
    buf.seek(0)
    return buf.getvalue()
