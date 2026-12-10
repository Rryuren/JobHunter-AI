import subprocess
import sys
import time
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
MAIN_SCRIPT = BASE_DIR / "app" / "main.py"

# Arranca Streamlit sin abrir navegador automático doble
process = subprocess.Popen(
    [
        sys.executable,
        "-m",
        "streamlit",
        "run",
        str(MAIN_SCRIPT),
        "--server.headless=true",
        "--server.port=8501",
    ],
    cwd=str(BASE_DIR),
    creationflags=subprocess.CREATE_NO_WINDOW if sys.platform == "win32" else 0,
)

time.sleep(2.5)
webbrowser.open("http://localhost:8501")
process.wait()