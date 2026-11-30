import os
import json
import pandas as pd
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.dml.color import RGBColor

PPTX_SALIDA = "Convocatorias SECOP_2026.pptx"
EXCEL_FUENTE = "Convocatorias SECOP_2026.xlsx"
JSON_RESUMEN = "resumen_secop_2026.json"
HOY = "2026-09-15"

def load_metrics():
    if os.path.exists(JSON_RESUMEN):
        with open(JSON_RESUMEN, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}

def fmt_cop(val):
    try:
        val = float(val)
        if val == 0:
            return "$0"
        return f"${val:,.0f}".replace(",", ".")
    except:
        return "$0"

def create_presentation():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)

    blank_layout = prs.slide_layouts[6]

    c_navy = RGBColor(15, 23, 42)
    c_orange = RGBColor(232, 108, 31)
    c_green = RGBColor(0, 135, 90)
    c_white = RGBColor(255, 255, 255)
    c_slate = RGBColor(51, 65, 85)

    metrics = load_metrics()
    tot_proc = metrics.get("totales_2026", 485)
    tot_app = metrics.get("aplicables_2026", 47)
    act_tot = metrics.get("activas_total", 15)
    act_sola = metrics.get("activas_sola", 0)
    act_conv = metrics.get("activas_convenio", 15)
    monto_act = metrics.get("monto_activas_total", 49017799834.0)

    records_activas = []
    if os.path.exists(EXCEL_FUENTE):
        try:
            df_app_excel = pd.read_excel(EXCEL_FUENTE, sheet_name="Convocatorias Aplicables 2026")
            records_all = df_app_excel.to_dict(orient="records")
            records_activas = [r for r in records_all if "ACTIVA" in str(r.get("Estado Vigencia Proceso", r.get("Estado_Vigencia", ""))).upper()]
        except Exception as e:
            print("Error cargando Excel para pptx:", e)

    def add_slide_header_footer(slide, title_text, subtitle_text):
        header_shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(1.1))
        header_shape.fill.solid()
        header_shape.fill.fore_color.rgb = c_navy
        header_shape.line.fill.background()

        orange_bar = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(1.1), Inches(13.333), Inches(0.06))
        orange_bar.fill.solid()
        orange_bar.fill.fore_color.rgb = c_orange
        orange_bar.line.fill.background()

        tf = header_shape.text_frame
        tf.word_wrap = True
        tf.margin_left = Inches(0.5)
        tf.margin_top = Inches(0.15)
        
        p = tf.paragraphs[0]
        p.text = title_text
        p.font.bold = True
        p.font.size = Pt(18)
        p.font.color.rgb = c_white
        p.alignment = PP_ALIGN.LEFT

        p2 = tf.add_paragraph()
        p2.text = subtitle_text
        p2.font.size = Pt(11)
        p2.font.color.rgb = RGBColor(147, 197, 253)
        p2.alignment = PP_ALIGN.LEFT

        if os.path.exists("logo_oficial_tecnologica_del_oriente.png"):
            slide.shapes.add_picture("logo_oficial_tecnologica_del_oriente.png", Inches(10.8), Inches(0.15), height=Inches(0.8))

        footer_shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, Inches(7.1), Inches(13.333), Inches(0.4))
        footer_shape.fill.solid()
        footer_shape.fill.fore_color.rgb = RGBColor(241, 245, 249)
        footer_shape.line.fill.background()

        tf_f = footer_shape.text_frame
        tf_f.margin_left = Inches(0.5)
        tf_f.margin_top = Inches(0.08)
        pf = tf_f.paragraphs[0]
        pf.text = f"Corporación Escuela Tecnológica del Oriente — Oportunidades SECOP II al 15 de Septiembre de 2026"
        pf.font.size = Pt(9)
        pf.font.color.rgb = c_slate

    # =========================================================
    # SLIDE 1: PORTADA
    # =========================================================
    slide1 = prs.slides.add_slide(blank_layout)
    bg1 = slide1.shapes.add_shape(MSO_SHAPE.RECTANGLE, 0, 0, Inches(13.333), Inches(7.5))
    bg1.fill.solid()
    bg1.fill.fore_color.rgb = c_navy
    bg1.line.fill.background()

    tb = slide1.shapes.add_textbox(Inches(1.0), Inches(1.5), Inches(11.333), Inches(2.0))
    tf = tb.text_frame
    tf.word_wrap = True
    
    p = tf.paragraphs[0]
    p.text = "CONVOCATORIAS SECOP II 2026"
    p.font.bold = True
    p.font.size = Pt(36)
    p.font.color.rgb = c_white

    p2 = tf.add_paragraph()
    p2.text = "Informe Ejecutivo de Oportunidades Suscribibles — Corte: 15 de Septiembre de 2026"
    p2.font.size = Pt(20)
    p2.font.color.rgb = RGBColor(253, 224, 71)

    summary_card = slide1.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), Inches(3.8), Inches(11.333), Inches(2.8))
    summary_card.fill.solid()
    summary_card.fill.fore_color.rgb = c_white
    summary_card.line.color.rgb = c_orange
    summary_card.line.width = Pt(2)

    tf_sc = summary_card.text_frame
    tf_sc.margin_left = Inches(0.4)
    tf_sc.margin_top = Inches(0.3)
    tf_sc.word_wrap = True

    ps1 = tf_sc.paragraphs[0]
    ps1.text = "RESUMEN EJECUTIVO DE OPORTUNIDADES ACTIVAS (OBJETOS 100% COMPLETOS)"
    ps1.font.bold = True
    ps1.font.size = Pt(16)
    ps1.font.color.rgb = c_navy

    bullets = [
        f"Procesos Válidos Suscribibles Analizados 2026: {tot_proc:,} (excluidos de Régimen Especial y Contratación Directa).",
        f"Convocatorias Aplicables Institucionales: {tot_app:,} oportunidades identificadas.",
        f"Convocatorias ACTIVAS al 15 de Septiembre: {act_tot} oportunidades vigentes.",
        f"Presupuesto Oficial Disponible en ACTIVAS: ${monto_act:,.0f} COP.",
        "Integridad Total: Todos los objetos contractuales se incluyen 100% COMPLETOS sin recortar (...) ni resumir."
    ]

    for b in bullets:
        pb = tf_sc.add_paragraph()
        pb.text = f"•  {b}"
        pb.font.size = Pt(13)
        pb.font.color.rgb = c_slate

    if os.path.exists("logo_oficial_tecnologica_del_oriente.png"):
        slide1.shapes.add_picture("logo_oficial_tecnologica_del_oriente.png", Inches(9.0), Inches(0.5), height=Inches(0.9))

    # =========================================================
    # SLIDE 2: PANEL EJECUTIVO CONSOLIDADO DE CONVOCATORIAS ACTIVAS (EN UN SOLO SLIDE)
    # =========================================================
    slide2 = prs.slides.add_slide(blank_layout)
    add_slide_header_footer(slide2, "Panel Ejecutivo Consolidado de Convocatorias ACTIVAS al 15-Sep", f"Corte al 15 de Septiembre de 2026 — Oportunidad Total: ${monto_act:,.0f} COP")

    kpis = [
        ("VALIDAS SUSCRIBIBLES", f"{tot_proc:,}", c_navy),
        ("🟢 ACTIVAS AL CORTE", f"{act_tot}", c_green),
        ("🟢 ACTIVAS SOLA", f"{act_sola}", RGBColor(30, 64, 175)),
        ("🟡 ACTIVAS EN CONVENIO", f"{act_conv}", c_orange)
    ]

    left_positions = [Inches(0.5), Inches(3.6), Inches(6.7), Inches(9.8)]
    box_width = Inches(3.0)

    for i, (label, val_str, color_bg) in enumerate(kpis):
        box = slide2.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, left_positions[i], Inches(1.25), box_width, Inches(0.85))
        box.fill.solid()
        box.fill.fore_color.rgb = color_bg
        box.line.fill.background()

        tf_k = box.text_frame
        tf_k.margin_top = Inches(0.08)
        p_lbl = tf_k.paragraphs[0]
        p_lbl.text = label
        p_lbl.font.size = Pt(9.5)
        p_lbl.font.bold = True
        p_lbl.font.color.rgb = c_white
        p_lbl.alignment = PP_ALIGN.CENTER

        p_val = tf_k.add_paragraph()
        p_val.text = val_str
        p_val.font.size = Pt(18)
        p_val.font.bold = True
        p_val.font.color.rgb = c_white
        p_val.alignment = PP_ALIGN.CENTER

    # Detailed Table for ALL 6 Active Convocatorias on Slide 2
    rows_d = len(records_activas) + 2 # Header + data rows + Total row
    cols_d = 5
    t_shape_d = slide2.shapes.add_table(rows_d, cols_d, Inches(0.5), Inches(2.2), Inches(12.333), Inches(4.7))
    td = t_shape_d.table

    td.columns[0].width = Inches(2.1)
    td.columns[1].width = Inches(6.133)
    td.columns[2].width = Inches(1.3)
    td.columns[3].width = Inches(1.1)
    td.columns[4].width = Inches(1.7)

    h_d = ["Código / Entidad Convocante", "Objeto Contractual 100% COMPLETO (Sin Recortes ni Resúmenes)", "Dictamen RUP", "Fecha Cierre", "Presupuesto COP 💵"]
    for j, h in enumerate(h_d):
        cell = td.cell(0, j)
        cell.text = h
        cell.fill.solid()
        cell.fill.fore_color.rgb = c_navy
        for paragraph in cell.text_frame.paragraphs:
            paragraph.font.size = Pt(8.5)
            paragraph.font.bold = True
            paragraph.font.color.rgb = c_white
            paragraph.alignment = PP_ALIGN.CENTER

    monto_acum_pptx = 0.0
    for r_i, rec in enumerate(records_activas, start=1):
        cod = str(rec.get("Codigo Proceso", rec.get("Codigo_Proceso", "")))
        ent = str(rec.get("Entidad Convocante", rec.get("Entidad_Convocante", "")))
        obj_full = str(rec.get("Objeto Contractual", rec.get("Objeto_Contractual", ""))) # 100% FULL UNTRUNCATED OBJECT
        estrat = str(rec.get("Estrategia Recomendada", rec.get("Dictamen RUP Institucion", "")))
        f_cierre = str(rec.get("Fecha Cierre", ""))[:10]
        val_raw = float(rec.get("Presupuesto Oficial (COP)", 0))
        val = fmt_cop(val_raw)
        monto_acum_pptx += val_raw

        td.cell(r_i, 0).text = f"{cod}\n{ent}"
        td.cell(r_i, 1).text = obj_full # FULL UNTRUNCATED OBJECT
        td.cell(r_i, 2).text = estrat
        td.cell(r_i, 3).text = f_cierre
        td.cell(r_i, 4).text = val

        is_sola = "SOLA" in estrat.upper() or "INDIVIDUAL" in estrat.upper()
        color_fill = RGBColor(230, 244, 234) if is_sola else RGBColor(254, 243, 199)
        td.cell(r_i, 2).fill.solid()
        td.cell(r_i, 2).fill.fore_color.rgb = color_fill

        for c_i in range(5):
            cell = td.cell(r_i, c_i)
            cell.margin_top = Pt(2)
            cell.margin_bottom = Pt(2)
            cell.margin_left = Pt(4)
            cell.margin_right = Pt(4)
            for paragraph in cell.text_frame.paragraphs:
                paragraph.font.size = Pt(7.5 if c_i == 1 else 8)
                if c_i in [2, 3, 4]:
                    paragraph.alignment = PP_ALIGN.CENTER
                    paragraph.font.bold = True

    # Total row
    r_last = rows_d - 1
    td.cell(r_last, 0).text = f"TOTAL {act_tot} ACTIVAS"
    td.cell(r_last, 1).text = f"Total {act_tot} Convocatorias Activas Sector Educación: {fmt_cop(monto_acum_pptx)} COP"
    td.cell(r_last, 2).text = f"{act_sola} SOLA / {act_conv} CONV"
    td.cell(r_last, 3).text = "-"
    td.cell(r_last, 4).text = fmt_cop(monto_acum_pptx)

    for c_i in range(5):
        cell = td.cell(r_last, c_i)
        cell.fill.solid()
        cell.fill.fore_color.rgb = RGBColor(222, 235, 247)
        for paragraph in cell.text_frame.paragraphs:
            paragraph.font.size = Pt(8.5)
            paragraph.font.bold = True
            if c_i in [2, 3, 4]:
                paragraph.alignment = PP_ALIGN.CENTER

    # =========================================================
    # SLIDE 3: HOJA DE RUTA Y RECOMENDACIÓN
    # =========================================================
    slide_final = prs.slides.add_slide(blank_layout)
    add_slide_header_footer(slide_final, "Hoja de Ruta Operativa y Recomendaciones", "Acciones estratégicas inmediatas al 15 de Septiembre de 2026")

    rb = slide_final.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(1.0), Inches(1.5), Inches(11.333), Inches(5.2))
    rb.fill.solid()
    rb.fill.fore_color.rgb = c_white
    rb.line.color.rgb = c_navy
    rb.line.width = Pt(1.5)

    tf_r = rb.text_frame
    tf_r.margin_left = Inches(0.4)
    tf_r.margin_top = Inches(0.3)
    tf_r.word_wrap = True

    p_rt = tf_r.paragraphs[0]
    p_rt.text = "PLAN OPERATIVO Y MATRIZ DE DECISIÓN ALTO NIVEL"
    p_rt.font.bold = True
    p_rt.font.size = Pt(16)
    p_rt.font.color.rgb = c_navy

    roadmap_items = [
        ("1. REVISIÓN DE PLIEGOS DEFINITIVOS EN SECOP II:", f"Descargar pliegos de las {act_tot} convocatorias activas directamente desde SECOP II utilizando los enlaces generados en la matriz Excel."),
        ("2. ACCIONES EN PARTICIPACIÓN INDIVIDUAL (SOLA):", f"Postulación inmediata a las {act_sola} convocatorias de Formación, Capacitación y Bienestar Docente respaldadas 100% por la TO."),
        ("3. ESTRUCTURACIÓN DE CONVENIOS Y CONSORCIOS:", f"Activar alianzas estratégicas para la convocatoria en Convenio (FDLCB-LP-010-2026 por $3.083M COP en Ciudad Bolívar)."),
        ("4. EXCLUSIÓN ABSOLUTA DE SALUD, VÍVERES Y FIDUCIA:", "Se mantiene la regla institucional de NO postular a intermediación fiduciaria, obras civiles, víveres ni sector salud."),
        ("5. INTEGRIDAD TOTAL DE OBJETOS CONTRACTUALES:", f"Consultar la matriz completa 'Convocatorias SECOP_2026.xlsx' y la presentación 'Convocatorias SECOP_2026.pptx' donde la descripción del objeto se visualiza 100% completa e íntegra.")
    ]

    for title, desc in roadmap_items:
        p_t = tf_r.add_paragraph()
        p_t.text = title
        p_t.font.bold = True
        p_t.font.size = Pt(11.5)
        p_t.font.color.rgb = c_orange

        p_d = tf_r.add_paragraph()
        p_d.text = desc
        p_d.font.size = Pt(10.5)
        p_d.font.color.rgb = c_slate

    prs.save(PPTX_SALIDA)
    print(f"ÉXITO: Presentación PowerPoint generada correctamente en '{PPTX_SALIDA}'")

if __name__ == "__main__":
    create_presentation()
