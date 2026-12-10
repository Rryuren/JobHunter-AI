import json
import sys
import time
from pathlib import Path
from typing import Any, Dict
from google import genai
from google.genai import types

# Asegurar que la raíz del proyecto esté en sys.path
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.append(str(BASE_DIR))

from config.settings import GEMINI_API_KEY, GEMINI_MODEL


def _call_gemini_with_retry(
    client: genai.Client,
    contents: str,
    config: types.GenerateContentConfig,
    retries: int = 3
) -> str:
    """Llama a Gemini con reintentos automáticos ante picos de demanda (503/429)."""
    last_error = None
    for attempt in range(retries):
        try:
            response = client.models.generate_content(
                model=GEMINI_MODEL,
                contents=contents,
                config=config
            )
            return response.text
        except Exception as e:
            last_error = e
            error_str = str(e)
            if "503" in error_str or "429" in error_str or "UNAVAILABLE" in error_str:
                time.sleep(2 * (attempt + 1))
                continue
            raise e
    raise last_error


def analyze_job_compatibility(
    job_title: str,
    company: str,
    job_location: str,
    job_description: str,
    profile: Dict[str, Any]
) -> Dict[str, Any]:
    """
    Evalúa la compatibilidad entre una oferta laboral y el perfil del candidato
    usando Gemini y devuelve un diccionario estructurado.
    """
    if not GEMINI_API_KEY:
        raise ValueError(
            "No se encontró GEMINI_API_KEY en el archivo .env. "
            "Añade tu clave gratuita de Google AI Studio para activar el análisis."
        )

    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
Eres un orientador laboral y técnico de selección especializado en perfiles junior de informática y logística.
Analiza la compatibilidad real entre el siguiente candidato y la oferta de empleo.

--- DATOS DEL CANDIDATO ---
Nombre: {profile.get('full_name', 'Candidato')}
Ubicación: {profile.get('location', 'Lanzarote, Canarias')}
Modalidad preferida: {profile.get('work_modality', '')}
Disponibilidad horaria: {profile.get('availability', '')}
Formación: {profile.get('studies', '')}
Habilidades declaradas: {profile.get('skills', '')}
Resumen de experiencia: {profile.get('experience_summary', '')}

--- TEXTO EXTRAÍDO DEL CURRÍCULUM ---
{profile.get('cv_text', 'No hay CV adjunto.')}

--- OFERTA DE EMPLEO ---
Puesto: {job_title}
Empresa: {company}
Ubicación de la oferta: {job_location}
Descripción y requisitos:
{job_description}

--- INSTRUCCIONES DE EVALUACIÓN ---
1. Evalúa de 0 a 100 la compatibilidad real teniendo en cuenta formación, experiencia práctica, idiomas (inglés B1), ubicación (Lanzarote o remoto) y disponibilidad horaria (tardes L-V y fines de semana completos).
2. Sé honesto y práctico: si la oferta exige jornada completa presencial fuera de Lanzarote o 3 años de experiencia senior, refléjalo en la puntuación y en el análisis.
3. Responde ÚNICAMENTE con un objeto JSON válido con esta estructura exacta:
{{
  "compatibility_score": 75,
  "summary": "Explicación clara en 3-4 frases sobre por qué encaja o no esta oferta con el perfil.",
  "strengths": ["Punto fuerte 1", "Punto fuerte 2"],
  "missing_skills": ["Requisito o habilidad que falta 1", "Requisito 2"],
  "application_tip": "Consejo breve y accionable para destacar en esta candidatura."
}}
"""

    raw_text = _call_gemini_with_retry(
        client=client,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            temperature=0.2
        )
    )

    return json.loads(raw_text)


def generate_cover_letter(
    job_title: str,
    company: str,
    job_location: str,
    job_description: str,
    profile: Dict[str, Any]
) -> str:
    """
    Genera una carta de presentación personalizada y directa usando Gemini,
    adaptada al idioma de la oferta y al perfil real del candidato.
    """
    if not GEMINI_API_KEY:
        raise ValueError("No se encontró GEMINI_API_KEY en el archivo .env.")

    client = genai.Client(api_key=GEMINI_API_KEY)

    prompt = f"""
Redacta una carta de presentación profesional, cercana y directa para postular a la siguiente oferta de empleo.

--- DATOS DEL CANDIDATO ---
Nombre: {profile.get('full_name', 'Ayoze')}
Ubicación: {profile.get('location', 'Lanzarote, Canarias')}
Disponibilidad: {profile.get('availability', '')}
Formación: {profile.get('studies', '')}
Habilidades: {profile.get('skills', '')}
Experiencia: {profile.get('experience_summary', '')}

--- CURRÍCULUM ---
{profile.get('cv_text', '')}

--- OFERTA ---
Puesto: {job_title}
Empresa: {company}
Ubicación: {job_location}
Descripción:
{job_description}

--- REGLAS DE REDACCIÓN ---
1. Si la oferta está redactada en inglés, escribe la carta en inglés natural y profesional. Si está en español, escríbela en español.
2. Extensión máxima: 3 párrafos cortos (entre 150 y 220 palabras). Nada de relleno ni frases genéricas exageradas.
3. Conecta directamente la experiencia real del candidato (soporte IT, sistemas, prácticas o logística según encaje con el puesto) con lo que pide la empresa.
4. No inventes experiencia ni tecnologías que no aparezcan en el perfil o el CV.
5. Devuelve únicamente el texto de la carta lista para copiar y enviar.
"""

    raw_text = _call_gemini_with_retry(
        client=client,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.4
        )
    )

    return raw_text.strip()