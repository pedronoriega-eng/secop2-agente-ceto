import pandas as pd
import json

excel_path = 'Oportunidades_Priorizadas_IES_Colombia.xlsx'
xl = pd.ExcelFile(excel_path)
print("Sheet names:", xl.sheet_names)

resumen_dict = {}

for sheet in xl.sheet_names:
    df = xl.parse(sheet)
    resumen_dict[sheet] = {
        "rows": len(df),
        "columns": df.columns.tolist()
    }
    print(f"\n--- SHEET: {sheet} --- ({len(df)} rows)")
    print("Columns:", df.columns.tolist())
    
    for col in df.columns:
        if any(k in str(col).lower() for k in ['aplica', 'dictamen', 'estrategia', 'clasifica', 'estado']):
            print(f"Value counts for column '{col}':")
            print(df[col].value_counts(dropna=False))

# Let's inspect the last sheet (usually Matriz Completa) to get exact numbers
last_sheet = xl.sheet_names[-1]
df_completa = xl.parse(last_sheet)
dictamen_col = [c for c in df_completa.columns if 'aplica' in str(c).lower() or 'dictamen' in str(c).lower()][0]

total_consultadas = len(df_completa)
vc = df_completa[dictamen_col].value_counts()

print("\n================ DETAILED STATS ================")
print(f"Total Convocatorias Consultadas: {total_consultadas}")

sola_mask = df_completa[dictamen_col].astype(str).str.contains("SOLA|DIRECTA|INDIVIDUAL", case=False, na=False)
convenio_mask = df_completa[dictamen_col].astype(str).str.contains("CONVENIO|CONSORCIO|ALIANZA", case=False, na=False)
condicionado_mask = df_completa[dictamen_col].astype(str).str.contains("CONDICIONADO|DUE DILIGENCE", case=False, na=False)
no_aplica_mask = df_completa[dictamen_col].astype(str).str.contains("NO APLICA", case=False, na=False)

sola_count = int(sola_mask.sum())
convenio_count = int(convenio_mask.sum())
condicionado_count = int(condicionado_mask.sum())
no_aplica_count = int(no_aplica_mask.sum())

print(f"Participación SOLA (Individual): {sola_count}")
print(f"Participación EN CONVENIO / CONSORCIO / ALIANZA: {convenio_count}")
print(f"Participación CONDICIONADA: {condicionado_count}")
print(f"NO APLICA: {no_aplica_count}")

# Save results to a json file to read cleanly
out_data = {
    "total_consultadas": total_consultadas,
    "sola_count": sola_count,
    "convenio_count": convenio_count,
    "condicionado_count": condicionado_count,
    "no_aplica_count": no_aplica_count,
    "sheet_names": xl.sheet_names,
    "breakdown": vc.to_dict()
}

with open("stats_summary.json", "w", encoding="utf-8") as f:
    json.dump(out_data, f, ensure_ascii=False, indent=2)

print("\nSaved stats_summary.json successfully.")
