# JobHunter AI

Aplicación web local de gestión personal de empleo desarrollada en Python con **Streamlit**, **SQLite** y **Google Gemini API**.

## Funcionalidades principales
- **Perfil profesional y análisis de CV:** Extracción automática de texto desde currículum en PDF (`pypdf`) y persistencia en SQLite.
- **Buscador automático de ofertas:** Consulta de fuentes públicas de empleo en español e internacional (Jooble España RSS, Remotive, Jobicy y WeWorkRemotely RSS) con limpieza de HTML, equivalencias de términos y deduplicación por URL.
- **Evaluación inteligente con Gemini:** Puntuación de compatibilidad (0–100%), diagnóstico de puntos fuertes, detección de requisitos faltantes y consejos personalizados en formato JSON estructurado.
- **Seguimiento de candidaturas y cartas de presentación:** Gestión de estados, notas personales, exportación a CSV y redacción automática de cartas adaptadas al idioma de cada oferta.

## Instalación y ejecución local

1. Clonar el repositorio y crear el entorno virtual:
   ```bash
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt