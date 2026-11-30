import requests
import json
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils.dataframe import dataframe_to_rows
from datetime import datetime

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

POSITIVE_KEYWORDS = [
    "formacion", "capacitacion", "educacion", "diplomado", "curso", "taller",
    "investigacion", "estudio", "observatorio", "caracterizacion", "evaluacion",
    "consultoria", "asistencia tecnica", "asesoria", "acompanamiento",
    "interventoria", "supervision", "seguimiento", "seguridad y salud", "sst",
    "psicosocial", "comunitario", "primera infancia", "ambiente", "desarrollo social"
]

NEGATIVE_KEYWORDS = [
    "prestar servicios profesionales para", "prestar servicios de apoyo",
    "persona natural", "honorarios", "suministro de", "adquisicion de",
    "compra de", "dotacion", "obra civil", "mantenimiento preventivo",
    "poliza", "seguro", "arrendamiento", "aseo", "vigilancia",
    "docente", "docente curso", "docente catedra", "profesor", "tallerista",
    "orden de prestacion de servicios", "orden de servicios"
]

def fetch_secop_processes():
    processes = []
    
    # Queries prioritarias optimizadas con timeout
    queries = [
        f"{BASE_URL}?$where=upper(entidad) like '%25MINISTERIO DEL TRABAJO%25' AND estado_del_procedimiento='Publicado'&$limit=50&$order=fecha_de_publicacion_del DESC",
        f"{BASE_URL}?$where=upper(entidad) like '%25INSTITUTO COLOMBIANO DE BIENESTAR FAMILIAR%25' AND estado_del_procedimiento='Publicado'&$limit=50&$order=fecha_de_publicacion_del DESC",
        f"{BASE_URL}?$where=upper(entidad) like '%25ICBF REGIONAL%25' AND estado_del_procedimiento='Publicado'&$limit=50&$order=fecha_de_publicacion_del DESC",
        f"{BASE_URL}?$where=(codigo_principal_de_categoria like '%2586%25' OR codigo_principal_de_categoria like '%2580%25') AND estado_del_procedimiento='Publicado'&$limit=50&$order=fecha_de_publicacion_del DESC"
    ]
    
    seen_ids = set()
    headers = {"User-Agent": "Mozilla/5.0"}
    
    for url in queries:
        try:
            res = requests.get(url, headers=headers, timeout=10)
            if res.status_code == 200:
                items = res.json()
                for item in items:
                    pid = item.get("id_del_proceso") or item.get("referencia_del_proceso")
                    if pid and pid not in seen_ids:
                        seen_ids.add(pid)
                        processes.append(item)
        except Exception as e:
            print(f"Error fetching query: {e}")
            
    print(f"Total de procesos obtenidos de SECOP II: {len(processes)}")
    return processes

def evaluate_process(p):
    entidad = p.get("entidad", "No Definido")
    ref = p.get("referencia_del_proceso") or p.get("id_del_proceso", "N/D")
    nombre = p.get("nombre_del_procedimiento", "") or ""
    descripcion = p.get("descripci_n_del_procedimiento", "") or ""
    objeto = (nombre + " " + descripcion).strip()
    
    modalidad = p.get("modalidad_de_contratacion", "No Definida")
    tipo_contrato = p.get("tipo_de_contrato", "No Definido")
    justificacion = p.get("justificaci_n_modalidad_de", "") or ""
    
    try:
        presupuesto = float(p.get("precio_base", 0))
    except:
        presupuesto = 0.0
        
    fecha_pub = p.get("fecha_de_publicacion_del", "")[:10] if p.get("fecha_de_publicacion_del") else "N/D"
    fecha_cierre = p.get("fecha_de_recepcion_de", "")[:10] if p.get("fecha_de_recepcion_de") else "N/D"
    
    unspsc = p.get("codigo_principal_de_categoria", "N/D")
    url_obj = p.get("urlproceso", {})
    url = url_obj.get("url", "") if isinstance(url_obj, dict) else ""
    
    objeto_norm = objeto.lower().replace("á","a").replace("é","e").replace("í","i").replace("ó","o").replace("ú","u")
    
    # Filtros excluyentes (Persona natural, docentes individuales, suministros, obra)
    if "servicios profesionales y apoyo a la gestion" in justificacion.lower() or "servicios profesionales y apoyo a la gestión" in justificacion.lower() or (("docente" in objeto_norm or "tallerista" in objeto_norm or "profesor" in objeto_norm) and presupuesto < 20000000.0):
        aplica = "NO APLICA"
        razon = "Contratación directa para persona natural (docente / tallerista / honorarios)."
        score = 10
        estrategia = "No participar"
    elif tipo_contrato in ["Obra", "Compraventa", "Suministros", "Arrendamiento de inmuebles"]:
        aplica = "NO APLICA"
        razon = f"Tipo de contrato excluido ({tipo_contrato}). No corresponde a IES."
        score = 15
        estrategia = "No participar"
    else:
        pos_hits = [kw for kw in POSITIVE_KEYWORDS if kw in objeto_norm]
        neg_hits = [kw for kw in NEGATIVE_KEYWORDS if kw in objeto_norm]
        
        if neg_hits and not pos_hits:
            aplica = "NO APLICA"
            razon = f"Objeto no pertinente para IES ({', '.join(neg_hits[:2])})."
            score = 20
            estrategia = "No participar"
        elif pos_hits:
            score = 60 + len(pos_hits) * 8
            if modalidad in ["Licitación pública", "Concurso de méritos", "Selección abreviada"]:
                score += 15
            elif modalidad == "Contratación régimen especial":
                score += 10
                
            score = min(98, score)
            
            if score >= 80:
                aplica = "SÍ - PRIORITARIO"
                estrategia = "Participación Directa" if presupuesto < 3000000000 else "Consorcio / Unión Temporal"
                razon = f"Alta pertinencia IES ({', '.join(pos_hits[:3])}). Cumple requisitos académicos y técnicos."
            elif score >= 65:
                aplica = "SÍ - CON ALIANZA"
                estrategia = "Consorcio o Alianza Académica"
                razon = f"Proceso viable ({', '.join(pos_hits[:2])}). Se recomienda alianza."
            else:
                aplica = "CONDICIONADO"
                estrategia = "Due Diligence Adicional"
                razon = "Requiere análisis detallado de pliegos."
        else:
            score = 45
            aplica = "REVISIÓN MANUAL"
            estrategia = "Analizar Pliegos"
            razon = "Objeto general sin coincidencia clara de keywords. Verificar en SECOP II."
            
    return {
        "Codigo_Proceso": ref,
        "Entidad_Convocante": entidad,
        "Objeto_Contractual": objeto[:250] + ("..." if len(objeto) > 250 else ""),
        "Modalidad_Contratacion": modalidad,
        "Presupuesto_Oficial_COP": presupuesto,
        "Fecha_Publicacion": fecha_pub,
        "Fecha_Cierre": fecha_cierre,
        "UNSPSC": unspsc,
        "Aplica_Institucion": aplica,
        "Indice_IO_IES": score,
        "Estrategia_Recomendada": estrategia,
        "Razon_Evaluacion_Requisitos": razon,
        "Enlace_SECOP_II": url
    }

def main():
    print("Iniciando recolección de datos de SECOP II...")
    raw = fetch_secop_processes()
    
    evaluated = [evaluate_process(p) for p in raw]
    evaluated.sort(key=lambda x: x["Indice_IO_IES"], reverse=True)
    
    df = pd.DataFrame(evaluated)
    filename = "Oportunidades_Contratacion_IES_Colombia.xlsx"
    
    wb = openpyxl.Workbook()
    
    # Hoja 1: Resumen Ejecutivo
    ws_resumen = wb.active
    ws_resumen.title = "Resumen Ejecutivo"
    ws_resumen.views.sheetView[0].showGridLines = True
    
    ws_resumen["A1"] = "SISTEMA DE INTELIGENCIA DE CONTRATACIÓN PÚBLICA — IES COLOMBIA"
    ws_resumen["A1"].font = Font(name="Calibri", size=16, bold=True, color="1F497D")
    ws_resumen["A2"] = f"Reporte Consolidado SECOP II | Generado: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
    ws_resumen["A2"].font = Font(name="Calibri", size=11, italic=True, color="595959")
    
    totales = len(df)
    prioritarias = len(df[df["Aplica_Institucion"] == "SÍ - PRIORITARIO"])
    con_alianza = len(df[df["Aplica_Institucion"] == "SÍ - CON ALIANZA"])
    condicionadas = len(df[df["Aplica_Institucion"] == "CONDICIONADO"])
    no_aplica = len(df[df["Aplica_Institucion"] == "NO APLICA"])
    
    kpi_data = [
        ["Métrica de Inteligencia", "Cantidad de Procesos", "Porcentaje (%)"],
        ["Total Procesos Analizados SECOP II", totales, 1.0],
        ["Oportunidades Prioritarias (Aplicación Directa / Consorcio)", prioritarias, round(prioritarias/totales, 3) if totales else 0],
        ["Oportunidades Viables (Requieren Alianza / Consorcio)", con_alianza, round(con_alianza/totales, 3) if totales else 0],
        ["Oportunidades Condicionadas (Due Diligence)", condicionadas, round(condicionadas/totales, 3) if totales else 0],
        ["Procesos No Aplicables para IES (Persona natural / Obras / Suministros)", no_aplica, round(no_aplica/totales, 3) if totales else 0],
    ]
    
    for r_idx, row in enumerate(kpi_data, start=4):
        for c_idx, val in enumerate(row, start=1):
            cell = ws_resumen.cell(row=r_idx, column=c_idx, value=val)
            if r_idx == 4:
                cell.font = Font(bold=True, color="FFFFFF")
                cell.fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
                cell.alignment = Alignment(horizontal="center")
            else:
                if c_idx == 1:
                    cell.font = Font(bold=True)
                elif c_idx == 3:
                    cell.number_format = "0.0%"
                    
    # Hoja 2: Convocatorias Aplicables IES
    ws_aplicables = wb.create_sheet(title="Convocatorias Aplicables IES")
    ws_aplicables.views.sheetView[0].showGridLines = True
    
    df_aplicables = df[df["Aplica_Institucion"].isin(["SÍ - PRIORITARIO", "SÍ - CON ALIANZA", "CONDICIONADO"])]
    ws_aplicables.append(list(df_aplicables.columns))
    
    header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    
    for col in ws_aplicables[1]:
        col.fill = header_fill
        col.font = header_font
        col.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        
    for row in dataframe_to_rows(df_aplicables, index=False, header=False):
        ws_aplicables.append(row)
        
    thin_border = Border(
        left=Side(style='thin', color='D9D9D9'),
        right=Side(style='thin', color='D9D9D9'),
        top=Side(style='thin', color='D9D9D9'),
        bottom=Side(style='thin', color='D9D9D9')
    )
    
    for row in ws_aplicables.iter_rows(min_row=2, max_row=ws_aplicables.max_row, min_col=1, max_col=ws_aplicables.max_column):
        aplica_val = row[8].value
        if aplica_val == "SÍ - PRIORITARIO":
            fill_color = "E2EFDA"
            text_color = "375623"
        elif aplica_val == "SÍ - CON ALIANZA":
            fill_color = "DDEBF7"
            text_color = "1F497D"
        else:
            fill_color = "FFF2CC"
            text_color = "7F6000"
            
        row[8].fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        row[8].font = Font(bold=True, color=text_color)
        row[4].number_format = "$#,##0"
        
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            
    col_widths = {
        'A': 18, 'B': 30, 'C': 45, 'D': 22, 'E': 18,
        'F': 14, 'G': 14, 'H': 14, 'I': 20, 'J': 14,
        'K': 24, 'L': 40, 'M': 45
    }
    for col_letter, width in col_widths.items():
        if col_letter in ws_aplicables.column_dimensions:
            ws_aplicables.column_dimensions[col_letter].width = width
            
    # Hoja 3: Todos los Procesos
    ws_todos = wb.create_sheet(title="Todos los Procesos SECOP II")
    ws_todos.views.sheetView[0].showGridLines = True
    ws_todos.append(list(df.columns))
    
    for col in ws_todos[1]:
        col.fill = PatternFill(start_color="595959", end_color="595959", fill_type="solid")
        col.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        col.alignment = Alignment(horizontal="center", vertical="center")
        
    for row in dataframe_to_rows(df, index=False, header=False):
        ws_todos.append(row)
        
    for row in ws_todos.iter_rows(min_row=2, max_row=ws_todos.max_row, min_col=1, max_col=ws_todos.max_column):
        row[4].number_format = "$#,##0"
        for cell in row:
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top")

    for col_letter, width in col_widths.items():
        if col_letter in ws_todos.column_dimensions:
            ws_todos.column_dimensions[col_letter].width = width

    wb.save(filename)
    print(f"EXITO: Archivo Excel generado en: {filename}")
    
    # Save a JSON file for quick summary inspection
    df_aplicables_list = df_aplicables.to_dict(orient="records")
    with open("reporte_resumen.json", "w", encoding="utf-8") as f:
        json.dump({
            "totales": totales,
            "prioritarias": prioritarias,
            "con_alianza": con_alianza,
            "condicionadas": condicionadas,
            "no_aplica": no_aplica,
            "aplicables": df_aplicables_list
        }, f, ensure_ascii=False, indent=2)

if __name__ == "__main__":
    main()
