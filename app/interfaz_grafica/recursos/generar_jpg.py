"""
Script para generar un JPG de fondo para el splash screen.
Ejecutar para crear un fondo atractivo.
"""

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from pathlib import Path

def generar_fondo_jpg():
    """Genera un JPG atractivo para el splash screen."""
    
    print("🎨 Generando fondo JPG para splash screen...")
    
    # Crear imagen con fondo degradado
    img = Image.new('RGB', (600, 400), color=(30, 144, 255))
    draw = ImageDraw.Draw(img)
    
    # Degradado vertical más atractivo
    for y in range(400):
        # Azul marino a azul celeste
        r = int(20 + (y * 0.1))
        g = int(60 + (y * 0.15))
        b = int(140 + (y * 0.2))
        draw.line([(0, y), (600, y)], fill=(r, g, b))
    
    # Círculo central con efecto de luz
    # Sombra
    draw.ellipse([195, 95, 405, 305], fill=(200, 150, 0))
    # Círculo principal
    draw.ellipse([190, 90, 410, 310], fill=(255, 215, 0))
    
    # Guardar como JPG con alta calidad
    ruta = Path(__file__).parent / "fondo_splash.jpg"
    img.save(ruta, 'JPEG', quality=95)
    print(f"✅ Fondo JPG generado en: {ruta}")
    
    # También guardar como PNG para comparar
    img.save(Path(__file__).parent / "fondo_splash.png")
    print(f"✅ Fondo PNG generado en: {Path(__file__).parent / 'fondo_splash.png'}")

if __name__ == "__main__":
    generar_fondo_jpg()