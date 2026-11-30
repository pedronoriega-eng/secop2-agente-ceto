import pandas as pd

excel_file = 'Oportunidades_Priorizadas_IES_Colombia.xlsx'
xl = pd.ExcelFile(excel_file)
print("Hojas en el Excel:", xl.sheet_names)

for sheet in xl.sheet_names:
    df = pd.read_excel(excel_file, sheet_name=sheet)
    # Buscar '399-2026' en todas las columnas
    mask = df.astype(str).apply(lambda x: x.str.contains('399-2026', case=False, na=False)).any(axis=1)
    matches = df[mask]
    if len(matches) > 0:
        print(f"\n[+] ENCONTRADO EN HOJA '{sheet}': {len(matches)} fila(s)")
        print(matches.to_string())
    else:
        print(f"\n[-] No encontrado en hoja '{sheet}'")
