import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

filename = "Oportunidades_Priorizadas_IES_Colombia_Actualizado.xlsx"

try:
    wb = openpyxl.load_workbook(filename)
    ws = wb["Convocatorias Aplicables IES"]
    
    # Fila a insertar al inicio de la tabla
    row_data = [
        "4. Otras Entidades Públicas (Alcaldía)",
        "SAMC-SVCH-SGG-399-2026",
        "ALCALDIA MUNICIPAL DE VILLA DE LEYVA",
        "Villa de Leyva (Boyacá)",
        "PRESTAR SERVICIOS DE ASESORIA Y ACOMPAÑAMIENTO TECNICO EN LA SECRETARIA GENERAL Y DE GOBIERNO DEL MUNICIPIO DE VILLA DE LEYVA",
        "Selección abreviada de menor cuantía",
        36000000.0,
        "2026-09-02",
        "2026-09-09",
        "V1.80101500",
        "SÍ - CON ALIANZA / CONSULTORÍA IES",
        81,
        "Consorcio o Alianza Académica (Asistencia Técnica)",
        "Compatible IES: Selección Abreviada de Menor Cuantía para asesoría y acompañamiento técnico institucional en la Secretaría General y de Gobierno.",
        "https://community.secop.gov.co/Public/Tendering/OpportunityDetail/Index?noticeUID=CO1.NTC.10815432"
    ]
    
    # Verificar si ya está en el archivo
    already_exists = False
    for r in ws.iter_rows(min_row=2, max_col=2, values_only=True):
        if r[1] == "SAMC-SVCH-SGG-399-2026":
            already_exists = True
            break
            
    if not already_exists:
        ws.insert_rows(2)
        header_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
        header_font = Font(name="Calibri", size=11, bold=True, color="375623")
        thin_border = Border(
            left=Side(style='thin', color='D9D9D9'),
            right=Side(style='thin', color='D9D9D9'),
            top=Side(style='thin', color='D9D9D9'),
            bottom=Side(style='thin', color='D9D9D9')
        )
        
        for col_idx, val in enumerate(row_data, start=1):
            cell = ws.cell(row=2, column=col_idx, value=val)
            cell.border = thin_border
            cell.alignment = Alignment(vertical="top", wrap_text=True)
            if col_idx == 7:
                cell.number_format = "$#,##0"
            if col_idx == 11:
                cell.fill = header_fill
                cell.font = header_font
                
        wb.save(filename)
        print("ÉXITO: Proceso SAMC-SVCH-SGG-399-2026 insertado en la Fila 2 de la hoja 'Convocatorias Aplicables IES'")
    else:
        print("El proceso ya estaba en el archivo Excel.")
        
except Exception as e:
    print(f"Error actualizando el archivo: {e}")
