import csv
import io
import sys
from pathlib import Path
import streamlit as st


# Asegurar que la raíz del proyecto esté en sys.path para importar app.database
BASE_DIR = Path(__file__).resolve().parent.parent
if str(BASE_DIR) not in sys.path:
    sys.path.append(str(BASE_DIR))

from app.database import (
    init_db,
    get_profile,
    update_profile,
    save_job,
    update_job_analysis,
    create_application,
    log_search,
    get_recent_searches,
    get_dashboard_metrics,
    get_all_jobs,
    get_all_applications,
    update_application,
    delete_application_and_job
)

from app.cv_parser import save_and_extract_cv
from app.ai_analyzer import analyze_job_compatibility, generate_cover_letter
from app.search_engine import search_jobs
from config.settings import GEMINI_API_KEY, GEMINI_MODEL

# --------------------------------------------------
# CONFIGURATION & DATABASE INIT
# --------------------------------------------------

st.set_page_config(
    page_title="JobHunter AI",
    page_icon="J",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_db()

# --------------------------------------------------
# STATE INITIALIZATION
# --------------------------------------------------

if "navigation" not in st.session_state:
    st.session_state.navigation = "Dashboard"

if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = False

# --------------------------------------------------
# THEME PALETTE
# --------------------------------------------------

if st.session_state.dark_mode:
    THEME = {
        "bg": "#0F172A",           # Fondo principal slate muy oscuro
        "surface": "#1E293B",      # Tarjetas y sidebar
        "surface_alt": "#334155",  # Hover y badges
        "border": "#334155",       # Bordes sutiles
        "text": "#F8FAFC",         # Texto principal
        "text_muted": "#94A3B8",   # Subtítulos y captions
        "primary": "#3B82F6",      # Azul eléctrico adaptado a fondo oscuro
        "primary_hover": "#2563EB",
        "brand_bg": "#3B82F6",
        "input_bg": "#0F172A",
        "shadow": "0 1px 3px rgba(0, 0, 0, 0.3)"
    }
else:
    THEME = {
        "bg": "#F5F7FB",           # Fondo claro
        "surface": "#FFFFFF",      # Superficies blancas
        "surface_alt": "#F1F5F9",  # Hover y badges
        "border": "#E2E8F0",       # Bordes sutiles
        "text": "#172033",         # Texto azul muy oscuro
        "text_muted": "#64748B",   # Subtítulos y captions
        "primary": "#2563EB",      # Azul eléctrico
        "primary_hover": "#1D4ED8",
        "brand_bg": "#172D4F",
        "input_bg": "#FFFFFF",
        "shadow": "0 1px 3px rgba(15, 23, 42, 0.03)"
    }

# --------------------------------------------------
# CUSTOM CSS
# --------------------------------------------------

st.markdown(f"""
<style>

/* Global & Header */
.stApp {{
    background-color: {THEME["bg"]};
    color: {THEME["text"]};
}}

header[data-testid="stHeader"] {{
    background-color: {THEME["bg"]};
    border-bottom: 1px solid {THEME["border"]};
}}

.block-container {{
    padding: 2.2rem 3rem 3rem 3rem;
    max-width: 1500px;
}}

/* Sidebar */
[data-testid="stSidebar"] {{
    background-color: {THEME["surface"]};
    border-right: 1px solid {THEME["border"]};
}}

[data-testid="stSidebar"] > div:first-child {{
    padding-top: 1.5rem;
}}

[data-testid="stSidebar"] hr {{
    border-color: {THEME["border"]};
    margin: 1.2rem 0;
}}

/* Brand */
.brand {{
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 0 0 6px 0;
}}

.brand-mark {{
    width: 38px;
    height: 38px;
    background: {THEME["brand_bg"]};
    border-radius: 8px;
    display: flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
}}

.brand-name {{
    font-size: 19px;
    font-weight: 700;
    color: {THEME["text"]};
    letter-spacing: -0.4px;
}}

/* Navigation Radio & Toggles */
[data-testid="stRadio"] > div {{
    gap: 4px;
}}

[data-testid="stRadio"] label,
[data-testid="stWidgetLabel"] p {{
    font-size: 14px;
    font-weight: 500;
    color: {THEME["text"]} !important;
}}

[data-testid="stRadio"] label {{
    padding: 6px 10px;
    border-radius: 6px;
    transition: background-color 0.15s ease;
}}

[data-testid="stRadio"] label:hover {{
    background-color: {THEME["surface_alt"]};
}}

/* Headings & Paragraphs */
h1 {{
    font-size: 28px !important;
    font-weight: 700 !important;
    letter-spacing: -0.6px;
    color: {THEME["text"]} !important;
    margin-bottom: 0.2rem !important;
}}

h2, h3 {{
    color: {THEME["text"]} !important;
    font-weight: 600 !important;
    letter-spacing: -0.3px;
}}

p, span {{
    color: {THEME["text"]};
}}

/* Metrics */
[data-testid="stMetric"] {{
    background-color: {THEME["surface"]};
    border: 1px solid {THEME["border"]};
    border-radius: 10px;
    padding: 18px 20px;
    box-shadow: {THEME["shadow"]};
}}

[data-testid="stMetricLabel"] p {{
    color: {THEME["text_muted"]} !important;
    font-size: 13px !important;
    font-weight: 500 !important;
}}

[data-testid="stMetricValue"] div {{
    color: {THEME["text"]} !important;
    font-weight: 700 !important;
    font-size: 28px !important;
}}

/* Bordered Containers (Cards) */
[data-testid="stVerticalBlockBorderWrapper"] {{
    background-color: {THEME["surface"]};
    border: 1px solid {THEME["border"]} !important;
    border-radius: 10px !important;
    padding: 0.5rem;
    box-shadow: {THEME["shadow"]};
}}

/* Buttons */
.stButton > button,
.stFormSubmitButton > button {{
    border-radius: 8px;
    font-weight: 600;
    font-size: 14px;
    min-height: 42px;
    transition: all 0.15s ease;
}}

/* Secondary Buttons */
.stButton > button[kind="secondary"] {{
    background-color: {THEME["surface"]};
    color: {THEME["text"]};
    border: 1px solid {THEME["border"]};
}}

.stButton > button[kind="secondary"]:hover {{
    background-color: {THEME["surface_alt"]};
    border-color: {THEME["text_muted"]};
}}

/* Primary Buttons */
.stButton > button[kind="primary"],
.stFormSubmitButton > button {{
    background-color: {THEME["primary"]};
    color: #FFFFFF !important;
    border: 1px solid {THEME["primary"]};
}}

.stButton > button[kind="primary"] p,
.stFormSubmitButton > button p {{
    color: #FFFFFF !important;
}}

.stButton > button[kind="primary"]:hover,
.stFormSubmitButton > button:hover {{
    background-color: {THEME["primary_hover"]};
    border-color: {THEME["primary_hover"]};
}}

/* Inputs & Selectboxes */
.stTextInput input,
.stTextArea textarea {{
    background-color: {THEME["input_bg"]} !important;
    color: {THEME["text"]} !important;
    border-radius: 8px;
    border: 1px solid {THEME["border"]} !important;
}}

.stSelectbox [data-baseweb="select"] > div {{
    background-color: {THEME["input_bg"]} !important;
    color: {THEME["text"]} !important;
    border-radius: 8px;
    border-color: {THEME["border"]} !important;
}}

/* File Uploader */
[data-testid="stFileUploader"] section {{
    background-color: {THEME["input_bg"]} !important;
    border: 1px dashed {THEME["border"]} !important;
}}

/* Alerts (st.success, st.info, st.warning) */
[data-testid="stAlert"] {{
    background-color: {THEME["surface_alt"]} !important;
    border: 1px solid {THEME["border"]} !important;
    border-radius: 8px !important;
}}

/* Custom SaaS Notification Box */
.saas-alert {{
    background-color: {THEME["surface_alt"]};
    border: 1px solid {THEME["border"]};
    border-left: 4px solid {THEME["primary"]};
    color: {THEME["text"]};
    padding: 12px 16px;
    border-radius: 8px;
    font-size: 14px;
    font-weight: 500;
    margin-top: 12px;
}}

/* File Uploader Button & Text */
[data-testid="stFileUploader"] button {{
    background-color: {THEME["surface_alt"]} !important;
    color: {THEME["text"]} !important;
    border: 1px solid {THEME["border"]} !important;
}}

[data-testid="stFileUploader"] small {{
    color: {THEME["text_muted"]} !important;
}}

/* Dividers & Captions */
hr {{
    border-color: {THEME["border"]};
}}

[data-testid="stCaptionContainer"] p {{
    color: {THEME["text_muted"]} !important;
    font-size: 12px;
    font-weight: 500;
}}

/* Status Badge */
.status-badge {{
    display: inline-flex;
    align-items: center;
    gap: 8px;
    font-size: 13px;
    font-weight: 600;
    color: {THEME["text"]};
    background-color: {THEME["surface_alt"]};
    padding: 6px 10px;
    border-radius: 6px;
    margin-top: 4px;
}}

.status-dot {{
    width: 8px;
    height: 8px;
    background-color: #10B981;
    border-radius: 50%;
}}

/* Activity Row */
.activity-row {{
    padding: 10px 12px;
    border-bottom: 1px solid {THEME["border"]};
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 14px;
}}

.activity-row:last-child {{
    border-bottom: none;
}}

/* Hide Streamlit Footer & Menu */
#MainMenu {{
    visibility: hidden;
}}

footer {{
    visibility: hidden;
}}

</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# NAVIGATION
# --------------------------------------------------

PAGES = [
    "Dashboard",
    "Buscar ofertas",
    "Candidaturas",
    "Perfil profesional",
    "Análisis inteligente",
    "Configuración"
]


def show_alert(message: str, border_color: str = THEME["primary"]) -> None:
    st.markdown(
        f'<div class="saas-alert" style="border-left-color: {border_color};">{message}</div>',
        unsafe_allow_html=True
    )


# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

with st.sidebar:

    st.markdown("""
    <div class="brand">
        <div class="brand-mark">
            <svg width="22" height="22" viewBox="0 0 24 24"
                 fill="none" xmlns="http://www.w3.org/2000/svg">
                <circle cx="12" cy="12" r="8.5"
                        stroke="white" stroke-width="1.75"/>
                <circle cx="12" cy="12" r="4.5"
                        stroke="white" stroke-width="1.75"/>
                <circle cx="12" cy="12" r="1.5" fill="white"/>
            </svg>
        </div>
        <div class="brand-name">JobHunter AI</div>
    </div>
    """, unsafe_allow_html=True)

    st.caption("GESTIÓN PERSONAL DE EMPLEO")

    st.divider()

    st.caption("ESPACIO DE TRABAJO")

    st.radio(
        "Navegación",
        PAGES,
        key="navigation",
        label_visibility="collapsed"
    )

    st.divider()

    st.caption("APARIENCIA")
    st.toggle("Modo oscuro", key="dark_mode")

    st.divider()

    st.caption("ESTADO DEL SISTEMA")

    st.markdown("""
    <div class="status-badge">
        <span class="status-dot"></span>
        SQLite conectado
    </div>
    """, unsafe_allow_html=True)
    st.caption("Versión 0.4.0")


# --------------------------------------------------
# DASHBOARD
# --------------------------------------------------

if st.session_state.navigation == "Dashboard":

    st.title("Dashboard")
    st.caption("Resumen general de tu actividad y oportunidades laborales.")

    st.write("")

    metrics = get_dashboard_metrics()
    col1, col2, col3 = st.columns(3)

    col1.metric("Ofertas encontradas", str(metrics["total_jobs"]))
    col2.metric("Candidaturas enviadas", str(metrics["sent_apps"]))
    col3.metric("Compatibilidad media", metrics["avg_score"])

    st.write("")

    left, right = st.columns([1.6, 1])

    with left:
        with st.container(border=True):
            st.subheader("Actividad reciente")
            st.caption("Últimos movimientos de tu búsqueda.")

            st.write("")
            recent_searches = get_recent_searches(limit=5)

            if not recent_searches:
                st.info(
                    "Todavía no hay actividad registrada. "
                    "Cuando empieces a buscar ofertas, aparecerán aquí."
                )
            else:
                for item in recent_searches:
                    st.markdown(f"""
                    <div class="activity-row">
                        <div>
                            <strong>Búsqueda:</strong> {item['keyword']}
                            <span style="color: {THEME['text_muted']};">({item['location']})</span>
                        </div>
                        <div style="color: {THEME['text_muted']}; font-size: 12px;">
                            {item['results_count']} resultados
                        </div>
                    </div>
                    """, unsafe_allow_html=True)

    with right:
        with st.container(border=True):
            st.subheader("Accesos rápidos")
            st.caption("Continúa con tu búsqueda.")

            st.write("")

            def _go_to(page_name: str) -> None:
                st.session_state.navigation = page_name

            st.button(
                "Buscar ofertas",
                type="primary",
                use_container_width=True,
                on_click=_go_to,
                args=("Buscar ofertas",)
            )

            st.button(
                "Ver candidaturas",
                type="secondary",
                use_container_width=True,
                on_click=_go_to,
                args=("Candidaturas",)
            )

# --------------------------------------------------
# JOB SEARCH
# --------------------------------------------------

elif st.session_state.navigation == "Buscar ofertas":

    st.title("Buscar ofertas")
    st.caption("Localiza oportunidades reales filtradas por puesto, ubicación y modalidad.")

    st.write("")

    if "search_results" not in st.session_state:
        st.session_state.search_results = []

    with st.container(border=True):
        with st.form("job_search_form"):
            col1, col2, col3 = st.columns([2, 1.5, 1])
            with col1:
                query = st.text_input(
                    "Puesto o palabras clave (opcional)",
                    value="",
                    placeholder="Déjalo vacío para ver todas las ofertas, o escribe ej. Dependiente..."
                )
            with col2:
                search_location = st.text_input(
                    "Ubicación",
                    value="Lanzarote",
                    placeholder="Ej. Lanzarote, Arrecife, España..."
                )
            with col3:
                search_modality = st.selectbox(
                    "Modalidad",
                    ["Cualquiera", "Remoto", "Híbrido", "Presencial"]
                )

            submitted = st.form_submit_button("Buscar ofertas ahora", use_container_width=True)

        if submitted:
            if not query.strip() and not search_location.strip():
                st.warning("Introduce al menos una ubicación o un puesto para buscar.")
            else:
                with st.spinner("Buscando ofertas en fuentes públicas..."):
                    results = search_jobs(
                        query=query.strip(),
                        location=search_location.strip(),
                        modality=search_modality,
                        max_results=25
                    )
                    st.session_state.search_results = results
                    log_search(
                        keyword=query.strip() or "Todas las ofertas",
                        location=search_location.strip() or "Cualquiera",
                        experience_filter="",
                        schedule_filter=search_modality,
                        results_count=len(results)
                    )

    if st.session_state.search_results:
        st.write(f"**{len(st.session_state.search_results)} ofertas encontradas:**")
        profile = get_profile()

        for idx, job in enumerate(st.session_state.search_results):
            with st.container(border=True):
                c1, c2 = st.columns([3, 1])
                with c1:
                    st.subheader(job["title"])
                    st.caption(f"{job['company']} · {job['location']} · Fuente: {job['source']}")
                with c2:
                    if job.get("url"):
                        st.link_button("Ver oferta original", job["url"], use_container_width=True)

                with st.expander("Ver descripción"):
                    st.write(job.get("description", "Sin descripción disponible."))

                b1, b2 = st.columns(2)
                with b1:
                    if st.button("Guardar en mi lista", key=f"save_job_{idx}", use_container_width=True):
                        job_id = save_job(job)
                        create_application(job_id=job_id, status="Pendiente de revisar")
                        st.success("Oferta guardada en SQLite y añadida a Candidaturas.")

                with b2:
                    if st.button("Analizar con Gemini y guardar", key=f"ai_job_{idx}", use_container_width=True):
                        with st.spinner("Evaluando compatibilidad con Gemini..."):
                            try:
                                job_id = save_job(job)
                                analysis = analyze_job_compatibility(
                                    job_title=job["title"],
                                    company=job["company"],
                                    job_location=job["location"],
                                    job_description=job["description"],
                                    profile=profile
                                )
                                update_job_analysis(
                                    job_id=job_id,
                                    compatibility_score=analysis.get("compatibility_score", 0),
                                    ai_analysis=analysis.get("summary", ""),
                                    missing_skills=", ".join(analysis.get("missing_skills", []))
                                )
                                create_application(job_id=job_id, status="Pendiente de revisar")
                                st.success(
                                    f"Compatibilidad: {analysis.get('compatibility_score', 0)}% — "
                                    f"{analysis.get('summary', '')}"
                                )
                            except Exception as e:
                                st.error(f"Error al analizar con Gemini: {e}")


# --------------------------------------------------
# APPLICATIONS
# --------------------------------------------------

elif st.session_state.navigation == "Candidaturas":

    st.title("Candidaturas")
    st.caption("Gestiona el estado de tus ofertas guardadas y genera cartas de presentación con IA.")

    st.write("")

    applications = get_all_applications()
    profile = get_profile()

    if not applications:
        with st.container(border=True):
            st.subheader("Tus candidaturas")
            st.info(
                "Todavía no hay candidaturas registradas. "
                "Ve a 'Buscar ofertas' y guarda o analiza alguna oferta para gestionarla aquí."
            )
    else:
        status_options = [
            "Pendiente de revisar",
            "Preparando candidatura",
            "Enviada",
            "Entrevista",
            "Descartada"
        ]

        filter_status = st.selectbox(
            "Filtrar por estado",
            ["Todas"] + status_options
        )

        filtered_apps = (
            applications
            if filter_status == "Todas"
            else [a for a in applications if a["status"] == filter_status]
        )

        st.write(f"**Mostrando {len(filtered_apps)} candidatura(s):**")

        for app_item in filtered_apps:
            app_id = app_item["app_id"]
            job_id = app_item["job_id"]
            score = app_item.get("compatibility_score")
            score_badge = f" · Compatibilidad: {score}%" if score is not None else ""

            with st.container(border=True):
                top_l, top_r = st.columns([3, 1])
                with top_l:
                    st.subheader(app_item["title"])
                    st.caption(
                        f"{app_item['company']} · {app_item['location']} · "
                        f"Estado: {app_item['status']}{score_badge}"
                    )
                with top_r:
                    if app_item.get("url"):
                        st.link_button("Abrir oferta", app_item["url"], use_container_width=True)

                if app_item.get("ai_analysis"):
                    st.info(f"**Análisis IA:** {app_item['ai_analysis']}")

                c_status, c_notes = st.columns([1, 2])
                with c_status:
                    current_idx = (
                        status_options.index(app_item["status"])
                        if app_item["status"] in status_options
                        else 0
                    )
                    new_status = st.selectbox(
                        "Estado",
                        status_options,
                        index=current_idx,
                        key=f"status_{app_id}"
                    )
                with c_notes:
                    new_notes = st.text_input(
                        "Notas personales",
                        value=app_item.get("notes") or "",
                        placeholder="Ej. Enviado CV por web, contactar el viernes...",
                        key=f"notes_{app_id}"
                    )

                cover_letter_text = st.text_area(
                    "Carta de presentación",
                    value=app_item.get("cover_letter") or "",
                    height=160,
                    placeholder="Pulsa 'Generar carta con Gemini' para redactar una carta adaptada a esta oferta...",
                    key=f"cover_{app_id}"
                )

                btn1, btn2, btn3 = st.columns(3)
                with btn1:
                    if st.button("Generar carta con Gemini", key=f"gen_cl_{app_id}", use_container_width=True):
                        with st.spinner("Redactando carta personalizada con Gemini..."):
                            try:
                                generated = generate_cover_letter(
                                    job_title=app_item["title"],
                                    company=app_item["company"],
                                    job_location=app_item["location"],
                                    job_description=app_item.get("description", ""),
                                    profile=profile
                                )
                                update_application(
                                    app_id=app_id,
                                    status=new_status,
                                    cover_letter=generated,
                                    notes=new_notes
                                )
                                st.success("Carta generada y guardada.")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Error al generar carta: {e}")

                with btn2:
                    if st.button("Guardar cambios", type="primary", key=f"save_app_{app_id}", use_container_width=True):
                        update_application(
                            app_id=app_id,
                            status=new_status,
                            cover_letter=cover_letter_text,
                            notes=new_notes
                        )
                        st.success("Candidatura actualizada en SQLite.")
                        st.rerun()

                with btn3:
                    if st.button("Eliminar oferta", key=f"del_app_{app_id}", use_container_width=True):
                        delete_application_and_job(job_id)
                        st.warning("Oferta eliminada.")
                        st.rerun()


# --------------------------------------------------
# PROFILE
# --------------------------------------------------

elif st.session_state.navigation == "Perfil profesional":

    st.title("Perfil profesional")
    st.caption("Administra tu información y experiencia laboral.")

    st.write("")

    profile = get_profile()

    with st.container(border=True):

        st.subheader("Información personal")

        col1, col2 = st.columns(2)
        with col1:
            name = st.text_input(
                "Nombre completo",
                value=profile.get("full_name", "")
            )
            location = st.text_input(
                "Ubicación principal",
                value=profile.get("location", "Lanzarote, Canarias")
            )
        with col2:
            email = st.text_input(
                "Correo electrónico",
                value=profile.get("email", "")
            )
            work_modality = st.text_input(
                "Modalidad preferida",
                value=profile.get("work_modality", "Presencial en Lanzarote o Remoto en España")
            )

        availability = st.text_input(
            "Disponibilidad horaria",
            value=profile.get("availability", "Lunes a viernes: tardes | Fines de semana: completa")
        )

        st.subheader("Perfil profesional")

        studies = st.text_input(
            "Formación académica",
            value=profile.get("studies", "CFGS Administración de Sistemas Informáticos en Red")
        )

        skills = st.text_area(
            "Habilidades",
            value=profile.get("skills", ""),
            placeholder="Linux, redes, Windows Server, soporte técnico..."
        )

        experience_summary = st.text_area(
            "Resumen de experiencia (prácticas y otros sectores)",
            value=profile.get("experience_summary", ""),
            placeholder="Prácticas en departamento de informática de hotel, almacén y clasificación de mercancía..."
        )

        cv = st.file_uploader(
            "Subir currículum (PDF)",
            type=["pdf"]
        )

        if profile.get("cv_filename"):
            st.caption(f"Currículum guardado actualmente: {profile['cv_filename']}")

        if st.button("Guardar perfil", type="primary"):
            cv_filename = None
            cv_text = None

            if cv is not None:
                cv_filename, cv_text = save_and_extract_cv(cv)

            update_profile(
                full_name=name.strip(),
                email=email.strip(),
                location=location.strip(),
                studies=studies.strip(),
                skills=skills.strip(),
                experience_summary=experience_summary.strip(),
                availability=availability.strip(),
                work_modality=work_modality.strip(),
                cv_filename=cv_filename,
                cv_text=cv_text
            )
            st.success("Perfil y currículum guardados correctamente en SQLite.")
            st.rerun()

        if profile.get("cv_text"):
            with st.expander("Ver texto extraído del currículum"):
                st.text(profile["cv_text"])


# --------------------------------------------------
# AI ANALYSIS
# --------------------------------------------------

elif st.session_state.navigation == "Análisis inteligente":

    st.title("Análisis inteligente")
    st.caption("Evalúa oportunidades laborales mediante inteligencia artificial.")

    st.write("")

    profile = get_profile()

    with st.container(border=True):
        st.subheader("Evaluar una oferta con Gemini")
        st.caption("Pega los datos de una oferta para analizar tu encaje real según tu perfil y CV.")

        with st.form("ai_analyze_form"):
            col1, col2 = st.columns(2)
            with col1:
                job_title = st.text_input(
                    "Puesto",
                    placeholder="Ej. Técnico de Soporte Informático Junior"
                )
                job_location = st.text_input(
                    "Ubicación",
                    value="Lanzarote"
                )
            with col2:
                company = st.text_input(
                    "Empresa",
                    placeholder="Ej. Grupo Hotelero / Empresa IT"
                )

            job_description = st.text_area(
                "Descripción y requisitos de la oferta",
                height=180,
                placeholder="Pega aquí el texto completo de la oferta de empleo..."
            )

            analyze_btn = st.form_submit_button(
                "Analizar compatibilidad con IA",
                use_container_width=True
            )

        if analyze_btn:
            if not job_title.strip() or not job_description.strip():
                st.warning("Introduce al menos el puesto y la descripción de la oferta.")
            else:
                with st.spinner("Analizando perfil, CV y requisitos con Gemini..."):
                    try:
                        analysis = analyze_job_compatibility(
                            job_title=job_title.strip(),
                            company=company.strip() or "Empresa no especificada",
                            job_location=job_location.strip(),
                            job_description=job_description.strip(),
                            profile=profile
                        )

                        st.divider()
                        st.metric(
                            "Puntuación de compatibilidad",
                            f"{analysis.get('compatibility_score', 0)}%"
                        )

                        st.write("**Diagnóstico general:**")
                        st.write(analysis.get("summary", ""))

                        col_s, col_m = st.columns(2)
                        with col_s:
                            st.write("**Puntos fuertes de tu perfil:**")
                            for item in analysis.get("strengths", []):
                                st.write(f"- {item}")

                        with col_m:
                            st.write("**Requisitos o habilidades que faltan:**")
                            for item in analysis.get("missing_skills", []):
                                st.write(f"- {item}")

                        if analysis.get("application_tip"):
                            st.info(f"**Consejo para tu candidatura:** {analysis['application_tip']}")

                    except Exception as e:
                        st.error(f"Error al conectar con Gemini: {e}")


# --------------------------------------------------
# SETTINGS
# --------------------------------------------------

elif st.session_state.navigation == "Configuración":

    st.title("Configuración")
    st.caption("Estado del sistema, seguridad y exportación de datos.")

    st.write("")

    with st.container(border=True):
        st.subheader("Conexión con Gemini API")

        if GEMINI_API_KEY:
            st.success(f"Clave API detectada en .env · Modelo activo: `{GEMINI_MODEL}`")
        else:
            st.warning("No se ha detectado GEMINI_API_KEY en el archivo .env.")

        st.caption(
            "Tu clave se lee exclusivamente desde variables de entorno locales (.env) "
            "y nunca se almacena en la base de datos ni se sube a Git."
        )

    st.write("")

    with st.container(border=True):
        st.subheader("Copia de seguridad y exportación")
        st.caption("Descarga tus candidaturas registradas en formato CSV para abrirlas en Excel o Calc.")

        apps_export = get_all_applications()
        if apps_export:
            output = io.StringIO()
            writer = csv.writer(output, delimiter=";")
            writer.writerow([
                "Puesto", "Empresa", "Ubicación", "Modalidad",
                "Estado", "Compatibilidad (%)", "Notas", "Enlace"
            ])
            for row in apps_export:
                writer.writerow([
                    row.get("title", ""),
                    row.get("company", ""),
                    row.get("location", ""),
                    row.get("modality", ""),
                    row.get("status", ""),
                    row.get("compatibility_score", ""),
                    row.get("notes", ""),
                    row.get("url", "")
                ])

            st.download_button(
                label="Descargar candidaturas (.csv)",
                data=output.getvalue().encode("utf-8-sig"),
                file_name="candidaturas_jobhunter.csv",
                mime="text/csv",
                type="primary"
            )
        else:
            st.info("Aún no tienes candidaturas guardadas para exportar.")