import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Ruta raíz: carpeta del .exe si está compilado, o raíz del proyecto en desarrollo
if getattr(sys, "frozen", False):
    BASE_DIR = Path(sys.executable).resolve().parent
else:
    BASE_DIR = Path(__file__).resolve().parent.parent

# Cargar variables privadas desde .env
load_dotenv(BASE_DIR / ".env", override=True)

# Directorio de datos locales (base de datos y CVs)
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Ruta del archivo SQLite
DB_PATH = DATA_DIR / "jobhunter.db"

# Configuración de Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-3.5-flash-lite"

# APIs de búsqueda de empleo (opcionales según claves en .env)
ADZUNA_APP_ID = os.getenv("ADZUNA_APP_ID", "")
ADZUNA_APP_KEY = os.getenv("ADZUNA_APP_KEY", "")
JOOBLE_API_KEY = os.getenv("JOOBLE_API_KEY", "")
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY", "")

# Metadatos de la aplicación
APP_NAME = "JobHunter AI"
APP_VERSION = "0.4.1"