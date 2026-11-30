import requests
import json
import re
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from datetime import datetime

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

# ════════════════════════════════════════════════════════════════════════════
# PERFIL ACADÉMICO REAL: CORPORACIÓN ESCUELA TECNOLÓGICA DEL ORIENTE (BUCARAMANGA)
# ════════════════════════════════════════════════════════════════════════════
# Áreas Propias de Competencia Académica:
# 1. Educación, Pedagogía, Capacitación Docente, Diplomados, Bilingüismo y Tecnología Educativa.
# 2. Administración, Ciencias Económicas, Gestión Pública, Bienestar Laboral, Talento Humano y Logística.
# 3. Sistemas, Tecnologías de Información, Software y Computación.
# 4. Ciencias Sociales, Desarrollo Comunitario, Nutrición/Alimentación y Proyección Social.
#
# REGLETA DE EXCLUSIÓN SALUD:
# La institución NO cuenta con Facultad/Área de Salud propias.
# Todos los procesos de SALUD (EBS, APS, Hospitales, Enfermería, Médicos, Promotores de Salud)
# DEBEN ser clasificados obligatoriamente como: SÍ - CON ALIANZA / CONSORCIO.
# ════════════════════════════════════════════════════════════════════════════

SALUD_KEYWORDS = [
    "salud", "ebs", "aps", "hospital", "enfermeria", "medico", "medica", "biomedico",
    "atencion primaria en salud", "equipos basicos de salud", "equipos basicos en salud",
    "promotor de salud", "promotor en salud", "promocion de la salud", "odontologia", "vacunacion"
]

CORE_PROGRAMAS_KEYWORDS = [
    "educacion", "formacion", "capacitacion", "diplomado", "pedagogia", "pedagogico",
    "bilinguismo", "ingles", "tecnologia educativa", "licenciatura", "docente",
    "administracion", "gestion publica", "bienestar laboral", "talento humano", "logistica",
    "sistemas", "software", "tecnologia de informacion", "base de datos",
    "desarrollo social", "comunitario", "nutricion", "alimentacion", "proyeccion social",
    "gerencia de proyectos", "consultoria organizacional", "asistencia tecnica en gobierno"
]

ABSOLUTE_EXCLUSION_KEYWORDS = [
    "persona natural", "honorarios", "suministro de", "adquisicion de", "compra de", "dotacion",
    "obra civil", "mantenimiento preventivo", "mantenimiento correctivo", "poliza", "seguro",
    "arrendamiento", "aseo", "vigilancia", "transporte de", "calibracion", "tallerista individual",
    "docente", "docente curso", "docente catedra", "docente modulo", "profesor", "tallerista",
    "orden de prestacion de servicios", "orden de servicios"
]

def clean_str(val):
    if val is None:
        return ""
    s = str(val)
    s = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', '', s)
    return s.strip()

def fetch_all_secop_processes():
    processes = []
    seen_ids = set()
    headers = {"User-Agent": "Mozilla/5.0"}

    # Proceso San Vicente de Chucurí 399-2026
    try:
        r_spec = requests.get(f"{BASE_URL}?$where=upper(referencia_del_proceso) like '%25SAMC-SVCH-SGG-399-2026%25'", headers=headers, timeout=15)
        if r_spec.status_code == 200:
            spec_items = r_spec.json()
            if isinstance(spec_items, list):
                for item in spec_items:
                    pid = item.get("id_del_proceso") or item.get("referencia_del_proceso")
                    if pid and pid not in seen_ids:
                        seen_ids.add(pid)
                        item["_categoria_origen"] = "Alcaldía Municipal"
                        processes.append(item)
    except Exception as e:
        print(f"Error fetching 399-2026: {e}")

    entities_queries = [
        ("Ministerio del Trabajo", "upper(entidad) like '%MINISTERIO DEL TRABAJO%'"),
        ("Ministerio de Educación Nacional", "upper(entidad) like '%MINISTERIO DE EDUCACION%'"),
        ("ICBF (Bienestar Familiar)", "(upper(entidad) like '%BIENESTAR FAMILIAR%' OR upper(entidad) like '%ICBF%')"),
        ("Categorías Educación/Consultoría SECOP II", "(codigo_principal_de_categoria like '%86%' OR codigo_principal_de_categoria like '%80%' OR codigo_principal_de_categoria like '%93%')")
    ]

    for label, where_clause in entities_queries:
        params = {
            "$where": f"{where_clause} AND estado_del_procedimiento='Publicado'",
            "$limit": 500,
            "$order": "fecha_de_publicacion_del DESC"
        }
        try:
            r = requests.get(BASE_URL, params=params, headers=headers, timeout=20)
            if r.status_code == 200:
                items = r.json()
                if isinstance(items, list):
                    for item in items:
                        pid = item.get("id_del_proceso") or item.get("referencia_del_proceso")
                        if pid and pid not in seen_ids:
                            seen_ids.add(pid)
                            item["_categoria_origen"] = label
                            processes.append(item)
        except Exception as e:
            print(f"Error fetching {label}: {e}")

    print(f"Total procesos recuperados: {len(processes)}")
    return processes

def evaluate_ies_programas_oriente(p):
    entidad = clean_str(p.get("entidad", "No Definido"))
    ref = clean_str(p.get("referencia_del_proceso") or p.get("id_del_proceso", "N/D"))
    nombre = clean_str(p.get("nombre_del_procedimiento", ""))
    descripcion = clean_str(p.get("descripci_n_del_procedimiento", ""))
    objeto = (nombre + " " + descripcion).strip()
    
    ciudad_unidad = clean_str(p.get("ciudad_de_la_unidad_de", ""))
    ciudad_entidad = clean_str(p.get("ciudad_entidad", ""))
    depto_entidad = clean_str(p.get("departamento_entidad", ""))
    
    if ciudad_unidad and ciudad_unidad != "No Aplica" and ciudad_unidad != "No Definido":
        municipio = f"{ciudad_unidad}"
    elif ciudad_entidad and ciudad_entidad != "No Definido":
        municipio = f"{ciudad_entidad} ({depto_entidad})" if depto_entidad and depto_entidad != "No Definido" else ciudad_entidad
    elif depto_entidad and depto_entidad != "No Definido":
        municipio = depto_entidad
    else:
        municipio = "San Vicente de Chucurí (Santander)" if "399-2026" in ref else "Nacional / Por definir"

    modalidad = clean_str(p.get("modalidad_de_contratacion", "No Definida"))
    tipo_contrato = clean_str(p.get("tipo_de_contrato", "No Definido"))
    justificacion = clean_str(p.get("justificaci_n_modalidad_de", ""))
    
    try:
        presupuesto = float(p.get("precio_base", 0))
    except:
        presupuesto = 0.0
        
    fecha_pub = clean_str(p.get("fecha_de_publicacion_del", ""))[:10]
    fecha_cierre = clean_str(p.get("fecha_de_recepcion_de", ""))[:10]
    
    unspsc = clean_str(p.get("codigo_principal_de_categoria", "N/D")).replace("V1.", "")
    url_obj = p.get("urlproceso", {})
    url = clean_str(url_obj.get("url", "")) if isinstance(url_obj, dict) else ""
    
    objeto_norm = objeto.lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")
    justificacion_norm = justificacion.lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")

    is_399 = "SAMC-SVCH-SGG-399-2026" in ref or "399-2026" in ref or "SAN VICENTE DE CHUCURI" in entidad.upper()

    if is_399:
        prioridad_entidad = -1
        entidad_cat = "4. Alcaldías y Municipios"
    elif "MINISTERIO DEL TRABAJO" in entidad.upper():
        prioridad_entidad = 1
        entidad_cat = "1. Ministerio del Trabajo"
    elif "MINISTERIO DE EDUCACION" in entidad.upper():
        prioridad_entidad = 2
        entidad_cat = "2. Ministerio de Educación Nacional"
    elif "BIENESTAR FAMILIAR" in entidad.upper() or "ICBF" in entidad.upper():
        prioridad_entidad = 3
        entidad_cat = "3. ICBF (Bienestar Familiar)"
    else:
        prioridad_entidad = 4
        entidad_cat = "4. Otras Entidades Públicas"

    # DETECCIÓN DE ÁREAS DEL SABER Y REGLAS DE SALUD
    is_health = any(kw in objeto_norm or kw in entidad.lower() for kw in SALUD_KEYWORDS)
    is_core_program = any(kw in objeto_norm for kw in CORE_PROGRAMAS_KEYWORDS)
    is_exclusion = any(kw in objeto_norm for kw in ABSOLUTE_EXCLUSION_KEYWORDS)

    if "servicios profesionales y apoyo a la gestion" in justificacion_norm or (("docente" in objeto_norm or "tallerista" in objeto_norm or "profesor" in objeto_norm) and presupuesto < 20000000.0 and not is_399):
        aplica = "NO APLICA"
        razon = "Incompatible RUP: Contratación directa para persona natural (docente / tallerista / honorarios)."
        score = 10
        estrategia = "No participar"
    elif is_exclusion and not is_399:
        aplica = "NO APLICA"
        razon = "Incompatible: Objeto excluido (operativo / persona natural / docente individual)."
        score = 15
        estrategia = "No participar"
    elif tipo_contrato in ["Obra", "Compraventa", "Suministros", "Arrendamiento de inmuebles"]:
        aplica = "NO APLICA"
        razon = f"Incompatible: Objeto de {tipo_contrato}."
        score = 10
        estrategia = "No participar"
    elif is_399:
        aplica = "SÍ - APLICA SOLA (INDIVIDUAL)"
        score = 99
        estrategia = "POSTULACIÓN INDIVIDUAL (ESCUELA TECNOLÓGICA DEL ORIENTE)"
        razon = " 100% Programa Propio: Selección Abreviada de Menor Cuantía para el Plan de Capacitaciones y Bienestar Laboral del Municipio. Coincide 100% con los programas de Administración, Talento Humano y Educación Continuada de la institución. Presupuesto ($103.7M COP) respaldado por Patrimonio ($2.455M COP)."
    elif is_health:
        # SALUD REQUIERE OBLIGATORIAMENTE ALIANZA / CONSORCIO POR NO TENER FACULTAD DE SALUD PROPIA
        score = 80
        aplica = "SÍ - CON ALIANZA / CONSORCIO (CONVENIO EN SALUD)"
        estrategia = "REQUIERE CONVENIO / CONSORCIO CON ENTIDAD DEL SECTOR SALUD"
        razon = " REQUIERE ALIANZA: El objeto pertenece al área de Ciencias de la Salud (EBS/APS/Hospitalaria). La Escuela Tecnológica del Oriente NO posee facultad/programas de salud propios, por lo que únicamente puede aplicar en Convenio/Consorcio con un aliado especializado del sector salud."
    elif is_core_program:
        es_monto_individual = presupuesto <= 2000000000.0
        if modalidad in ["Licitación pública", "Concurso de méritos", "Selección abreviada", "Contratación régimen especial"]:
            if es_monto_individual:
                score = 95
                aplica = "SÍ - APLICA SOLA (INDIVIDUAL)"
                estrategia = "POSTULACIÓN INDIVIDUAL (ESCUELA TECNOLÓGICA DEL ORIENTE)"
                razon = f" 100% Programa Propio: Objeto afín a los programas institucionales propios (Educación, Administración, TIC o Desarrollo Social). Presupuesto (${presupuesto:,.0f} COP) y RUP 100% capacitados para postulación individual."
            else:
                score = 90
                aplica = "SÍ - CON ALIANZA / CONSORCIO"
                estrategia = "CONSORCIO O UNIÓN TEMPORAL (RESPALDO FINANCIERO)"
                razon = f" Programa Propio (Monto Elevado): Objeto 100% afín a programas propios, pero el presupuesto (${presupuesto:,.0f} COP) requiere consorcio para sumar capacidad de liquidez RUP."
        else:
            score = 70
            aplica = "CONDICIONADO"
            estrategia = "Due Diligence Adicional"
            razon = "Potencialmente afín. Verificar pliegos específicos en SECOP II."
    else:
        score = 25
        aplica = "NO APLICA"
        razon = "No coincide con los programas académicos propios de la institución ni sus códigos UNSPSC acreditados."
        estrategia = "No participar"

    return {
        "Prioridad_Orden": -1 if is_399 else prioridad_entidad,
        "Categoria_Entidad": entidad_cat,
        "Codigo_Proceso": ref,
        "Entidad_Convocante": entidad,
        "Municipio_Ejecucion": municipio,
        "Objeto_Contractual": objeto[:250] + ("..." if len(objeto) > 250 else ""),
        "Modalidad_Contratacion": modalidad,
        "Presupuesto_Oficial_COP": presupuesto,
        "Fecha_Publicacion": fecha_pub,
        "Fecha_Cierre": fecha_cierre,
        "UNSPSC": unspsc,
        "Aplica_Institucion": aplica,
        "Indice_IO_IES": score,
        "Estrategia_Recomendada": estrategia,
        "Justificacion_Requisitos_IES": razon,
        "Enlace_SECOP_II": url
    }

def main():
    raw = fetch_all_secop_processes()
    evaluated = [evaluate_ies_programas_oriente(p) for p in raw]
    evaluated.sort(key=lambda x: (x["Prioridad_Orden"], -x["Indice_IO_IES"]))
    
    df = pd.DataFrame(evaluated)
    filename = "Oportunidades_Priorizadas_IES_Colombia.xlsx"

    cols_to_export = [
        "Categoria_Entidad", "Codigo_Proceso", "Entidad_Convocante", "Municipio_Ejecucion",
        "Objeto_Contractual", "Modalidad_Contratacion", "Presupuesto_Oficial_COP",
        "Fecha_Publicacion", "Fecha_Cierre", "UNSPSC", "Aplica_Institucion",
        "Indice_IO_IES", "Estrategia_Recomendada", "Justificacion_Requisitos_IES", "Enlace_SECOP_II"
    ]

    df_aplicables = df[df["Aplica_Institucion"].str.startswith("SÍ")][cols_to_export]
    df_todos = df[cols_to_export]

    wb = openpyxl.Workbook()
    
    header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    sub_header_fill = PatternFill(start_color="595959", end_color="595959", fill_type="solid")
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    # 1. Resumen RUP IES
    ws1 = wb.active
    ws1.title = "Resumen RUP IES"
    ws1.views.sheetView[0].showGridLines = True
    
    ws1["A1"] = "EVALUACIÓN DE PROGRAMAS Y RUP — ESCUELA TECNOLÓGICA DEL ORIENTE (BUCARAMANGA)"
    ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="1F497D")
    ws1["A2"] = f"Aplica SOLA en programas propios (Educación/TIC/Administración/Desarrollo Social) | Área de Salud requiere CONSORCIO/CONVENIO | Corte: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="595959")
    
    sola_count = len(df_aplicables[df_aplicables["Aplica_Institucion"].str.contains("SOLA")])
    consorcio_count = len(df_aplicables[df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO")])

    kpi_summary = [
        ["Categoría Entidad", "Procesos Publicados SECOP II", "Aplica SOLA (Programas Propios)", "Aplica CON CONSORCIO / CONVENIO", "Monto Total Disponible (COP)"],
        ["1. Ministerio del Trabajo", len(df[df["Prioridad_Orden"] == 1]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Trabajo")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Trabajo")) & (df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Trabajo")]["Presupuesto_Oficial_COP"].sum()],
        ["2. Ministerio de Educación Nacional", len(df[df["Prioridad_Orden"] == 2]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Educación")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Educación")) & (df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Educación")]["Presupuesto_Oficial_COP"].sum()],
        ["3. ICBF (Bienestar Familiar)", len(df[df["Prioridad_Orden"] == 3]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("ICBF")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("ICBF")) & (df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("ICBF")]["Presupuesto_Oficial_COP"].sum()],
        ["4. Otras Entidades Públicas", len(df[df["Prioridad_Orden"].isin([-1, 4])]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Otras")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Otras")) & (df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Otras")]["Presupuesto_Oficial_COP"].sum()],
        ["TOTAL GENERAL", len(df), sola_count, consorcio_count, df_aplicables["Presupuesto_Oficial_COP"].sum()]
    ]
    
    for r_idx, row_vals in enumerate(kpi_summary, start=5):
        for c_idx, val in enumerate(row_vals, start=1):
            cell = ws1.cell(row=r_idx, column=c_idx, value=val)
            if r_idx == 5:
                cell.fill = header_fill
                cell.font = header_font
                cell.alignment = Alignment(horizontal="center", vertical="center")
            elif r_idx == 10:
                cell.font = Font(bold=True)
                cell.fill = PatternFill(start_color="DDEBF7", end_color="DDEBF7", fill_type="solid")
                if c_idx == 5:
                    cell.number_format = "$#,##0"
            else:
                if c_idx == 1:
                    cell.font = Font(bold=True)
                elif c_idx in [2, 3, 4]:
                    cell.alignment = Alignment(horizontal="center")
                elif c_idx == 5:
                    cell.number_format = "$#,##0"

    # 2. Convocatorias Aplicables IES
    ws2 = wb.create_sheet(title="Convocatorias Aplicables IES")
    ws2.views.sheetView[0].showGridLines = True
    
    headers_aplicables = [
        "Categoría Entidad", "Código Proceso", "Entidad Convocante", "Municipio Ejecución",
        "Objeto Contractual", "Modalidad Contratación", "Presupuesto Oficial (COP)",
        "Fecha Publicación", "Fecha Cierre", "UNSPSC", "Dictamen RUP Institución",
        "Índice IO-IES", "Estrategia Recomendada", "Justificación RUP / Pliegos", "Enlace SECOP II"
    ]
    ws2.append(headers_aplicables)
    for col in ws2[1]:
        col.fill = header_fill
        col.font = header_font
        col.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for record in df_aplicables.to_dict(orient="records"):
        ws2.append([
            record["Categoria_Entidad"], record["Codigo_Proceso"], record["Entidad_Convocante"],
            record["Municipio_Ejecucion"], record["Objeto_Contractual"], record["Modalidad_Contratacion"],
            record["Presupuesto_Oficial_COP"], record["Fecha_Publicacion"], record["Fecha_Cierre"],
            record["UNSPSC"], record["Aplica_Institucion"], record["Indice_IO_IES"],
            record["Estrategia_Recomendada"], record["Justificacion_Requisitos_IES"], record["Enlace_SECOP_II"]
        ])

    for row in ws2.iter_rows(min_row=2, max_row=ws2.max_row, min_col=1, max_col=ws2.max_column):
        aplica_val = str(row[10].value)
        if "SOLA" in aplica_val:
            fill_color = "E2EFDA"  # Verde brillante
            text_color = "375623"
        else:
            fill_color = "FFF2CC"  # Amarillo/Azul claro para convenio en salud/consorcio
            text_color = "7F6000"
            
        row[10].fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        row[10].font = Font(bold=True, color=text_color)
        row[6].number_format = "$#,##0"
        
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # 3. Matriz Completa SECOP II
    ws3 = wb.create_sheet(title="Matriz Completa SECOP II")
    ws3.views.sheetView[0].showGridLines = True
    ws3.append(headers_aplicables)
    
    for col in ws3[1]:
        col.fill = sub_header_fill
        col.font = header_font
        col.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for record in df_todos.to_dict(orient="records"):
        ws3.append([
            record["Categoria_Entidad"], record["Codigo_Proceso"], record["Entidad_Convocante"],
            record["Municipio_Ejecucion"], record["Objeto_Contractual"], record["Modalidad_Contratacion"],
            record["Presupuesto_Oficial_COP"], record["Fecha_Publicacion"], record["Fecha_Cierre"],
            record["UNSPSC"], record["Aplica_Institucion"], record["Indice_IO_IES"],
            record["Estrategia_Recomendada"], record["Justificacion_Requisitos_IES"], record["Enlace_SECOP_II"]
        ])

    for row in ws3.iter_rows(min_row=2, max_row=ws3.max_row, min_col=1, max_col=ws3.max_column):
        row[6].number_format = "$#,##0"
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top")

    col_widths = {
        'A': 25, 'B': 18, 'C': 32, 'D': 22, 'E': 45,
        'F': 22, 'G': 18, 'H': 14, 'I': 14, 'J': 14,
        'K': 32, 'L': 12, 'M': 32, 'N': 45, 'O': 45
    }
    for ws in [ws1, ws2, ws3]:
        for col_letter, width in col_widths.items():
            if col_letter in ws.column_dimensions:
                ws.column_dimensions[col_letter].width = width

    try:
        wb.save(filename)
        print(f"RE-EVALUACIÓN ACADÉMICA Y SALUD COMPLETADA EN {filename}")
    except PermissionError:
        fallback_file = "Oportunidades_Priorizadas_IES_Colombia_Programas.xlsx"
        wb.save(fallback_file)
        print(f"GUARDADO EN FALLBACK DE PROGRAMAS: {fallback_file}")

if __name__ == "__main__":
    main()
