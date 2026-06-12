"""
database.py
-----------
Capa de acceso a datos del Sistema Financiero (PYME de confección textil).
Maneja la creación del esquema SQLite, conexiones y operaciones CRUD genéricas
para los 12 módulos del sistema.

Cada tabla corresponde a un módulo del sistema. Las columnas calculadas
(utilidad, margen, depreciación, días de mora, etc.) NO se almacenan: se
calculan al vuelo en la capa de negocio (utils/finance.py) para que siempre
reflejen la información actual.
"""

import sqlite3
import os
import pandas as pd
from contextlib import contextmanager

# Ruta de la base de datos (carpeta /data junto a este archivo)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
os.makedirs(DATA_DIR, exist_ok=True)
DB_PATH = os.path.join(DATA_DIR, "finanzas.db")


# ---------------------------------------------------------------------------
# Definición del esquema: un diccionario por tabla con sus columnas.
# Se usa tanto para crear las tablas como para validar formularios dinámicos.
# ---------------------------------------------------------------------------
SCHEMA = {
    # 2. MÓDULO DE INGRESOS (ventas)
    "ingresos": """
        CREATE TABLE IF NOT EXISTS ingresos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            cliente TEXT,
            num_factura TEXT,
            descripcion TEXT,
            cantidad REAL DEFAULT 0,
            valor_venta REAL DEFAULT 0,
            costo_produccion REAL DEFAULT 0,
            forma_pago TEXT,
            estado TEXT DEFAULT 'Pagado',
            observaciones TEXT
        )""",

    # 3. MÓDULO DE EGRESOS (incluye materia prima, gastos admin/operativos vía categoría)
    "egresos": """
        CREATE TABLE IF NOT EXISTS egresos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            proveedor TEXT,
            categoria TEXT,
            descripcion TEXT,
            valor REAL DEFAULT 0,
            metodo_pago TEXT,
            centro_costo TEXT,
            observaciones TEXT
        )""",

    # 4. CUENTAS POR COBRAR
    "cuentas_cobrar": """
        CREATE TABLE IF NOT EXISTS cuentas_cobrar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            cliente TEXT,
            factura TEXT,
            fecha_emision TEXT,
            fecha_vencimiento TEXT,
            valor REAL DEFAULT 0,
            saldo REAL DEFAULT 0,
            estado TEXT DEFAULT 'Pendiente',
            observaciones TEXT
        )""",

    # 5. CUENTAS POR PAGAR
    "cuentas_pagar": """
        CREATE TABLE IF NOT EXISTS cuentas_pagar (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proveedor TEXT,
            factura TEXT,
            fecha_emision TEXT,
            fecha_vencimiento TEXT,
            valor REAL DEFAULT 0,
            saldo REAL DEFAULT 0,
            estado TEXT DEFAULT 'Pendiente',
            observaciones TEXT
        )""",

    # 6. NÓMINA (quincenal)
    "nomina": """
        CREATE TABLE IF NOT EXISTS nomina (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            periodo TEXT,
            empleado TEXT,
            cargo TEXT,
            salario REAL DEFAULT 0,
            auxilio REAL DEFAULT 0,
            horas_extras REAL DEFAULT 0,
            comisiones REAL DEFAULT 0,
            descuentos REAL DEFAULT 0,
            observaciones TEXT
        )""",

    # 7. INVENTARIO
    "inventario": """
        CREATE TABLE IF NOT EXISTS inventario (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT,
            descripcion TEXT,
            unidad TEXT,
            costo_unitario REAL DEFAULT 0,
            stock_minimo REAL DEFAULT 0,
            stock_actual REAL DEFAULT 0,
            observaciones TEXT
        )""",

    # 8. ACTIVOS FIJOS
    "activos": """
        CREATE TABLE IF NOT EXISTS activos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            activo TEXT,
            fecha_compra TEXT,
            valor_compra REAL DEFAULT 0,
            vida_util REAL DEFAULT 1,
            valor_residual REAL DEFAULT 0,
            observaciones TEXT
        )""",

    # 9. PRÉSTAMOS Y CRÉDITOS
    "prestamos": """
        CREATE TABLE IF NOT EXISTS prestamos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            entidad TEXT,
            fecha_inicio TEXT,
            valor_inicial REAL DEFAULT 0,
            saldo REAL DEFAULT 0,
            tasa REAL DEFAULT 0,
            plazo_meses INTEGER DEFAULT 12,
            cuota REAL DEFAULT 0,
            fecha_vencimiento TEXT,
            observaciones TEXT
        )""",

    # Inversiones de la empresa
    "inversiones": """
        CREATE TABLE IF NOT EXISTS inversiones (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT,
            descripcion TEXT,
            tipo TEXT,
            valor REAL DEFAULT 0,
            observaciones TEXT
        )""",

    # Parámetros de configuración (tasa de impuestos, capital social, etc.)
    "parametros": """
        CREATE TABLE IF NOT EXISTS parametros (
            clave TEXT PRIMARY KEY,
            valor REAL,
            descripcion TEXT
        )""",
}

# Columnas editables por el usuario (sin id) para los formularios dinámicos
COLUMNS = {
    "ingresos": ["fecha", "cliente", "num_factura", "descripcion", "cantidad",
                 "valor_venta", "costo_produccion", "forma_pago", "estado", "observaciones"],
    "egresos": ["fecha", "proveedor", "categoria", "descripcion", "valor",
                "metodo_pago", "centro_costo", "observaciones"],
    "cuentas_cobrar": ["cliente", "factura", "fecha_emision", "fecha_vencimiento",
                       "valor", "saldo", "estado", "observaciones"],
    "cuentas_pagar": ["proveedor", "factura", "fecha_emision", "fecha_vencimiento",
                      "valor", "saldo", "estado", "observaciones"],
    "nomina": ["periodo", "empleado", "cargo", "salario", "auxilio",
               "horas_extras", "comisiones", "descuentos", "observaciones"],
    "inventario": ["codigo", "descripcion", "unidad", "costo_unitario",
                   "stock_minimo", "stock_actual", "observaciones"],
    "activos": ["activo", "fecha_compra", "valor_compra", "vida_util",
                "valor_residual", "observaciones"],
    "prestamos": ["entidad", "fecha_inicio", "valor_inicial", "saldo", "tasa",
                  "plazo_meses", "cuota", "fecha_vencimiento", "observaciones"],
    "inversiones": ["fecha", "descripcion", "tipo", "valor", "observaciones"],
}

# Parámetros por defecto del sistema
PARAMETROS_DEFAULT = {
    "tasa_impuesto": (0.35, "Tasa de impuesto de renta aplicada a la utilidad antes de impuestos"),
    "capital_social": (0.0, "Aportes de socios / patrimonio inicial"),
    "tasa_crecimiento": (0.05, "Crecimiento mensual estimado para proyecciones (escenario base)"),
    "efectivo_inicial": (0.0, "Saldo de caja/bancos al inicio del periodo"),
}


@contextmanager
def get_conn():
    """Context manager que entrega una conexión SQLite con row_factory de diccionario."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    """Crea todas las tablas si no existen e inserta parámetros por defecto."""
    with get_conn() as conn:
        cur = conn.cursor()
        for ddl in SCHEMA.values():
            cur.execute(ddl)
        # Insertar parámetros por defecto solo si no existen
        for clave, (valor, desc) in PARAMETROS_DEFAULT.items():
            cur.execute(
                "INSERT OR IGNORE INTO parametros (clave, valor, descripcion) VALUES (?,?,?)",
                (clave, valor, desc),
            )


# ---------------------------------------------------------------------------
# CRUD genérico
# ---------------------------------------------------------------------------
def insert(tabla: str, datos: dict):
    """Inserta un registro en la tabla indicada. `datos` es {columna: valor}."""
    cols = list(datos.keys())
    placeholders = ",".join(["?"] * len(cols))
    sql = f"INSERT INTO {tabla} ({','.join(cols)}) VALUES ({placeholders})"
    with get_conn() as conn:
        cur = conn.cursor()
        cur.execute(sql, list(datos.values()))
        return cur.lastrowid


def update(tabla: str, row_id: int, datos: dict):
    """Actualiza un registro por id."""
    sets = ",".join([f"{c}=?" for c in datos.keys()])
    sql = f"UPDATE {tabla} SET {sets} WHERE id=?"
    with get_conn() as conn:
        conn.cursor().execute(sql, list(datos.values()) + [row_id])


def delete(tabla: str, row_id: int):
    """Elimina un registro por id."""
    with get_conn() as conn:
        conn.cursor().execute(f"DELETE FROM {tabla} WHERE id=?", (row_id,))


def fetch_df(tabla: str) -> pd.DataFrame:
    """Devuelve toda la tabla como DataFrame de pandas."""
    with get_conn() as conn:
        return pd.read_sql_query(f"SELECT * FROM {tabla}", conn)


def get_parametro(clave: str, default: float = 0.0) -> float:
    """Lee un parámetro de configuración."""
    with get_conn() as conn:
        row = conn.cursor().execute(
            "SELECT valor FROM parametros WHERE clave=?", (clave,)
        ).fetchone()
        return row["valor"] if row else default


def set_parametro(clave: str, valor: float):
    """Actualiza (o crea) un parámetro de configuración."""
    with get_conn() as conn:
        conn.cursor().execute(
            "INSERT INTO parametros (clave, valor) VALUES (?,?) "
            "ON CONFLICT(clave) DO UPDATE SET valor=excluded.valor",
            (clave, valor),
        )


def reset_table(tabla: str):
    """Vacía una tabla (borra todas sus filas) sin eliminar su estructura."""
    with get_conn() as conn:
        conn.cursor().execute(f"DELETE FROM {tabla}")


def reset_db():
    """Borra todas las tablas y las vuelve a crear (uso administrativo)."""
    with get_conn() as conn:
        cur = conn.cursor()
        for tabla in SCHEMA:
            cur.execute(f"DROP TABLE IF EXISTS {tabla}")
    init_db()


if __name__ == "__main__":
    init_db()
    print("Base de datos inicializada en:", DB_PATH)
    for t in SCHEMA:
        print(" -", t)
