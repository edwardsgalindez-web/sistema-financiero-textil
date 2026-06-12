"""
utils/excel_io.py
-----------------
Importación y exportación de datos en formato Excel.

  - exportar_excel(): genera un libro .xlsx con una hoja por módulo más hojas
    de Estado de Resultados, Indicadores y Proyección.
  - importar_excel(): lee un libro .xlsx y vuelca los registros a la base de datos,
    haciendo coincidir nombres de hoja con tablas.
"""

import io
import pandas as pd
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

import database as db
from . import finance

AZUL = "1F4E78"
GRIS = "D9E1F2"


def _estilo_encabezado(ws, ncols):
    for c in range(1, ncols + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, color="FFFFFF", name="Arial", size=11)
        cell.fill = PatternFill("solid", start_color=AZUL)
        cell.alignment = Alignment(horizontal="center", vertical="center")


def _autoancho(ws):
    for col in ws.columns:
        try:
            length = max(len(str(c.value)) for c in col if c.value is not None)
        except ValueError:
            length = 10
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max(length + 2, 12), 40)


def exportar_excel() -> bytes:
    """Genera el libro Excel completo en memoria y devuelve los bytes."""
    data = {t: db.fetch_df(t) for t in db.COLUMNS}
    tasa = db.get_parametro("tasa_impuesto", 0.35)
    efectivo = db.get_parametro("efectivo_inicial", 0.0)
    capital = db.get_parametro("capital_social", 0.0)

    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        # Hojas de datos crudos por módulo
        for tabla, df in data.items():
            df_out = df.drop(columns=["id"], errors="ignore")
            sheet = tabla[:31]
            (df_out if not df_out.empty else pd.DataFrame(columns=db.COLUMNS[tabla])).to_excel(
                writer, sheet_name=sheet, index=False)

        # Estado de Resultados
        er = finance.estado_resultados(data, periodo=None, tasa_impuesto=tasa)
        pd.DataFrame(list(er.items()), columns=["Concepto", "Valor"]).to_excel(
            writer, sheet_name="Estado_Resultados", index=False)

        # Indicadores
        ind = finance.indicadores(data, tasa, efectivo, capital)
        pd.DataFrame(list(ind.items()), columns=["Indicador", "Valor"]).to_excel(
            writer, sheet_name="Indicadores", index=False)

        # Proyección 12 meses (escenario base)
        proy = finance.proyeccion(data, meses=12, escenario="base",
                                  crecimiento_base=db.get_parametro("tasa_crecimiento", 0.05))
        (proy if not proy.empty else pd.DataFrame(
            columns=["Periodo", "Ventas Proyectadas", "Egresos Proyectados", "Utilidad Proyectada"])
         ).to_excel(writer, sheet_name="Proyeccion_12m", index=False)

    # Post-formato
    buffer.seek(0)
    from openpyxl import load_workbook
    wb = load_workbook(buffer)
    for ws in wb.worksheets:
        if ws.max_row >= 1:
            _estilo_encabezado(ws, ws.max_column)
            _autoancho(ws)
            ws.freeze_panes = "A2"
    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out.getvalue()


def importar_excel(file) -> dict:
    """
    Lee un Excel y vuelca a la BD las hojas cuyo nombre coincida con una tabla.
    Devuelve un resumen {tabla: filas_importadas}.
    """
    resumen = {}
    xls = pd.read_excel(file, sheet_name=None)
    for hoja, df in xls.items():
        tabla = hoja.strip().lower()
        if tabla not in db.COLUMNS:
            continue
        cols_validas = db.COLUMNS[tabla]
        df = df[[c for c in df.columns if c in cols_validas]]
        n = 0
        for _, row in df.iterrows():
            datos = {c: (None if pd.isna(row[c]) else row[c]) for c in df.columns}
            if any(v is not None for v in datos.values()):
                db.insert(tabla, datos)
                n += 1
        resumen[tabla] = n
    return resumen
