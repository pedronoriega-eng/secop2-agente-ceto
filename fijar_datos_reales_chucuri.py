import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

REAL_CHUCURI_DATA = [
    "4. Alcaldías y Municipios",
    "SAMC-SVCH-SGG-399-2026",
    "MUNICIPIO DE SAN VICENTE DE CHUCURÍ",
    "San Vicente de Chucurí (Santander)",
    "PRESTACIÓN DE SERVICIOS DE APOYO LOGÍSTICO PARA EL DESARROLLO DE ACTIVIDADES CONTEMPLADAS EN EL PLAN DE BIENESTAR LABORAL Y DEL PLAN DE CAPACITACIÓN PARA LOS FUNCIONARIOS DEL MUNICIPIO DE SAN VICENTE DE CHUCURÍ S.",
    "Selección Abreviada de Menor Cuantía",
    103766000.0,
    "2026-08-31",
    "2026-09-04",
    "93131608",
    "SÍ - APLICA SOLA (INDIVIDUAL)",
    95,
    "POSTULACIÓN INDIVIDUAL (ESCUELA TECNOLÓGICA DEL ORIENTE)",
    "Cumple RUP 100% Sola: Selección Abreviada de Menor Cuantía para el Plan de Capacitación y Bienestar Laboral municipal. Presupuesto ($103.7M COP) respaldado 100% por Patrimonio ($2.455M COP). UNSPSC 93131608 acreditado en RUP #3330.",
    "https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=CO1.NTC.10807589"
]

targets = ["Oportunidades_Priorizadas_IES_Colombia.xlsx", "Oportunidades_Priorizadas_IES_Colombia_Actualizado.xlsx"]

for filename in targets:
    try:
        wb = openpyxl.load_workbook(filename)
        ws_app = wb["Convocatorias Aplicables IES"]
        
        # Eliminar cualquier fila previa de 399
        rows_to_keep = []
        for row in ws_app.iter_rows(min_row=2, values_only=True):
            cod = str(row[1]) if row[1] else ""
            if "399-2026" in cod or "SAMC-SVCH" in cod:
                continue
            rows_to_keep.append(list(row))
            
        ws_app.delete_rows(2, ws_app.max_row)
        
        # Insertar San Vicente de Chucurí en Fila 2
        ws_app.append(REAL_CHUCURI_DATA)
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

        wb.save(filename)
        print(f"GUARDADO EXITOSO DE SAN VICENTE DE CHUCURÍ EN: {filename}")
    except Exception as e:
        print(f"No se pudo guardar en {filename}: {e}")
