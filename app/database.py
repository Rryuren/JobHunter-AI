import sqlite3
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

# Asegurar que la raíz del proyecto esté en sys.path para importar config
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.append(str(BASE_DIR))

from config.settings import DB_PATH


def get_connection() -> sqlite3.Connection:
    """Crea y devuelve una conexión a SQLite con acceso por nombre de columna."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    """Crea las tablas necesarias si todavía no existen."""
    with get_connection() as conn:
        cursor = conn.cursor()

        # 1. Tabla de perfil profesional (fila única id=1)
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS profile (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                full_name TEXT DEFAULT '',
                email TEXT DEFAULT '',
                location TEXT DEFAULT 'Lanzarote, Canarias',
                studies TEXT DEFAULT 'CFGS Administración de Sistemas Informáticos en Red (1º) | Grado Medio SMR',
                skills TEXT DEFAULT '',
                experience_summary TEXT DEFAULT '',
                availability TEXT DEFAULT 'Lunes a viernes: tardes | Fines de semana: completa',
                work_modality TEXT DEFAULT 'Presencial en Lanzarote o Remoto en España',
                cv_filename TEXT DEFAULT '',
                cv_text TEXT DEFAULT '',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # Insertar perfil inicial por defecto si no existe
        cursor.execute("""
            INSERT OR IGNORE INTO profile (id) VALUES (1);
        """)

        # 2. Tabla de ofertas de empleo
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS jobs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                company TEXT NOT NULL,
                location TEXT DEFAULT '',
                modality TEXT DEFAULT 'No especificada',
                schedule TEXT DEFAULT 'No especificada',
                experience_required TEXT DEFAULT 'No especificada',
                salary TEXT DEFAULT 'No especificado',
                source TEXT DEFAULT '',
                url TEXT NOT NULL UNIQUE,
                description TEXT DEFAULT '',
                compatibility_score INTEGER DEFAULT NULL,
                ai_analysis TEXT DEFAULT '',
                missing_skills TEXT DEFAULT '',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        # 3. Tabla de candidaturas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS applications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                job_id INTEGER NOT NULL UNIQUE,
                status TEXT NOT NULL DEFAULT 'Pendiente de revisar',
                cover_letter TEXT DEFAULT '',
                notes TEXT DEFAULT '',
                applied_date TEXT DEFAULT '',
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (job_id) REFERENCES jobs (id) ON DELETE CASCADE
            );
        """)

        # 4. Tabla de historial de búsquedas
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS search_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                location TEXT DEFAULT '',
                experience_filter TEXT DEFAULT '',
                schedule_filter TEXT DEFAULT '',
                results_count INTEGER DEFAULT 0,
                searched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
        """)

        conn.commit()


# --------------------------------------------------
# FUNCIONES DE PERFIL
# --------------------------------------------------

def get_profile() -> Dict[str, Any]:
    """Obtiene los datos del perfil profesional."""
    with get_connection() as conn:
        row = conn.execute("SELECT * FROM profile WHERE id = 1;").fetchone()
        return dict(row) if row else {}


def update_profile(
    full_name: str,
    email: str,
    location: str,
    studies: str,
    skills: str,
    experience_summary: str,
    availability: str,
    work_modality: str,
    cv_filename: Optional[str] = None,
    cv_text: Optional[str] = None
) -> None:
    """Actualiza los datos del perfil profesional."""
    with get_connection() as conn:
        if cv_filename is not None and cv_text is not None:
            conn.execute("""
                UPDATE profile
                SET full_name = ?,
                    email = ?,
                    location = ?,
                    studies = ?,
                    skills = ?,
                    experience_summary = ?,
                    availability = ?,
                    work_modality = ?,
                    cv_filename = ?,
                    cv_text = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = 1;
            """, (
                full_name, email, location, studies, skills,
                experience_summary, availability, work_modality,
                cv_filename, cv_text
            ))
        else:
            conn.execute("""
                UPDATE profile
                SET full_name = ?,
                    email = ?,
                    location = ?,
                    studies = ?,
                    skills = ?,
                    experience_summary = ?,
                    availability = ?,
                    work_modality = ?,
                    updated_at = CURRENT_TIMESTAMP
                WHERE id = 1;
            """, (
                full_name, email, location, studies, skills,
                experience_summary, availability, work_modality
            ))
        conn.commit()


# --------------------------------------------------
# FUNCIONES DE OFERTAS Y BÚSQUEDAS
# --------------------------------------------------

def save_job(job_data: Dict[str, Any]) -> int:
    """
    Guarda una oferta en la base de datos (si no existe ya por URL)
    y devuelve siempre su ID numérico.
    """
    url = job_data.get("url", "").strip()
    with get_connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO jobs (
                title, company, location, modality, schedule,
                experience_required, salary, source, url, description
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """, (
            job_data.get("title", "Sin título"),
            job_data.get("company", "Empresa confidencial"),
            job_data.get("location", ""),
            job_data.get("modality", "No especificada"),
            job_data.get("schedule", "No especificada"),
            job_data.get("experience_required", "No especificada"),
            job_data.get("salary", "No especificado"),
            job_data.get("source", ""),
            url,
            job_data.get("description", "")
        ))
        conn.commit()
        row = conn.execute("SELECT id FROM jobs WHERE url = ?;", (url,)).fetchone()
        return int(row["id"]) if row else 0


def update_job_analysis(
    job_id: int,
    compatibility_score: int,
    ai_analysis: str,
    missing_skills: str
) -> None:
    """Guarda la puntuación y el diagnóstico de Gemini en una oferta."""
    with get_connection() as conn:
        conn.execute("""
            UPDATE jobs
            SET compatibility_score = ?,
                ai_analysis = ?,
                missing_skills = ?
            WHERE id = ?;
        """, (compatibility_score, ai_analysis, missing_skills, job_id))
        conn.commit()


def create_application(job_id: int, status: str = "Pendiente de revisar") -> None:
    """Crea una candidatura asociada a una oferta si todavía no existe."""
    if not job_id:
        return
    with get_connection() as conn:
        conn.execute("""
            INSERT OR IGNORE INTO applications (job_id, status)
            VALUES (?, ?);
        """, (job_id, status))
        conn.commit()

def get_all_applications() -> List[Dict[str, Any]]:
    """Obtiene todas las candidaturas combinadas con los datos de su oferta."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT
                a.id AS app_id,
                a.job_id,
                a.status,
                a.cover_letter,
                a.notes,
                a.applied_date,
                a.updated_at,
                j.title,
                j.company,
                j.location,
                j.modality,
                j.source,
                j.url,
                j.description,
                j.compatibility_score,
                j.ai_analysis,
                j.missing_skills
            FROM applications a
            INNER JOIN jobs j ON a.job_id = j.id
            ORDER BY a.updated_at DESC;
        """).fetchall()
        return [dict(row) for row in rows]


def update_application(
    app_id: int,
    status: str,
    cover_letter: str,
    notes: str
) -> None:
    """Actualiza el estado, carta de presentación y notas de una candidatura."""
    with get_connection() as conn:
        conn.execute("""
            UPDATE applications
            SET status = ?,
                cover_letter = ?,
                notes = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = ?;
        """, (status, cover_letter, notes, app_id))
        conn.commit()


def delete_application_and_job(job_id: int) -> None:
    """Elimina una oferta y su candidatura asociada (ON DELETE CASCADE)."""
    with get_connection() as conn:
        conn.execute("DELETE FROM jobs WHERE id = ?;", (job_id,))
        conn.commit()

def get_all_jobs() -> List[Dict[str, Any]]:
    """Devuelve todas las ofertas ordenadas de más reciente a más antigua."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM jobs ORDER BY created_at DESC;"
        ).fetchall()
        return [dict(row) for row in rows]


def log_search(
    keyword: str,
    location: str,
    experience_filter: str,
    schedule_filter: str,
    results_count: int = 0
) -> None:
    """Registra una búsqueda en el historial."""
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO search_history (
                keyword, location, experience_filter, schedule_filter, results_count
            ) VALUES (?, ?, ?, ?, ?);
        """, (keyword, location, experience_filter, schedule_filter, results_count))
        conn.commit()


def get_recent_searches(limit: int = 5) -> List[Dict[str, Any]]:
    """Obtiene las últimas búsquedas realizadas."""
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM search_history ORDER BY searched_at DESC LIMIT ?;",
            (limit,)
        ).fetchall()
        return [dict(row) for row in rows]


# --------------------------------------------------
# FUNCIONES DE CANDIDATURAS Y MÉTRICAS
# --------------------------------------------------

def get_dashboard_metrics() -> Dict[str, Any]:
    """Calcula las métricas principales para el Dashboard."""
    with get_connection() as conn:
        total_jobs = conn.execute("SELECT COUNT(*) FROM jobs;").fetchone()[0]
        sent_apps = conn.execute("""
            SELECT COUNT(*) FROM applications
            WHERE status NOT IN ('Pendiente de revisar', 'Preparando candidatura');
        """).fetchone()[0]
        avg_score = conn.execute("""
            SELECT AVG(compatibility_score) FROM jobs
            WHERE compatibility_score IS NOT NULL;
        """).fetchone()[0]

        return {
            "total_jobs": total_jobs,
            "sent_apps": sent_apps,
            "avg_score": f"{round(avg_score)}%" if avg_score is not None else "—"
        }