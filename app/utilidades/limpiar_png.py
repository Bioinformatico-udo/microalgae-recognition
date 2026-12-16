#!/usr/bin/env python3
"""
Script para limpiar perfiles de color de archivos PNG.
Elimina los warnings "iCCP: known incorrect sRGB profile".
"""

import os
from pathlib import Path
from PIL import Image
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def limpiar_png_en_directorio(directorio):
    """
    Elimina perfiles de color de todos los PNG en un directorio y subdirectorios.
    """
    directorio = Path(directorio)
    if not directorio.exists():
        logger.error(f"El directorio {directorio} no existe")
        return
    
    contador = 0
    errores = 0
    
    for png_file in directorio.rglob("*.png"):
        try:
            # Abrir imagen
            img = Image.open(png_file)
            
            # Guardar sin perfil ICC
            img.save(png_file, optimize=True, icc_profile=None)
            
            contador += 1
            if contador % 10 == 0:
                logger.info(f"Procesados {contador} archivos...")
                
        except Exception as e:
            logger.error(f"Error en {png_file}: {e}")
            errores += 1
    
    logger.info(f"✅ Procesados {contador} archivos PNG")
    if errores > 0:
        logger.warning(f"⚠️ {errores} errores encontrados")

if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1:
        ruta = sys.argv[1]
    else:
        ruta = input("📁 Directorio a limpiar (Enter para 'datos'): ").strip()
        if not ruta:
            ruta = "datos"
    
    print("\n🧹 LIMPIANDO ARCHIVOS PNG")
    print("=" * 60)
    limpiar_png_en_directorio(ruta)
    print("=" * 60)