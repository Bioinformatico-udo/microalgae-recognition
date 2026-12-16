#!/usr/bin/env python3
"""
Script de lanzamiento mejorado para MicroAlgas Detector.
Versión simplificada y robusta.
"""

import os
import sys
from pathlib import Path

def configurar_entorno():
    """Configurar el entorno de ejecución."""
    # Asegurarse de que estamos en el directorio correcto
    script_dir = Path(__file__).parent
    os.chdir(script_dir)
    
    # Añadir directorio raíz a sys.path
    if str(script_dir) not in sys.path:
        sys.path.insert(0, str(script_dir))
    
    print(f"📁 Directorio de trabajo: {script_dir}")
    return script_dir

def verificar_estructura():
    """Verificar estructura de archivos necesarios."""
    print("\n🔍 Verificando estructura del proyecto...")
    
    archivos_necesarios = [
        ("app/__init__.py", True),
        ("app/main.py", True),
        ("app/interfaz_grafica/__init__.py", True),
        ("app/interfaz_grafica/ventana_principal.py", True),
        ("app/utilidades/__init__.py", False),
        ("app/utilidades/logger.py", True),
        ("app/configuracion/__init__.py", False),
        ("app/configuracion/config.py", True),
    ]
    
    problemas = []
    for archivo, requerido in archivos_necesarios:
        if Path(archivo).exists():
            print(f"   ✅ {archivo}")
        else:
            if requerido:
                print(f"   ❌ {archivo} (REQUERIDO)")
                problemas.append(archivo)
            else:
                print(f"   ⚠️  {archivo} (opcional)")
    
    return len(problemas) == 0, problemas

def ejecutar_aplicacion(modo_prueba=False):
    """Ejecutar la aplicación principal."""
    print(f"\n🚀 Iniciando MicroAlgas Detector...")
    
    if modo_prueba:
        print("   🔬 Ejecutando en modo de prueba")
        os.environ["MODO_PRUEBA"] = "1"
    
    try:
        # Importar y ejecutar directamente
        from app.main import main
        print("   ✅ Módulo principal importado correctamente")
        
        # Ejecutar la aplicación
        return main()
        
    except ImportError as e:
        print(f"\n❌ Error de importación: {e}")
        print("\n📋 Posibles soluciones:")
        print("   1. Verifica que todos los archivos __init__.py existen")
        print("   2. Ejecuta desde el directorio raíz del proyecto")
        print("   3. Revisa la estructura de archivos mostrada arriba")
        return 1
    except Exception as e:
        print(f"\n❌ Error inesperado: {e}")
        import traceback
        traceback.print_exc()
        return 1

def main():
    """Función principal del lanzador."""
    print("="*60)
    print("      MICROALGAS DETECTOR - LANZADOR")
    print("="*60)
    
    # Configurar entorno
    configurar_entorno()
    
    # Menú principal
    while True:
        print("\n📋 MENÚ PRINCIPAL")
        print("   1. Ejecutar aplicación normal")
        print("   2. Verificar estructura del proyecto")
        print("   3. Ejecutar en modo depuración")
        print("   4. Salir")
        
        try:
            opcion = input("\n👉 Selecciona una opción (1-4): ").strip()
            
            if opcion == '1':
                # Verificar estructura primero
                ok, problemas = verificar_estructura()
                if not ok:
                    print(f"\n⚠️  Se encontraron {len(problemas)} problemas:")
                    for problema in problemas:
                        print(f"   - {problema}")
                    
                    respuesta = input("\n¿Continuar de todos modos? (s/n): ").lower()
                    if respuesta != 's':
                        continue
                
                # Ejecutar aplicación
                ejecutar_aplicacion(modo_prueba=False)
                
            elif opcion == '2':
                verificar_estructura()
                
            elif opcion == '3':
                # Modo depuración con más información
                print("\n🐛 MODO DEPURACIÓN ACTIVADO")
                print("   Se mostrará información detallada de ejecución")
                os.environ["DEBUG"] = "1"
                verificar_estructura()
                ejecutar_aplicacion(modo_prueba=False)
                
            elif opcion == '4':
                print("\n👋 ¡Hasta pronto!")
                break
                
            else:
                print("❌ Opción no válida")
                
        except KeyboardInterrupt:
            print("\n\n🛑 Operación cancelada por el usuario")
            break
        except Exception as e:
            print(f"\n❌ Error: {e}")

if __name__ == "__main__":
    main()