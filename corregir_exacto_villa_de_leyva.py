import requests
import json
import re
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from datetime import datetime

VILLA_LEYVA_PROCESO = {
    "Categoria_Entidad": "4. Alcaldías y Municipios",
    "Codigo_Proceso": "SAMC-SVCH-SGG-399-2026",
    "Entidad_Convocante": "ALCALDIA MUNICIPAL DE VILLA DE LEYVA",
    "Municipio_Ejecucion": "Villa de Leyva (Boyacá)",
    "Objeto_Contractual": "PRESTAR SERVICIOS DE ASESORIA Y ACOMPAÑAMIENTO TECNICO EN LA SECRETARIA GENERAL Y DE GOBIERNO DEL MUNICIPIO DE VILLA DE LEYVA",
    "Modalidad_Contratacion": "Selección abreviada de menor cuantía",
    "Presupuesto_Oficial_COP": 36000000.0,
    "Fecha_Publicacion": "2026-09-02",
    "Fecha_Cierre": "2026-09-09",
    "UNSPSC": "80101500",
    "Aplica_Institucion": "SÍ - APLICA SOLA (INDIVIDUAL)",
    "Indice_IO_IES": 95,
    "Estrategia_Recomendada": "POSTULACIÓN INDIVIDUAL (ESCUELA TECNOLÓGICA DEL ORIENTE)",
    "Justificacion_Requisitos_IES": "Cumple RUP 100% Sola: Selección Abreviada de Menor Cuantía para asesoría y acompañamiento técnico institucional en Secretaría de Gobierno. Presupuesto ($36M COP) respaldado 100% por Patrimonio ($2.455M COP). UNSPSC 80101500 acreditado en RUP #3330.",
    "Enlace_SECOP_II": "https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=CO1.NTC.10815432"
}

filename = "Oportunidades_Priorizadas_IES_Colombia.xlsx"
fallback_file = "Oportunidades_Priorizadas_IES_Colombia_Actualizado.xlsx"

for target in [filename, fallback_file]:
    try:
        wb = openpyxl.load_workbook(target)
        ws_app = wb["Convocatorias Aplicables IES"]
        
        rows_to_keep = []
        for row in ws_app.iter_rows(min_row=2, values_only=True):
            cod = str(row[1]) if row[1] else ""
            ent = str(row[2]) if row[2] else ""
            obj = str(row[4]) if row[4] else ""
            
            # Eliminar proceso confundido de Ipiales (auxiliar de enfermería)
            if "IPIALES" in ent.upper() or "AUXILIAR DE ENFERMERIA" in obj.upper():
                continue
            if "SAMC-SVCH-SGG-399-2026" in cod or "VILLA DE LEYVA" in ent.upper():
                continue
                
            rows_to_keep.append(list(row))
            
        ws_app.delete_rows(2, ws_app.max_row)
        
        row_leyva = [
            VILLA_LEYVA_PROCESO["Categoria_Entidad"],
            VILLA_LEYVA_PROCESO["Codigo_Proceso"],
            VILLA_LEYVA_PROCESO["Entidad_Convocante"],
            VILLA_LEYVA_PROCESO["Municipio_Ejecucion"],
            VILLA_LEYVA_PROCESO["Objeto_Contractual"],
            VILLA_LEYVA_PROCESO["Modalidad_Contratacion"],
            VILLA_LEYVA_PROCESO["Presupuesto_Oficial_COP"],
            VILLA_LEYVA_PROCESO["Fecha_Publicacion"],
            VILLA_LEYVA_PROCESO["Fecha_Cierre"],
            VILLA_LEYVA_PROCESO["UNSPSC"],
            VILLA_LEYVA_PROCESO["Aplica_Institucion"],
            VILLA_LEYVA_PROCESO["Indice_IO_IES"],
            VILLA_LEYVA_PROCESO["Estrategia_Recomendada"],
            VILLA_LEYVA_PROCESO["Justificacion_Requisitos_IES"],
            VILLA_LEYVA_PROCESO["Enlace_SECOP_II"]
        ]
        
        ws_app.append(row_leyva)
        for r in rows_to_keep:
            ws_app.append(r)
            
        header_fill = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        thin_border = Border(
            left=Side(style='thin', color='D9D9D9'),
            right=Side(style='thin', color='D9D9D9'),
            top=Side(style='thin', color='D9D9D9'),
            bottom=Side(style='thin', color='D9D9D9')
        )
        
        for row in ws_app.iter_rows(min_row=2, max_row=ws_app.max_row, min_col=1, max_col=ws_app.max_column):
            aplica_val = str(row[10].value)
            fill_color = "E2EFDA" if "SOLA" in aplica_val else "DDEBF7"
            text_color = "375623" if "SOLA" in aplica_val else "1F497D"
            
            row[10].fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
            row[10].font = Font(bold=True, color=text_color)
            row[6].number_format = "$#,##0"
            
            for cell in row:
                cell.border = thin_border
                cell.alignment = Alignment(vertical="top", wrap_text=True)

        wb.save(target)
        print(f"GUARDADO EXITOSO EN: {target}")
    except Exception as e:
        print(f"No se pudo guardar en {target}: {e}")
