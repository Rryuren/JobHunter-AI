import os
from pathlib import Path
from dotenv import load_dotenv

# Ruta raíz del proyecto (JobHunterAI/)
BASE_DIR = Path(__file__).resolve().parent.parent

# Cargar variables privadas desde .env
load_dotenv(BASE_DIR / ".env")

# Directorio de datos locales (base de datos y CVs)
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)

# Ruta del archivo SQLite
DB_PATH = DATA_DIR / "jobhunter.db"

# Configuración de Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = "gemini-3.5-flash-lite"

# Metadatos de la aplicación
APP_NAME = "JobHunter AI"
APP_VERSION = "0.2.0"