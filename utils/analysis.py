"""
utils/analysis.py
-----------------
Genera comentarios ejecutivos automáticos a partir de los indicadores
financieros. Cada comentario incluye un nivel de alerta (ok / warning / danger)
para pintar semáforos en el dashboard.

La lógica es basada en reglas (no requiere conexión a internet ni API externa),
lo que la hace 100% offline y auditable.
"""

from . import finance


def _fmt_pct(x):
    return f"{x * 100:,.1f}%"


def _fmt_money(x):
    return f"${x:,.0f}"


def generar_comentarios(data: dict, tasa_impuesto: float = 0.35,
                        efectivo_inicial: float = 0.0, capital_social: float = 0.0) -> list:
    """
    Devuelve una lista de dicts: {nivel, texto}.
    nivel ∈ {"ok", "warning", "danger", "info"}.
    """
    comentarios = []
    ind = finance.indicadores(data, tasa_impuesto, efectivo_inicial, capital_social)
    er = finance.estado_resultados(data, periodo=None, tasa_impuesto=tasa_impuesto)
    pe = finance.punto_equilibrio(data)
    fc = finance.flujo_caja(data, periodo=None, efectivo_inicial=efectivo_inicial)
    nom = finance.enrich_nomina(data.get("nomina", finance.pd.DataFrame()))
    cxc = data.get("cuentas_cobrar", finance.pd.DataFrame())

    ventas = er["Ventas"]

    # 1. Rentabilidad neta
    mn = ind["Margen Neto"]
    if ventas <= 0:
        comentarios.append({"nivel": "info",
                            "texto": "Aún no hay ventas registradas. Carga información de ingresos para activar el análisis."})
        return comentarios
    nivel = "ok" if mn >= 0.10 else ("warning" if mn >= 0 else "danger")
    comentarios.append({
        "nivel": nivel,
        "texto": f"La empresa presenta una rentabilidad neta del {_fmt_pct(mn)}."
    })

    # 2. Peso de la nómina sobre ventas
    nomina_total = float(nom["total_pagado"].sum()) if not nom.empty else 0.0
    peso_nomina = finance.safe_div(nomina_total, ventas)
    if nomina_total > 0:
        nivel = "ok" if peso_nomina <= 0.30 else ("warning" if peso_nomina <= 0.45 else "danger")
        comentarios.append({
            "nivel": nivel,
            "texto": f"Los gastos de nómina representan el {_fmt_pct(peso_nomina)} de las ventas."
        })

    # 3. Riesgo de liquidez por cuentas por cobrar
    saldo_cxc = float(cxc["saldo"].sum()) if not cxc.empty else 0.0
    peso_cxc = finance.safe_div(saldo_cxc, ventas)
    if saldo_cxc > 0:
        if peso_cxc > 0.40:
            comentarios.append({
                "nivel": "danger",
                "texto": f"Existe riesgo de liquidez: las cuentas por cobrar ({_fmt_money(saldo_cxc)}) "
                         f"equivalen al {_fmt_pct(peso_cxc)} de las ventas. Acelera la cobranza."
            })
        else:
            comentarios.append({
                "nivel": "ok",
                "texto": f"La cartera por cobrar ({_fmt_money(saldo_cxc)}) está bajo control "
                         f"({_fmt_pct(peso_cxc)} de las ventas)."
            })

    # 4. Razón corriente / liquidez
    rc = ind["Razón Corriente"]
    if rc > 0:
        if rc < 1:
            comentarios.append({
                "nivel": "danger",
                "texto": f"La razón corriente es {rc:,.2f}: el activo corriente no cubre los pasivos de corto plazo."
            })
        elif rc < 1.5:
            comentarios.append({
                "nivel": "warning",
                "texto": f"La razón corriente es {rc:,.2f}: liquidez ajustada, vigila los vencimientos."
            })
        else:
            comentarios.append({
                "nivel": "ok",
                "texto": f"La razón corriente es {rc:,.2f}: la empresa tiene buena capacidad de pago de corto plazo."
            })

    # 5. Endeudamiento
    end = ind["Nivel de Endeudamiento"]
    nivel = "ok" if end <= 0.5 else ("warning" if end <= 0.7 else "danger")
    comentarios.append({
        "nivel": nivel,
        "texto": f"El nivel de endeudamiento es del {_fmt_pct(end)} de los activos totales."
    })

    # 6. Flujo de caja
    if fc["Flujo Neto"] < 0:
        comentarios.append({
            "nivel": "danger",
            "texto": f"El flujo de caja acumulado es negativo ({_fmt_money(fc['Flujo Neto'])}). "
                     f"Se proyecta déficit si no se ajustan egresos o se acelera la cobranza."
        })
    else:
        comentarios.append({
            "nivel": "ok",
            "texto": f"El flujo de caja neto es positivo ({_fmt_money(fc['Flujo Neto'])})."
        })

    # 7. Punto de equilibrio
    if pe["Ventas de Equilibrio"] > 0:
        cobertura = finance.safe_div(ventas, pe["Ventas de Equilibrio"])
        if cobertura >= 1:
            comentarios.append({
                "nivel": "ok",
                "texto": f"Las ventas ({_fmt_money(ventas)}) superan el punto de equilibrio "
                         f"({_fmt_money(pe['Ventas de Equilibrio'])}). Margen de seguridad del "
                         f"{_fmt_pct(cobertura - 1)}."
            })
        else:
            faltante = pe["Ventas de Equilibrio"] - ventas
            comentarios.append({
                "nivel": "warning",
                "texto": f"Las ventas están por debajo del punto de equilibrio. Faltan {_fmt_money(faltante)} "
                         f"para cubrir los costos fijos."
            })

    # 8. Recomendación de eficiencia de gastos
    peso_gastos = finance.safe_div(abs(er["(-) Gastos Operacionales"]), ventas)
    if peso_gastos > 0.30:
        objetivo = (peso_gastos - 0.25) * ventas
        comentarios.append({
            "nivel": "warning",
            "texto": f"Los gastos operativos representan el {_fmt_pct(peso_gastos)} de las ventas. "
                     f"Se recomienda reducir gastos en ~{_fmt_money(objetivo)} para llevarlos al 25%."
        })

    return comentarios
