import requests
import json
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

BASE_URL = "https://www.datos.gov.co/resource/p6dx-8zbt.json"

params = {"$where": "referencia_del_proceso like '%SAMC-SVCH-SGG-399-2026%'"}
r = requests.get(BASE_URL, params=params).json()

if r and isinstance(r, list):
    item = r[0]
    
    proceso_evaluado = {
        "Categoria_Entidad": "4. Otras Entidades Públicas (Alcaldía)",
        "Codigo_Proceso": "SAMC-SVCH-SGG-399-2026",
        "Entidad_Convocante": item.get("entidad", "ALCALDIA MUNICIPAL DE VILLA DE LEYVA"),
        "Municipio_Ejecucion": "Villa de Leyva (Boyacá)",
        "Objeto_Contractual": item.get("nombre_del_procedimiento"),
        "Modalidad_Contratacion": item.get("modalidad_de_contratacion"),
        "Presupuesto_Oficial_COP": float(item.get("precio_base", 36000000)),
        "Fecha_Publicacion": item.get("fecha_de_publicacion_del")[:10] if item.get("fecha_de_publicacion_del") else "2026-09-02",
        "Fecha_Cierre": item.get("fecha_de_recepcion_de")[:10] if item.get("fecha_de_recepcion_de") else "2026-09-09",
        "UNSPSC": item.get("codigo_principal_de_categoria", "V1.80101500"),
        "Aplica_Institucion": "SÍ - CON ALIANZA / CONSULTORÍA IES",
        "Indice_IO_IES": 78,
        "Estrategia_Recomendada": "Consorcio o Alianza Académica (Asistencia Técnica)",
        "Justificacion_Requisitos_IES": "Compatible IES: Selección Abreviada de Menor Cuantía para asesoría y acompañamiento técnico institucional en la Secretaría General y de Gobierno.",
        "Enlace_SECOP_II": "https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=CO1.NTC.10815432"
    }
    
    print("PROCESO EVALUADO:")
    print(json.dumps(proceso_evaluado, indent=2, ensure_ascii=False))

    filename = "Oportunidades_Priorizadas_IES_Colombia.xlsx"
    try:
        wb = openpyxl.load_workbook(filename)
        ws_app = wb["Convocatorias Aplicables IES"]
        
        # Insertar fila
        new_row = [
            proceso_evaluado["Categoria_Entidad"],
            proceso_evaluado["Codigo_Proceso"],
            proceso_evaluado["Entidad_Convocante"],
            proceso_evaluado["Municipio_Ejecucion"],
            proceso_evaluado["Objeto_Contractual"],
            proceso_evaluado["Modalidad_Contratacion"],
            proceso_evaluado["Presupuesto_Oficial_COP"],
            proceso_evaluado["Fecha_Publicacion"],
            proceso_evaluado["Fecha_Cierre"],
            proceso_evaluado["UNSPSC"],
            proceso_evaluado["Aplica_Institucion"],
            proceso_evaluado["Indice_IO_IES"],
            proceso_evaluado["Estrategia_Recomendada"],
            proceso_evaluado["Justificacion_Requisitos_IES"],
            proceso_evaluado["Enlace_SECOP_II"]
        ]
        
        ws_app.insert_rows(2) # Insert at top of data
        for c_idx, val in enumerate(new_row, start=1):
            ws_app.cell(row=2, column=c_idx, value=val)
            
        wb.save(filename)
        print(f"Insertado exitosamente en Excel {filename}")
    except Exception as e:
        print(f"Error actualizando Excel: {e}")
