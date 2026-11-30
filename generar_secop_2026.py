import requests
import json
import re
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from datetime import datetime

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

# ════════════════════════════════════════════════════════════════════════════
# PERFIL Y REGLAS DE EVALUACIÓN RUP — TECNOLÓGICA DEL ORIENTE (BUCARAMANGA)
# ════════════════════════════════════════════════════════════════════════════
# 1. Áreas Propias Institucionales (Aplica SOLA si Presupuesto <= $3,000M COP):
#    - Educación, Pedagogía, Formación Docente, Bilingüismo, Diplomados, Tecnología Educativa.
#    - Administración, Gestión Pública, Bienestar Laboral, Talento Humano, Logística.
#    - Sistemas, Tecnologías de Información (TIC), Software, Bases de Datos.
#    - Ciencias Sociales, Desarrollo Comunitario, Nutrición/Alimentación y Proyección Social.
#
# 2. Regla Estricta Sector Salud (Aplica CONVENIO / CONSORCIO):
#    - Procesos del área de Salud (EBS, APS, Hospitales, Enfermería, Medicina, Promotores de Salud).
#    - La institución NO posee Facultad de Salud propia, por lo que legalmente DEBE participar en CONVENIO/CONSORCIO con ESE/IPS.
#
# 3. Exclusión Absoluta: Persona Natural / Honorarios / Obra / Mantenimiento preventivo.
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
    "docente curso", "docente catedra", "docente modulo", "profesor", "tallerista",
    "orden de prestacion de servicios", "orden de servicios"
]

def clean_str(val):
    if val is None:
        return ""
    s = str(val)
    s = re.sub(r'[\x00-\x08\x0B\x0C\x0E-\x1F\x7F-\x9F]', '', s)
    return s.strip()

def fetch_secop_2026_processes():
    processes = []
    seen_ids = set()
    headers = {"User-Agent": "Mozilla/5.0"}

    # 1. Proceso Específico Prioritario San Vicente de Chucurí 399-2026
    try:
        r_spec = requests.get(f"{BASE_URL}?$where=upper(referencia_del_proceso) like '%25399-2026%25' OR upper(referencia_del_proceso) like '%25SAMC-SVCH-SGG-399-2026%25'", headers=headers, timeout=15)
        if r_spec.status_code == 200:
            spec_items = r_spec.json()
            if isinstance(spec_items, list):
                for item in spec_items:
                    pid = item.get("id_del_proceso") or item.get("referencia_del_proceso")
                    if pid and pid not in seen_ids:
                        seen_ids.add(pid)
                        item["_categoria_origen"] = "Alcaldía Municipal San Vicente de Chucurí"
                        processes.append(item)
    except Exception as e:
        print(f"Error fetching 399-2026: {e}")

    # 2. Consultas para vigencia 2026
    queries_2026 = [
        ("Ministerio del Trabajo (2026)", "upper(entidad) like '%MINISTERIO DEL TRABAJO%' AND fecha_de_publicacion_del >= '2026-01-01T00:00:00.000'"),
        ("Ministerio de Educación Nacional (2026)", "upper(entidad) like '%MINISTERIO DE EDUCACION%' AND fecha_de_publicacion_del >= '2026-01-01T00:00:00.000'"),
        ("ICBF (Bienestar Familiar 2026)", "(upper(entidad) like '%BIENESTAR FAMILIAR%' OR upper(entidad) like '%ICBF%') AND fecha_de_publicacion_del >= '2026-01-01T00:00:00.000'"),
        ("Educación/Consultoría SECOP II (2026)", "(codigo_principal_de_categoria like '%86%' OR codigo_principal_de_categoria like '%80%' OR codigo_principal_de_categoria like '%93%') AND fecha_de_publicacion_del >= '2026-01-01T00:00:00.000'"),
        ("Procesos SECOP II Vigencia 2026 (General)", "fecha_de_publicacion_del >= '2026-01-01T00:00:00.000'")
    ]

    for label, where_clause in queries_2026:
        offset = 0
        limit = 1000
        while True:
            params = {
                "$where": f"{where_clause} AND estado_del_procedimiento='Publicado'",
                "$limit": limit,
                "$offset": offset,
                "$order": "fecha_de_publicacion_del DESC"
            }
            try:
                r = requests.get(BASE_URL, params=params, headers=headers, timeout=25)
                if r.status_code == 200:
                    items = r.json()
                    if not items or not isinstance(items, list):
                        break
                    
                    for item in items:
                        pid = item.get("id_del_proceso") or item.get("referencia_del_proceso")
                        if pid and pid not in seen_ids:
                            seen_ids.add(pid)
                            item["_categoria_origen"] = label
                            processes.append(item)
                    
                    if len(items) < limit:
                        break
                    offset += limit
                else:
                    break
            except Exception as e:
                print(f"Error fetching {label}: {e}")
                break

    print(f"Total convocatorias 2026 obtenidas de SECOP II: {len(processes)}")
    return processes

def evaluate_process_2026(p):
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

    # DETECCIÓN DE ÁREAS Y EVALUACIÓN DE REGLAS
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
        aplica = "SÍ - PARTICIPACIÓN SOLA (DIRECTA)"
        score = 99
        estrategia = "POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)"
        razon = " 100% Programa Propio: Selección Abreviada de Menor Cuantía para Plan de Capacitaciones y Bienestar Laboral Municipal ($103.7M COP). RUP y Patrimonio 100% capacitados para postulación individual."
    elif is_health:
        score = 80
        aplica = "SÍ - EN CONVENIO / CONSORCIO (SALUD)"
        estrategia = "REQUIERE CONVENIO CON ESE O IPS ACREDITADA"
        razon = " REQUIERE CONVENIO: El objeto pertenece al Sector Salud (APS/EBS/Hospitalario). La Tecnológica del Oriente NO posee Facultad de Salud propia, por lo que legalmente DEBE participar en Convenio con una IPS o ESE."
    elif is_core_program:
        es_monto_individual = presupuesto <= 3000000000.0
        if modalidad in ["Licitación pública", "Concurso de méritos", "Selección abreviada", "Contratación régimen especial", "Mínima cuantía"]:
            if es_monto_individual:
                score = 95
                aplica = "SÍ - PARTICIPACIÓN SOLA (DIRECTA)"
                estrategia = "POSTULACIÓN INDIVIDUAL (TECNOLÓGICA DEL ORIENTE)"
                razon = f" 100% Programa Propio: Objeto afín a programas propios (Educación, Administración, TIC o Desarrollo Social). Presupuesto (${presupuesto:,.0f} COP) y RUP respaldan postulación individual."
            else:
                score = 90
                aplica = "SÍ - EN CONVENIO / CONSORCIO"
                estrategia = "CONSORCIO O UNIÓN TEMPORAL (APORTAR CAPACIDAD FINANCIERA)"
                razon = f" Programa Propio (Monto Elevado): Objeto afín a programas propios, pero el presupuesto (${presupuesto:,.0f} COP) supera el cupo RUP individual y requiere Consorcio."
        else:
            score = 70
            aplica = "CONDICIONADO"
            estrategia = "Due Diligence Adicional"
            razon = "Potencialmente afín. Verificar pliegos específicos en SECOP II."
    else:
        score = 25
        aplica = "NO APLICA"
        razon = "No coincide con programas académicos propios de la institución ni códigos UNSPSC acreditados."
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
    print("Iniciando procesamiento estricto de Convocatorias SECOP II Vigencia 2026...")
    raw = fetch_secop_2026_processes()
    
    # Filter strictly for 2026
    raw_2026 = []
    for p in raw:
        f_pub = str(p.get("fecha_de_publicacion_del", ""))
        ref_p = str(p.get("referencia_del_proceso", ""))
        id_p = str(p.get("id_del_proceso", ""))
        if f_pub.startswith("2026") or "2026" in ref_p or "2026" in id_p or "399-2026" in ref_p:
            raw_2026.append(p)
            
    print(f"Convocatorias filtradas estrictamente con código/fecha 2026: {len(raw_2026)}")
    
    evaluated = [evaluate_process_2026(p) for p in raw_2026]
    evaluated.sort(key=lambda x: (x["Prioridad_Orden"], -x["Indice_IO_IES"]))
    
    df = pd.DataFrame(evaluated)
    filename = "Convocatorias SECOP_2026.xlsx"

    cols_to_export = [
        "Categoria_Entidad", "Codigo_Proceso", "Entidad_Convocante", "Municipio_Ejecucion",
        "Objeto_Contractual", "Modalidad_Contratacion", "Presupuesto_Oficial_COP",
        "Fecha_Publicacion", "Fecha_Cierre", "UNSPSC", "Aplica_Institucion",
        "Indice_IO_IES", "Estrategia_Recomendada", "Justificacion_Requisitos_IES", "Enlace_SECOP_II"
    ]

    df_aplicables = df[df["Aplica_Institucion"].str.startswith("SÍ")][cols_to_export]
    df_todos = df[cols_to_export]

    sola_df = df_aplicables[df_aplicables["Aplica_Institucion"].str.contains("SOLA|DIRECTA")]
    convenio_df = df_aplicables[df_aplicables["Aplica_Institucion"].str.contains("CONVENIO|CONSORCIO")]

    sola_count = len(sola_df)
    convenio_count = len(convenio_df)

    print(f"\n================ RESUMEN CONVOCATORIAS SECOP 2026 ================")
    print(f"Total Convocatorias Consultadas 2026: {len(df)}")
    print(f"Total Convocatorias Aplicables 2026: {len(df_aplicables)}")
    print(f"Participación SOLA (Directa 2026): {sola_count}")
    print(f"Participación EN CONVENIO (2026): {convenio_count}")

    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color="0A2540", end_color="0A2540", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    sub_header_fill = PatternFill(start_color="595959", end_color="595959", fill_type="solid")
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    # 1. Sheet 1: Resumen RUP 2026
    ws1 = wb.active
    ws1.title = "Resumen RUP 2026"
    ws1.views.sheetView[0].showGridLines = True
    
    ws1["A1"] = "TECNOLÓGICA DEL ORIENTE — EVALUACIÓN RUP Y CONVOCATORIAS SECOP II 2026"
    ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="0A2540")
    ws1["A2"] = f"Filtro Estricto Código/Fecha Vigencia 2026 | Corte: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="595959")
    
    kpi_summary = [
        ["Categoría Entidad", "Procesos Publicados 2026", "Aplica SOLA (Directa)", "Aplica EN CONVENIO", "Monto Total Disponible (COP)"],
        ["1. Ministerio del Trabajo (2026)", len(df[df["Prioridad_Orden"] == 1]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Trabajo")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Trabajo")) & (df_aplicables["Aplica_Institucion"].str.contains("CONVENIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Trabajo")]["Presupuesto_Oficial_COP"].sum()],
        ["2. Ministerio de Educación Nacional (2026)", len(df[df["Prioridad_Orden"] == 2]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Educación")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Educación")) & (df_aplicables["Aplica_Institucion"].str.contains("CONVENIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Educación")]["Presupuesto_Oficial_COP"].sum()],
        ["3. ICBF (Bienestar Familiar 2026)", len(df[df["Prioridad_Orden"] == 3]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("ICBF")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("ICBF")) & (df_aplicables["Aplica_Institucion"].str.contains("CONVENIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("ICBF")]["Presupuesto_Oficial_COP"].sum()],
        ["4. Otras Entidades Públicas (2026)", len(df[df["Prioridad_Orden"].isin([-1, 4])]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Otras|Alcaldías")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Otras|Alcaldías")) & (df_aplicables["Aplica_Institucion"].str.contains("CONVENIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Otras|Alcaldías")]["Presupuesto_Oficial_COP"].sum()],
        ["TOTAL GENERAL 2026", len(df), sola_count, convenio_count, df_aplicables["Presupuesto_Oficial_COP"].sum()]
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

    # 2. Sheet 2: Convocatorias Aplicables 2026
    ws2 = wb.create_sheet(title="Convocatorias Aplicables 2026")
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
            fill_color = "E2EFDA"  # Verde claro para sola
            text_color = "375623"
        else:
            fill_color = "FFF2CC"  # Naranja/amarillo claro para convenio
            text_color = "7F6000"
            
        row[10].fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        row[10].font = Font(bold=True, color=text_color)
        row[6].number_format = "$#,##0"
        
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # 3. Sheet 3: Matriz Completa SECOP 2026
    ws3 = wb.create_sheet(title="Matriz Completa SECOP 2026")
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

    wb.save(filename)
    print(f"ÉXITO: Archivo Excel generado correctamente en '{filename}'")

    # Guardar resumen en json para la presentación PDF
    summary_data = {
        "totales_2026": len(df),
        "aplicables_2026": len(df_aplicables),
        "sola_count": sola_count,
        "convenio_count": convenio_count,
        "monto_total": float(df_aplicables["Presupuesto_Oficial_COP"].sum())
    }
    with open("resumen_secop_2026.json", "w", encoding="utf-8") as f:
        json.dump(summary_data, f, indent=2)

if __name__ == "__main__":
    main()
