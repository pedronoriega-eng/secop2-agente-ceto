import pandas as pd

excel_file = 'Oportunidades_Priorizadas_IES_Colombia.xlsx'
xl = pd.ExcelFile(excel_file)
print(f"Buscando 'SAMC-SVCH-SGG-399-2026' en el archivo: {excel_file}")
print("Hojas encontradas:", xl.sheet_names)

for sheet in xl.sheet_names:
    df = pd.read_excel(excel_file, sheet_name=sheet)
    for idx, row in df.iterrows():
        row_str = ' '.join(str(val) for val in row.values)
        if '399-2026' in row_str or 'SAMC-SVCH-SGG' in row_str:
            excel_line = idx + 2 # Fila 1 es encabezado
            print(f"\n[+] HOJA: '{sheet}'")
            print(f"    --> LÍNEA / FILA EXCEL EXACTA: FILA {excel_line}")
            print(f"    --> Código registrado: {row.iloc[1]}")
            print(f"    --> Entidad: {row.iloc[2]}")
            print(f"    --> Municipio: {row.iloc[3]}")
            print(f"    --> Dictamen: {row.iloc[10]}")
