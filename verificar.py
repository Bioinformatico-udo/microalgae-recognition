# verificar.py
#!/usr/bin/env python3
"""
Script para verificar rápidamente la instalación.
"""

import sys
import os
from pathlib import Path

def verificar():
    print("🔧 Verificación rápida de MicroAlgas Detector\n")
    
    # 1. Verificar Python
    print(f"1. Python: {sys.version.split()[0]}")
    
    # 2. Verificar directorio actual
    dir_actual = Path.cwd()
    print(f"2. Directorio actual: {dir_actual}")
    
    # 3. Verificar estructura básica
    print("\n3. Estructura del proyecto:")
    
    estructura = [
        "app/__init__.py",
        "app/main.py",
        "app/interfaz_grafica/__init__.py",
        "app/interfaz_grafica/ventana_principal.py",
        "app/utilidades/logger.py",
        "app/configuracion/config.py",
        "lanzar_app.py"
    ]
    
    for item in estructura:
        if Path(item).exists():
            print(f"   ✅ {item}")
        else:
            print(f"   ❌ {item}")
    
    # 4. Verificar imports
    print("\n4. Probando importaciones...")
    
    # Añadir directorio raíz a sys.path
    if str(dir_actual) not in sys.path:
        sys.path.insert(0, str(dir_actual))
    
    try:
        import app
        print("   ✅ Paquete 'app' importado")
    except ImportError as e:
        print(f"   ❌ Error importando 'app': {e}")
    
    try:
        from app.main import main
        print("   ✅ Función main() importada")
    except ImportError as e:
        print(f"   ❌ Error importando main(): {e}")
    
    print("\n🎯 Instrucciones:")
    print("   Para ejecutar: python lanzar_app.py")
    print("   Para verificar: python verificar.py")

if __name__ == "__main__":
    verificar()