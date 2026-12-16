#!/usr/bin/env python3
"""
Script de diagnóstico rápido para verificar la configuración.
"""

import sys
from pathlib import Path

def verificar_archivo(ruta, nombre):
    """Verifica si un archivo existe."""
    if ruta.exists():
        print(f"  ✅ {nombre}: {ruta}")
        return True
    else:
        print(f"  ❌ {nombre}: No encontrado")
        return False

def main():
    print("\n🔍 DIAGNÓSTICO RÁPIDO")
    print("=" * 60)
    
    # Verificar estructura de directorios
    print("\n📁 ESTRUCTURA DE DIRECTORIOS:")
    directorios = [
        "app",
        "app/interfaz_grafica",
        "app/logica",
        "app/logica/datos",
        "app/utilidades",
        "datos",
        "modelos",
        "resultados",
        "logs"
    ]
    
    for dir_name in directorios:
        dir_path = Path(dir_name)
        if dir_path.exists() and dir_path.is_dir():
            print(f"  ✅ {dir_name}/")
        else:
            print(f"  ❌ {dir_name}/")
    
    # Verificar archivos importantes
    print("\n📄 ARCHIVOS IMPORTANTES:")
    archivos = [
        ("app/main.py", "Archivo principal"),
        ("app/interfaz_grafica/ventana_principal.py", "Ventana principal"),
        ("app/interfaz_grafica/panel_anotacion.py", "Panel de anotación"),
        ("app/logica/datos/gestor_anotaciones.py", "Gestor de anotaciones"),
        ("app/logica/datos/cargador_dataset.py", "Cargador de dataset"),
        ("app/utilidades/validaciones.py", "Validaciones"),
        ("modelos/configuraciones/hiperparametros.yaml", "Hiperparámetros"),
    ]
    
    for ruta, desc in archivos:
        verificar_archivo(Path(ruta), desc)
    
    # Verificar conexiones de señales
    print("\n🔌 VERIFICACIÓN DE SEÑALES:")
    print("  Revisar en ventana_principal.py:")
    print("    - Línea ~90: 'anotaciones_guardadas' (debe estar bien escrito)")
    
    print("\n" + "=" * 60)
    print("✅ DIAGNÓSTICO COMPLETADO")
    print("=" * 60)

if __name__ == "__main__":
    main()