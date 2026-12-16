"""
Script para generar una imagen de respaldo del logo S.A.R.C.M.
Ejecutar solo si no tienes la imagen original.
"""

from PIL import Image, ImageDraw, ImageFont
from pathlib import Path

def generar_logo_respaldo():
    """Genera una imagen simple con el texto S.A.R.C.M."""
    
    print("🎨 Generando logo de respaldo...")
    
    # Crear imagen con fondo azul
    img = Image.new('RGB', (600, 400), color=(30, 144, 255))
    draw = ImageDraw.Draw(img)
    
    # Dibujar fondo con gradiente (más oscuro en la parte inferior)
    for i in range(400):
        color = (30, max(0, 144 - i//10), max(0, 255 - i//5))
        draw.line([(0, i), (600, i)], fill=color)
    
    # Dibujar círculo central dorado
    draw.ellipse([200, 100, 400, 300], fill=(255, 215, 0))
    
    # Texto principal S.A.R.C.M.
    try:
        font = ImageFont.truetype("arial.ttf", 48)
    except:
        font = ImageFont.load_default()
    
    # Calcular posición para centrar el texto
    bbox = draw.textbbox((0, 0), "S.A.R.C.M.", font=font)
    ancho_texto = bbox[2] - bbox[0]
    draw.text(((600 - ancho_texto)//2, 170), "S.A.R.C.M.", fill=(25, 25, 112), font=font)
    
    # Subtítulos (más pequeños)
    try:
        font_small = ImageFont.truetype("arial.ttf", 16)
    except:
        font_small = ImageFont.load_default()
    
    texto1 = "Sistema Automatizado de Reconocimiento"
    texto2 = "y Cuantificación de Microalgas"
    texto3 = "para su Monitoreo en Cultivos"
    
    # Centrar cada línea
    bbox1 = draw.textbbox((0, 0), texto1, font=font_small)
    ancho1 = bbox1[2] - bbox1[0]
    bbox2 = draw.textbbox((0, 0), texto2, font=font_small)
    ancho2 = bbox2[2] - bbox2[0]
    bbox3 = draw.textbbox((0, 0), texto3, font=font_small)
    ancho3 = bbox3[2] - bbox3[0]
    
    draw.text(((600 - ancho1)//2, 250), texto1, fill=(255, 255, 255), font=font_small)
    draw.text(((600 - ancho2)//2, 275), texto2, fill=(255, 255, 255), font=font_small)
    draw.text(((600 - ancho3)//2, 300), texto3, fill=(255, 255, 255), font=font_small)
    
    # Guardar imagen PNG
    ruta = Path(__file__).parent / "sarcm.png"
    img.save(ruta)
    print(f"✅ Logo generado en: {ruta}")
    
    # También crear versión .ico para el ejecutable
    img_ico = img.resize((256, 256), Image.Resampling.LANCZOS)
    ruta_ico = Path(__file__).parent / "sarcm.ico"
    img_ico.save(ruta_ico, sizes=[(16,16), (32,32), (48,48), (64,64), (128,128), (256,256)])
    print(f"✅ Icono generado en: {ruta_ico}")

if __name__ == "__main__":
    generar_logo_respaldo()