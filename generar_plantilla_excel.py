"""
generar_plantilla_excel.py
--------------------------
Crea 'Sistema_Financiero_Textil.xlsx': una plantilla profesional autocontenida
con fórmulas vivas (no valores quemados), semáforos por formato condicional,
dashboard con KPIs enlazados y gráficos nativos de Excel.

Hojas:
  DASHBOARD · INGRESOS · EGRESOS · CXC · CXP · NOMINA · INVENTARIO ·
  ACTIVOS · PRESTAMOS · ESTADO_RESULTADOS · INDICADORES · PARAMETROS

Convención de colores (estándar de modelos financieros):
  Azul  = entradas que el usuario cambia
  Negro = fórmulas y cálculos
  Verde = enlaces a otras hojas
"""

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.formatting.rule import CellIsRule, FormulaRule, ColorScaleRule
from openpyxl.chart import BarChart, LineChart, PieChart, Reference
from openpyxl.utils import get_column_letter

AZUL = "1F4E78"
AZUL_CLARO = "D9E1F2"
GRIS = "F2F2F2"
BLANCO = "FFFFFF"
MONEDA = '$#,##0;($#,##0);"-"'
PORC = '0.0%'

thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=thin, right=thin, top=thin, bottom=thin)
H_FONT = Font(bold=True, color=BLANCO, name="Arial", size=11)
H_FILL = PatternFill("solid", start_color=AZUL)
TITULO = Font(bold=True, color=AZUL, name="Arial", size=16)
SUBT = Font(bold=True, color=AZUL, name="Arial", size=12)
LINK = Font(color="008000", name="Arial", size=11)   # verde = enlace entre hojas
INPUT = Font(color="0000FF", name="Arial", size=11)   # azul = entrada


def estilar_encabezado(ws, fila, columnas):
    for i, titulo in enumerate(columnas, start=1):
        c = ws.cell(row=fila, column=i, value=titulo)
        c.font = H_FONT
        c.fill = H_FILL
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = BORDER
    ws.row_dimensions[fila].height = 28


def ancho(ws, anchos):
    for col, w in anchos.items():
        ws.column_dimensions[col].width = w


def crear():
    wb = Workbook()

    # ----------------------- PARAMETROS -----------------------
    par = wb.active
    par.title = "PARAMETROS"
    par["A1"] = "Parámetros del Modelo"; par["A1"].font = TITULO
    datos_par = [
        ("Tasa de impuesto de renta", 0.35, PORC),
        ("Efectivo inicial (Caja/Bancos)", 15000000, MONEDA),
        ("Capital social", 40000000, MONEDA),
        ("Crecimiento mensual proyección", 0.05, PORC),
    ]
    par["A3"] = "Concepto"; par["B3"] = "Valor"
    estilar_encabezado(par, 3, ["Concepto", "Valor"])
    for i, (nombre, val, fmt) in enumerate(datos_par, start=4):
        par.cell(row=i, column=1, value=nombre).border = BORDER
        c = par.cell(row=i, column=2, value=val)
        c.font = INPUT; c.number_format = fmt; c.border = BORDER
    ancho(par, {"A": 38, "B": 18})
    # nombres de celda usados en fórmulas
    wb.defined_names.add  # placeholder

    # ----------------------- INGRESOS -----------------------
    ing = wb.create_sheet("INGRESOS")
    ing["A1"] = "Módulo de Ingresos (Ventas)"; ing["A1"].font = TITULO
    cols_ing = ["Fecha", "Cliente", "N° Factura", "Descripción", "Cantidad",
                "Valor Venta", "Costo Producción", "Forma Pago", "Estado",
                "Utilidad", "Margen %", "Rentabilidad %"]
    estilar_encabezado(ing, 3, cols_ing)
    # filas de fórmulas (50 filas listas)
    for r in range(4, 54):
        ing.cell(row=r, column=10, value=f"=IF(F{r}=\"\",\"\",F{r}-G{r})").number_format = MONEDA
        ing.cell(row=r, column=11, value=f"=IFERROR(J{r}/F{r},0)").number_format = PORC
        ing.cell(row=r, column=12, value=f"=IFERROR(J{r}/G{r},0)").number_format = PORC
        for col in (5, 6, 7):
            ing.cell(row=r, column=col).number_format = MONEDA
    # totales
    ing["E54"] = "TOTAL"; ing["E54"].font = Font(bold=True)
    ing["F54"] = "=SUM(F4:F53)"; ing["G54"] = "=SUM(G4:G53)"; ing["J54"] = "=SUM(J4:J53)"
    for col in ("F", "G", "J"):
        ing[f"{col}54"].number_format = MONEDA; ing[f"{col}54"].font = Font(bold=True)
    ancho(ing, {"A": 12, "B": 22, "C": 12, "D": 24, "E": 10, "F": 15, "G": 15,
                "H": 14, "I": 12, "J": 14, "K": 10, "L": 12})
    ing.freeze_panes = "A4"

    # ----------------------- EGRESOS -----------------------
    egr = wb.create_sheet("EGRESOS")
    egr["A1"] = "Módulo de Egresos"; egr["A1"].font = TITULO
    cols_egr = ["Fecha", "Proveedor", "Categoría", "Descripción", "Valor",
                "Método Pago", "Centro de Costo", "Observaciones"]
    estilar_encabezado(egr, 3, cols_egr)
    for r in range(4, 54):
        egr.cell(row=r, column=5).number_format = MONEDA
    egr["D54"] = "TOTAL"; egr["D54"].font = Font(bold=True)
    egr["E54"] = "=SUM(E4:E53)"; egr["E54"].number_format = MONEDA; egr["E54"].font = Font(bold=True)
    ancho(egr, {"A": 12, "B": 22, "C": 18, "D": 24, "E": 15, "F": 14, "G": 18, "H": 22})
    egr.freeze_panes = "A4"

    # ----------------------- CXC -----------------------
    cxc = wb.create_sheet("CXC")
    cxc["A1"] = "Cuentas por Cobrar"; cxc["A1"].font = TITULO
    cols = ["Cliente", "Factura", "Fecha Emisión", "Fecha Vencimiento", "Valor",
            "Saldo", "Estado", "Días Mora", "Semáforo"]
    estilar_encabezado(cxc, 3, cols)
    for r in range(4, 34):
        cxc.cell(row=r, column=5).number_format = MONEDA
        cxc.cell(row=r, column=6).number_format = MONEDA
        cxc.cell(row=r, column=8, value=f"=IF(D{r}=\"\",\"\",IF(F{r}<=0,0,TODAY()-D{r}))")
        cxc.cell(row=r, column=9,
                 value=f"=IF(F{r}<=0,\"Verde\",IF(H{r}<=0,\"Verde\",IF(H{r}<=30,\"Amarillo\",\"Rojo\")))")
    # formato condicional de semáforo (columna I = Semáforo)
    rojo = PatternFill("solid", start_color="FFC7CE")
    amar = PatternFill("solid", start_color="FFEB9C")
    verd = PatternFill("solid", start_color="C6EFCE")
    rng = "I4:I33"
    cxc.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Rojo"'], fill=rojo))
    cxc.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Amarillo"'], fill=amar))
    cxc.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Verde"'], fill=verd))
    ancho(cxc, {"A": 22, "B": 12, "C": 14, "D": 16, "E": 15, "F": 15, "G": 12, "H": 10, "I": 12})
    cxc.freeze_panes = "A4"

    # ----------------------- CXP -----------------------
    cxp = wb.create_sheet("CXP")
    cxp["A1"] = "Cuentas por Pagar"; cxp["A1"].font = TITULO
    cols = ["Proveedor", "Factura", "Fecha Emisión", "Fecha Vencimiento", "Valor",
            "Saldo", "Estado", "Días Mora", "Semáforo"]
    estilar_encabezado(cxp, 3, cols)
    for r in range(4, 34):
        cxp.cell(row=r, column=5).number_format = MONEDA
        cxp.cell(row=r, column=6).number_format = MONEDA
        cxp.cell(row=r, column=8, value=f"=IF(D{r}=\"\",\"\",IF(F{r}<=0,0,TODAY()-D{r}))")
        cxp.cell(row=r, column=9,
                 value=f"=IF(F{r}<=0,\"Verde\",IF(H{r}<=0,\"Verde\",IF(H{r}<=30,\"Amarillo\",\"Rojo\")))")
    rng = "I4:I33"
    cxp.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Rojo"'], fill=rojo))
    cxp.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Amarillo"'], fill=amar))
    cxp.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Verde"'], fill=verd))
    ancho(cxp, {"A": 22, "B": 12, "C": 14, "D": 16, "E": 15, "F": 15, "G": 12, "H": 10, "I": 12})
    cxp.freeze_panes = "A4"

    # ----------------------- NOMINA -----------------------
    nom = wb.create_sheet("NOMINA")
    nom["A1"] = "Nómina (quincenal)"; nom["A1"].font = TITULO
    cols = ["Empleado", "Cargo", "Salario", "Auxilio", "Horas Extras", "Comisiones",
            "Descuentos", "Total Devengado", "Total Pagado"]
    estilar_encabezado(nom, 3, cols)
    for r in range(4, 34):
        for col in (3, 4, 5, 6, 7, 8, 9):
            nom.cell(row=r, column=col).number_format = MONEDA
        nom.cell(row=r, column=8, value=f"=C{r}+D{r}+E{r}+F{r}")
        nom.cell(row=r, column=9, value=f"=H{r}-G{r}")
    nom["B34"] = "TOTAL"; nom["B34"].font = Font(bold=True)
    nom["H34"] = "=SUM(H4:H33)"; nom["I34"] = "=SUM(I4:I33)"
    for col in ("H", "I"):
        nom[f"{col}34"].number_format = MONEDA; nom[f"{col}34"].font = Font(bold=True)
    ancho(nom, {"A": 22, "B": 20, "C": 14, "D": 12, "E": 13, "F": 13, "G": 13, "H": 16, "I": 15})
    nom.freeze_panes = "A4"

    # ----------------------- INVENTARIO -----------------------
    inv = wb.create_sheet("INVENTARIO")
    inv["A1"] = "Inventario"; inv["A1"].font = TITULO
    cols = ["Código", "Descripción", "Unidad", "Costo Unitario", "Stock Mínimo",
            "Stock Actual", "Costo Total", "Alerta"]
    estilar_encabezado(inv, 3, cols)
    for r in range(4, 34):
        inv.cell(row=r, column=4).number_format = MONEDA
        inv.cell(row=r, column=7, value=f"=F{r}*D{r}").number_format = MONEDA
        inv.cell(row=r, column=8, value=f"=IF(B{r}=\"\",\"\",IF(F{r}<=E{r},\"REPONER\",\"OK\"))")
    inv.conditional_formatting.add("H4:H33",
        CellIsRule(operator="equal", formula=['"REPONER"'], fill=rojo))
    inv.conditional_formatting.add("H4:H33",
        CellIsRule(operator="equal", formula=['"OK"'], fill=verd))
    ancho(inv, {"A": 12, "B": 26, "C": 10, "D": 14, "E": 13, "F": 13, "G": 15, "H": 12})
    inv.freeze_panes = "A4"

    # ----------------------- ACTIVOS -----------------------
    act = wb.create_sheet("ACTIVOS")
    act["A1"] = "Activos Fijos"; act["A1"].font = TITULO
    cols = ["Activo", "Fecha Compra", "Valor Compra", "Vida Útil (años)",
            "Valor Residual", "Depreciación Anual", "Dep. Acumulada", "Valor Actual"]
    estilar_encabezado(act, 3, cols)
    for r in range(4, 34):
        for col in (3, 5, 6, 7, 8):
            act.cell(row=r, column=col).number_format = MONEDA
        act.cell(row=r, column=6, value=f"=IFERROR((C{r}-E{r})/D{r},0)")
        act.cell(row=r, column=7,
                 value=f"=IF(B{r}=\"\",0,MIN(F{r}*((TODAY()-B{r})/365.25),C{r}-E{r}))")
        act.cell(row=r, column=8, value=f"=IF(C{r}=\"\",\"\",MAX(C{r}-G{r},E{r}))")
    act["B34"] = "TOTAL"; act["B34"].font = Font(bold=True)
    act["H34"] = "=SUM(H4:H33)"; act["H34"].number_format = MONEDA; act["H34"].font = Font(bold=True)
    ancho(act, {"A": 26, "B": 14, "C": 15, "D": 15, "E": 15, "F": 16, "G": 16, "H": 15})
    act.freeze_panes = "A4"

    # ----------------------- PRESTAMOS -----------------------
    pre = wb.create_sheet("PRESTAMOS")
    pre["A1"] = "Préstamos y Créditos — Amortización"; pre["A1"].font = TITULO
    pre["A3"] = "Valor préstamo"; pre["B3"] = 30000000; pre["B3"].font = INPUT; pre["B3"].number_format = MONEDA
    pre["A4"] = "Tasa anual"; pre["B4"] = 0.24; pre["B4"].font = INPUT; pre["B4"].number_format = PORC
    pre["A5"] = "Plazo (meses)"; pre["B5"] = 36; pre["B5"].font = INPUT
    pre["A6"] = "Cuota mensual"; pre["B6"] = "=IFERROR(B3*((B4/12)*(1+B4/12)^B5)/((1+B4/12)^B5-1),0)"
    pre["B6"].number_format = MONEDA; pre["B6"].font = Font(bold=True)
    for r in (3, 4, 5, 6):
        pre[f"A{r}"].font = Font(bold=True, name="Arial", size=11)
    estilar_encabezado(pre, 8, ["Mes", "Cuota", "Interés", "Abono Capital", "Saldo"])
    # mes 1
    pre["A9"] = 1
    pre["B9"] = "=$B$6"
    pre["C9"] = "=$B$3*($B$4/12)"
    pre["D9"] = "=B9-C9"
    pre["E9"] = "=$B$3-D9"
    for r in range(10, 9 + 36):
        pre.cell(row=r, column=1, value=f"=A{r-1}+1")
        pre.cell(row=r, column=2, value=f"=IF(E{r-1}<=0,0,$B$6)")
        pre.cell(row=r, column=3, value=f"=E{r-1}*($B$4/12)")
        pre.cell(row=r, column=4, value=f"=IF(B{r}=0,0,B{r}-C{r})")
        pre.cell(row=r, column=5, value=f"=MAX(E{r-1}-D{r},0)")
    for r in range(9, 9 + 36):
        for col in (2, 3, 4, 5):
            pre.cell(row=r, column=col).number_format = MONEDA
    ancho(pre, {"A": 18, "B": 16, "C": 16, "D": 16, "E": 16})

    # gráfico amortización
    ch = BarChart(); ch.type = "col"; ch.grouping = "stacked"; ch.title = "Composición de la cuota"
    data_ref = Reference(pre, min_col=3, max_col=4, min_row=8, max_row=8 + 36)
    cats = Reference(pre, min_col=1, min_row=9, max_row=8 + 36)
    ch.add_data(data_ref, titles_from_data=True); ch.set_categories(cats)
    ch.height = 8; ch.width = 16
    pre.add_chart(ch, "G3")

    # ----------------------- ESTADO_RESULTADOS -----------------------
    er = wb.create_sheet("ESTADO_RESULTADOS")
    er["A1"] = "Estado de Resultados"; er["A1"].font = TITULO
    filas = [
        ("Ventas", "=INGRESOS!F54"),
        ("(-) Costo de Ventas", "=INGRESOS!G54"),
        ("Utilidad Bruta", "=B3-B4"),
        ("(-) Gastos Operacionales", "=SUMIF(EGRESOS!C4:C53,\"<>Materia Prima\",EGRESOS!E4:E53)+NOMINA!I34"),
        ("Utilidad Operacional", "=B5-B6"),
        ("(-) Gastos Financieros", "=SUMIF(EGRESOS!C4:C53,\"Gastos Financieros\",EGRESOS!E4:E53)"),
        ("Utilidad Antes de Impuestos", "=B7-B8"),
        ("(-) Impuestos", "=MAX(B9,0)*PARAMETROS!B4"),
        ("UTILIDAD NETA", "=B9-B10"),
    ]
    er["A2"] = "Concepto"; er["B2"] = "Valor ($)"
    estilar_encabezado(er, 2, ["Concepto", "Valor ($)"])
    for i, (concepto, formula) in enumerate(filas, start=3):
        er.cell(row=i, column=1, value=concepto).border = BORDER
        c = er.cell(row=i, column=2, value=formula)
        c.number_format = MONEDA; c.border = BORDER
        if concepto in ("Utilidad Bruta", "Utilidad Operacional", "UTILIDAD NETA"):
            er.cell(row=i, column=1).font = Font(bold=True, color=AZUL)
            er.cell(row=i, column=2).font = Font(bold=True)
            er.cell(row=i, column=1).fill = PatternFill("solid", start_color=AZUL_CLARO)
            er.cell(row=i, column=2).fill = PatternFill("solid", start_color=AZUL_CLARO)
    ancho(er, {"A": 32, "B": 18})

    # ----------------------- INDICADORES -----------------------
    ind = wb.create_sheet("INDICADORES")
    ind["A1"] = "Indicadores Financieros"; ind["A1"].font = TITULO
    # bloques auxiliares: activos / pasivos
    ind["D2"] = "Componentes del Balance"; ind["D2"].font = SUBT
    aux = [
        ("Caja", "=PARAMETROS!B5+INGRESOS!F54-EGRESOS!E54"),
        ("Cuentas por Cobrar", "=SUM(CXC!F4:F33)"),
        ("Inventarios", "=SUM(INVENTARIO!G4:G33)"),
        ("Activo Corriente", "=E3+E4+E5"),
        ("Activos Fijos", "=ACTIVOS!H34"),
        ("Total Activos", "=E6+E7"),
        ("Cuentas por Pagar", "=SUM(CXP!F4:F33)"),
        ("Obligaciones Financieras", "=PRESTAMOS!E9"),
        ("Total Pasivos", "=E9+E10"),
        ("Patrimonio", "=E8-E11"),
    ]
    for i, (n, f) in enumerate(aux, start=3):
        ind.cell(row=i, column=4, value=n).border = BORDER
        c = ind.cell(row=i, column=5, value=f); c.number_format = MONEDA; c.border = BORDER

    estilar_encabezado(ind, 2, ["Indicador", "Valor"])
    indicadores = [
        ("Razón Corriente", "=IFERROR(E6/E9,0)", '0.00'),
        ("Prueba Ácida", "=IFERROR((E6-E5)/E9,0)", '0.00'),
        ("Capital de Trabajo", "=E6-E9", MONEDA),
        ("Nivel de Endeudamiento", "=IFERROR(E11/E8,0)", PORC),
        ("Apalancamiento", "=IFERROR(E11/E12,0)", '0.00'),
        ("Margen Bruto", "=IFERROR(ESTADO_RESULTADOS!B5/ESTADO_RESULTADOS!B3,0)", PORC),
        ("Margen Operacional", "=IFERROR(ESTADO_RESULTADOS!B7/ESTADO_RESULTADOS!B3,0)", PORC),
        ("Margen Neto", "=IFERROR(ESTADO_RESULTADOS!B11/ESTADO_RESULTADOS!B3,0)", PORC),
        ("ROA", "=IFERROR(ESTADO_RESULTADOS!B11/E8,0)", PORC),
        ("ROE", "=IFERROR(ESTADO_RESULTADOS!B11/E12,0)", PORC),
        ("EBITDA", "=ESTADO_RESULTADOS!B7+SUM(ACTIVOS!F4:F33)", MONEDA),
    ]
    for i, (n, f, fmt) in enumerate(indicadores, start=3):
        ind.cell(row=i, column=1, value=n).border = BORDER
        c = ind.cell(row=i, column=2, value=f); c.number_format = fmt; c.border = BORDER
    ancho(ind, {"A": 26, "B": 16, "C": 4, "D": 26, "E": 18})

    # ----------------------- DASHBOARD -----------------------
    dash = wb.create_sheet("DASHBOARD")
    wb.move_sheet("DASHBOARD", -(len(wb.sheetnames) - 1))  # mover al inicio
    dash["A1"] = "DASHBOARD FINANCIERO"; dash["A1"].font = Font(bold=True, color=AZUL, size=20)
    dash["A2"] = "PYME de Confección Textil — indicadores en tiempo real"
    dash["A2"].font = Font(italic=True, color="808080")

    kpis = [
        ("Ventas", "=ESTADO_RESULTADOS!B3", MONEDA),
        ("Utilidad Bruta", "=ESTADO_RESULTADOS!B5", MONEDA),
        ("Utilidad Operacional", "=ESTADO_RESULTADOS!B7", MONEDA),
        ("Utilidad Neta", "=ESTADO_RESULTADOS!B11", MONEDA),
        ("EBITDA", "=INDICADORES!B13", MONEDA),
        ("Capital de Trabajo", "=INDICADORES!B5", MONEDA),
        ("Razón Corriente", "=INDICADORES!B3", '0.00'),
        ("Endeudamiento", "=INDICADORES!B6", PORC),
        ("Margen Neto", "=INDICADORES!B10", PORC),
        ("ROE", "=INDICADORES!B12", PORC),
    ]
    # tarjetas en grilla 2 columnas
    fila = 4
    for idx, (label, formula, fmt) in enumerate(kpis):
        col = 1 if idx % 2 == 0 else 4
        if idx % 2 == 0 and idx > 0:
            fila += 3
        lbl = dash.cell(row=fila, column=col, value=label)
        lbl.font = Font(bold=True, color=BLANCO); lbl.fill = H_FILL
        lbl.alignment = Alignment(horizontal="center")
        val = dash.cell(row=fila + 1, column=col, value=formula)
        val.font = Font(bold=True, size=14, color=AZUL); val.number_format = fmt
        val.alignment = Alignment(horizontal="center")
        val.fill = PatternFill("solid", start_color=AZUL_CLARO)
        for cc in (col, col + 1):
            dash.cell(row=fila, column=cc).border = BORDER
            dash.cell(row=fila + 1, column=cc).border = BORDER
        dash.merge_cells(start_row=fila, start_column=col, end_row=fila, end_column=col + 1)
        dash.merge_cells(start_row=fila + 1, start_column=col, end_row=fila + 1, end_column=col + 1)

    # semáforo de margen neto
    dash["A22"] = "Semáforo de Rentabilidad"; dash["A22"].font = SUBT
    dash["A23"] = "=IF(INDICADORES!B10>=0.1,\"🟢 Saludable\",IF(INDICADORES!B10>=0,\"🟡 Ajustada\",\"🔴 En pérdida\"))"
    dash["A23"].font = Font(bold=True, size=13)

    ancho(dash, {"A": 20, "B": 18, "C": 4, "D": 20, "E": 18})

    out = "Sistema_Financiero_Textil.xlsx"
    wb.save(out)
    return out


if __name__ == "__main__":
    print("Plantilla creada:", crear())
