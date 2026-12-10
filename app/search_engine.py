import html
import re
import warnings
from datetime import datetime, timedelta
from typing import Any, Dict, List
import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning
from config.settings import (
    ADZUNA_APP_ID,
    ADZUNA_APP_KEY,
    JOOBLE_API_KEY,
    RAPIDAPI_KEY,
)

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) JobHunterAI/1.0"
}

ES_TO_EN_KEYWORDS = {
    "dependiente": ["retail", "sales assistant", "customer service", "store"],
    "almacen": ["warehouse", "logistics", "inventory", "supply chain"],
    "almacén": ["warehouse", "logistics", "inventory", "supply chain"],
    "soporte": ["support", "helpdesk", "service desk", "it support"],
    "informatica": ["it", "sysadmin", "system administrator", "support", "software"],
    "informática": ["it", "sysadmin", "system administrator", "support", "software"],
    "sistemas": ["sysadmin", "system administrator", "infrastructure", "network"],
    "administrativo": ["administrative", "office assistant", "data entry", "operations"],
    "atencion al cliente": ["customer support", "customer service"],
    "atención al cliente": ["customer support", "customer service"],
}


def _clean_html(raw_html: str) -> str:
    """Elimina etiquetas HTML y limpia espacios extra de las descripciones."""
    if not raw_html:
        return ""
    text = BeautifulSoup(html.unescape(raw_html), "html.parser").get_text(separator=" ")
    return re.sub(r"\s+", " ", text).strip()


def _expand_keywords(query: str) -> List[str]:
    """Devuelve palabras clave originales y equivalentes en inglés si el término está en español."""
    q_lower = query.strip().lower()
    terms = [q_lower]
    terms.extend([w for w in q_lower.split() if len(w) > 2])

    for es_term, en_list in ES_TO_EN_KEYWORDS.items():
        if es_term in q_lower:
            terms.extend(en_list)

    seen = set()
    unique_terms = []
    for t in terms:
        if t not in seen:
            seen.add(t)
            unique_terms.append(t)
    return unique_terms


def _matches_query(job: Dict[str, Any], keywords: List[str]) -> bool:
    """
    Exige que el TÍTULO contenga alguna palabra clave relevante,
    o que la descripción contenga la frase exacta buscada por el usuario.
    """
    if not keywords:
        return True
    title_lower = job.get("title", "").lower()
    desc_lower = job.get("description", "").lower()
    exact_phrase = keywords[0]

    if exact_phrase in title_lower or exact_phrase in desc_lower:
        return True

    return any(kw in title_lower for kw in keywords[1:])


def _detect_modality(title: str, desc: str) -> str:
    text = f"{title} {desc}".lower()
    if any(w in text for w in ("remoto", "teletrabajo", "remote")):
        return "Remoto"
    if any(w in text for w in ("híbrido", "hibrido", "hybrid")):
        return "Híbrido"
    return "Presencial"


# --------------------------------------------------
# FUENTES LOCALES / ESPAÑA (CON CLAVE EN .ENV)
# --------------------------------------------------

def _search_adzuna(query: str, location: str, limit: int = 12) -> List[Dict[str, Any]]:
    """Busca ofertas locales en España mediante la API oficial de Adzuna."""
    if not ADZUNA_APP_ID or not ADZUNA_APP_KEY:
        return []

    url = "https://api.adzuna.com/v1/api/jobs/es/search/1"
    params = {
        "app_id": ADZUNA_APP_ID,
        "app_key": ADZUNA_APP_KEY,
        "results_per_page": limit,
        "what": query,
        "where": location or "España",
        "content-type": "application/json",
    }
    results: List[Dict[str, Any]] = []

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        for item in resp.json().get("results", []):
            title = item.get("title", "Sin título").strip()
            desc = _clean_html(item.get("description", ""))[:2500]
            results.append({
                "title": title,
                "company": item.get("company", {}).get("display_name", "Empresa no especificada").strip(),
                "location": item.get("location", {}).get("display_name", location or "España").strip(),
                "modality": _detect_modality(title, desc),
                "source": "Adzuna España",
                "url": item.get("redirect_url", "").strip(),
                "description": desc,
            })
    except Exception as e:
        print(f"[ERROR Adzuna]: {e}")

    return results


def _search_jooble_api(query: str, location: str, limit: int = 12) -> List[Dict[str, Any]]:
    """Busca ofertas recientes en España mediante la API REST oficial de Jooble."""
    if not JOOBLE_API_KEY:
        return []

    url = f"https://es.jooble.org/api/{JOOBLE_API_KEY}"
    payload = {
        "keywords": query,
        "location": location or "Lanzarote",
        "page": 1,
        "searchMode": 1,  # Prioriza ofertas más recientes
    }
    results: List[Dict[str, Any]] = []
    cutoff_date = datetime.utcnow() - timedelta(days=15)

    try:
        resp = requests.post(url, json=payload, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        for item in resp.json().get("jobs", []):
            company = (item.get("company") or "").strip()
            # Evitar agregadores que suelen pedir registro de pago o tener enlaces caducados
            if company.lower() in ("jobleads", "jobrapido", "neuvoo", "talent.com"):
                continue

            # Filtrar ofertas con más de 15 días de antigüedad
            updated_raw = item.get("updated", "")
            if updated_raw:
                try:
                    updated_dt = datetime.fromisoformat(updated_raw[:19])
                    if updated_dt < cutoff_date:
                        continue
                except ValueError:
                    pass

            title = _clean_html(item.get("title", "Sin título"))
            desc = _clean_html(item.get("snippet", ""))[:2500]
            results.append({
                "title": title,
                "company": company or "Empresa no especificada",
                "location": item.get("location", location or "España").strip(),
                "modality": _detect_modality(title, desc),
                "source": "Jooble España API",
                "url": item.get("link", "").strip(),
                "description": desc,
            })

            if len(results) >= limit:
                break
    except Exception as e:
        print(f"[ERROR Jooble]: {e}")

    return results


def _search_jsearch_rapidapi(query: str, location: str, limit: int = 12) -> List[Dict[str, Any]]:
    """Busca ofertas de Google Jobs (LinkedIn, Indeed, etc.) vía JSearch en RapidAPI."""
    if not RAPIDAPI_KEY:
        return []

    url = "https://jsearch.p.rapidapi.com/search"
    search_phrase = f"{query} en {location}" if location else f"{query} España"
    params = {
        "query": search_phrase,
        "page": "1",
        "num_pages": "1",
        "country": "es",
        "language": "es",
    }
    headers = {
        **HEADERS,
        "X-RapidAPI-Key": RAPIDAPI_KEY,
        "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
    }
    results: List[Dict[str, Any]] = []

    try:
        resp = requests.get(url, params=params, headers=headers, timeout=12)
        resp.raise_for_status()
        for item in resp.json().get("data", [])[:limit]:
            title = item.get("job_title", "Sin título").strip()
            desc = _clean_html(item.get("job_description", ""))[:2500]
            city = item.get("job_city") or ""
            country = item.get("job_country") or "España"
            job_loc = f"{city}, {country}".strip(", ") if city else (location or country)
            is_remote = item.get("job_is_remote", False)

            results.append({
                "title": title,
                "company": item.get("employer_name", "Empresa no especificada").strip(),
                "location": job_loc,
                "modality": "Remoto" if is_remote else _detect_modality(title, desc),
                "source": "Google Jobs (JSearch)",
                "url": item.get("job_apply_link", "").strip(),
                "description": desc,
            })
    except Exception as e:
        print(f"[ERROR JSearch]: {e}")

    return results


# --------------------------------------------------
# FUENTES REMOTAS PÚBLICAS (SIN CLAVE)
# --------------------------------------------------

def _search_remotive(query: str, limit: int = 12) -> List[Dict[str, Any]]:
    """Busca ofertas remotas en la API pública gratuita de Remotive."""
    url = "https://remotive.com/api/remote-jobs"
    params = {"search": query, "limit": limit}
    results: List[Dict[str, Any]] = []

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        for item in resp.json().get("jobs", [])[:limit]:
            results.append({
                "title": item.get("title", "Sin título").strip(),
                "company": item.get("company_name", "Empresa no especificada").strip(),
                "location": item.get("candidate_required_location", "Remoto").strip(),
                "modality": "Remoto",
                "source": "Remotive",
                "url": item.get("url", "").strip(),
                "description": _clean_html(item.get("description", ""))[:2500],
            })
    except Exception:
        pass

    return results


def _search_jobicy(query: str, limit: int = 12) -> List[Dict[str, Any]]:
    """Busca ofertas remotas en la API pública gratuita de Jobicy."""
    url = "https://jobicy.com/api/v2/remote-jobs"
    params = {"count": limit, "tag": query}
    results: List[Dict[str, Any]] = []

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        for item in resp.json().get("jobs", [])[:limit]:
            results.append({
                "title": html.unescape(item.get("jobTitle", "Sin título")).strip(),
                "company": html.unescape(item.get("companyName", "Empresa no especificada")).strip(),
                "location": item.get("jobGeo", "Remoto").strip(),
                "modality": "Remoto",
                "source": "Jobicy",
                "url": item.get("url", "").strip(),
                "description": _clean_html(item.get("jobDescription", item.get("jobExcerpt", "")))[:2500],
            })
    except Exception:
        pass

    return results


def _search_weworkremotely_rss(keywords: List[str], limit: int = 12) -> List[Dict[str, Any]]:
    """Extrae ofertas desde RSS público y filtra por palabras clave."""
    rss_urls = [
        "https://weworkremotely.com/categories/remote-customer-support-jobs.rss",
        "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss",
    ]
    results: List[Dict[str, Any]] = []

    for rss_url in rss_urls:
        try:
            resp = requests.get(rss_url, headers=HEADERS, timeout=10)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.content, "html.parser")

            for item in soup.find_all("item"):
                title_raw = item.title.get_text(strip=True) if item.title else ""
                desc_raw = item.description.get_text(strip=True) if item.description else ""
                link_tag = item.find("link")
                link = link_tag.next_sibling.strip() if link_tag and link_tag.next_sibling else ""
                if not link and link_tag:
                    link = link_tag.get_text(strip=True)

                if ":" in title_raw:
                    company, title = [part.strip() for part in title_raw.split(":", 1)]
                else:
                    company, title = "Empresa remota", title_raw

                job_obj = {
                    "title": title,
                    "company": company,
                    "location": "Remoto (Internacional)",
                    "modality": "Remoto",
                    "source": "WeWorkRemotely RSS",
                    "url": link,
                    "description": _clean_html(desc_raw)[:2500],
                }

                if _matches_query(job_obj, keywords):
                    results.append(job_obj)

                if len(results) >= limit:
                    return results
        except Exception:
            continue

    return results


# --------------------------------------------------
# ORQUESTADOR DE BÚSQUEDA
# --------------------------------------------------

def search_jobs(
    query: str,
    location: str = "",
    modality: str = "Cualquiera",
    max_results: int = 15
) -> List[Dict[str, Any]]:
    """
    Consulta todas las fuentes configuradas (locales en España + remotas),
    elimina duplicados por URL y filtra por ubicación y modalidad.
    """
    keywords = _expand_keywords(query)
    api_query = keywords[1] if len(keywords) > 1 and any(k in query.lower() for k in ES_TO_EN_KEYWORDS) else query

    # 1. Fuentes locales / España
    adzuna_jobs = _search_adzuna(query, location, limit=max_results)
    jooble_jobs = _search_jooble_api(query, location, limit=max_results)
    jsearch_jobs = _search_jsearch_rapidapi(query, location, limit=max_results)

    print(f"[DEBUG] Adzuna: {len(adzuna_jobs)} | Jooble: {len(jooble_jobs)} | JSearch: {len(jsearch_jobs)}")

    # 2. Fuentes remotas internacionales
    remotive_jobs = _search_remotive(api_query, limit=max_results)
    jobicy_jobs = _search_jobicy(api_query, limit=max_results)
    wwr_jobs = _search_weworkremotely_rss(keywords, limit=max_results)

    local_sources = {"Adzuna España", "Jooble España API", "Google Jobs (JSearch)"}
    raw_results = adzuna_jobs + jooble_jobs + jsearch_jobs + remotive_jobs + jobicy_jobs + wwr_jobs

    seen_urls = set()
    unique_jobs: List[Dict[str, Any]] = []
    loc_filter = location.strip().lower()

    for job in raw_results:
        url = job.get("url", "")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)

        is_local_api = job.get("source") in local_sources

        # En fuentes remotas genéricas exigimos coincidencia estricta de palabra clave
        if not is_local_api and not _matches_query(job, keywords):
            continue

        # Filtrar por modalidad
        if modality != "Cualquiera" and job.get("modality", "").lower() != modality.lower():
            continue

        # Filtrar por ubicación solo en fuentes remotas (las APIs locales ya buscaron en 'location')
        if not is_local_api:
            job_loc = job.get("location", "").lower()
            if loc_filter in ("españa", "spain"):
                if not any(tag in job_loc for tag in ("spain", "españa", "europe", "emea", "anywhere", "worldwide")):
                    continue
            elif loc_filter in ("remoto", "remote"):
                if job.get("modality", "").lower() != "remoto":
                    continue
            elif loc_filter and loc_filter != "cualquiera":
                if loc_filter not in job_loc:
                    continue

        unique_jobs.append(job)
        if len(unique_jobs) >= max_results:
            break

    return unique_jobs