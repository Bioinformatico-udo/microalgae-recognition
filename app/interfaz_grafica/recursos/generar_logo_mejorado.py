"""
Script para generar una imagen de respaldo del logo S.A.R.C.M. más atractiva.
"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path

def generar_logo_mejorado():
    """Genera una imagen profesional con el texto S.A.R.C.M."""
    
    print("🎨 Generando logo mejorado...")
    
    # Crear imagen con fondo degradado
    img = Image.new('RGB', (600, 400), color=(30, 144, 255))
    draw = ImageDraw.Draw(img)
    
    # Degradado vertical
    for y in range(400):
        # Azul marino en la parte superior, azul más claro abajo
        r = int(25 + (y * 0.1))
        g = int(70 + (y * 0.15))
        b = int(150 + (y * 0.2))
        draw.line([(0, y), (600, y)], fill=(r, g, b))
    
    # Círculo central con efecto de luz
    # Sombra
    draw.ellipse([195, 95, 405, 305], fill=(200, 150, 0))
    # Círculo principal
    draw.ellipse([190, 90, 410, 310], fill=(255, 215, 0))
    
    # Reflejo (óvalo blanco semitransparente)
    for i in range(30):
        alpha = 30 - i
        draw.ellipse([200 + i, 100 + i//2, 400 - i, 200 - i//2], 
                    fill=(255, 255, 255, alpha))
    
    # Texto principal S.A.R.C.M. con borde
    try:
        font = ImageFont.truetype("arial.ttf", 56)
        font_pequeno = ImageFont.truetype("arial.ttf", 18)
    except:
        font = ImageFont.load_default()
        font_pequeno = ImageFont.load_default()
    
    # Sombra del texto
    draw.text((152, 172), "S.A.R.C.M.", fill=(0, 0, 0, 150), font=font)
    # Texto principal
    draw.text((150, 170), "S.A.R.C.M.", fill=(25, 25, 112), font=font)
    
    # Línea decorativa
    draw.line([(150, 230), (450, 230)], fill=(255, 255, 255, 200), width=2)
    
    # Subtítulos
    texto1 = "Sistema Automatizado de Reconocimiento"
    texto2 = "y Cuantificación de Microalgas"
    texto3 = "para su Monitoreo en Cultivos"
    
    # Calcular posiciones para centrar
    bbox1 = draw.textbbox((0, 0), texto1, font=font_pequeno)
    ancho1 = bbox1[2] - bbox1[0]
    bbox2 = draw.textbbox((0, 0), texto2, font=font_pequeno)
    ancho2 = bbox2[2] - bbox2[0]
    bbox3 = draw.textbbox((0, 0), texto3, font=font_pequeno)
    ancho3 = bbox3[2] - bbox3[0]
    
    # Sombra de los textos
    draw.text(((600 - ancho1)//2 + 1, 251), texto1, fill=(0, 0, 0, 150), font=font_pequeno)
    draw.text(((600 - ancho2)//2 + 1, 276), texto2, fill=(0, 0, 0, 150), font=font_pequeno)
    draw.text(((600 - ancho3)//2 + 1, 301), texto3, fill=(0, 0, 0, 150), font=font_pequeno)
    
    # Textos principales
    draw.text(((600 - ancho1)//2, 250), texto1, fill=(255, 255, 255), font=font_pequeno)
    draw.text(((600 - ancho2)//2, 275), texto2, fill=(255, 255, 255), font=font_pequeno)
    draw.text(((600 - ancho3)//2, 300), texto3, fill=(255, 255, 255), font=font_pequeno)
    
    # Guardar imagen PNG
    ruta = Path(__file__).parent / "sarcm.png"
    img.save(ruta)
    print(f"✅ Logo mejorado generado en: {ruta}")
    
    # También crear versión .ico para el ejecutable
    img_ico = img.resize((256, 256), Image.Resampling.LANCZOS)
    ruta_ico = Path(__file__).parent / "sarcm.ico"
    img_ico.save(ruta_ico, sizes=[(16,16), (32,32), (48,48), (64,64), (128,128), (256,256)])
    print(f"✅ Icono mejorado generado en: {ruta_ico}")

if __name__ == "__main__":
    generar_logo_mejorado()