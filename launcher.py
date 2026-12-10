import os
import shutil
import socket
import sys
import threading
import time
import traceback
import webbrowser
from pathlib import Path
from dotenv import load_dotenv


def _find_free_port(start_port: int = 8501) -> int:
    for port in range(start_port, start_port + 20):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return start_port


def _open_browser(port: int) -> None:
    time.sleep(3.5)
    webbrowser.open(f"http://localhost:{port}")


if __name__ == "__main__":
    if getattr(sys, "frozen", False):
        bundle_dir = Path(sys._MEIPASS)
        exe_dir = Path(sys.executable).resolve().parent
        os.chdir(exe_dir)

        # Copia .streamlit junto al .exe si no existe para que conserve el tema visual
        bundled_st = bundle_dir / ".streamlit"
        target_st = exe_dir / ".streamlit"
        if bundled_st.exists() and not target_st.exists():
            shutil.copytree(bundled_st, target_st)
    else:
        bundle_dir = Path(__file__).resolve().parent
        exe_dir = bundle_dir

    # Carga explícitamente el .env ubicado junto al .exe con prioridad máxima
    env_file = exe_dir / ".env"
    if env_file.exists():
        load_dotenv(dotenv_path=env_file, override=True)

    if str(bundle_dir) not in sys.path:
        sys.path.insert(0, str(bundle_dir))

    log_path = exe_dir / "app_runtime.log"
    if sys.stdout is None:
        sys.stdout = open(log_path, "w", encoding="utf-8", buffering=1)
    if sys.stderr is None:
        sys.stderr = sys.stdout

    try:
        from streamlit.web import cli as stcli

        port = _find_free_port(8501)
        main_path = str(bundle_dir / "app" / "main.py")
        threading.Thread(target=_open_browser, args=(port,), daemon=True).start()

        sys.argv = [
            "streamlit",
            "run",
            main_path,
            "--global.developmentMode=false",
            "--server.headless=true",
            f"--server.port={port}",
        ]
        sys.exit(stcli.main())
    except Exception:
        with open(exe_dir / "error_log.txt", "w", encoding="utf-8") as f:
            traceback.print_exc(file=f)
        raise