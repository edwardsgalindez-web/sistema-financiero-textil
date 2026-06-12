"""
utils/backup.py
---------------
Copias de seguridad de la base de datos. Crea una copia con marca de tiempo en
la carpeta /backups y permite listar y restaurar copias.
"""

import os
import shutil
from datetime import datetime

import database as db

BACKUP_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "backups")
os.makedirs(BACKUP_DIR, exist_ok=True)


def crear_backup() -> str:
    """Crea una copia con marca de tiempo y devuelve la ruta."""
    if not os.path.exists(db.DB_PATH):
        db.init_db()
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = os.path.join(BACKUP_DIR, f"finanzas_{ts}.db")
    shutil.copy2(db.DB_PATH, destino)
    _rotar(max_copias=20)
    return destino


def listar_backups():
    """Lista las copias disponibles, más recientes primero."""
    archivos = [f for f in os.listdir(BACKUP_DIR) if f.endswith(".db")]
    archivos.sort(reverse=True)
    return archivos


def restaurar_backup(nombre: str):
    """Restaura una copia sobre la base de datos activa."""
    origen = os.path.join(BACKUP_DIR, nombre)
    if os.path.exists(origen):
        shutil.copy2(origen, db.DB_PATH)
        return True
    return False


def _rotar(max_copias=20):
    """Mantiene como máximo `max_copias` backups, borrando los más antiguos."""
    archivos = sorted([f for f in os.listdir(BACKUP_DIR) if f.endswith(".db")])
    while len(archivos) > max_copias:
        os.remove(os.path.join(BACKUP_DIR, archivos.pop(0)))
