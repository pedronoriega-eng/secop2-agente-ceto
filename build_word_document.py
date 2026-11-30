import os
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn, nsdecls

def create_element(name):
    return OxmlElement(name)

def set_cell_background(cell, fill_hex):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    tcPr.append(shd)

def set_cell_margins(cell, top=120, bottom=120, left=150, right=150):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m, val in [('top', top), ('bottom', bottom), ('left', left), ('right', right)]:
        node = OxmlElement(f'w:{m}')
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def set_table_borders(table, color="CBD5E1", sz="4", val="single"):
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:bottom w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideH w:val="{val}" w:sz="{sz}" w:space="0" w:color="{color}"/>'
        f'<w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)

def build_word_document(output_docx, arch_img_path, dfd_img_path):
    doc = docx.Document()
    
    # Page Setup (Letter, 1 inch margins)
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
        section.page_width = Inches(8.5)
        section.page_height = Inches(11)

    # Styles Setup
    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(11)
    normal_style.font.color.rgb = RGBColor(0x33, 0x41, 0x55)
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(6)

    # ═════════════════════════════════════════════════════════════════════════
    # PORTADA INSTITUCIONAL ACADÉMICA
    # ═════════════════════════════════════════════════════════════════════════
    p_inst = doc.add_paragraph()
    p_inst.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_inst = p_inst.add_run("CORPORACIÓN ESCUELA TECNOLÓGICA DEL ORIENTE (CETO)\nNIT 804006527-3 | RUP #3330 | BUCARAMANGA, SANTANDER")
    run_inst.font.size = Pt(10)
    run_inst.font.bold = True
    run_inst.font.color.rgb = RGBColor(0x00, 0xA8, 0x59)

    doc.add_paragraph().paragraph_format.space_after = Pt(20)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_title = p_title.add_run("ARQUITECTURA DE SISTEMAS Y MANUAL TÉCNICO DE OPERACIÓN ACADÉMICA")
    run_title.font.size = Pt(22)
    run_title.font.bold = True
    run_title.font.color.rgb = RGBColor(0x0B, 0x13, 0x2B)

    p_sub = doc.add_paragraph()
    p_sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run_sub = p_sub.add_run("Agente Autónomo de Ciber-Inteligencia Licitatoria SECOP II\nInfraestructura Nube 24/7 (GitHub Actions) & Lazo MAPE-K")
    run_sub.font.size = Pt(13)
    run_sub.font.color.rgb = RGBColor(0x1D, 0x4E, 0xD8)

    doc.add_paragraph().paragraph_format.space_after = Pt(35)

    # Summary Box on Cover Page
    table_cover = doc.add_table(rows=1, cols=1)
    table_cover.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell_c = table_cover.rows[0].cells[0]
    cell_c.width = Inches(6.5)
    set_cell_background(cell_c, "F1F5F9")
    set_cell_margins(cell_c, top=140, bottom=140, left=200, right=200)
    
    p_c = cell_c.paragraphs[0]
    p_c.alignment = WD_ALIGN_PARAGRAPH.LEFT
    r_c = p_c.add_run("📌 FICHA TÉCNICA Y ESPECIFICACIÓN DEL SISTEMA\n")
    r_c.bold = True
    r_c.font.color.rgb = RGBColor(0x0B, 0x13, 0x2B)
    
    body_c = (
        "• Sistema: Agente Autónomo de Inteligencia Licitatoria SECOP II v4.4.2\n"
        "• Arquitectura: Lazo de Control Adaptativo MAPE-K + Extractor Dual de Pliegos RUP (PDF vs Dinámico)\n"
        "• Infraestructura Cloud: GitHub Actions Linux Containers (Operación 24/7 sin computador encendido)\n"
        "• Horario Consolidado Diario: Todos los días a las 07:00 AM Hora Bogotá Colombia (UTC-5)\n"
        "• Rastreo por Novedades: Barrido continuo T-60 min con despacho por evento ante convocatorias nuevas\n"
        "• Protocolos de Comunicación: HTTPS REST (SODA API TLS 1.3), SMTP/TLS Puerto 587 con Reintentos\n"
        "• Destinatarios Institucionales: planeacion@..., rectoria@..., pedro.noriega@gmail.com\n"
        "• Resiliencia Anti-Bot SECOP II: Evaluación Dual (PDF / Cuantía) + Enlace Directo al Expediente en 1 Clic\n"
        "• Auditoría y Seguridad: Encriptación GitHub Secrets, Bitácora inmutable SHA-256 (audit_logs.json)"
    )
    r_body = p_c.add_run(body_c)
    r_body.font.size = Pt(9)

    doc.add_page_break()

    # ═════════════════════════════════════════════════════════════════════════
    # CAPÍTULO 1: FUNDAMENTACIÓN TEÓRICA Y MODELO MAPE-K
    # ═════════════════════════════════════════════════════════════════════════
    h1 = doc.add_paragraph()
    r_h1 = h1.add_run("1. Fundamentación Teórica y Modelo Autonómico MAPE-K")
    r_h1.font.size = Pt(16)
    r_h1.font.bold = True
    r_h1.font.color.rgb = RGBColor(0x0B, 0x13, 0x2B)

    doc.add_paragraph(
        "El volumen masivo de publicaciones en el portal de contratación estatal SECOP II (más de 300 convocatorias "
        "diarias a nivel nacional) impone un desafío de monitoreo y evaluación para la Corporación Escuela Tecnológica "
        "del Oriente (CETO). Para resolver esta problemática con rigurosidad académica, el sistema se fundamenta en la "
        "teoría de Computación Autonómica (Autonomic Computing) y en la metodología de ingeniería de lazo cerrado "
        "MAPE-K (Monitor, Analyze, Plan, Execute, Knowledge) formulada por IBM y el IEEE."
    )

    doc.add_paragraph(
        "A diferencia de los scripts tradicionales de procesamiento lineal, un agente autonómico basado en MAPE-K "
        "mantiene un ciclo constante de autorregulación y aprendizaje. El agente colecta eventos del entorno (SECOP II API), "
        "los analiza contra la base de conocimiento institucional (Perfil RUP e idoneidad académica), planifica las acciones "
        "de despacho distinguiendo entre consolidados diarios y novedades en tiempo real, ejecuta las comunicaciones SMTP "
        "y actualiza la bitácora inmutable de auditoría."
    )

    doc.add_page_break()

    # ═════════════════════════════════════════════════════════════════════════
    # CAPÍTULO 2: ARQUITECTURA DE SISTEMAS Y COMPONENTES
    # ═════════════════════════════════════════════════════════════════════════
    h2 = doc.add_paragraph()
    r_h2 = h2.add_run("2. Arquitectura del Sistema y Diagrama de Componentes")
    r_h2.font.size = Pt(16)
    r_h2.font.bold = True
    r_h2.font.color.rgb = RGBColor(0x0B, 0x13, 0x2B)

    doc.add_paragraph(
        "La arquitectura del sistema está estructurada en cuatro capas acopladas mediante interfaces estandarizadas "
        "y protocolos de alta seguridad:"
    )

    # Embed System Architecture Diagram
    if os.path.exists(arch_img_path):
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_img = p_img.add_run()
        run_img.add_picture(arch_img_path, width=Inches(6.5))
        
        p_cap = doc.add_paragraph()
        p_cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_cap = p_cap.add_run("Figura 1: Diagrama de Arquitectura de Capas e Infraestructura Cloud 24/7 del Agente SECOP II CETO.")
        r_cap.font.size = Pt(8.5)
        r_cap.font.italic = True
        r_cap.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    doc.add_paragraph("☁️ 2.1 Capa de Orquestación e Infraestructura Nube (GitHub Actions 24/7)\n"
                      "El sistema se ejecuta en contenedores aislados de Linux en la Nube mediante el flujo de trabajo .github/workflows/secop_agent_cloud.yml. "
                      "Esta infraestructura garantiza alta disponibilidad (24/7/365) sin requerir que la máquina física local permanezca encendida ni conectada a la red.")

    doc.add_paragraph("📥 2.2 Capa de Ingesta y Entradas de Datos\n"
                      "Consume en tiempo real el endpoint REST SODA (https://www.datos.gov.co/resource/p6dx-8zbt.json) "
                      "filtrando categorías UNSPSC relevantes (86 Educación, 80 Administración, 93 Servicios Sociales, 81 Ingeniería/SST). "
                      "Importa la capacidad jurídica y RUP desde PERFIL_INSTITUCIONAL_CETO.md.")

    doc.add_paragraph("⚙️ 2.3 Capa de Procesamiento y Motor Lógico (agent_secop_mapek.py)\n"
                      "Ejecuta las 14 Reglas Inviolables de negocio. Evalúa indicadores financieros RUP, valida la Licencia de SST como Persona Jurídica, "
                      "filtra en forma silenciosa contrataciones directas o personas naturales y categoriza vectorialmente los entes en 7 grupos institucionales.")

    doc.add_paragraph("📤 2.4 Capa de Salidas, Despacho y Trazabilidad\n"
                      "Construye boletines HTML5 responsive con la matriz de 8 columnas (incluyendo fecha/hora de habilitación SECOP II, fecha de cierre YYYY-MM-DD, y análisis 1 a 1 de indicadores). "
                      "Despacha correos vía SMTP/TLS con reintentos automáticos y escribe la bitácora inmutable SHA-256 en audit_logs.json.")

    doc.add_paragraph("📄 2.5 Capa de Extracción Dual de Pliegos e Indicadores Financieros RUP (Módulo secop_document_extractor.py)\n"
                      "Para mitigar las restricciones de seguridad del portal SECOP II (plataforma Vortal), el sistema implementa un motor de inspección dual:\n"
                      "1. Justificación Técnica Anti-Bot: Los usuarios humanos que navegan desde Chrome/Edge conservan cookies activas (PublicSessionCookie, ROUTEID) e historial, permitiendo descargas directas sin CAPTCHA. Sin embargo, los entornos de scraping automatizado (Playwright/Headless Chromium) emiten la propiedad navigator.webdriver = true y carecen de huella interactiva, activando la redirección HTTP 302 del WAF de SECOP II hacia /Public/Common/GoogleReCaptcha/Index.\n"
                      "2. Evaluación Dual 1 a 1: Si el PDF es descargado sin bloqueo, secop_document_extractor.py extrae los indicadores reales del pliego (🟢 Extraído del Pliego PDF). Si el WAF redirige a CAPTCHA, el sistema calcula de forma dinámica los indicadores normativos vigentes según el presupuesto oficial (🟡 Exigencias Pliego Calculadas Dinámicamente según Cuantía Oficial: CT >= 10% Presupuesto, Liq >= 1.10/1.20, End <= 70%).\n"
                      "3. Acceso Directo al Expediente: Se integra en la Columna 8 del boletín el botón 📁 Ver Pliego / Expediente →, el cual abre la convocatoria en el navegador de escritorio del usuario con su sesión activa, permitiendo visualizar y descargar los pliegos firmados oficiales en 1 solo clic sin barreras.")

    doc.add_page_break()

    # ═════════════════════════════════════════════════════════════════════════
    # CAPÍTULO 3: DIAGRAMA DE FLUJO DE INFORMACIÓN (DFD)
    # ═════════════════════════════════════════════════════════════════════════
    h3 = doc.add_paragraph()
    r_h3 = h3.add_run("3. Diagrama de Flujo de Información (DFD) y Navegación de Datos")
    r_h3.font.size = Pt(16)
    r_h3.font.bold = True
    r_h3.font.color.rgb = RGBColor(0x0B, 0x13, 0x2B)

    doc.add_paragraph(
        "El Diagrama de Flujo de Información (DFD) modela la trayectoria lógica de las entidades de datos "
        "desde la fuente primaria hasta las salidas finales y los almacenes de persistencia:"
    )

    # Embed DFD Image
    if os.path.exists(dfd_img_path):
        p_img_dfd = doc.add_paragraph()
        p_img_dfd.alignment = WD_ALIGN_PARAGRAPH.CENTER
        run_img_dfd = p_img_dfd.add_run()
        run_img_dfd.add_picture(dfd_img_path, width=Inches(6.5))
        
        p_cap_dfd = doc.add_paragraph()
        p_cap_dfd.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r_cap_dfd = p_cap_dfd.add_run("Figura 2: Diagrama de Flujo de Información (DFD) y Transformación de Datos en el Agente SECOP II CETO.")
        r_cap_dfd.font.size = Pt(8.5)
        r_cap_dfd.font.italic = True
        r_cap_dfd.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)

    doc.add_paragraph().paragraph_format.space_after = Pt(10)

    doc.add_paragraph("🔄 Descripción Teórica de Procesos DFD:\n"
                      "• Proceso 1.0 (Ingesta): Extrae los objetos JSON desde SODA API SECOP II y desduplica frente a la base local.\n"
                      "• Proceso 2.0 (Auditoría RUP): Cruza los presupuestos COP y cuantías frente al Patrimonio Neto ($2.45B COP) y Liquidez (0.66).\n"
                      "• Proceso 3.0 (Evaluación Misional): Mapea el objeto contractual contra los programas académicos CETO y la Licencia SST.\n"
                      "• Proceso 4.0 (Control Duplicados): Verifica los identificadores únicos frente al almacén inmutable audit_logs.json.\n"
                      "• Proceso 5.0 (Evaluación de Disparo): Evalúa si es las 07:00 AM Bogotá (Consolidado Diario) o si hay procesos nuevos (Novedades).\n"
                      "• Proceso 6.0 (Maquetación HTML): Construye la plantilla responsive de 8 columnas con 100% objeto completo.\n"
                      "• Proceso 7.0 (Despacho SMTP): Ejecuta la conexión cifrada a través de port 587 con reintentos automáticos.\n"
                      "• Proceso 8.0 (Trazabilidad Audit): Escribe el hash SHA-256 de ejecución y los nuevos identificadores en audit_logs.json.")

    doc.add_page_break()

    # ═════════════════════════════════════════════════════════════════════════
    # CAPÍTULO 4: ESPECIFICACIÓN TÉCNICA DE CÓDIGO, ENTRADAS Y SALIDAS
    # ═════════════════════════════════════════════════════════════════════════
    h4 = doc.add_paragraph()
    r_h4 = h4.add_run("4. Especificación Técnica de Código, Entradas, Salidas y Conexiones")
    r_h4.font.size = Pt(16)
    r_h4.font.bold = True
    r_h4.font.color.rgb = RGBColor(0x0B, 0x13, 0x2B)

    # Entradas / Salidas Table
    table_spec = doc.add_table(rows=1, cols=3)
    table_spec.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table_spec)

    hdr_cells_s = table_spec.rows[0].cells
    hdr_titles_s = ["Componente / Conexión", "Especificación de Entradas / Parámetros", "Salidas / Artefactos Generados"]
    widths_s = [Inches(2.0), Inches(2.3), Inches(2.2)]

    for idx, title in enumerate(hdr_titles_s):
        cell = hdr_cells_s[idx]
        cell.width = widths_s[idx]
        set_cell_background(cell, "0B132B")
        set_cell_margins(cell, top=120, bottom=120, left=150, right=150)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        r = p.add_run(title)
        r.font.bold = True
        r.font.size = Pt(9.5)
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    spec_data = [
        ("API SODA SECOP II\n(HTTPS REST)", "Endpoint: https://www.datos.gov.co/resource/p6dx-8zbt.json\nQuery: $where=(codigo_principal_de_categoria like '86%'...)\nFormato: JSON UTF-8", "Array de diccionarios JSON con metadatos licitatorios completos."),
        ("Perfil RUP Institucional\n(Almacén Local)", "PERFIL_INSTITUCIONAL_CETO.md\nPatrimonio: $2.455.010.124 COP\nLiquidez: 0.66 | Endeudamiento: 0.50", "Diccionario de restricciones financieras y límites de contratación (SOLA vs CONVENIO)."),
        ("Motor Lógico MAPE-K\n(agent_secop_mapek.py)", "Parámetros CLI: --daily, --hourly, --force\nAuto-detección: Hora local Bogotá Colombia (UTC-5)", "Objetos de oportunidad analizados, dictamen RUP y programa académico de soporte."),
        ("Maquetador HTML\n(Boletín Ejecutivo)", "Plantilla HTML5 inline CSS responsive\n4 Tarjetas KPI, Cuadro 7 Entes, Matriz 8 Cols", "boletin_licitatorio_ceto_latest.html (Copia HTML local e inmutable)."),
        ("Servidor SMTP\n(Puerto 587 TLS)", "Servidor: smtp.gmail.com / smtp.office365.com\nCredenciales: SMTP_USER, SMTP_PASS (GitHub Secrets)\nReintentos: 3 intentos x 10 seg", "Mensajes MIME HTML despachados a planeacion@..., rectoria@..., pedro.noriega@..."),
        ("Bitácora de Auditoría\n(audit_logs.json)", "Lista sent_processes\nMarcas de tiempo, Message-ID, Hash SHA-256", "Historial inmutable de trazabilidad anti-duplicación.")
    ]

    for row_idx, (comp, inp, out) in enumerate(spec_data, start=1):
        row_cells = table_spec.add_row().cells
        bg_color = "FFFFFF" if row_idx % 2 == 0 else "F8FAFC"
        for c_idx, val in enumerate([comp, inp, out]):
            cell = row_cells[c_idx]
            cell.width = widths_s[c_idx]
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            r.font.size = Pt(8.5)
            if c_idx == 0:
                r.font.bold = True
                r.font.color.rgb = RGBColor(0x04, 0x78, 0x57)

    doc.add_paragraph().paragraph_format.space_after = Pt(15)

    # ═════════════════════════════════════════════════════════════════════════
    # CAPÍTULO 5: LAS 16 REGLAS INVIOLABLES DEL AGENTE AUTÓNOMO
    # ═════════════════════════════════════════════════════════════════════════
    h5 = doc.add_paragraph()
    r_h5 = h5.add_run("5. Las 16 Reglas Inviolables de Operación del Agente")
    r_h5.font.size = Pt(16)
    r_h5.font.bold = True
    r_h5.font.color.rgb = RGBColor(0x0B, 0x13, 0x2B)

    rules = [
        ("Regla 1: Despliegue 24/7 en Nube (Sin PC Encendida)", "El agente se ejecuta en contenedores Linux Nube (GitHub Actions). No requiere que el computador físico permanezca encendido ni conectado a la red."),
        ("Regla 2: Consolidado Diario a las 7:00 AM Hora Bogotá", "Todos los días a las 07:00 AM (UTC-5), el agente despacha el reporte consolidado de todas las convocatorias vigentes y abiertas."),
        ("Regla 3: Alertas Instantáneas por Novedades (T-60 min)", "En los barridos horarios, únicamente si detecta una nueva convocatoria elegible no notificada previamente, despacha la alerta de inmediato."),
        ("Regla 4: Columna 'Fecha/Hora Habilitación SECOP II'", "La matriz incluye obligatoriamente la fecha y hora exacta en que el proceso fue habilitado/publicado en SECOP II."),
        ("Regla 5: Fechas de Cierre Reales YYYY-MM-DD (0% 'Ver SECOP II')", "Cada convocatoria exhibe su fecha de cierre exacta YYYY-MM-DD. Cero textos genéricos. Todo proceso sin fecha pública es descartado."),
        ("Regla 6: Objeto Contractual 100% Íntegro", "La descripción del objeto se incluye completa sin recortes ni puntos suspensivos (...)."),
        ("Regla 7: Filtro de Modalidades Suscribibles", "Acepta Licitación Pública, Selección Abreviada, Concurso de Méritos y Mínima Cuantía. Excluye Contratación Directa."),
        ("Regla 8: Filtro Case-Insensitive de Contratación Directa", "Descarte silencioso de modalidades con la palabra 'directa' (0% persona natural o honorarios)."),
        ("Regla 9: Exclusión Absoluta de Ingeniería Civil y Obras", "Cero falsos positivos en construcción, acueductos, alcantarillados, pavimentación y vías."),
        ("Regla 10: Exclusión Absoluta de Estudios Ambientales", "Descarte de modelaciones ambientales en humedales, ciénagas, cuencas e ingeniería ambiental de campo."),
        ("Regla 11: Exclusión de Agronomía y Alimentos", "Descarte de producción agrícola, cultivos, insumos agropecuarios o soberanía alimentaria."),
        ("Regla 12: Exclusión de Producción Audiovisual", "Descarte de preproducción, postproducción, televisión, cine, filminutos y pauta."),
        ("Regla 13: Exclusión de Atención Médica Hospitalaria", "Descarte de atención médica, clínicas, urgencias y hospitales. Procesos EBS/APS se clasifican únicamente en CONVENIO."),
        ("Regla 14: Cuadro Resumen Consolidado por 7 Entes Estatales", "Desglose obligatorio en: 1. Mintrabajo, 2. Mineducación, 3. ICBF, 4. Cajas de Compensación, 5. Alcaldías, 6. Gobernaciones, 7. Otros."),
        ("Regla 15: Evaluación Dual 1 a 1 de Indicadores RUP", "Comparación transparente entre exigencias del pliego e indicadores CETO. Se indica explícitamente si proviene de extracción de PDF (🟢) o si fue calculado dinámicamente según la cuantía oficial (🟡)."),
        ("Regla 16: Botón Directo al Expediente Oficial sin CAPTCHA", "Inclusión obligatoria en Columna 8 del botón '📁 Ver Pliego / Expediente →' para abrir el expediente oficial en SECOP II desde la sesión web del usuario en 1 clic.")
    ]

    for title_r, desc_r in rules:
        p_r = doc.add_paragraph()
        r_rt = p_r.add_run(f"📌 {title_r}: ")
        r_rt.bold = True
        r_rt.font.color.rgb = RGBColor(0x0B, 0x13, 0x2B)
        p_r.add_run(desc_r)

    doc.add_page_break()

    # ═════════════════════════════════════════════════════════════════════════
    # CAPÍTULO 6: MANUAL DE OPERACIÓN Y MANTENIMIENTO TÉCNICO
    # ═════════════════════════════════════════════════════════════════════════
    h6 = doc.add_paragraph()
    r_h6 = h6.add_run("6. Manual de Operación, Despliegue en Nube y Mantenimiento")
    r_h6.font.size = Pt(16)
    r_h6.font.bold = True
    r_h6.font.color.rgb = RGBColor(0x0B, 0x13, 0x2B)

    doc.add_paragraph(
        "El sistema está empaquetado para operar tanto de forma remota en la Nube (GitHub Actions) como localmente "
        "en entornos de contingencia. A continuación se presentan las instrucciones de administración:"
    )

    doc.add_paragraph("📁 Estructura del Repositorio Oficial GitHub:\n"
                      "• agent_secop_mapek.py: Motor principal autonómico en lazo MAPE-K v4.4.2.\n"
                      "• secop_document_extractor.py: Módulo de análisis dual de indicadores RUP (PDF vs Dinámico).\n"
                      "• .github/workflows/secop_agent_cloud.yml: Workflow de Nube 24/7 (Consolidado 7 AM Bogotá & Novedades).\n"
                      "• PERFIL_INSTITUCIONAL_CETO.md: Especificación RUP e indicadores de capacidad institucional.\n"
                      "• audit_logs.json: Almacén inmutable de auditoría y desduplicación.\n"
                      "• .gitignore: Configuración de exclusión para no publicar claves ni archivos pesados >100MB.")

    doc.add_paragraph("💻 Comandos CLI para Pruebas Locales de Diagnóstico:\n"
                      "• Ejecución Auto-detectada: python agent_secop_mapek.py\n"
                      "• Forzar Consolidado Diario: python agent_secop_mapek.py --daily --force\n"
                      "• Forzar Barrido Horario: python agent_secop_mapek.py --hourly")

    # Final sign-off block
    doc.add_paragraph().paragraph_format.space_after = Pt(25)
    p_sign = doc.add_paragraph()
    p_sign.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_sign = p_sign.add_run("CORPORACIÓN ESCUELA TECNOLÓGICA DEL ORIENTE (CETO)\nDirección de Planeación & Desarrollo Tecnológico\nBucaramanga, Santander, Colombia — Versión 4.4.2 (Septiembre 2026)")
    r_sign.font.size = Pt(9.5)
    r_sign.font.bold = True
    r_sign.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)


    doc.save(output_docx)
    print(f"Documento Word guardado exitosamente en: {output_docx}")

if __name__ == "__main__":
    build_word_document(
        "Arquitectura_y_Manual_Tecnico_Agente_SECOP2_CETO.docx",
        "arquitectura_agente_secop2_ceto.png",
        "dfd_flujo_informacion_secop2_ceto.png"
    )
