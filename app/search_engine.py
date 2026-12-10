import html
import re
import warnings
from typing import Any, Dict, List
import requests
from bs4 import BeautifulSoup, XMLParsedAsHTMLWarning

warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) JobHunterAI/1.0"
}

# Equivalencias básicas español -> inglés para ampliar búsquedas en portales internacionales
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


def _search_remotive(query: str, limit: int = 12) -> List[Dict[str, Any]]:
    """Busca ofertas remotas en la API pública gratuita de Remotive."""
    url = "https://remotive.com/api/remote-jobs"
    params = {"search": query, "limit": limit}
    results: List[Dict[str, Any]] = []

    try:
        resp = requests.get(url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        jobs = resp.json().get("jobs", [])

        for item in jobs[:limit]:
            results.append({
                "title": item.get("title", "Sin título").strip(),
                "company": item.get("company_name", "Empresa no especificada").strip(),
                "location": item.get("candidate_required_location", "Remoto").strip(),
                "modality": "Remoto",
                "source": "Remotive",
                "url": item.get("url", "").strip(),
                "description": _clean_html(item.get("description", ""))[:2500]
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
        jobs = resp.json().get("jobs", [])

        for item in jobs[:limit]:
            results.append({
                "title": html.unescape(item.get("jobTitle", "Sin título")).strip(),
                "company": html.unescape(item.get("companyName", "Empresa no especificada")).strip(),
                "location": item.get("jobGeo", "Remoto").strip(),
                "modality": "Remoto",
                "source": "Jobicy",
                "url": item.get("url", "").strip(),
                "description": _clean_html(item.get("jobDescription", item.get("jobExcerpt", "")))[:2500]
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
                    "description": _clean_html(desc_raw)[:2500]
                }

                if _matches_query(job_obj, keywords):
                    results.append(job_obj)

                if len(results) >= limit:
                    return results
        except Exception:
            continue

    return results


def _search_spain_rss(query: str, location: str, limit: int = 12) -> List[Dict[str, Any]]:
    """Busca ofertas en español (presenciales y remotas) mediante feed RSS público."""
    rss_url = "https://es.jooble.org/rss"
    params = {"q": query, "l": location or "Lanzarote"}
    results: List[Dict[str, Any]] = []

    try:
        resp = requests.get(rss_url, params=params, headers=HEADERS, timeout=10)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.content, "html.parser")

        for item in soup.find_all("item")[:limit]:
            title = item.title.get_text(strip=True) if item.title else "Sin título"
            desc = item.description.get_text(strip=True) if item.description else ""
            link_tag = item.find("link")
            link = link_tag.next_sibling.strip() if link_tag and link_tag.next_sibling else ""
            if not link and link_tag:
                link = link_tag.get_text(strip=True)

            is_remote = "remoto" in f"{title} {desc}".lower() or "teletrabajo" in f"{title} {desc}".lower()

            results.append({
                "title": title,
                "company": "Oferta local / portal España",
                "location": location.strip() or "España",
                "modality": "Remoto" if is_remote else "Presencial",
                "source": "Jooble España RSS",
                "url": link,
                "description": _clean_html(desc)[:2500]
            })
    except Exception:
        pass

    return results


def search_jobs(
    query: str,
    location: str = "",
    modality: str = "Cualquiera",
    max_results: int = 15
) -> List[Dict[str, Any]]:
    """
    Ejecuta la búsqueda en fuentes en español e internacionales, valida relevancia
    por palabra clave, elimina duplicados por URL y filtra por ubicación y modalidad.
    """
    keywords = _expand_keywords(query)
    api_query = keywords[1] if len(keywords) > 1 and any(k in query.lower() for k in ES_TO_EN_KEYWORDS) else query

    raw_results: List[Dict[str, Any]] = []
    raw_results.extend(_search_spain_rss(query, location, limit=max_results))
    raw_results.extend(_search_remotive(api_query, limit=max_results))
    raw_results.extend(_search_jobicy(api_query, limit=max_results))
    raw_results.extend(_search_weworkremotely_rss(keywords, limit=max_results))

    seen_urls = set()
    unique_jobs: List[Dict[str, Any]] = []
    loc_filter = location.strip().lower()

    for job in raw_results:
        url = job.get("url", "")
        if not url or url in seen_urls:
            continue
        seen_urls.add(url)

        # 1. Validar que la oferta realmente coincide con lo buscado
        if not _matches_query(job, keywords):
            continue

        # 2. Filtrar por modalidad
        if modality != "Cualquiera" and job.get("modality", "").lower() != modality.lower():
            continue

        # 3. Filtrar por ubicación
        job_loc = job.get("location", "").lower()
        if loc_filter in ("españa", "spain"):
            if not any(tag in job_loc for tag in ("spain", "españa", "europe", "emea", "anywhere", "worldwide", "lanzarote", "canarias")):
                continue
        elif loc_filter in ("remoto", "remote"):
            if job.get("modality", "").lower() != "remoto":
                continue
        elif loc_filter and loc_filter != "cualquiera":
            local_tags = [loc_filter]
            if loc_filter == "lanzarote":
                local_tags.extend(["arrecife", "san bartolomé", "tías", "teguise", "yaiza", "las palmas", "canarias"])
            if not any(tag in job_loc or tag in job.get("title", "").lower() for tag in local_tags):
                continue

        unique_jobs.append(job)
        if len(unique_jobs) >= max_results:
            break

    return unique_jobs