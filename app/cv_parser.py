from typing import Tuple
from pypdf import PdfReader
from config.settings import DATA_DIR


def save_and_extract_cv(uploaded_file) -> Tuple[str, str]:
    """Guarda el PDF en data/ y extrae su texto completo."""
    if uploaded_file is None:
        return "", ""

    filename = uploaded_file.name
    file_path = DATA_DIR / filename

    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())

    extracted_text = ""
    if filename.lower().endswith(".pdf"):
        reader = PdfReader(file_path)
        pages = [page.extract_text().strip() for page in reader.pages if page.extract_text()]
        extracted_text = "\n\n".join(pages)

    return filename, extracted_text.strip()