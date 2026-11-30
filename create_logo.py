from PIL import Image, ImageDraw, ImageFont
import os

# Create high-res logo image (width=1200, height=300 for crisp rendering)
w, h = 1200, 300
img = Image.new("RGBA", (w, h), (255, 255, 255, 0))
draw = ImageDraw.Draw(img)

# Institutional Colors:
# Primary Navy: #0A2540
# Institutional Green: #00966C
# Accent Gold: #F5A623

navy = (10, 37, 64, 255)
green = (0, 150, 108, 255)
gold = (245, 166, 35, 255)
white = (255, 255, 255, 255)

# Draw Crest / Emblem on the left side
# Outer Shield / Badge (Green and Navy)
cx, cy = 120, 150

# Draw layered geometric crest (Shield + Book + Torch/Star rays)
# Shield outline
draw.polygon([(cx, 30), (cx + 80, 70), (cx + 80, 180), (cx, 240), (cx - 80, 180), (cx - 80, 70)], fill=navy, outline=gold, width=4)

# Inner Shield accent (Green)
draw.polygon([(cx, 45), (cx + 65, 80), (cx + 65, 170), (cx, 220), (cx - 65, 170), (cx - 65, 80)], fill=green)

# Golden Rays / Book shape inside shield
# Open Book symbol
draw.polygon([(cx - 45, 130), (cx, 145), (cx + 45, 130), (cx + 45, 175), (cx, 190), (cx - 45, 175)], fill=white)
draw.line([(cx, 145), (cx, 190)], fill=navy, width=3)

# Rising Sun / Stars rays above book
draw.polygon([(cx - 30, 115), (cx, 85), (cx + 30, 115)], fill=gold)

# Typography on the right side
try:
    font_bold = ImageFont.truetype("arialbd.ttf", 46)
    font_sub = ImageFont.truetype("arial.ttf", 26)
    font_loc = ImageFont.truetype("arial.ttf", 22)
except:
    font_bold = ImageFont.load_default()
    font_sub = ImageFont.load_default()
    font_loc = ImageFont.load_default()

# Main Title
draw.text((230, 60), "CORPORACIÓN ESCUELA TECNOLÓGICA", fill=navy, font=font_bold)
draw.text((230, 120), "DEL ORIENTE", fill=green, font=font_bold)

# Subtitle line
draw.line([(230, 190), (1150, 190)], fill=gold, width=4)
draw.text((230, 205), "INSTITUCIÓN DE EDUCACIÓN SUPERIOR — BUCARAMANGA", fill=(70, 80, 95, 255), font=font_sub)

logo_filename = "logo_escuela_tecnologica_del_oriente.png"
img.save(logo_filename)
print(f"Logo file created successfully: {logo_filename}")
