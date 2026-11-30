import requests
import json
import re
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from datetime import datetime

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
    # Eliminar cualquier caracter no imprimible o nulo que rompa el XML de Excel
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
        offset = 0
        limit = 500
        while True:
            params = {
                "$where": f"{where_clause} AND estado_del_procedimiento='Publicado'",
                "$limit": limit,
                "$offset": offset,
                "$order": "fecha_de_publicacion_del DESC"
            }
            try:
                r = requests.get(BASE_URL, params=params, headers=headers, timeout=20)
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

    print(f"Total procesos recuperados: {len(processes)}")
    return processes

def evaluate_ies_compatibility(p):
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
    
    unspsc = clean_str(p.get("codigo_principal_de_categoria", "N/D"))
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

    if "servicios profesionales y apoyo a la gestion" in justificacion_norm:
        aplica = "NO APLICA"
        razon = "Incompatible: Contratación directa de persona natural (servicios individuales de honorarios)."
        score = 10
        estrategia = "No participar"
    elif tipo_contrato in ["Obra", "Compraventa", "Suministros", "Arrendamiento de inmuebles"]:
        aplica = "NO APLICA"
        razon = f"Incompatible: Objeto de {tipo_contrato}. Las IES ejecutan contratos de educación, investigación o consultoría."
        score = 10
        estrategia = "No participar"
    else:
        ies_hits = [kw for kw in IES_COMPATIBLE_KEYWORDS if kw in objeto_norm]
        exclusion_hits = [kw for kw in ABSOLUTE_EXCLUSION_KEYWORDS if kw in objeto_norm]
        
        if exclusion_hits and not ies_hits:
            aplica = "NO APLICA"
            razon = f"Incompatible: Objeto operativo/individual ({', '.join(exclusion_hits[:2])})."
            score = 15
            estrategia = "No participar"
        elif ies_hits:
            if modalidad in ["Licitación pública", "Concurso de méritos", "Selección abreviada", "Contratación régimen especial"]:
                if presupuesto >= 100000000:
                    score = 90 + len(ies_hits) * 2
                    score = min(100, score)
                    aplica = "SÍ - PARTICIPACIÓN DIRECTA" if presupuesto <= 3000000000 else "SÍ - CON ALIANZA / CONSORCIO"
                    estrategia = "Participación Directa (IES)" if presupuesto <= 3000000000 else "Consorcio o Unión Temporal"
                    razon = f"100% Compatible IES: Requiere capacidades de {', '.join(ies_hits[:3])}."
                else:
                    score = 75 + len(ies_hits) * 3
                    score = min(85, score)
                    aplica = "SÍ - CON ALIANZA"
                    estrategia = "Consorcio o Alianza Académica"
                    razon = f"Compatible IES: Objeto enfocado en {', '.join(ies_hits[:2])}."
            else:
                score = 65
                aplica = "CONDICIONADO"
                estrategia = "Due Diligence Adicional"
                razon = f"Potencialmente compatible en {', '.join(ies_hits[:2])}."
        else:
            score = 25
            aplica = "NO APLICA"
            razon = "No se identifican requerimientos universitarios de docencia, investigación o consultoría."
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
    evaluated = [evaluate_ies_compatibility(p) for p in raw]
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

    # Construcción 100% pura con OpenPyXL desde cero (sin sobreescribir ni usar pandas writer de dos pasos)
    wb = openpyxl.Workbook()
    
    # Estilos compartidos
    header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    sub_header_fill = PatternFill(start_color="595959", end_color="595959", fill_type="solid")
    
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )

    # 1. Hoja Resumen IES (máx 31 chars)
    ws1 = wb.active
    ws1.title = "Resumen IES"
    ws1.views.sheetView[0].showGridLines = True
    
    ws1["A1"] = "SISTEMA DE INTELIGENCIA DE CONTRATACIÓN PÚBLICA PARA IES EN COLOMBIA"
    ws1["A1"].font = Font(name="Calibri", size=15, bold=True, color="1F497D")
    ws1["A2"] = f"BÚSQUEDA EXHAUSTIVA SECOP II | Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws1["A2"].font = Font(name="Calibri", size=11, italic=True, color="595959")
    
    kpi_summary = [
        ["Entidad Convocante Prioritaria", "Procesos Publicados SECOP II", "Convocatorias 100% Compatibles IES", "Monto Total Disponible (COP)"],
        ["1. Ministerio del Trabajo", len(df[df["Prioridad_Orden"] == 1]), len(df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Trabajo")]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Trabajo")]["Presupuesto_Oficial_COP"].sum()],
        ["2. Ministerio de Educación Nacional", len(df[df["Prioridad_Orden"] == 2]), len(df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Educación")]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Educación")]["Presupuesto_Oficial_COP"].sum()],
        ["3. ICBF (Bienestar Familiar)", len(df[df["Prioridad_Orden"] == 3]), len(df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("ICBF")]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("ICBF")]["Presupuesto_Oficial_COP"].sum()],
        ["4. Otras Entidades Públicas", len(df[df["Prioridad_Orden"] == 4]), len(df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Otras")]), df_aplicables[df_aplicables["Categoria_Entidad"].str.contains("Otras")]["Presupuesto_Oficial_COP"].sum()],
        ["TOTAL GENERAL", len(df), len(df_aplicables), df_aplicables["Presupuesto_Oficial_COP"].sum()]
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
                if c_idx == 4:
                    cell.number_format = "$#,##0"
            else:
                if c_idx == 1:
                    cell.font = Font(bold=True)
                elif c_idx in [2, 3]:
                    cell.alignment = Alignment(horizontal="center")
                elif c_idx == 4:
                    cell.number_format = "$#,##0"

    # 2. Hoja Convocatorias Aplicables IES (28 chars)
    ws2 = wb.create_sheet(title="Convocatorias Aplicables IES")
    ws2.views.sheetView[0].showGridLines = True
    
    headers_aplicables = [
        "Categoría Entidad", "Código Proceso", "Entidad Convocante", "Municipio Ejecución",
        "Objeto Contractual", "Modalidad Contratación", "Presupuesto Oficial (COP)",
        "Fecha Publicación", "Fecha Cierre", "UNSPSC", "Aplica Institución",
        "Índice IO-IES", "Estrategia Recomendada", "Justificación Requisitos", "Enlace SECOP II"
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
        fill_color = "E2EFDA" if "DIRECTA" in aplica_val else "DDEBF7"
        text_color = "375623" if "DIRECTA" in aplica_val else "1F497D"
        
        row[10].fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        row[10].font = Font(bold=True, color=text_color)
        row[6].number_format = "$#,##0"
        
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top", wrap_text=True)

    # 3. Hoja Matriz Completa SECOP II (24 chars)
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
        'K': 24, 'L': 12, 'M': 28, 'N': 45, 'O': 45
    }
    for ws in [ws1, ws2, ws3]:
        for col_letter, width in col_widths.items():
            if col_letter in ws.column_dimensions:
                ws.column_dimensions[col_letter].width = width

    wb.save(filename)
    print(f"EXITO TOTAL: Libro Excel generado limpio en {filename}")

if __name__ == "__main__":
    main()
