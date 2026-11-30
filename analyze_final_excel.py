import openpyxl
import json

excel_path = 'Oportunidades_Priorizadas_IES_Colombia_final.xlsx'
wb = openpyxl.load_workbook(excel_path, data_only=True)
print("Sheet names:", wb.sheetnames)

sheet_info = {}

for sheet_name in wb.sheetnames:
    ws = wb[sheet_name]
    rows_data = []
    for row in ws.iter_rows(values_only=True):
        if any(row):
            rows_data.append(list(row))
    
    print(f"\n================ SHEET: {sheet_name} ================")
    print(f"Total non-empty rows: {len(rows_data)}")
    for r in rows_data[:20]: # print first 20 rows
        print(r)
    
    sheet_info[sheet_name] = {
        "total_rows": len(rows_data),
        "sample": rows_data[:30]
    }

wb.close()

with open("final_excel_analysis.json", "w", encoding="utf-8") as f:
    json.dump(sheet_info, f, ensure_ascii=False, indent=2, default=str)

print("\nAnalysis saved to final_excel_analysis.json successfully.")
