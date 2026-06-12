"""
utils/finance.py
----------------
Motor de cálculo financiero del sistema. Toma los DataFrames crudos de la base
de datos y produce:

  - Columnas derivadas por registro (utilidad, margen, días de mora, etc.)
  - KPIs agregados para el Dashboard
  - Estado de Resultados, Flujo de Caja y Balance General
  - Indicadores financieros (liquidez, endeudamiento, rentabilidad, EBITDA)
  - Punto de equilibrio
  - Proyecciones a 12 / 24 / 36 meses con escenarios
  - Tabla de amortización de préstamos

Todas las funciones son puras: reciben datos y devuelven datos. No tocan la BD.
"""

import pandas as pd
import numpy as np
from datetime import datetime, date


# ---------------------------------------------------------------------------
# Utilidades de fecha
# ---------------------------------------------------------------------------
def _to_date(value):
    """Convierte un valor a date de forma tolerante; None si no se puede."""
    if value is None or (isinstance(value, float) and np.isnan(value)):
        return None
    if isinstance(value, (datetime, date)):
        return value if isinstance(value, date) else value.date()
    try:
        return pd.to_datetime(value).date()
    except Exception:
        return None


def _periodo(value):
    """Devuelve el periodo 'YYYY-MM' de una fecha, o None."""
    d = _to_date(value)
    return d.strftime("%Y-%m") if d else None


def safe_div(a, b):
    """División protegida contra cero (evita #DIV/0!)."""
    return a / b if b not in (0, None) and not pd.isna(b) else 0.0


# ---------------------------------------------------------------------------
# Columnas derivadas por módulo
# ---------------------------------------------------------------------------
def enrich_ingresos(df: pd.DataFrame) -> pd.DataFrame:
    """Agrega utilidad por venta, margen % y rentabilidad % al módulo de ingresos."""
    df = df.copy()
    if df.empty:
        for c in ["utilidad", "margen_pct", "rentabilidad_pct", "periodo"]:
            df[c] = pd.Series(dtype="float")
        return df
    df["utilidad"] = df["valor_venta"] - df["costo_produccion"]
    df["margen_pct"] = df.apply(lambda r: safe_div(r["utilidad"], r["valor_venta"]), axis=1)
    df["rentabilidad_pct"] = df.apply(lambda r: safe_div(r["utilidad"], r["costo_produccion"]), axis=1)
    df["periodo"] = df["fecha"].apply(_periodo)
    return df


def enrich_egresos(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    if df.empty:
        df["periodo"] = pd.Series(dtype="object")
        return df
    df["periodo"] = df["fecha"].apply(_periodo)
    return df


def enrich_cuentas(df: pd.DataFrame, hoy=None) -> pd.DataFrame:
    """Calcula días de mora y semáforo para cuentas por cobrar/pagar."""
    df = df.copy()
    hoy = hoy or date.today()
    if df.empty:
        for c in ["dias_mora", "semaforo"]:
            df[c] = pd.Series(dtype="object")
        return df

    def dias(row):
        venc = _to_date(row.get("fecha_vencimiento"))
        if venc is None:
            return 0
        return (hoy - venc).days

    df["dias_mora"] = df.apply(dias, axis=1)

    def semaforo(row):
        saldo = row.get("saldo", 0) or 0
        if saldo <= 0:
            return "Verde"          # pagado / sin saldo
        d = row["dias_mora"]
        if d <= 0:
            return "Verde"          # aún no vence
        if d <= 30:
            return "Amarillo"       # mora leve
        return "Rojo"               # mora alta
    df["semaforo"] = df.apply(semaforo, axis=1)
    return df


def enrich_nomina(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula total devengado y total pagado de nómina."""
    df = df.copy()
    if df.empty:
        for c in ["total_devengado", "total_pagado"]:
            df[c] = pd.Series(dtype="float")
        return df
    df["total_devengado"] = (df["salario"].fillna(0) + df["auxilio"].fillna(0)
                             + df["horas_extras"].fillna(0) + df["comisiones"].fillna(0))
    df["total_pagado"] = df["total_devengado"] - df["descuentos"].fillna(0)
    return df


def enrich_inventario(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula costo total y alerta de reposición."""
    df = df.copy()
    if df.empty:
        for c in ["costo_total", "alerta"]:
            df[c] = pd.Series(dtype="object")
        return df
    df["costo_total"] = df["stock_actual"].fillna(0) * df["costo_unitario"].fillna(0)
    df["alerta"] = np.where(
        df["stock_actual"].fillna(0) <= df["stock_minimo"].fillna(0),
        "REPONER", "OK"
    )
    return df


def enrich_activos(df: pd.DataFrame, hoy=None) -> pd.DataFrame:
    """Depreciación lineal acumulada y valor en libros actual."""
    df = df.copy()
    hoy = hoy or date.today()
    if df.empty:
        for c in ["depreciacion_anual", "depreciacion_acumulada", "valor_actual"]:
            df[c] = pd.Series(dtype="float")
        return df

    def calc(row):
        vc = row.get("valor_compra", 0) or 0
        vr = row.get("valor_residual", 0) or 0
        vu = row.get("vida_util", 0) or 0
        dep_anual = safe_div(vc - vr, vu)
        fcompra = _to_date(row.get("fecha_compra"))
        anios = 0.0
        if fcompra:
            anios = max(0.0, (hoy - fcompra).days / 365.25)
        dep_acum = min(dep_anual * anios, max(vc - vr, 0))
        return pd.Series({
            "depreciacion_anual": dep_anual,
            "depreciacion_acumulada": dep_acum,
            "valor_actual": max(vc - dep_acum, vr),
        })

    df = pd.concat([df, df.apply(calc, axis=1)], axis=1)
    return df


def tabla_amortizacion(valor: float, tasa_anual: float, plazo_meses: int) -> pd.DataFrame:
    """Genera tabla de amortización francesa (cuota fija) para un préstamo."""
    plazo_meses = int(plazo_meses) if plazo_meses else 0
    if valor <= 0 or plazo_meses <= 0:
        return pd.DataFrame(columns=["Mes", "Cuota", "Interés", "Abono Capital", "Saldo"])
    i = (tasa_anual or 0) / 12.0
    if i == 0:
        cuota = valor / plazo_meses
    else:
        cuota = valor * (i * (1 + i) ** plazo_meses) / ((1 + i) ** plazo_meses - 1)
    filas, saldo = [], valor
    for mes in range(1, plazo_meses + 1):
        interes = saldo * i
        abono = cuota - interes
        saldo = max(saldo - abono, 0)
        filas.append({
            "Mes": mes,
            "Cuota": round(cuota, 2),
            "Interés": round(interes, 2),
            "Abono Capital": round(abono, 2),
            "Saldo": round(saldo, 2),
        })
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# Agregados / Estados financieros
# ---------------------------------------------------------------------------
def _filtra_periodo(df, periodo):
    if periodo is None or df.empty or "periodo" not in df.columns:
        return df
    return df[df["periodo"] == periodo]


def estado_resultados(data: dict, periodo: str = None, tasa_impuesto: float = 0.35) -> dict:
    """
    Construye el Estado de Resultados.
    `data` es un dict con los DataFrames crudos: ingresos, egresos, nomina, prestamos.
    Si `periodo` ('YYYY-MM') es None, considera todo el histórico.
    """
    ing = enrich_ingresos(data.get("ingresos", pd.DataFrame()))
    egr = enrich_egresos(data.get("egresos", pd.DataFrame()))
    nom = enrich_nomina(data.get("nomina", pd.DataFrame()))

    ing_p = _filtra_periodo(ing, periodo)
    egr_p = _filtra_periodo(egr, periodo)

    ventas = float(ing_p["valor_venta"].sum()) if not ing_p.empty else 0.0
    costo_ventas = float(ing_p["costo_produccion"].sum()) if not ing_p.empty else 0.0
    utilidad_bruta = ventas - costo_ventas

    # Clasificación de egresos
    cat = egr_p.copy()
    def suma_cat(categorias):
        if cat.empty:
            return 0.0
        return float(cat[cat["categoria"].isin(categorias)]["valor"].sum())

    gastos_financieros = suma_cat(["Gastos Financieros", "Intereses"])
    # Materia prima ya está reflejada como costo de producción en ventas; el resto son gastos operativos
    gastos_operacionales = float(cat["valor"].sum()) - gastos_financieros if not cat.empty else 0.0
    # Restamos materia prima de operativos para no duplicar con costo de ventas
    materia_prima = suma_cat(["Materia Prima"])
    gastos_operacionales -= materia_prima

    utilidad_operacional = utilidad_bruta - gastos_operacionales
    utilidad_antes_imp = utilidad_operacional - gastos_financieros
    impuestos = max(utilidad_antes_imp, 0) * tasa_impuesto
    utilidad_neta = utilidad_antes_imp - impuestos

    return {
        "Ventas": ventas,
        "(-) Costo de Ventas": costo_ventas,
        "Utilidad Bruta": utilidad_bruta,
        "(-) Gastos Operacionales": gastos_operacionales,
        "Utilidad Operacional": utilidad_operacional,
        "(-) Gastos Financieros": gastos_financieros,
        "Utilidad Antes de Impuestos": utilidad_antes_imp,
        "(-) Impuestos": impuestos,
        "UTILIDAD NETA": utilidad_neta,
    }


def flujo_caja(data: dict, periodo: str = None, efectivo_inicial: float = 0.0) -> dict:
    """Flujo de caja simple: entradas (ventas pagadas + cobros) vs salidas (egresos pagados)."""
    ing = enrich_ingresos(data.get("ingresos", pd.DataFrame()))
    egr = enrich_egresos(data.get("egresos", pd.DataFrame()))
    ing_p = _filtra_periodo(ing, periodo)
    egr_p = _filtra_periodo(egr, periodo)

    entradas = float(ing_p[ing_p["estado"].isin(["Pagado", "Pagada"])]["valor_venta"].sum()) if not ing_p.empty else 0.0
    if entradas == 0 and not ing_p.empty:
        entradas = float(ing_p["valor_venta"].sum())  # si no hay estado, contamos todo
    salidas = float(egr_p["valor"].sum()) if not egr_p.empty else 0.0
    flujo_neto = entradas - salidas
    return {
        "Entradas": entradas,
        "Salidas": salidas,
        "Flujo Neto": flujo_neto,
        "Saldo Acumulado": efectivo_inicial + flujo_neto,
    }


def balance_general(data: dict, tasa_impuesto: float = 0.35,
                    efectivo_inicial: float = 0.0, capital_social: float = 0.0) -> dict:
    """Balance General simplificado a la fecha (todo el histórico)."""
    inv = enrich_inventario(data.get("inventario", pd.DataFrame()))
    act = enrich_activos(data.get("activos", pd.DataFrame()))
    cxc = data.get("cuentas_cobrar", pd.DataFrame())
    cxp = data.get("cuentas_pagar", pd.DataFrame())
    pre = data.get("prestamos", pd.DataFrame())

    # Caja = efectivo inicial + flujo neto histórico
    fc = flujo_caja(data, periodo=None, efectivo_inicial=efectivo_inicial)
    caja = fc["Saldo Acumulado"]

    cuentas_por_cobrar = float(cxc["saldo"].sum()) if not cxc.empty else 0.0
    inventarios = float(inv["costo_total"].sum()) if not inv.empty else 0.0
    activos_fijos = float(act["valor_actual"].sum()) if not act.empty else 0.0

    activo_corriente = caja + cuentas_por_cobrar + inventarios
    activo_total = activo_corriente + activos_fijos

    cuentas_por_pagar = float(cxp["saldo"].sum()) if not cxp.empty else 0.0
    deuda_financiera = float(pre["saldo"].sum()) if not pre.empty else 0.0
    pasivo_total = cuentas_por_pagar + deuda_financiera

    # Patrimonio = capital social + utilidades retenidas (cuadre contable)
    patrimonio = activo_total - pasivo_total

    return {
        "ACTIVOS": {
            "Caja y Bancos": caja,
            "Cuentas por Cobrar": cuentas_por_cobrar,
            "Inventarios": inventarios,
            "Activo Corriente": activo_corriente,
            "Activos Fijos (neto)": activos_fijos,
            "TOTAL ACTIVOS": activo_total,
        },
        "PASIVOS": {
            "Cuentas por Pagar": cuentas_por_pagar,
            "Obligaciones Financieras": deuda_financiera,
            "TOTAL PASIVOS": pasivo_total,
        },
        "PATRIMONIO": {
            "Capital Social": capital_social,
            "Utilidades Retenidas": patrimonio - capital_social,
            "TOTAL PATRIMONIO": patrimonio,
        },
    }


# ---------------------------------------------------------------------------
# Indicadores financieros
# ---------------------------------------------------------------------------
def indicadores(data: dict, tasa_impuesto: float = 0.35,
                efectivo_inicial: float = 0.0, capital_social: float = 0.0) -> dict:
    """Calcula el conjunto completo de indicadores financieros."""
    er = estado_resultados(data, periodo=None, tasa_impuesto=tasa_impuesto)
    bg = balance_general(data, tasa_impuesto, efectivo_inicial, capital_social)

    ac = bg["ACTIVOS"]["Activo Corriente"]
    inventarios = bg["ACTIVOS"]["Inventarios"]
    pc = bg["PASIVOS"]["Cuentas por Pagar"]  # pasivo corriente aprox = CxP
    activo_total = bg["ACTIVOS"]["TOTAL ACTIVOS"]
    pasivo_total = bg["PASIVOS"]["TOTAL PASIVOS"]
    patrimonio = bg["PATRIMONIO"]["TOTAL PATRIMONIO"]

    ventas = er["Ventas"]
    util_bruta = er["Utilidad Bruta"]
    util_oper = er["Utilidad Operacional"]
    util_neta = er["UTILIDAD NETA"]
    gastos_fin = er["(-) Gastos Financieros"]

    # EBITDA = Utilidad operacional + depreciación
    act = enrich_activos(data.get("activos", pd.DataFrame()))
    depreciacion = float(act["depreciacion_anual"].sum()) if not act.empty else 0.0
    ebitda = util_oper + depreciacion

    return {
        # Liquidez
        "Razón Corriente": safe_div(ac, pc),
        "Prueba Ácida": safe_div(ac - inventarios, pc),
        "Capital de Trabajo": ac - pc,
        # Endeudamiento
        "Nivel de Endeudamiento": safe_div(pasivo_total, activo_total),
        "Apalancamiento": safe_div(pasivo_total, patrimonio),
        "Cobertura de Intereses": safe_div(util_oper, gastos_fin) if gastos_fin else 0.0,
        # Rentabilidad
        "Margen Bruto": safe_div(util_bruta, ventas),
        "Margen Operacional": safe_div(util_oper, ventas),
        "Margen Neto": safe_div(util_neta, ventas),
        "ROA": safe_div(util_neta, activo_total),
        "ROE": safe_div(util_neta, patrimonio),
        "EBITDA": ebitda,
    }


# ---------------------------------------------------------------------------
# Punto de equilibrio
# ---------------------------------------------------------------------------
def punto_equilibrio(data: dict) -> dict:
    """
    Costos fijos = nómina + gastos no-materia-prima.
    Costos variables = costo de producción (materia prima incluida en ingresos).
    """
    ing = enrich_ingresos(data.get("ingresos", pd.DataFrame()))
    egr = enrich_egresos(data.get("egresos", pd.DataFrame()))
    nom = enrich_nomina(data.get("nomina", pd.DataFrame()))

    ventas = float(ing["valor_venta"].sum()) if not ing.empty else 0.0
    costos_variables = float(ing["costo_produccion"].sum()) if not ing.empty else 0.0
    unidades = float(ing["cantidad"].sum()) if not ing.empty else 0.0

    nomina_total = float(nom["total_pagado"].sum()) if not nom.empty else 0.0
    gastos_fijos_egr = 0.0
    if not egr.empty:
        fijos = egr[~egr["categoria"].isin(["Materia Prima"])]
        gastos_fijos_egr = float(fijos["valor"].sum())
    costos_fijos = nomina_total + gastos_fijos_egr

    margen_contribucion = ventas - costos_variables
    ratio_mc = safe_div(margen_contribucion, ventas)
    ventas_equilibrio = safe_div(costos_fijos, ratio_mc) if ratio_mc else 0.0
    precio_prom = safe_div(ventas, unidades)
    cv_unit = safe_div(costos_variables, unidades)
    mc_unit = precio_prom - cv_unit
    unidades_equilibrio = safe_div(costos_fijos, mc_unit) if mc_unit else 0.0

    return {
        "Costos Fijos": costos_fijos,
        "Costos Variables": costos_variables,
        "Margen de Contribución": margen_contribucion,
        "Ratio Margen Contribución": ratio_mc,
        "Ventas de Equilibrio": ventas_equilibrio,
        "Unidades de Equilibrio": unidades_equilibrio,
        "Precio Promedio": precio_prom,
        "Costo Variable Unitario": cv_unit,
    }


# ---------------------------------------------------------------------------
# Series mensuales y proyecciones
# ---------------------------------------------------------------------------
def serie_mensual(data: dict) -> pd.DataFrame:
    """Devuelve ventas, egresos y utilidad agrupados por periodo mensual."""
    ing = enrich_ingresos(data.get("ingresos", pd.DataFrame()))
    egr = enrich_egresos(data.get("egresos", pd.DataFrame()))

    v = ing.groupby("periodo")["valor_venta"].sum() if not ing.empty else pd.Series(dtype="float")
    c = ing.groupby("periodo")["costo_produccion"].sum() if not ing.empty else pd.Series(dtype="float")
    g = egr.groupby("periodo")["valor"].sum() if not egr.empty else pd.Series(dtype="float")

    df = pd.DataFrame({"Ventas": v, "Costo": c, "Egresos": g}).fillna(0)
    df = df.sort_index()
    df["Utilidad"] = df["Ventas"] - df["Costo"] - df["Egresos"]
    df.index.name = "Periodo"
    return df.reset_index()


def proyeccion(data: dict, meses: int = 12, escenario: str = "base",
               crecimiento_base: float = 0.05) -> pd.DataFrame:
    """
    Proyecta ventas, egresos y utilidad usando el promedio histórico y una tasa
    de crecimiento según escenario (optimista / base / pesimista).
    """
    sm = serie_mensual(data)
    factores = {"optimista": 1.5, "base": 1.0, "conservador": 0.6, "pesimista": -0.5}
    factor = factores.get(escenario, 1.0)
    g = crecimiento_base * factor

    if sm.empty:
        ventas0 = egresos0 = 0.0
    else:
        ventas0 = sm["Ventas"].tail(3).mean()
        egresos0 = (sm["Costo"] + sm["Egresos"]).tail(3).mean()

    filas = []
    v, e = ventas0, egresos0
    hoy = date.today()
    for m in range(1, meses + 1):
        v *= (1 + g)
        e *= (1 + g * 0.7)  # los costos crecen un poco menos que las ventas
        per = (pd.Timestamp(hoy) + pd.DateOffset(months=m)).strftime("%Y-%m")
        filas.append({
            "Periodo": per,
            "Ventas Proyectadas": round(v, 2),
            "Egresos Proyectados": round(e, 2),
            "Utilidad Proyectada": round(v - e, 2),
        })
    return pd.DataFrame(filas)


# ---------------------------------------------------------------------------
# KPIs del Dashboard (mes actual vs anterior)
# ---------------------------------------------------------------------------
def kpis_dashboard(data: dict, tasa_impuesto: float = 0.35,
                   efectivo_inicial: float = 0.0, capital_social: float = 0.0) -> dict:
    """Resumen de indicadores clave para las tarjetas del dashboard."""
    sm = serie_mensual(data)
    periodo_actual = sm["Periodo"].iloc[-1] if not sm.empty else None

    er = estado_resultados(data, periodo=periodo_actual, tasa_impuesto=tasa_impuesto)
    fc = flujo_caja(data, periodo=periodo_actual, efectivo_inicial=efectivo_inicial)
    ind = indicadores(data, tasa_impuesto, efectivo_inicial, capital_social)
    pe = punto_equilibrio(data)

    return {
        "periodo": periodo_actual or "—",
        "ventas_mes": er["Ventas"],
        "gastos_mes": er["(-) Gastos Operacionales"] + er["(-) Costo de Ventas"],
        "utilidad_bruta": er["Utilidad Bruta"],
        "utilidad_operacional": er["Utilidad Operacional"],
        "utilidad_neta": er["UTILIDAD NETA"],
        "flujo_caja": fc["Flujo Neto"],
        "capital_trabajo": ind["Capital de Trabajo"],
        "endeudamiento": ind["Nivel de Endeudamiento"],
        "liquidez": ind["Razón Corriente"],
        "rentabilidad": ind["Margen Neto"],
        "ebitda": ind["EBITDA"],
        "punto_equilibrio": pe["Ventas de Equilibrio"],
    }
