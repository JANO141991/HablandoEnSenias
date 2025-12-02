import os
from pathlib import Path

# Directorio base del proyecto (donde está main.py)
BASE_DIR = Path(__file__).resolve().parent

# Rutas de directorios principales
ASSETS_DIR = BASE_DIR / "assets"
DATA_STORAGE_DIR = BASE_DIR / "data_storage"

# Rutas de archivos específicos
MODEL_PATH = ASSETS_DIR / "model.p"
DB_PATH = DATA_STORAGE_DIR / "practica_datos.db"

# Asegurar que existan los directorios de almacenamiento
DATA_STORAGE_DIR.mkdir(parents=True, exist_ok=True)
ASSETS_DIR.mkdir(parents=True, exist_ok=True)

# Ruta del Diccionario PDF Local
DICTIONARY_PDF_PATH = ASSETS_DIR / "diccionario.pdf"
