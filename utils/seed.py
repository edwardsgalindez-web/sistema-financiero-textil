"""
utils/seed.py
-------------
Carga datos de demostración realistas para una PYME de confección textil,
de modo que el dashboard, los reportes y el análisis muestren información
desde el primer arranque. Es opcional: el usuario puede borrar todo y empezar
con su propia data.
"""

import random
from datetime import date, timedelta

import database as db

CLIENTES = ["Almacenes La Moda", "Confecciones del Valle", "Textiles Andinos",
            "Boutique Carmen", "Distribuidora Norte", "Uniformes Industriales SAS"]
PROVEEDORES = ["Hilos y Telas SA", "Insumos Textiles Ltda", "Empaques del Sur",
               "Servicios Públicos EPM", "Inmobiliaria Centro", "Transportes Rápidos"]
PRODUCTOS = ["Camiseta básica", "Pantalón dril", "Sudadera deportiva",
             "Camisa formal", "Conjunto infantil", "Chaqueta impermeable"]
CATEGORIAS = ["Materia Prima", "Nómina", "Servicios Públicos", "Arriendo",
              "Mantenimiento", "Transporte", "Impuestos", "Maquinaria", "Otros"]
EMPLEADOS = [("Ana Gómez", "Operaria de costura"), ("Luis Pérez", "Cortador"),
             ("María Ruiz", "Diseñadora"), ("Jorge Díaz", "Jefe de producción"),
             ("Sofía Mora", "Auxiliar administrativa")]


def cargar_demo():
    """Inserta ~6 meses de operación simulada."""
    db.init_db()
    if not db.fetch_df("ingresos").empty:
        return False  # ya hay datos, no duplicar

    hoy = date.today()
    random.seed(42)

    # Ingresos: ~10 ventas por mes durante 6 meses
    for m in range(6, 0, -1):
        base = date(hoy.year, hoy.month, 1) - timedelta(days=30 * (m - 1))
        for _ in range(random.randint(8, 14)):
            f = base + timedelta(days=random.randint(0, 27))
            cant = random.randint(20, 200)
            precio = random.choice([18000, 32000, 45000, 55000, 28000, 78000])
            venta = cant * precio
            costo = venta * random.uniform(0.55, 0.72)
            db.insert("ingresos", {
                "fecha": f.isoformat(),
                "cliente": random.choice(CLIENTES),
                "num_factura": f"FV-{random.randint(1000, 9999)}",
                "descripcion": random.choice(PRODUCTOS),
                "cantidad": cant,
                "valor_venta": round(venta, 2),
                "costo_produccion": round(costo, 2),
                "forma_pago": random.choice(["Contado", "Crédito 30 días", "Transferencia"]),
                "estado": random.choice(["Pagado", "Pagado", "Pendiente"]),
                "observaciones": "",
            })

    # Egresos mensuales
    for m in range(6, 0, -1):
        base = date(hoy.year, hoy.month, 1) - timedelta(days=30 * (m - 1))
        db.insert("egresos", {"fecha": base.isoformat(), "proveedor": "Inmobiliaria Centro",
                              "categoria": "Arriendo", "descripcion": "Arriendo planta",
                              "valor": 2500000, "metodo_pago": "Transferencia",
                              "centro_costo": "Administración", "observaciones": ""})
        db.insert("egresos", {"fecha": base.isoformat(), "proveedor": "Servicios Públicos EPM",
                              "categoria": "Servicios Públicos", "descripcion": "Energía y agua",
                              "valor": round(random.uniform(800000, 1400000), 2),
                              "metodo_pago": "Débito", "centro_costo": "Producción", "observaciones": ""})
        db.insert("egresos", {"fecha": base.isoformat(), "proveedor": "Hilos y Telas SA",
                              "categoria": "Materia Prima", "descripcion": "Compra de tela e insumos",
                              "valor": round(random.uniform(4000000, 8000000), 2),
                              "metodo_pago": "Crédito", "centro_costo": "Producción", "observaciones": ""})

    # Cuentas por cobrar
    for _ in range(6):
        emision = hoy - timedelta(days=random.randint(5, 70))
        venc = emision + timedelta(days=30)
        valor = round(random.uniform(2000000, 9000000), 2)
        saldo = valor if random.random() > 0.4 else 0
        db.insert("cuentas_cobrar", {
            "cliente": random.choice(CLIENTES), "factura": f"FV-{random.randint(1000,9999)}",
            "fecha_emision": emision.isoformat(), "fecha_vencimiento": venc.isoformat(),
            "valor": valor, "saldo": saldo,
            "estado": "Pendiente" if saldo else "Pagada", "observaciones": ""})

    # Cuentas por pagar
    for _ in range(5):
        emision = hoy - timedelta(days=random.randint(5, 50))
        venc = emision + timedelta(days=45)
        valor = round(random.uniform(1500000, 7000000), 2)
        saldo = valor if random.random() > 0.3 else 0
        db.insert("cuentas_pagar", {
            "proveedor": random.choice(PROVEEDORES), "factura": f"FC-{random.randint(1000,9999)}",
            "fecha_emision": emision.isoformat(), "fecha_vencimiento": venc.isoformat(),
            "valor": valor, "saldo": saldo,
            "estado": "Pendiente" if saldo else "Pagada", "observaciones": ""})

    # Nómina quincenal (2 quincenas del mes actual)
    for q in ["1ra quincena", "2da quincena"]:
        for nombre, cargo in EMPLEADOS:
            salario = random.choice([650000, 750000, 900000, 1200000, 1600000])
            db.insert("nomina", {
                "periodo": f"{hoy:%Y-%m} {q}", "empleado": nombre, "cargo": cargo,
                "salario": salario, "auxilio": 70000,
                "horas_extras": round(random.uniform(0, 120000), 2),
                "comisiones": round(random.uniform(0, 200000), 2),
                "descuentos": round(salario * 0.08, 2), "observaciones": ""})

    # Inventario
    for i, prod in enumerate(PRODUCTOS, start=1):
        stock = random.randint(0, 300)
        db.insert("inventario", {
            "codigo": f"INV-{i:03d}", "descripcion": prod, "unidad": "Unidad",
            "costo_unitario": random.choice([9000, 15000, 22000, 30000]),
            "stock_minimo": 50, "stock_actual": stock, "observaciones": ""})

    # Activos fijos
    activos = [("Máquina fileteadora", 4500000, 10), ("Máquina plana industrial", 3800000, 10),
               ("Cortadora de tela", 6200000, 8), ("Computador de diseño", 3200000, 5),
               ("Mobiliario taller", 2800000, 10)]
    for nombre, valor, vu in activos:
        fc = hoy - timedelta(days=random.randint(200, 1200))
        db.insert("activos", {"activo": nombre, "fecha_compra": fc.isoformat(),
                              "valor_compra": valor, "vida_util": vu,
                              "valor_residual": valor * 0.1, "observaciones": ""})

    # Préstamo
    inicio = hoy - timedelta(days=200)
    db.insert("prestamos", {"entidad": "Banco Bogotá", "fecha_inicio": inicio.isoformat(),
                            "valor_inicial": 30000000, "saldo": 24000000, "tasa": 0.24,
                            "plazo_meses": 36, "cuota": 1180000,
                            "fecha_vencimiento": (inicio + timedelta(days=36*30)).isoformat(),
                            "observaciones": "Crédito para maquinaria"})

    # Inversiones
    db.insert("inversiones", {"fecha": (hoy - timedelta(days=120)).isoformat(),
                              "descripcion": "Ampliación de planta", "tipo": "Capex",
                              "valor": 12000000, "observaciones": ""})

    # Parámetros
    db.set_parametro("efectivo_inicial", 15000000)
    db.set_parametro("capital_social", 40000000)
    return True
