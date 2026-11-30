import fitz # PyMuPDF
import os

pdf_filename = "Convocatorias SECOP_2026.pdf"
doc = fitz.open(pdf_filename)
print(f"Total pages in generated PDF ({pdf_filename}): {len(doc)}")

output_dir = "pdf_preview"
os.makedirs(output_dir, exist_ok=True)

for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=150)
    img_path = os.path.join(output_dir, f"slide_{i+1}.png")
    pix.save(img_path)
    print(f"Saved slide preview: {img_path}")

doc.close()
print("PDF preview rendering completed.")
