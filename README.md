# Sistema Financiero — PYME de Confección Textil

Sistema de gestión financiera profesional para una empresa de confección que factura
mediante cuentas de cobro y paga nómina quincenal. Incluye **dos entregables**:

1. **Aplicación web** (Python + Streamlit) — sistema completo con base de datos, reportes
   automáticos, análisis inteligente, proyecciones y exportación a Excel/PDF.
2. **Plantilla Excel** (`Sistema_Financiero_Textil.xlsx`) — libro autónomo con fórmulas
   vivas, semáforos y dashboard, sin necesidad de Python.

---

## 1. Aplicación web (recomendada)

### Requisitos
- Python 3.10 o superior
- pip

### Instalación paso a paso

```bash
# 1. Entrar a la carpeta del proyecto
cd sistema_financiero

# 2. (Opcional pero recomendado) crear entorno virtual
python -m venv venv
source venv/bin/activate        # En Windows: venv\Scripts\activate

# 3. Instalar dependencias
pip install -r requirements.txt

# 4. Ejecutar la aplicación
streamlit run app.py
```

La app abre en el navegador (normalmente `http://localhost:8501`).
La base de datos `data/finanzas.db` se crea sola en el primer arranque.

### Primeros pasos
- En el menú lateral entra a **⚙️ Configuración → Cargar datos demo** para ver el sistema
  con información realista de ejemplo y entender cómo funciona.
- Para empezar de cero, usa **Reiniciar base de datos** y carga tus propios registros desde
  cada módulo del menú lateral.

---

## 2. Plantilla Excel

Abre `Sistema_Financiero_Textil.xlsx` en Excel 365 (o LibreOffice Calc).
- Las celdas **azules** son de entrada (escribe tus datos ahí).
- Las celdas **negras/verdes** son fórmulas — no las toques, se calculan solas.
- El **DASHBOARD** y los **semáforos** se actualizan automáticamente.
- Comienza ajustando la hoja **PARAMETROS** (tasa de impuesto, capital, efectivo inicial).

---

## Estructura de carpetas

```
sistema_financiero/
├── app.py                       # Aplicación Streamlit (interfaz principal)
├── database.py                  # Capa de base de datos SQLite (esquema y CRUD)
├── generar_plantilla_excel.py   # Script que genera la plantilla Excel autónoma
├── requirements.txt
├── README.md
├── Sistema_Financiero_Textil.xlsx
├── data/        # Base de datos SQLite (finanzas.db)
├── backups/     # Copias de seguridad automáticas (rota las 20 más recientes)
├── exports/     # Exportaciones generadas (Excel/PDF)
├── assets/
└── utils/
    ├── finance.py      # Motor de cálculo financiero (indicadores, reportes, proyecciones)
    ├── analysis.py     # Análisis inteligente / comentarios ejecutivos
    ├── excel_io.py     # Importar / exportar Excel
    ├── pdf_export.py   # Reporte ejecutivo en PDF
    ├── backup.py       # Copias de seguridad
    └── seed.py         # Carga de datos demo
```

---

## Módulos incluidos

- **Dashboard gerencial**: KPIs (ventas, utilidad, EBITDA, liquidez, endeudamiento,
  punto de equilibrio), semáforos, tendencias y comentarios ejecutivos.
- **Ingresos**: calcula utilidad por venta, margen % y rentabilidad %.
- **Egresos**: clasificados por categoría y centro de costo (aquí entran compras de
  materia prima y gastos administrativos/operativos).
- **Cuentas por cobrar / por pagar**: días de mora con semáforo automático (verde /
  amarillo ≤30 / rojo).
- **Nómina** (quincenal): total devengado y total pagado.
- **Inventario**: costo total y alertas de reposición por stock mínimo.
- **Activos fijos**: depreciación lineal y valor actual.
- **Préstamos**: tabla de amortización (cuota fija / sistema francés).
- **Inversiones**.
- **Reportes automáticos**: Estado de Resultados, Flujo de Caja, Balance General.
- **Indicadores**: razón corriente, prueba ácida, capital de trabajo, endeudamiento,
  apalancamiento, cobertura de intereses, márgenes, ROA, ROE, EBITDA.
- **Proyecciones** a 12 / 24 / 36 meses con escenarios optimista / base / conservador /
  pesimista.
- **Punto de equilibrio** con gráfico.

---

## Nota técnica sobre las macros VBA

El requerimiento original pedía **macros VBA** dentro del Excel. La generación de archivos
`.xlsx` en este entorno **no permite incrustar código VBA** desde cero (limitación de la
librería). Por eso la automatización en Excel se entrega mediante **fórmulas vivas,
formato condicional y semáforos**, que cumplen la misma función sin macros.

Toda la automatización "inteligente" (comentarios ejecutivos dinámicos, proyecciones por
escenarios, análisis de riesgo) vive en la **aplicación web Python**, que es donde
realmente brilla esa capacidad. Si necesitas el Excel con macros `.xlsm`, se puede añadir
el módulo VBA manualmente; con gusto te entrego el código VBA por separado para pegarlo en
el editor de macros.
