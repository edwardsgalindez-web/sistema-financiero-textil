"""
app.py — Sistema Financiero PYME Confección Textil
==================================================
Aplicación web profesional (Streamlit) con dashboard gerencial y 12 módulos
conectados que generan automáticamente reportes e indicadores financieros.

Ejecutar:  streamlit run app.py
"""

import io
from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import database as db
from utils import finance, analysis, excel_io, pdf_export, backup, seed

# ---------------------------------------------------------------------------
# Configuración general
# ---------------------------------------------------------------------------
st.set_page_config(page_title="Sistema Financiero Textil", page_icon="🧵",
                   layout="wide", initial_sidebar_state="expanded")

db.init_db()

COLOR = {"azul": "#1F4E78", "verde": "#2E7D32", "ambar": "#B8860B", "rojo": "#C00000",
         "gris": "#5A6270"}

st.markdown(f"""
<style>
    .main {{ background-color: #F5F7FA; }}
    h1, h2, h3 {{ color: {COLOR['azul']}; }}
    .kpi-card {{
        background: white; border-radius: 12px; padding: 16px 18px;
        box-shadow: 0 2px 6px rgba(0,0,0,0.08); border-left: 6px solid {COLOR['azul']};
    }}
    .kpi-label {{ color: {COLOR['gris']}; font-size: 13px; font-weight: 600; }}
    .kpi-value {{ color: {COLOR['azul']}; font-size: 24px; font-weight: 700; }}
    .stDataFrame {{ border-radius: 8px; }}
</style>
""", unsafe_allow_html=True)


def money(x):
    try:
        return f"${x:,.0f}"
    except (ValueError, TypeError):
        return x


def pct(x):
    return f"{x*100:,.1f}%"


def cargar_data():
    return {t: db.fetch_df(t) for t in db.COLUMNS}


def params():
    return (db.get_parametro("tasa_impuesto", 0.35),
            db.get_parametro("efectivo_inicial", 0.0),
            db.get_parametro("capital_social", 0.0))


# ---------------------------------------------------------------------------
# Editor genérico de módulo (alta / edición / borrado con st.data_editor)
# ---------------------------------------------------------------------------
def editor_modulo(tabla: str, titulo: str, ayudas: dict = None,
                  num_cols=None, fecha_cols=None, derivadas_fn=None):
    """
    Renderiza un editor de tabla. Permite agregar, editar y eliminar filas.
    derivadas_fn: función opcional que agrega columnas calculadas para mostrar.
    """
    st.subheader(titulo)
    cols = db.COLUMNS[tabla]
    df = db.fetch_df(tabla)

    if df.empty:
        df = pd.DataFrame(columns=["id"] + cols)

    # Vista con columnas derivadas (solo lectura informativa)
    if derivadas_fn is not None and not db.fetch_df(tabla).empty:
        with st.expander("Ver cálculos automáticos del módulo", expanded=False):
            st.dataframe(derivadas_fn(db.fetch_df(tabla)).drop(columns=["id"], errors="ignore"),
                         use_container_width=True, hide_index=True)

    st.caption("Edita las celdas directamente. Usa la última fila vacía para agregar registros "
               "y la papelera para eliminar. Pulsa **Guardar cambios** al terminar.")

    edited = st.data_editor(
        df.drop(columns=["id"], errors="ignore") if "id" in df.columns else df,
        num_rows="dynamic", use_container_width=True, hide_index=True,
        key=f"editor_{tabla}",
    )

    c1, c2 = st.columns([1, 5])
    if c1.button("💾 Guardar cambios", key=f"save_{tabla}", type="primary"):
        # Estrategia simple y robusta: reemplazar todo el contenido de la tabla
        db.reset_table(tabla)
        n = 0
        for _, row in edited.iterrows():
            datos = {}
            for c in cols:
                v = row.get(c)
                if pd.isna(v):
                    v = None
                datos[c] = v
            if any(v not in (None, "", 0) for v in datos.values()):
                db.insert(tabla, datos)
                n += 1
        st.success(f"Guardado: {n} registro(s) en {titulo}.")
        st.rerun()


# ---------------------------------------------------------------------------
# DASHBOARD
# ---------------------------------------------------------------------------
def vista_dashboard():
    st.title("🧵 Dashboard Financiero Gerencial")
    data = cargar_data()
    tasa, efectivo, capital = params()
    k = finance.kpis_dashboard(data, tasa, efectivo, capital)

    if all(db.fetch_df(t).empty for t in db.COLUMNS):
        st.info("No hay datos cargados todavía. Ve a **⚙️ Configuración → Cargar datos de demostración** "
                "o empieza a registrar en los módulos.")
        return

    st.caption(f"Periodo más reciente analizado: **{k['periodo']}**")

    # Tarjetas KPI
    def card(col, label, value):
        col.markdown(f"<div class='kpi-card'><div class='kpi-label'>{label}</div>"
                     f"<div class='kpi-value'>{value}</div></div>", unsafe_allow_html=True)

    r1 = st.columns(4)
    card(r1[0], "Ventas del mes", money(k["ventas_mes"]))
    card(r1[1], "Gastos del mes", money(k["gastos_mes"]))
    card(r1[2], "Utilidad neta", money(k["utilidad_neta"]))
    card(r1[3], "Flujo de caja", money(k["flujo_caja"]))
    st.write("")
    r2 = st.columns(4)
    card(r2[0], "Capital de trabajo", money(k["capital_trabajo"]))
    card(r2[1], "EBITDA", money(k["ebitda"]))
    card(r2[2], "Punto de equilibrio", money(k["punto_equilibrio"]))
    card(r2[3], "Liquidez (Razón Cte.)", f"{k['liquidez']:,.2f}")
    st.write("")
    r3 = st.columns(3)
    card(r3[0], "Margen / Rentabilidad", pct(k["rentabilidad"]))
    card(r3[1], "Endeudamiento", pct(k["endeudamiento"]))
    card(r3[2], "Utilidad operacional", money(k["utilidad_operacional"]))

    st.divider()

    # Semáforos / análisis inteligente
    st.subheader("🚦 Análisis ejecutivo automático")
    iconos = {"ok": "🟢", "warning": "🟡", "danger": "🔴", "info": "🔵"}
    for c in analysis.generar_comentarios(data, tasa, efectivo, capital):
        st.markdown(f"{iconos.get(c['nivel'],'•')} {c['texto']}")

    st.divider()

    # Gráficos de tendencia
    sm = finance.serie_mensual(data)
    g1, g2 = st.columns(2)
    if not sm.empty:
        fig = go.Figure()
        fig.add_trace(go.Bar(x=sm["Periodo"], y=sm["Ventas"], name="Ventas",
                             marker_color=COLOR["azul"]))
        fig.add_trace(go.Bar(x=sm["Periodo"], y=sm["Egresos"] + sm["Costo"], name="Egresos+Costo",
                             marker_color=COLOR["rojo"]))
        fig.add_trace(go.Scatter(x=sm["Periodo"], y=sm["Utilidad"], name="Utilidad",
                                 mode="lines+markers", line=dict(color=COLOR["verde"], width=3)))
        fig.update_layout(title="Tendencia mensual: ventas, egresos y utilidad",
                          barmode="group", height=380, legend=dict(orientation="h"))
        g1.plotly_chart(fig, use_container_width=True)

    # Distribución de egresos por categoría
    egr = data["egresos"]
    if not egr.empty:
        dist = egr.groupby("categoria")["valor"].sum().reset_index()
        figp = px.pie(dist, names="categoria", values="valor", hole=0.45,
                      title="Distribución de egresos por categoría")
        figp.update_layout(height=380)
        g2.plotly_chart(figp, use_container_width=True)


# ---------------------------------------------------------------------------
# REPORTES
# ---------------------------------------------------------------------------
def vista_reportes():
    st.title("📊 Reportes Financieros")
    data = cargar_data()
    tasa, efectivo, capital = params()

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        ["Estado de Resultados", "Flujo de Caja", "Balance General",
         "Indicadores", "Punto de Equilibrio"])

    with tab1:
        er = finance.estado_resultados(data, periodo=None, tasa_impuesto=tasa)
        df = pd.DataFrame([(k, money(v)) for k, v in er.items()], columns=["Concepto", "Valor"])
        st.table(df)

    with tab2:
        fc = finance.flujo_caja(data, periodo=None, efectivo_inicial=efectivo)
        df = pd.DataFrame([(k, money(v)) for k, v in fc.items()], columns=["Concepto", "Valor"])
        st.table(df)
        sm = finance.serie_mensual(data)
        if not sm.empty:
            sm2 = sm.copy()
            sm2["Flujo"] = sm2["Ventas"] - sm2["Costo"] - sm2["Egresos"]
            sm2["Acumulado"] = sm2["Flujo"].cumsum() + efectivo
            fig = px.area(sm2, x="Periodo", y="Acumulado", title="Saldo de caja acumulado")
            st.plotly_chart(fig, use_container_width=True)

    with tab3:
        bg = finance.balance_general(data, tasa, efectivo, capital)
        for seccion, items in bg.items():
            st.markdown(f"**{seccion}**")
            st.table(pd.DataFrame([(k, money(v)) for k, v in items.items()],
                                  columns=["Concepto", "Valor"]))

    with tab4:
        ind = finance.indicadores(data, tasa, efectivo, capital)
        fmt_pct = {"Margen Bruto", "Margen Operacional", "Margen Neto", "ROA", "ROE",
                   "Nivel de Endeudamiento"}
        rows = []
        for kk, vv in ind.items():
            if kk in fmt_pct:
                rows.append((kk, pct(vv)))
            elif kk in ("EBITDA", "Capital de Trabajo"):
                rows.append((kk, money(vv)))
            else:
                rows.append((kk, f"{vv:,.2f}"))
        st.table(pd.DataFrame(rows, columns=["Indicador", "Valor"]))

    with tab5:
        pe = finance.punto_equilibrio(data)
        c1, c2 = st.columns(2)
        c1.metric("Costos Fijos", money(pe["Costos Fijos"]))
        c1.metric("Costos Variables", money(pe["Costos Variables"]))
        c1.metric("Margen de Contribución", money(pe["Margen de Contribución"]))
        c2.metric("Ventas de Equilibrio", money(pe["Ventas de Equilibrio"]))
        c2.metric("Unidades de Equilibrio", f"{pe['Unidades de Equilibrio']:,.0f}")
        c2.metric("Ratio Margen Contribución", pct(pe["Ratio Margen Contribución"]))

        if pe["Ventas de Equilibrio"] > 0:
            ventas = finance.estado_resultados(data, None, tasa)["Ventas"]
            max_v = max(ventas, pe["Ventas de Equilibrio"]) * 1.5
            xs = [0, max_v]
            cf = pe["Costos Fijos"]
            ratio_cv = finance.safe_div(pe["Costos Variables"],
                                        ventas if ventas else pe["Ventas de Equilibrio"])
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=xs, y=[cf, cf + ratio_cv * max_v], name="Costo Total",
                                     line=dict(color=COLOR["rojo"])))
            fig.add_trace(go.Scatter(x=xs, y=xs, name="Ingresos", line=dict(color=COLOR["verde"])))
            fig.add_vline(x=pe["Ventas de Equilibrio"], line_dash="dash",
                          annotation_text="Equilibrio")
            fig.update_layout(title="Gráfico de Punto de Equilibrio", height=400,
                              xaxis_title="Ventas ($)", yaxis_title="$")
            st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# PROYECCIONES
# ---------------------------------------------------------------------------
def vista_proyecciones():
    st.title("📈 Proyecciones Financieras")
    data = cargar_data()
    cg = db.get_parametro("tasa_crecimiento", 0.05)

    c1, c2 = st.columns(2)
    horizonte = c1.selectbox("Horizonte", [12, 24, 36], format_func=lambda m: f"{m} meses")
    escenario = c2.selectbox("Escenario", ["optimista", "base", "conservador", "pesimista"],
                             index=1)

    proy = finance.proyeccion(data, meses=horizonte, escenario=escenario, crecimiento_base=cg)
    if proy.empty:
        st.warning("Necesitas registrar ingresos para generar proyecciones.")
        return

    fig = go.Figure()
    fig.add_trace(go.Scatter(x=proy["Periodo"], y=proy["Ventas Proyectadas"],
                             name="Ventas", line=dict(color=COLOR["azul"], width=3)))
    fig.add_trace(go.Scatter(x=proy["Periodo"], y=proy["Egresos Proyectados"],
                             name="Egresos", line=dict(color=COLOR["rojo"])))
    fig.add_trace(go.Bar(x=proy["Periodo"], y=proy["Utilidad Proyectada"],
                         name="Utilidad", marker_color=COLOR["verde"], opacity=0.6))
    fig.update_layout(title=f"Proyección a {horizonte} meses — escenario {escenario}",
                      height=420, legend=dict(orientation="h"))
    st.plotly_chart(fig, use_container_width=True)

    disp = proy.copy()
    for c in ["Ventas Proyectadas", "Egresos Proyectados", "Utilidad Proyectada"]:
        disp[c] = disp[c].apply(money)
    st.dataframe(disp, use_container_width=True, hide_index=True)

    # Comparativo de escenarios
    st.subheader("Comparativo de escenarios (utilidad acumulada)")
    comp = pd.DataFrame()
    for esc in ["optimista", "base", "conservador", "pesimista"]:
        p = finance.proyeccion(data, meses=horizonte, escenario=esc, crecimiento_base=cg)
        comp[esc] = p["Utilidad Proyectada"].cumsum().values
    comp.index = proy["Periodo"]
    st.line_chart(comp)


# ---------------------------------------------------------------------------
# PRÉSTAMOS (con amortización)
# ---------------------------------------------------------------------------
def vista_prestamos():
    editor_modulo("prestamos", "9. Préstamos y Créditos",
                  num_cols=["valor_inicial", "saldo", "tasa", "plazo_meses", "cuota"],
                  fecha_cols=["fecha_inicio", "fecha_vencimiento"])
    df = db.fetch_df("prestamos")
    if not df.empty:
        st.divider()
        st.subheader("Tabla de amortización")
        opt = df.apply(lambda r: f"#{r['id']} — {r['entidad']} ({money(r['valor_inicial'])})", axis=1).tolist()
        sel = st.selectbox("Selecciona un préstamo", options=list(range(len(opt))),
                           format_func=lambda i: opt[i])
        row = df.iloc[sel]
        tabla = finance.tabla_amortizacion(row["valor_inicial"], row["tasa"], row["plazo_meses"])
        if not tabla.empty:
            disp = tabla.copy()
            for c in ["Cuota", "Interés", "Abono Capital", "Saldo"]:
                disp[c] = disp[c].apply(money)
            st.dataframe(disp, use_container_width=True, hide_index=True)
            fig = go.Figure()
            fig.add_trace(go.Bar(x=tabla["Mes"], y=tabla["Abono Capital"], name="Capital",
                                 marker_color=COLOR["azul"]))
            fig.add_trace(go.Bar(x=tabla["Mes"], y=tabla["Interés"], name="Interés",
                                 marker_color=COLOR["rojo"]))
            fig.update_layout(barmode="stack", title="Composición de la cuota", height=350)
            st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# CONFIGURACIÓN / DATOS
# ---------------------------------------------------------------------------
def vista_config():
    st.title("⚙️ Configuración y Datos")

    st.subheader("Parámetros financieros")
    c1, c2, c3, c4 = st.columns(4)
    tasa = c1.number_input("Tasa de impuesto", 0.0, 1.0, db.get_parametro("tasa_impuesto", 0.35), 0.01)
    efectivo = c2.number_input("Efectivo inicial ($)", value=db.get_parametro("efectivo_inicial", 0.0), step=100000.0)
    capital = c3.number_input("Capital social ($)", value=db.get_parametro("capital_social", 0.0), step=100000.0)
    crec = c4.number_input("Crecimiento mensual base", 0.0, 1.0, db.get_parametro("tasa_crecimiento", 0.05), 0.01)
    if st.button("Guardar parámetros", type="primary"):
        db.set_parametro("tasa_impuesto", tasa)
        db.set_parametro("efectivo_inicial", efectivo)
        db.set_parametro("capital_social", capital)
        db.set_parametro("tasa_crecimiento", crec)
        st.success("Parámetros actualizados.")

    st.divider()
    st.subheader("Importar / Exportar Excel")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Exportar todo a Excel**")
        if st.button("📥 Generar Excel"):
            data_bytes = excel_io.exportar_excel()
            st.download_button("Descargar libro Excel", data_bytes,
                               file_name="sistema_financiero.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.markdown("**Reporte ejecutivo PDF**")
        if st.button("📄 Generar PDF"):
            pdf_bytes = pdf_export.generar_pdf()
            st.download_button("Descargar PDF", pdf_bytes,
                               file_name="reporte_ejecutivo.pdf", mime="application/pdf")
    with c2:
        st.markdown("**Importar desde Excel**")
        up = st.file_uploader("Sube un .xlsx con hojas por módulo", type=["xlsx"])
        if up and st.button("Importar datos"):
            resumen = excel_io.importar_excel(up)
            st.success("Importado: " + ", ".join(f"{k}: {v}" for k, v in resumen.items()))
            st.rerun()

    st.divider()
    st.subheader("Copias de seguridad")
    c1, c2 = st.columns(2)
    with c1:
        if st.button("💾 Crear backup ahora"):
            ruta = backup.crear_backup()
            st.success(f"Backup creado: {ruta.split('/')[-1]}")
    with c2:
        copias = backup.listar_backups()
        if copias:
            sel = st.selectbox("Restaurar copia", copias)
            if st.button("♻️ Restaurar seleccionada"):
                backup.restaurar_backup(sel)
                st.success("Base de datos restaurada.")
                st.rerun()
        else:
            st.caption("Aún no hay copias de seguridad.")

    st.divider()
    st.subheader("Datos de demostración / reinicio")
    c1, c2 = st.columns(2)
    if c1.button("🎬 Cargar datos de demostración"):
        ok = seed.cargar_demo()
        st.success("Datos de demo cargados." if ok else "Ya existían datos; no se duplicó.")
        st.rerun()
    if c2.button("🗑️ Borrar TODA la información", type="secondary"):
        backup.crear_backup()
        db.reset_db()
        st.warning("Base de datos reiniciada (se creó un backup previo).")
        st.rerun()


# ---------------------------------------------------------------------------
# NAVEGACIÓN
# ---------------------------------------------------------------------------
def main():
    st.sidebar.title("🧵 Sistema Financiero")
    st.sidebar.caption("PYME de confección textil")

    seccion = st.sidebar.radio("Navegación", [
        "📊 Dashboard", "💰 Ingresos", "💸 Egresos", "📥 Cuentas por Cobrar",
        "📤 Cuentas por Pagar", "👥 Nómina", "📦 Inventario", "🏭 Activos Fijos",
        "🏦 Préstamos", "📈 Inversiones", "📑 Reportes", "🔮 Proyecciones",
        "⚙️ Configuración",
    ])

    if seccion == "📊 Dashboard":
        vista_dashboard()
    elif seccion == "💰 Ingresos":
        editor_modulo("ingresos", "2. Módulo de Ingresos (Ventas)",
                      derivadas_fn=finance.enrich_ingresos)
    elif seccion == "💸 Egresos":
        editor_modulo("egresos", "3. Módulo de Egresos",
                      derivadas_fn=finance.enrich_egresos)
    elif seccion == "📥 Cuentas por Cobrar":
        editor_modulo("cuentas_cobrar", "4. Cuentas por Cobrar",
                      derivadas_fn=finance.enrich_cuentas)
    elif seccion == "📤 Cuentas por Pagar":
        editor_modulo("cuentas_pagar", "5. Cuentas por Pagar",
                      derivadas_fn=finance.enrich_cuentas)
    elif seccion == "👥 Nómina":
        editor_modulo("nomina", "6. Nómina (quincenal)",
                      derivadas_fn=finance.enrich_nomina)
    elif seccion == "📦 Inventario":
        editor_modulo("inventario", "7. Inventario",
                      derivadas_fn=finance.enrich_inventario)
    elif seccion == "🏭 Activos Fijos":
        editor_modulo("activos", "8. Activos Fijos",
                      derivadas_fn=finance.enrich_activos)
    elif seccion == "🏦 Préstamos":
        vista_prestamos()
    elif seccion == "📈 Inversiones":
        editor_modulo("inversiones", "Inversiones")
    elif seccion == "📑 Reportes":
        vista_reportes()
    elif seccion == "🔮 Proyecciones":
        vista_proyecciones()
    elif seccion == "⚙️ Configuración":
        vista_config()

    st.sidebar.divider()
    st.sidebar.caption("© Sistema Financiero Textil — desarrollado para gestión gerencial.")


if __name__ == "__main__":
    main()
