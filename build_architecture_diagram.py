import matplotlib.pyplot as plt
import matplotlib.patches as patches

def create_system_architecture_diagram(output_path):
    fig, ax = plt.subplots(figsize=(15, 11), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    # Color Palette
    navy = "#0B132B"
    dark_blue = "#1C2541"
    blue = "#1D4ED8"
    cyan = "#0284C7"
    green = "#00A859"
    orange = "#D97706"
    light_bg = "#F8FAFC"
    card_bg = "#FFFFFF"

    # Background canvas
    rect_bg = patches.Rectangle((0, 0), 100, 100, linewidth=0, facecolor=light_bg)
    ax.add_patch(rect_bg)

    # Header Banner
    header = patches.Rectangle((0, 91), 100, 9, linewidth=0, facecolor=navy)
    ax.add_patch(header)
    ax.text(50, 96, "ARQUITECTURA DEL AGENTE AUTÓNOMO SECOP II CETO (METODOLOGÍA MAPE-K)",
            color="white", fontsize=13, fontweight="bold", ha="center", va="center")
    ax.text(50, 93, "CORPORACIÓN ESCUELA TECNOLÓGICA DEL ORIENTE | NIT 804006527-3 | RUP #3330 | VERSIÓN 3.9.0",
            color="#38BDF8", fontsize=8.5, fontweight="bold", ha="center", va="center")

    # 1. Cloud Orchestrator Container (Top Box)
    box_cloud = patches.FancyBboxPatch((3, 76), 94, 13, boxstyle="round,pad=0.3", linewidth=1.5, edgecolor="#0284C7", facecolor="#1E293B")
    ax.add_patch(box_cloud)
    ax.text(50, 86.5, "☁️ INFRAESTRUCTURA Y ORQUESTACIÓN 24/7 EN LA NUBE (GITHUB ACTIONS CLOUD)", color="white", fontsize=10, fontweight="bold", ha="center", va="center")
    ax.text(50, 83.5, "Workflow: .github/workflows/secop_agent_cloud.yml | Despliegue Autónomo sin Necesidad de PC Encendida", color="#38BDF8", fontsize=8, ha="center", va="center")
    
    c1 = patches.FancyBboxPatch((5, 77.5), 42, 4.5, boxstyle="round,pad=0.2", linewidth=1, edgecolor="#00A859", facecolor="#064E3B")
    ax.add_patch(c1)
    ax.text(26, 79.7, "📅 Consolidado Diario: 07:00 AM Hora Bogotá Colombia (12:00 UTC)", color="#6EE7B7", fontsize=7.5, fontweight="bold", ha="center", va="center")

    c2 = patches.FancyBboxPatch((53, 77.5), 42, 4.5, boxstyle="round,pad=0.2", linewidth=1, edgecolor="#D97706", facecolor="#78350F")
    ax.add_patch(c2)
    ax.text(74, 79.7, "🚨 Barrido Horario (T-60 min): Alerta Inmediata por Novedades", color="#FDE68A", fontsize=7.5, fontweight="bold", ha="center", va="center")

    # Downward arrow from Cloud to Data Ingestion & Core
    ax.annotate("", xy=(50, 71), xytext=(50, 76), arrowprops=dict(arrowstyle="->", color=blue, lw=2.5))

    # 2. Data Ingestion & Inputs Box (Left)
    box_ds = patches.FancyBboxPatch((3, 16), 22, 53, boxstyle="round,pad=0.3", linewidth=1.5, edgecolor=blue, facecolor=card_bg)
    ax.add_patch(box_ds)
    ax.text(14, 66, "1. INGESTA DE DATOS\n(ENTRADAS)", color=navy, fontsize=9.5, fontweight="bold", ha="center", va="center")
    
    s1 = patches.FancyBboxPatch((4.5, 53), 19, 10, boxstyle="round,pad=0.2", linewidth=1, edgecolor="#94A3B8", facecolor="#E0F2FE")
    ax.add_patch(s1)
    ax.text(14, 58, "[API] SODA SECOP II\np6dx-8zbt.json\n(Categorías 86, 80, 93, 81)", color="#0369A1", fontsize=7.5, fontweight="bold", ha="center", va="center")
    
    s2 = patches.FancyBboxPatch((4.5, 39), 19, 10, boxstyle="round,pad=0.2", linewidth=1, edgecolor="#94A3B8", facecolor="#ECFDF5")
    ax.add_patch(s2)
    ax.text(14, 44, "[DATA] BASE LOCAL 2026\nactivas_15sep_kw.json\nraw_secop_15sep.json", color="#047857", fontsize=7.5, fontweight="bold", ha="center", va="center")

    s3 = patches.FancyBboxPatch((4.5, 25), 19, 10, boxstyle="round,pad=0.2", linewidth=1, edgecolor="#94A3B8", facecolor="#FEF3C7")
    ax.add_patch(s3)
    ax.text(14, 30, "[RUP] PERFIL CETO\nNIT 804006527-3\nRUP #3330 (Licencia SST)", color="#B45309", fontsize=7.5, fontweight="bold", ha="center", va="center")

    # Arrow from Inputs to Engine Core
    ax.annotate("", xy=(30, 42.5), xytext=(25, 42.5), arrowprops=dict(arrowstyle="->", color=blue, lw=2.5))

    # 3. Core MAPE-K Engine Container (Center)
    box_core = patches.FancyBboxPatch((30, 16), 40, 53, boxstyle="round,pad=0.5", linewidth=2, edgecolor=navy, facecolor=card_bg)
    ax.add_patch(box_core)
    ax.text(50, 66, "ENGINE CORE MAPE-K (agent_secop_mapek.py)", color=navy, fontsize=10.5, fontweight="bold", ha="center", va="center")

    phases = [
        ("[M] MONITOR", "Fusión incremental SODA API + Base Local sin duplicados", "#DBEAFE", "#1E40AF", 58),
        ("[A] ANALYZE", "Auditoría RUP, Licencia SST, Reglas Misionales & 0% Exclusiones", "#DCFCE7", "#15803D", 48),
        ("[P] PLAN", "Clasificación 7 Entes, Soporte CETO & Detección Novedades", "#FEF3C7", "#B45309", 38),
        ("[E] EXECUTE", "Maquetación HTML Matriz + Reintentos SMTP (3 intentos)", "#E0E7FF", "#4338CA", 28),
        ("[K] KNOWLEDGE", "Hash SHA-256 inmutable & Registro audit_logs.json", "#F3E8FF", "#6B21A8", 18)
    ]

    for title, desc, bg, text_c, y_pos in phases:
        p_box = patches.FancyBboxPatch((32, y_pos - 3.2), 36, 7, boxstyle="round,pad=0.2", linewidth=1, edgecolor=text_c, facecolor=bg)
        ax.add_patch(p_box)
        ax.text(34, y_pos + 1.2, title, color=text_c, fontsize=8.5, fontweight="bold", va="center")
        ax.text(34, y_pos - 1.2, desc, color="#334155", fontsize=7.2, va="center")

    for y_arrow in [53.5, 43.5, 33.5, 23.5]:
        ax.annotate("", xy=(50, y_arrow - 0.8), xytext=(50, y_arrow + 0.8), arrowprops=dict(arrowstyle="->", color=navy, lw=1.5))

    # Arrow from Core Engine to Deliverables
    ax.annotate("", xy=(75, 42.5), xytext=(70, 42.5), arrowprops=dict(arrowstyle="->", color=green, lw=2.5))

    # 4. Output Deliverables Box (Right)
    box_out = patches.FancyBboxPatch((75, 16), 22, 53, boxstyle="round,pad=0.3", linewidth=1.5, edgecolor=green, facecolor=card_bg)
    ax.add_patch(box_out)
    ax.text(86, 66, "3. CANALES Y\nENTREGABLES", color=navy, fontsize=9.5, fontweight="bold", ha="center", va="center")

    o1 = patches.FancyBboxPatch((76.5, 53), 19, 10, boxstyle="round,pad=0.2", linewidth=1, edgecolor=green, facecolor="#ECFDF5")
    ax.add_patch(o1)
    ax.text(86, 58, "📊 CONSOLIDADO 7 AM\nInforme Diario Completo\n(9 Convocatorias Vigentes)", color="#047857", fontsize=7.2, fontweight="bold", ha="center", va="center")

    o2 = patches.FancyBboxPatch((76.5, 39), 19, 10, boxstyle="round,pad=0.2", linewidth=1, edgecolor=orange, facecolor="#FEF3C7")
    ax.add_patch(o2)
    ax.text(86, 44, "🚨 ALERTAS NOVEDAD\nDespacho por Evento\nProcesos Nuevos Cargados", color="#B45309", fontsize=7.2, fontweight="bold", ha="center", va="center")

    o3 = patches.FancyBboxPatch((76.5, 25), 19, 10, boxstyle="round,pad=0.2", linewidth=1, edgecolor=blue, facecolor="#E0F2FE")
    ax.add_patch(o3)
    ax.text(86, 30, "📋 MATRIZ 8 COLUMNAS\n📅 Fecha/Hora Habilitación\n⏰ Fecha Cierre YYYY-MM-DD", color="#0369A1", fontsize=7.2, fontweight="bold", ha="center", va="center")

    # Footer Protocol Info
    footer = patches.Rectangle((0, 0), 100, 13, linewidth=0, facecolor="#0F172A")
    ax.add_patch(footer)
    ax.text(50, 8.5, "CONEXIONES Y PROTOCOLOS SEGURIDAD", color="white", fontsize=9, fontweight="bold", ha="center", va="center")
    ax.text(50, 4.5, "HTTPS REST (SODA API TLS 1.3) | SMTP/TLS Puerto 587 Reintentos (3 Intentos x 10s) | Encrypted GitHub Secrets | Bitácora SHA-256 audit_logs.json",
            color="#94A3B8", fontsize=7.5, ha="center", va="center")

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Diagrama de Arquitectura generado en: {output_path}")

def create_dataflow_diagram(output_path):
    fig, ax = plt.subplots(figsize=(15, 11), dpi=300)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100)
    ax.axis('off')

    navy = "#0B132B"
    blue = "#1D4ED8"
    green = "#00A859"
    purple = "#7C3AED"
    light_bg = "#F8FAFC"
    card_bg = "#FFFFFF"

    # Background canvas
    rect_bg = patches.Rectangle((0, 0), 100, 100, linewidth=0, facecolor=light_bg)
    ax.add_patch(rect_bg)

    # Header Banner
    header = patches.Rectangle((0, 91), 100, 9, linewidth=0, facecolor=navy)
    ax.add_patch(header)
    ax.text(50, 96, "DIAGRAMA DE FLUJO DE INFORMACIÓN (DFD) Y NAVEGACIÓN DE DATOS",
            color="white", fontsize=13, fontweight="bold", ha="center", va="center")
    ax.text(50, 93, "AGENTE SECOP II CETO | FLUJO DESDE INGESTA HASTA DESPACHO SMTP Y AUDITORÍA",
            color="#38BDF8", fontsize=8.5, fontweight="bold", ha="center", va="center")

    # DFD Process Blocks
    nodes = [
        ("1.0 INGESTA", "SODA API SECOP II\n(Filtro Categorías)", 8, 70, "#DBEAFE", "#1E40AF"),
        ("2.0 AUDITORÍA", "Motor de Reglas RUP\n& Exclusiones (14 Reglas)", 32, 70, "#DCFCE7", "#15803D"),
        ("3.0 EVALUACIÓN", "Clasificación 7 Entes &\nSoporte Programa CETO", 56, 70, "#FEF3C7", "#B45309"),
        ("4.0 CONTROL DUP", "Cruce Histórico vs\naudit_logs.json", 80, 70, "#F3E8FF", "#6B21A8"),
        
        ("5.0 DECISIÓN", "¿Hora 7:00 AM Bogotá\no Convocatoria NUEVA?", 80, 35, "#FCE7F3", "#9D174D"),
        ("6.0 MAQUETACIÓN", "Construcción Matriz HTML\n(8 Columnas Completas)", 56, 35, "#CCFBF1", "#0F766E"),
        ("7.0 DESPACHO", "Envío SMTP con Reintentos\n(Planeación, Rectoría, Pedro)", 32, 35, "#E0E7FF", "#4338CA"),
        ("8.0 TRAZABILIDAD", "Escritura Bitácora SHA-256\naudit_logs.json", 8, 35, "#FEE2E2", "#991B1B")
    ]

    for title, sub, x, y, bg, text_c in nodes:
        box = patches.FancyBboxPatch((x, y), 16, 12, boxstyle="round,pad=0.3", linewidth=1.5, edgecolor=text_c, facecolor=bg)
        ax.add_patch(box)
        ax.text(x + 8, y + 8.5, title, color=text_c, fontsize=8.5, fontweight="bold", ha="center", va="center")
        ax.text(x + 8, y + 4, sub, color="#1E293B", fontsize=7.2, ha="center", va="center")

    # Connectors Top Row (Forward Dataflow)
    ax.annotate("Datos Raw JSON", xy=(32, 76), xytext=(24, 76), arrowprops=dict(arrowstyle="->", color=blue, lw=2))
    ax.annotate("Viables RUP", xy=(56, 76), xytext=(48, 76), arrowprops=dict(arrowstyle="->", color=green, lw=2))
    ax.annotate("Procesos Evaluados", xy=(80, 76), xytext=(72, 76), arrowprops=dict(arrowstyle="->", color=purple, lw=2))

    # Connector Top to Bottom Right
    ax.annotate("Lista Filtrada", xy=(88, 47), xytext=(88, 70), arrowprops=dict(arrowstyle="->", color=purple, lw=2))

    # Connectors Bottom Row (Reverse Dataflow)
    ax.annotate("Criterio Cumplido", xy=(72, 41), xytext=(80, 41), arrowprops=dict(arrowstyle="->", color="#9D174D", lw=2))
    ax.annotate("HTML Maquetado", xy=(48, 41), xytext=(56, 41), arrowprops=dict(arrowstyle="->", color="#0F766E", lw=2))
    ax.annotate("Email Confirmado", xy=(24, 41), xytext=(32, 41), arrowprops=dict(arrowstyle="->", color="#4338CA", lw=2))

    # Data Stores (Bottom Section)
    store1 = patches.FancyBboxPatch((15, 10), 30, 10, boxstyle="square,pad=0.3", linewidth=1.5, edgecolor="#0284C7", facecolor="#E0F2FE")
    ax.add_patch(store1)
    ax.text(30, 15, "D1: PERFIL_INSTITUCIONAL_CETO.md\n(Capacidad RUP, Indicadores & Licencia SST)", color="#0369A1", fontsize=7.8, fontweight="bold", ha="center", va="center")

    store2 = patches.FancyBboxPatch((55, 10), 30, 10, boxstyle="square,pad=0.3", linewidth=1.5, edgecolor="#B45309", facecolor="#FEF3C7")
    ax.add_patch(store2)
    ax.text(70, 15, "D2: audit_logs.json (Bitácora Inmutable)\n(sent_processes & SHA-256 History)", color="#B45309", fontsize=7.8, fontweight="bold", ha="center", va="center")

    # Connector lines from Stores to Processes
    ax.annotate("", xy=(40, 70), xytext=(30, 20), arrowprops=dict(arrowstyle="->", color="#0284C7", lw=1.2, linestyle="dashed"))
    ax.annotate("", xy=(88, 70), xytext=(70, 20), arrowprops=dict(arrowstyle="->", color="#B45309", lw=1.2, linestyle="dashed"))

    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Diagrama de Flujo de Información (DFD) generado en: {output_path}")

if __name__ == "__main__":
    create_system_architecture_diagram("arquitectura_agente_secop2_ceto.png")
    create_dataflow_diagram("dfd_flujo_informacion_secop2_ceto.png")
