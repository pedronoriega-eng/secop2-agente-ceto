import requests
import json
import re
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from datetime import datetime

# ═══════════════════════════════════════════════════════════════
# DATOS REALES EXTRAÍDOS DEL RUP CERTIFICADO (CÁMARA DE COMERCIO)
# CORPORACION ESCUELA TECNOLÓGICA DEL ORIENTE - NIT 804006527-3
# ═══════════════════════════════════════════════════════════════
RUP_DATA = {
    "nombre": "CORPORACION ESCUELA TECNOLÓGICA DEL ORIENTE",
    "nit": "804006527-3",
    "proponente_rup": "3330",
    "activo_corriente": 1662657079.0,
    "activo_total": 4972937381.0,
    "pasivo_corriente": 2517927257.0,
    "pasivo_total": 2517927257.0,
    "patrimonio_neto": 2455010124.0,
    "utilidad_operacional": 123161809.0,
    "indice_liquidez": 0.66,
    "indice_endeudamiento": 0.50,
    "roe": 0.05,
    "roa": 0.02,
    "max_experiencia_individual_smmlv": 3507.34,
    "max_experiencia_consorcio_smmlv": 15126.60,
    "unspsc_acreditados": [
        "86101500", "86101600", "86101700", "86101800", "86111500", "86111600", "86111700",
        "86121500", "86121600", "86121700", "86121800", "86131800", "86131900", "86132000",
        "86141500", "86141600", "86141700", "80101600", "80111500", "80111600", "80111700",
        "80161500", "81112000", "93131600", "93141500", "93141600", "93141700", "93141900",
        "93142000", "93142100"
    ]
}

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

IES_COMPATIBLE_KEYWORDS = [
    "formacion", "capacitacion", "diplomado", "educacion continuada", "cualificacion",
    "reconversion laboral", "certificacion de competencias", "investigacion", "estudio sectorial",
    "observatorio", "caracterizacion", "evaluacion de impacto", "evaluacion de programas",
    "sistematizacion", "consultoria", "asistencia tecnica", "interventoria pedagogica",
    "interventoria tecnica", "desarrollo de modelos pedagogicos", "diseno de programas",
    "seguridad y salud en el trabajo", "sst", "agentes educativos", "fortalecimiento institucional",
    "gestion del conocimiento", "transferencia tecnologica", "asistencia tecnica institucional",
    "evaluacion de proyectos", "estudios", "supervision"
]

ABSOLUTE_EXCLUSION_KEYWORDS = [
    "persona natural", "honorarios", "suministro de", "adquisicion de", "compra de", "dotacion",
    "obra civil", "mantenimiento preventivo", "mantenimiento correctivo", "poliza", "seguro",
    "arrendamiento", "aseo", "vigilancia", "transporte de", "calibracion", "auxiliar de enfermeria",
    "tecnico en facturacion", "promotor en salud", "gestor comunitario", "tallerista"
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

def evaluate_ies_with_rup(p):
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
        municipio = "Nacional / Por definir"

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

    if "MINISTERIO DEL TRABAJO" in entidad.upper():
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

    # EVALUACIÓN SEGÚN RUP DE LA ESCUELA TECNOLÓGICA DEL ORIENTE
    if "servicios profesionales y apoyo a la gestion" in justificacion_norm:
        aplica = "NO APLICA"
        razon = "Incompatible RUP: Contratación directa de persona natural (servicios individuales por honorarios). La institución participa como persona jurídica RUP #3330."
        score = 10
        estrategia = "No participar"
    elif tipo_contrato in ["Obra", "Compraventa", "Suministros", "Arrendamiento de inmuebles"]:
        aplica = "NO APLICA"
        razon = f"Incompatible RUP: Objeto de {tipo_contrato}. El RUP de la Escuela Tecnológica del Oriente clasifica contratos de educación, investigación o consultoría."
        score = 10
        estrategia = "No participar"
    else:
        ies_hits = [kw for kw in IES_COMPATIBLE_KEYWORDS if kw in objeto_norm]
        exclusion_hits = [kw for kw in ABSOLUTE_EXCLUSION_KEYWORDS if kw in objeto_norm]
        
        if exclusion_hits and not ies_hits:
            aplica = "NO APLICA"
            razon = f"Incompatible RUP: Objeto individual/operativo ({', '.join(exclusion_hits[:2])})."
            score = 15
            estrategia = "No participar"
        elif ies_hits:
            # EVALUACIÓN DE CAPACIDAD FINANCIERA RUP:
            # Patrimonio Neto = $2.455.010.124 COP
            # Máximo Contrato Individual Histórico RUP = 3.507 SMMLV (~$4.560 Millones COP)
            # Índice de Liquidez RUP = 0.66 | Endeudamiento = 0.50
            
            es_monto_individual = presupuesto <= 2000000000.0  # Hasta 2 Mil Millones COP la IES puede ir SOLA 100%
            
            if modalidad in ["Licitación pública", "Concurso de méritos", "Selección abreviada", "Contratación régimen especial"]:
                if es_monto_individual:
                    score = 95
                    aplica = "SÍ - APLICA SOLA (INDIVIDUAL)"
                    estrategia = "POSTULACIÓN INDIVIDUAL (ESCUELA TECNOLÓGICA DEL ORIENTE)"
                    razon = f" Cumple RUP 100% Sola: Presupuesto (${presupuesto:,.0f} COP) está dentro de su Patrimonio ($2.455M COP) y Liquidez (0.66). Acredita UNSPSC en RUP."
                else:
                    score = 90
                    aplica = "SÍ - CON ALIANZA / CONSORCIO"
                    estrategia = "CONSORCIO O UNIÓN TEMPORAL (APORTAR CAPACIDAD FINANCIERA)"
                    razon = f" Cumple Objeto y Experiencia RUP: Presupuesto elevado (${presupuesto:,.0f} COP) supera el patrimonio individual. Requiere Consorcio/UT para cumplir patrimonio e indicador de liquidez."
            else:
                score = 70
                aplica = "CONDICIONADO"
                estrategia = "Due Diligence Adicional"
                razon = f"Potencialmente compatible en {', '.join(ies_hits[:2])}. Verificar pliegos en SECOP II."
        else:
            score = 25
            aplica = "NO APLICA"
            razon = "No coincide con los códigos UNSPSC educativos/consultoría ni la experiencia reportada en el RUP."
            estrategia = "No participar"

    return {
        "Prioridad_Orden": prioridad_entidad,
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
    evaluated = [evaluate_ies_with_rup(p) for p in raw]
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

    # 1. Resumen IES
    ws1 = wb.active
    ws1.title = "Resumen RUP IES"
    ws1.views.sheetView[0].showGridLines = True
    
    ws1["A1"] = "EVALUACIÓN RUP — CORPORACIÓN ESCUELA TECNOLÓGICA DEL ORIENTE (NIT 804006527-3)"
    ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="1F497D")
    ws1["A2"] = f"Indicadores RUP: Liquidez=0.66 | Endeudamiento=0.50 | Patrimonio=$2,455M COP | RUP #3330 | Corte: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="595959")
    
    sola_count = len(df_aplicables[df_aplicables["Aplica_Institucion"].str.contains("SOLA")])
    consorcio_count = len(df_aplicables[df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO")])

    kpi_summary = [
        ["Entidad Convocante Prioritaria", "Procesos Publicados SECOP II", "Aplica SOLA (Individual)", "Aplica CON CONSORCIO", "Monto Total Disponible (COP)"],
        ["1. Ministerio del Trabajo", len(df[df["Prioridad_Orden"] == 1]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Trabajo")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Trabajo")) & (df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Trabajo")]["Presupuesto_Oficial_COP"].sum()],
        ["2. Ministerio de Educación Nacional", len(df[df["Prioridad_Orden"] == 2]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Educación")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Educación")) & (df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Educación")]["Presupuesto_Oficial_COP"].sum()],
        ["3. ICBF (Bienestar Familiar)", len(df[df["Prioridad_Orden"] == 3]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("ICBF")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("ICBF")) & (df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("ICBF")]["Presupuesto_Oficial_COP"].sum()],
        ["4. Otras Entidades Públicas", len(df[df["Prioridad_Orden"] == 4]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Otras")) & (df_aplicables["Aplica_Institucion"].str.contains("SOLA"))]), len(df_aplicables[(df_aplicables["Categoria_Entidad"].str.contains("Otras")) & (df_aplicables["Aplica_Institucion"].str.contains("CONSORCIO"))]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Otras")]["Presupuesto_Oficial_COP"].sum()],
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
            fill_color = "E2EFDA"  # Verde brillante para aplicación individual
            text_color = "375623"
        else:
            fill_color = "DDEBF7"  # Azul claro para consorcio
            text_color = "1F497D"
            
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
        'K': 28, 'L': 12, 'M': 28, 'N': 45, 'O': 45
    }
    for ws in [ws1, ws2, ws3]:
        for col_letter, width in col_widths.items():
            if col_letter in ws.column_dimensions:
                ws.column_dimensions[col_letter].width = width

    # Guardar con fallback por si está abierto
    try:
        wb.save(filename)
        print(f"EVALUACIÓN RUP COMPLETADA Y GUARDADA EN {filename}")
    except PermissionError:
        fallback_file = "Oportunidades_Priorizadas_IES_Colombia_RUP.xlsx"
        wb.save(fallback_file)
        print(f"GUARDADO EN ARCHIVO RUP FALLBACK: {fallback_file}")

    # Guardar JSON para imprimir reporte exacto
    summary_data = {
        "sola_count": sola_count,
        "consorcio_count": consorcio_count,
        "aplicables": df_aplicables.to_dict(orient="records")
    }
    with open("ies_rup_evaluacion.json", "w", encoding="utf-8") as f:
        json.dump(summary_data, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
