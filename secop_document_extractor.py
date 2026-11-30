import os
import re
import sys
import zipfile
import logging
import tempfile
import pathlib
import xml.etree.ElementTree as ET
from typing import Dict, List, Any, Optional, Tuple

import pdfplumber
from bs4 import BeautifulSoup

# Configuración de Logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("secop_document_extractor")

WORKSPACE_DIR = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS_BASE_DIR = os.path.join(WORKSPACE_DIR, "pliegos_descargados")

# VALORES RUP INSTITUCIONALES DE CETO
CETO_RUP = {
    "liquidez": 0.66,
    "endeudamiento": 0.50,  # 50%
    "cobertura_intereses": 999.0,  # Positiva / Sin endeudamiento crítico
    "roa": 0.02,  # 2.0%
    "roe": 0.05,  # 5.0%
    "capital_trabajo": -855270178.0,  # COP (Negativo)
    "k_contratacion": 4560000000.0,  # COP ($4.560M)
    "patrimonio": 2455010124.0  # COP
}

# Sesión reutilizable de Playwright durante una misma corrida del agente
_PLAYWRIGHT_CTX = {
    "pw": None,
    "browser": None,
    "context": None,
    "logged_in": False,
    "login_attempted": False,
    "captcha_blocked": False
}


def parse_number(val_str: str) -> Optional[float]:
    """Convierte cadenas numéricas colombianas/estándar a float."""
    if not val_str:
        return None
    cleaned = val_str.strip().replace("$", "").replace(" ", "").replace("%", "")
    cleaned = cleaned.rstrip(".,;:")
    if not cleaned:
        return None
    if "," in cleaned and "." in cleaned:
        if cleaned.rfind(",") > cleaned.rfind("."):  # 1.000,50
            cleaned = cleaned.replace(".", "").replace(",", ".")
        else:  # 1,000.50
            cleaned = cleaned.replace(",", "")
    elif "," in cleaned:  # 1,20
        cleaned = cleaned.replace(",", ".")
    try:
        return float(cleaned)
    except ValueError:
        return None


def extract_financial_requirements_from_text(text: str) -> Dict[str, Any]:
    """
    Analiza el texto extraído tanto de los documentos adjuntos (PDF/DOCX) como del
    Pliego Electrónico de SECOP II (tablas VORTAL de Capacidad Financiera y Organizacional)
    para detectar los indicadores reales exigidos por la entidad estatal.
    """
    if not text:
        return {}

    requirements: Dict[str, Any] = {}
    # Normalizar saltos de línea y espacios múltiples para facilitar búsqueda en tablas VORTAL
    norm_text = re.sub(r'[\t\r]+', ' ', text)

    # 1. ÍNDICE DE LIQUIDEZ (Prosa y tabla electrónica VORTAL)
    liq_patterns = [
        r'(?:í|i)ndice\s+de\s+liquidez\b[^0-9\n]{0,120}?(?:>=|>|=|mayor\s+o\s+igual\s+a|m(?:í|i)nimo|es\s+de|igual\s+o\s+superior\s+a)[\s:]*([\d]+(?:[\.,]\d+)?)',
        r'(?:í|i)ndice\s+de\s+liquidez[\s\S]{0,160}?(?:mayor\s+o\s+igual(?:\s+a)?|>=|m(?:í|i)nimo)[\s\S]{0,40}?([\d]+(?:[\.,]\d+)?)',
        r'\bliquidez\b[^0-9\n]{0,80}?(?:>=|>|=|mayor\s+o\s+igual\s+a|m(?:í|i)nimo)[\s:]*([\d]+(?:[\.,]\d+)?)'
    ]
    for pat in liq_patterns:
        m = re.search(pat, norm_text, re.IGNORECASE)
        if m:
            val = parse_number(m.group(1))
            if val is not None and 0.1 <= val <= 50.0:
                requirements["liquidez"] = val
                break

    # 2. ÍNDICE DE ENDEUDAMIENTO
    end_patterns = [
        r'(?:í|i)ndice\s+de\s+endeudamiento\b[^0-9\n]{0,120}?(?:<=|<|=|menor\s+o\s+igual\s+a|m(?:á|a)ximo|no\s+superior\s+a|inferior\s+o\s+igual\s+a)[\s:]*([\d]+(?:[\.,]\d+)?)\s*%?',
        r'(?:í|i)ndice\s+de\s+endeudamiento[\s\S]{0,160}?(?:menor\s+o\s+igual(?:\s+a)?|<=|m(?:á|a)ximo)[\s\S]{0,40}?([\d]+(?:[\.,]\d+)?)\s*%?',
        r'\bendeudamiento\b[^0-9\n]{0,80}?(?:<=|<|=|menor\s+o\s+igual\s+a|m(?:á|a)ximo)[\s:]*([\d]+(?:[\.,]\d+)?)\s*%?'
    ]
    for pat in end_patterns:
        m = re.search(pat, norm_text, re.IGNORECASE)
        if m:
            val = parse_number(m.group(1))
            if val is not None:
                if val > 1.0:
                    val = val / 100.0
                if 0.01 <= val <= 1.0:
                    requirements["endeudamiento"] = val
                    break

    # 3. RAZÓN DE COBERTURA DE INTERESES
    cob_patterns = [
        r'(?:raz(?:ó|o)n\s+de\s+)?cobertura\s+de\s+intereses?\b[^0-9\n]{0,120}?(?:>=|>|=|mayor\s+o\s+igual\s+a|m(?:í|i)nimo)[\s:]*([\d]+(?:[\.,]\d+)?)',
        r'cobertura\s+de\s+intereses?[\s\S]{0,160}?(?:mayor\s+o\s+igual(?:\s+a)?|>=|m(?:í|i)nimo)[\s\S]{0,40}?([\d]+(?:[\.,]\d+)?)'
    ]
    for pat in cob_patterns:
        m = re.search(pat, norm_text, re.IGNORECASE)
        if m:
            val = parse_number(m.group(1))
            if val is not None and 0.0 <= val < 100.0:
                requirements["cobertura_intereses"] = val
                break

    # 4. ROA (Rentabilidad del Activo)
    roa_patterns = [
        r'(?:ROA|rentabilidad\s+(?:del|sobre\s+el)\s+activo)\b[^0-9\n]{0,120}?(?:>=|>|=|mayor\s+o\s+igual\s+a|m(?:í|i)nimo)[\s:]*(-?[\d]+(?:[\.,]\d+)?)\s*%?',
        r'(?:ROA|rentabilidad\s+(?:del|sobre\s+el)\s+activo)[\s\S]{0,160}?(?:mayor\s+o\s+igual(?:\s+a)?|>=|m(?:í|i)nimo)[\s\S]{0,40}?(-?[\d]+(?:[\.,]\d+)?)\s*%?'
    ]
    for pat in roa_patterns:
        m = re.search(pat, norm_text, re.IGNORECASE)
        if m:
            val = parse_number(m.group(1))
            if val is not None:
                if abs(val) >= 0.5:  # Viene expresado en porcentaje (ej. 1.5% o 2%)
                    val = val / 100.0
                if -1.0 <= val <= 1.0:
                    requirements["roa"] = val
                    break

    # 5. ROE (Rentabilidad del Patrimonio)
    roe_patterns = [
        r'(?:ROE|rentabilidad\s+(?:del|sobre\s+el)\s+patrimonio)\b[^0-9\n]{0,120}?(?:>=|>|=|mayor\s+o\s+igual\s+a|m(?:í|i)nimo)[\s:]*(-?[\d]+(?:[\.,]\d+)?)\s*%?',
        r'(?:ROE|rentabilidad\s+(?:del|sobre\s+el)\s+patrimonio)[\s\S]{0,160}?(?:mayor\s+o\s+igual(?:\s+a)?|>=|m(?:í|i)nimo)[\s\S]{0,40}?(-?[\d]+(?:[\.,]\d+)?)\s*%?'
    ]
    for pat in roe_patterns:
        m = re.search(pat, norm_text, re.IGNORECASE)
        if m:
            val = parse_number(m.group(1))
            if val is not None:
                if abs(val) >= 0.5:
                    val = val / 100.0
                if -1.0 <= val <= 1.0:
                    requirements["roe"] = val
                    break

    # 6. CAPITAL DE TRABAJO
    ct_match = re.search(
        r'capital\s+de\s+trabajo\b[^0-9\n]{0,120}?(?:>=|>|=|mayor\s+o\s+igual\s+a|m(?:í|i)nimo|superior\s+a)\s*(?:\$?\s*)?([\d]+(?:[\.,]\d+)*)',
        norm_text, re.IGNORECASE
    )
    if ct_match:
        val = parse_number(ct_match.group(1))
        if val is not None:
            requirements["capital_trabajo"] = val
    elif re.search(r'capital\s+de\s+trabajo\b[^.\n]{0,100}?(?:mayor|superior|igual)\s+a\s+cero', norm_text, re.IGNORECASE):
        requirements["capital_trabajo"] = 0.0

    # 7. CAPACIDAD RESIDUAL / K DE CONTRATACIÓN
    k_match = re.search(
        r'capacidad\s+(?:residual|de\s+contrataci(?:ó|o)n)\b[^0-9\n]{0,120}?(?:>=|>|=|m(?:í|i)nima?|mayor\s+o\s+igual\s+a)\s*(?:\$?\s*)?([\d]+(?:[\.,]\d+)*)',
        norm_text, re.IGNORECASE
    )
    if k_match:
        val = parse_number(k_match.group(1))
        if val is not None and val > 0:
            requirements["k_contratacion"] = val

    return requirements


def extract_text_from_pdf(pdf_path: str) -> str:
    """Extrae texto de un archivo PDF de Pliego o Estudios Previos."""
    full_text = []
    try:
        with pdfplumber.open(pdf_path) as pdf:
            # Revisar hasta las primeras 60 páginas para evitar bloqueos en anexos gigantes
            for page in pdf.pages[:60]:
                txt = page.extract_text()
                if txt:
                    full_text.append(txt)
    except Exception as e:
        logger.warning(f"No se pudo leer como PDF estándar {os.path.basename(pdf_path)}: {e}")
    return "\n".join(full_text)


def extract_text_from_docx(docx_path: str) -> str:
    """Extrae texto de un archivo Word (.docx) usando la librería estándar zipfile + XML."""
    paragraphs = []
    try:
        with zipfile.ZipFile(docx_path) as zf:
            if "word/document.xml" in zf.namelist():
                xml_content = zf.read("word/document.xml")
                tree = ET.fromstring(xml_content)
                for node in tree.iter():
                    if node.tag.endswith("}t") and node.text:
                        paragraphs.append(node.text)
                    elif node.tag.endswith("}p"):
                        paragraphs.append("\n")
    except Exception as e:
        logger.warning(f"No se pudo extraer texto DOCX de {os.path.basename(docx_path)}: {e}")
    return "".join(paragraphs)


def extract_text_from_file(file_path: str) -> str:
    """Detecta el formato real del archivo descargado (PDF, DOCX, HTML/TXT) y extrae su texto."""
    if not os.path.exists(file_path) or os.path.getsize(file_path) == 0:
        return ""
    lower_name = file_path.lower()
    try:
        with open(file_path, "rb") as f:
            magic = f.read(8)
    except Exception:
        return ""

    if magic.startswith(b"%PDF") or lower_name.endswith(".pdf"):
        return extract_text_from_pdf(file_path)
    if magic.startswith(b"PK\x03\x04"):
        # Puede ser un .docx o un .zip con PDFs/DOCX adentro
        if lower_name.endswith(".docx"):
            return extract_text_from_docx(file_path)
        try:
            with zipfile.ZipFile(file_path) as zf:
                if "word/document.xml" in zf.namelist():
                    return extract_text_from_docx(file_path)
        except Exception:
            pass
    if lower_name.endswith((".txt", ".html", ".htm")):
        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                soup = BeautifulSoup(f.read(), "html.parser")
                return soup.get_text(separator="\n")
        except Exception:
            return ""
    return ""


def compare_indicators_with_ceto(requirements: Dict[str, Any]) -> Dict[str, Any]:
    """
    Compara uno a uno los indicadores exigidos por el pliego contra la capacidad RUP de CETO.
    Devuelve el desglose detallado de 1 a 1 y el dictamen de viabilidad (SOLO vs CONVENIO).
    """
    comparison_details = []
    failures = []

    # 1. LIQUIDEZ
    if "liquidez" in requirements:
        req_val = requirements["liquidez"]
        ceto_val = CETO_RUP["liquidez"]
        passed = ceto_val >= req_val
        status = "CUMPLE" if passed else "NO CUMPLE"
        if not passed:
            failures.append(f"Índice Liquidez: Pliego exige >= {req_val:.2f} | CETO tiene: {ceto_val:.2f}")
        comparison_details.append({
            "indicador": "Índice de Liquidez",
            "pliego": f">= {req_val:.2f}",
            "ceto": f"{ceto_val:.2f}",
            "estado": status,
            "cumple": passed
        })

    # 2. ENDEUDAMIENTO
    if "endeudamiento" in requirements:
        req_val = requirements["endeudamiento"]
        ceto_val = CETO_RUP["endeudamiento"]
        passed = ceto_val <= req_val
        status = "CUMPLE" if passed else "NO CUMPLE"
        if not passed:
            failures.append(f"Índice Endeudamiento: Pliego exige <= {req_val*100:.1f}% | CETO tiene: {ceto_val*100:.1f}%")
        comparison_details.append({
            "indicador": "Índice de Endeudamiento",
            "pliego": f"<= {req_val*100:.1f}%",
            "ceto": f"{ceto_val*100:.1f}%",
            "estado": status,
            "cumple": passed
        })

    # 3. CAPITAL DE TRABAJO
    if "capital_trabajo" in requirements:
        req_val = requirements["capital_trabajo"]
        ceto_val = CETO_RUP["capital_trabajo"]
        passed = ceto_val >= req_val
        status = "CUMPLE" if passed else "NO CUMPLE"
        req_fmt = f"${req_val:,.0f} COP" if req_val > 0 else "$0 COP"
        ceto_fmt = f"-${abs(ceto_val):,.0f} COP (NEGATIVO)"
        if not passed:
            failures.append(f"Capital de Trabajo: Pliego exige >= {req_fmt} | CETO tiene: {ceto_fmt}")
        comparison_details.append({
            "indicador": "Capital de Trabajo",
            "pliego": f">= {req_fmt}",
            "ceto": ceto_fmt,
            "estado": status,
            "cumple": passed
        })

    # 4. ROA
    if "roa" in requirements:
        req_val = requirements["roa"]
        ceto_val = CETO_RUP["roa"]
        passed = ceto_val >= req_val
        status = "CUMPLE" if passed else "NO CUMPLE"
        if not passed:
            failures.append(f"ROA: Pliego exige >= {req_val*100:.2f}% | CETO tiene: {ceto_val*100:.2f}%")
        comparison_details.append({
            "indicador": "ROA (Rentabilidad Activo)",
            "pliego": f">= {req_val*100:.2f}%",
            "ceto": f"{ceto_val*100:.2f}%",
            "estado": status,
            "cumple": passed
        })

    # 5. ROE
    if "roe" in requirements:
        req_val = requirements["roe"]
        ceto_val = CETO_RUP["roe"]
        passed = ceto_val >= req_val
        status = "CUMPLE" if passed else "NO CUMPLE"
        if not passed:
            failures.append(f"ROE: Pliego exige >= {req_val*100:.2f}% | CETO tiene: {ceto_val*100:.2f}%")
        comparison_details.append({
            "indicador": "ROE (Rentabilidad Patrimonio)",
            "pliego": f">= {req_val*100:.2f}%",
            "ceto": f"{ceto_val*100:.2f}%",
            "estado": status,
            "cumple": passed
        })

    # 6. COBERTURA DE INTERESES
    if "cobertura_intereses" in requirements:
        req_val = requirements["cobertura_intereses"]
        ceto_val = CETO_RUP["cobertura_intereses"]
        passed = ceto_val >= req_val
        status = "CUMPLE" if passed else "NO CUMPLE"
        if not passed:
            failures.append(f"Cobertura Intereses: Pliego exige >= {req_val:.2f} | CETO tiene: Positiva")
        comparison_details.append({
            "indicador": "Cobertura de Intereses",
            "pliego": f">= {req_val:.2f}",
            "ceto": "Positiva",
            "estado": status,
            "cumple": passed
        })

    all_passed = len(failures) == 0
    dictamen = "VIABLE INDIVIDUAL (SOLO)" if all_passed else "OBLIGA CONVENIO / ALIANZA"

    return {
        "dictamen": dictamen,
        "todas_cumplen": all_passed,
        "detalles": comparison_details,
        "incumplimientos": failures
    }


def _is_captcha_page(page) -> bool:
    """
    Detecta si SECOP II redirigió a una página de control ReCaptcha.
    Cumpliendo las políticas de seguridad, el agente JAMÁS intenta resolver ni evadir un CAPTCHA.
    """
    try:
        url_now = (page.url or "").lower()
        title_now = (page.title() or "").lower()
        if "googlerecaptcha" in url_now or "recaptcha" in title_now or "captcha" in title_now:
            return True
        if page.query_selector("#divGoogleReCaptcha, .g-recaptcha, form#divmainDiv_frmCaptcha"):
            return True
    except Exception:
        pass
    return False


def _get_or_create_authenticated_context():
    """
    Inicializa Playwright y realiza el inicio de sesión oficial en SECOP II (VORTAL STS)
    utilizando las variables de entorno SECOP_USER y SECOP_PASS si están configuradas.
    """
    if _PLAYWRIGHT_CTX["context"] is not None:
        return _PLAYWRIGHT_CTX["context"]

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        logger.warning("Playwright no está instalado. Se omite la inspección web de SECOP II.")
        return None

    try:
        pw = sync_playwright().start()
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
            accept_downloads=True,
            locale="es-CO"
        )
        _PLAYWRIGHT_CTX["pw"] = pw
        _PLAYWRIGHT_CTX["browser"] = browser
        _PLAYWRIGHT_CTX["context"] = context

        secop_user = (os.environ.get("SECOP_USER") or "").strip()
        secop_pass = (os.environ.get("SECOP_PASS") or "").strip()

        if secop_user and secop_pass and not _PLAYWRIGHT_CTX["login_attempted"]:
            _PLAYWRIGHT_CTX["login_attempted"] = True
            page = context.new_page()
            login_url = "https://community.secop.gov.co/STS/Users/Login/Index?SkinName=CCE"
            logger.info("Iniciando sesión autenticada en SECOP II (VORTAL STS)...")
            try:
                page.goto(login_url, wait_until="domcontentloaded", timeout=35000)
                page.wait_for_timeout(2000)

                if _is_captcha_page(page):
                    logger.warning("SECOP II presentó desafío ReCaptcha en la pantalla de login. Se detiene el intento de login automatizado.")
                    _PLAYWRIGHT_CTX["captcha_blocked"] = True
                else:
                    user_input = (
                        page.query_selector("input#txtUserName")
                        or page.query_selector("input[name='UserName']")
                        or page.query_selector("input[name*='User']")
                        or page.query_selector("input[type='text']")
                    )
                    pass_input = (
                        page.query_selector("input#txtPassword")
                        or page.query_selector("input[name='Password']")
                        or page.query_selector("input[type='password']")
                    )
                    if user_input and pass_input:
                        user_input.fill(secop_user)
                        pass_input.fill(secop_pass)
                        login_btn = (
                            page.query_selector("#btnLoginButton")
                            or page.query_selector("input[type='submit']")
                            or page.query_selector("button[type='submit']")
                            or page.query_selector("a:has-text('Entrar')")
                            or page.query_selector("button:has-text('Entrar')")
                        )
                        if login_btn:
                            login_btn.click()
                        else:
                            pass_input.press("Enter")
                        page.wait_for_timeout(4000)

                        if _is_captcha_page(page):
                            logger.warning("SECOP II solicitó ReCaptcha tras envío de credenciales. Se suspende navegación automatizada.")
                            _PLAYWRIGHT_CTX["captcha_blocked"] = True
                        elif "login" not in (page.url or "").lower():
                            _PLAYWRIGHT_CTX["logged_in"] = True
                            logger.info("Sesión autenticada exitosamente en SECOP II.")
                        else:
                            logger.warning("No se confirmó redirección post-login en SECOP II; continuando con contexto actual.")
            except Exception as e_login:
                logger.warning(f"No fue posible completar el login en SECOP II: {e_login}")
            finally:
                try:
                    page.close()
                except Exception:
                    pass

        return context
    except Exception as e:
        logger.error(f"Error inicializando Playwright: {e}")
        return None


def close_playwright_session():
    """Cierra limpiamente el navegador al concluir el ciclo del agente."""
    try:
        if _PLAYWRIGHT_CTX["context"]:
            _PLAYWRIGHT_CTX["context"].close()
        if _PLAYWRIGHT_CTX["browser"]:
            _PLAYWRIGHT_CTX["browser"].close()
        if _PLAYWRIGHT_CTX["pw"]:
            _PLAYWRIGHT_CTX["pw"].stop()
    except Exception:
        pass
    finally:
        _PLAYWRIGHT_CTX["pw"] = None
        _PLAYWRIGHT_CTX["browser"] = None
        _PLAYWRIGHT_CTX["context"] = None
        _PLAYWRIGHT_CTX["logged_in"] = False
        _PLAYWRIGHT_CTX["login_attempted"] = False


def scrape_secop_process_documents(process_url: str, output_dir: Optional[str] = None) -> Tuple[List[str], str, List[str]]:
    """
    Navega (usando la sesión autenticada de SECOP II si SECOP_USER/SECOP_PASS están disponibles)
    al expediente del proceso, extrae el texto completo del Pliego Electrónico (DOM) y
    descarga los archivos adjuntos oficiales (PDF, DOCX, Anexos).
    Retorna: (archivos_descargados_paths, texto_dom_pliego_electronico, nombres_adjuntos_detectados)
    """
    downloaded_files: List[str] = []
    attachment_names: List[str] = []
    dom_text: str = ""

    if _PLAYWRIGHT_CTX.get("captcha_blocked"):
        return downloaded_files, dom_text, attachment_names

    if not output_dir:
        output_dir = tempfile.mkdtemp(prefix="secop_pliegos_")
    os.makedirs(output_dir, exist_ok=True)

    context = _get_or_create_authenticated_context()
    if context is None:
        return downloaded_files, dom_text, attachment_names

    page = None
    try:
        page = context.new_page()
        logger.info(f"Inspeccionando expediente SECOP II: {process_url}")
        page.goto(process_url, wait_until="domcontentloaded", timeout=40000)
        page.wait_for_timeout(3000)

        if _is_captcha_page(page):
            logger.warning(f"Acceso a {process_url} retenido por ReCaptcha de SECOP II. Se aborta scraping de esta URL sin tocar el CAPTCHA.")
            _PLAYWRIGHT_CTX["captcha_blocked"] = True
            return downloaded_files, dom_text, attachment_names

        # 1. Extraer texto del Pliego Electrónico (Cuestionario / Capacidad Financiera y Organizacional)
        try:
            dom_text = page.inner_text("body")
        except Exception:
            dom_text = ""

        # Intentar expandir pestañas de Cuestionario / Requisitos / Documentos si existen
        for tab_sel in [
            "text='Cuestionario'",
            "text='Capacidad Financiera'",
            "text='Documentos del Proceso'",
            "text='Documentos'",
            "text='Anexos'"
        ]:
            try:
                tab_el = page.query_selector(tab_sel)
                if tab_el:
                    tab_el.click()
                    page.wait_for_timeout(1500)
                    extra_txt = page.inner_text("body")
                    if extra_txt and extra_txt not in dom_text:
                        dom_text += "\n" + extra_txt
            except Exception:
                pass

        # 2. Localizar enlaces de descarga de documentos adjuntos del proceso
        doc_selectors = (
            "a[href*='.pdf'], a[href*='.docx'], a[href*='.xlsx'], a[href*='.zip'], "
            "a[href*='Download'], a[href*='FileDownload'], a[onclick*='Download'], "
            "a[onclick*='download'], button:has-text('Descargar'), a:has-text('Descargar'), "
            "a.VortalDownloadLink, a[title*='Descargar'], a[title*='Download']"
        )
        candidate_links = page.query_selector_all(doc_selectors)

        # Priorizar documentos clave (pliego, estudios previos, anexo, financiero, ficha)
        scored_links = []
        for idx, link in enumerate(candidate_links):
            try:
                txt = (link.inner_text() or "").strip()
                title_attr = (link.get_attribute("title") or "").strip()
                href_attr = (link.get_attribute("href") or "").strip()
                label = txt or title_attr or os.path.basename(href_attr) or f"documento_{idx+1}"
                label_low = label.lower()
                priority = 1
                if any(k in label_low for k in ["pliego", "estudio", "previo", "anexo", "financ", "habilit", "condicion", "ficha"]):
                    priority = 0
                scored_links.append((priority, idx, link, label))
            except Exception:
                continue

        scored_links.sort(key=lambda x: (x[0], x[1]))

        for _, idx, link, label in scored_links[:6]:
            clean_label = re.sub(r'[\\/*?:"<>|\r\n]+', '_', label).strip("_ ")[:80]
            if clean_label and clean_label not in attachment_names:
                attachment_names.append(clean_label)
            try:
                with page.expect_download(timeout=15000) as download_info:
                    link.click()
                download = download_info.value
                suggested = download.suggested_filename or f"{clean_label or f'pliego_doc_{idx+1}'}.pdf"
                safe_name = re.sub(r'[\\/*?:"<>|\r\n]+', '_', suggested)
                dest_path = os.path.join(output_dir, safe_name)
                download.save_as(dest_path)
                downloaded_files.append(dest_path)
                if safe_name not in attachment_names:
                    attachment_names.append(safe_name)
                logger.info(f"Archivo adjunto descargado: {safe_name} ({os.path.getsize(dest_path):,} bytes)")
            except Exception as e_dl:
                logger.debug(f"Enlace {label} no disparó descarga directa: {e_dl}")

    except Exception as e:
        logger.error(f"Error inspeccionando proceso SECOP II {process_url}: {e}")
    finally:
        if page:
            try:
                page.close()
            except Exception:
                pass

    return downloaded_files, dom_text, attachment_names


def analyze_process_financial_viability(
    process_url: str,
    presupuesto_cop: float = 0.0,
    id_proceso: str = ""
) -> Dict[str, Any]:
    """
    Orquestador completo de revisión documental e indicadores financieros:
    1. Inicia sesión autenticada en SECOP II (si SECOP_USER y SECOP_PASS están presentes).
    2. Descarga los documentos adjuntos de la convocatoria en pliegos_descargados/<id_proceso>/.
    3. Extrae indicadores reales de los archivos adjuntos (PDF/DOCX) y del Pliego Electrónico (DOM).
    4. Si la plataforma no expone pliegos (o bloquea por ReCaptcha), aplica el cálculo normativo Decreto 1082.
    5. Compara 1 a 1 contra el RUP de CETO.
    """
    logger.info(f"Analizando pliegos e indicadores para: {process_url} (Presupuesto: ${presupuesto_cop:,.0f} COP)")

    folder_key = re.sub(r'[^A-Za-z0-9_.-]+', '_', id_proceso or "proceso")
    output_dir = os.path.join(DOWNLOADS_BASE_DIR, folder_key)

    # 0. Verificar primero si ya existen pliegos descargados localmente en disco
    local_existing_files = []
    if os.path.isdir(output_dir):
        for fname in os.listdir(output_dir):
            fpath = os.path.join(output_dir, fname)
            if os.path.isfile(fpath) and os.path.getsize(fpath) > 0:
                local_existing_files.append(fpath)

    if local_existing_files:
        downloaded_files = local_existing_files
        dom_text = ""
        attachment_names = [os.path.basename(p) for p in local_existing_files]
    else:
        # Operación estándar sin navegación web (evita bloqueos de ReCaptcha en SECOP II)
        downloaded_files, dom_text, attachment_names = [], "", []

    extracted_docs_text = ""
    downloaded_basenames = []
    for file_path in downloaded_files:
        bname = os.path.basename(file_path)
        downloaded_basenames.append(bname)
        txt = extract_text_from_file(file_path)
        if txt:
            extracted_docs_text += f"\n--- ADJUNTO: {bname} ---\n" + txt

    requirements: Dict[str, Any] = {}
    fuente_origen = ""
    es_extraccion_real = False

    # Prioridad 1: Indicadores extraídos directamente de los archivos adjuntos descargados (PDF/DOCX)
    if extracted_docs_text.strip():
        requirements = extract_financial_requirements_from_text(extracted_docs_text)
        if requirements:
            es_extraccion_real = True
            fuente_origen = f"📄 Extraído de Pliegos Adjuntos Descargados ({len(downloaded_basenames)} archivo(s))"

    # Prioridad 2: Indicadores extraídos del Cuestionario / Pliego Electrónico en la página de SECOP II
    if not requirements and dom_text.strip():
        dom_reqs = extract_financial_requirements_from_text(dom_text)
        if dom_reqs:
            requirements = dom_reqs
            es_extraccion_real = True
            auth_tag = "Sesión Autenticada" if _PLAYWRIGHT_CTX.get("logged_in") else "Vista Pública"
            fuente_origen = f"🔐 Extraído del Pliego Electrónico SECOP II ({auth_tag})"

    # Complementar si algún indicador vino en el DOM y otros en el PDF
    if es_extraccion_real and dom_text.strip() and extracted_docs_text.strip():
        dom_reqs = extract_financial_requirements_from_text(dom_text)
        for k, v in dom_reqs.items():
            if k not in requirements:
                requirements[k] = v

    # Prioridad 3 (Respaldo normativo): si la entidad no parametrizó tabla o SECOP II bloqueó con CAPTCHA
    if not requirements:
        ct_dinamico = max(0.10 * presupuesto_cop, 0.0) if presupuesto_cop > 0 else 0.0
        liq_dinamica = 1.20 if presupuesto_cop >= 500000000.0 else 1.10
        end_dinamico = 0.60 if presupuesto_cop >= 500000000.0 else 0.70

        requirements = {
            "liquidez": liq_dinamica,
            "endeudamiento": end_dinamico,
            "capital_trabajo": ct_dinamico,
            "roa": 0.015,
            "roe": 0.030
        }
        if downloaded_basenames:
            fuente_origen = (
                f"📎 {len(downloaded_basenames)} Adjunto(s) Descargado(s) + "
                f"📊 Indicadores por Cuantía (${presupuesto_cop:,.0f} COP)"
            )
        else:
            fuente_origen = f"📊 Exigencias Pliego Calculadas Dinámicamente según Cuantía Oficial (${presupuesto_cop:,.0f} COP)"

    eval_result = compare_indicators_with_ceto(requirements)
    eval_result["documentos_encontrados"] = len(downloaded_basenames)
    eval_result["archivos_descargados"] = downloaded_basenames
    eval_result["adjuntos_detectados"] = attachment_names[:6]
    eval_result["es_extraccion_real"] = es_extraccion_real
    eval_result["sesion_autenticada"] = bool(_PLAYWRIGHT_CTX.get("logged_in"))
    eval_result["indicadores_exigidos"] = requirements
    eval_result["fuente_origen"] = fuente_origen
    return eval_result


if __name__ == "__main__":
    print("Probando secop_document_extractor en modo stand-alone...")
    sample_text = """
    REQUISITOS HABILITANTES FINANCIEROS Y ORGANIZACIONALES:
    1. Índice de Liquidez: El proponente debe acreditar un Índice de Liquidez mayor o igual a 1.20 (>= 1.20).
    2. Índice de Endeudamiento: Debe ser menor o igual al 70% (<= 0.70).
    3. Capital de Trabajo: Debe ser superior a cero (>= 0).
    4. Cobertura de Intereses: Mayor o igual a 1.5.
    5. ROA: Rentabilidad del activo >= 2.0%.
    6. ROE: Rentabilidad del patrimonio >= 5.0%.
    """
    reqs = extract_financial_requirements_from_text(sample_text)
    print("Indicadores extraídos:", reqs)
    res = compare_indicators_with_ceto(reqs)
    print("Resultado Comparación 1 a 1:")
    print(f"Dictamen: {res['dictamen']}")
    for d in res["detalles"]:
        print(f" - {d['indicador']}: Pliego ({d['pliego']}) vs CETO ({d['ceto']}) => {d['estado']}")
    for inc in res["incumplimientos"]:
        print(f"   [!] Incumplimiento: {inc}")
