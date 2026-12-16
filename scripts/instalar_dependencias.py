#!/usr/bin/env python3
"""
Script para instalar dependencias del proyecto.
"""

import subprocess
import sys
import platform

def ejecutar_comando(comando):
    """Ejecutar comando y manejar errores."""
    try:
        resultado = subprocess.run(
            comando,
            shell=True,
            check=True,
            capture_output=True,
            text=True
        )
        print(f"✓ {comando}")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ Error en {comando}:")
        print(f"  Salida: {e.stderr}")
        return False

def main():
    """Función principal."""
    print("=== Instalando dependencias para MicroAlgas Detector ===\n")
    
    # Verificar Python
    print(f"Python: {sys.version}")
    
    # Actualizar pip
    print("\n1. Actualizando pip...")
    ejecutar_comando(f"{sys.executable} -m pip install --upgrade pip")
    
    # Instalar dependencias básicas
    print("\n2. Instalando dependencias básicas...")
    dependencias = [
        "PyQt6",
        "ultralytics",
        "torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu118",
        "opencv-python",
        "pillow",
        "numpy",
        "pandas",
        "scipy",
        "scikit-learn",
        "matplotlib",
        "seaborn",
        "plotly",
        "pyyaml",
        "python-dotenv",
        "tqdm",
        "loguru",
        "openpyxl",
        "reportlab"
    ]
    
    for dep in dependencias:
        ejecutar_comando(f"{sys.executable} -m pip install {dep}")
    
    # Instalar YOLO11 específicamente
    print("\n3. Instalando YOLOv11...")
    ejecutar_comando(f"{sys.executable} -m pip install ultralytics==8.1.0")
    
    # Verificar instalación
    print("\n4. Verificando instalación...")
    try:
        import ultralytics
        import torch
        import cv2
        
        print(f"✓ Ultralytics: {ultralytics.__version__}")
        print(f"✓ PyTorch: {torch.__version__}")
        print(f"✓ CUDA disponible: {torch.cuda.is_available()}")
        print(f"✓ OpenCV: {cv2.__version__}")
        
        # Verificar PyQt6 de manera específica
        try:
            from PyQt6.QtCore import QT_VERSION_STR
            print(f"✓ PyQt6: {QT_VERSION_STR}")
        except ImportError as e:
            print(f"✗ PyQt6: Error al importar - {e}")
        
        print("\n✅ Proceso de instalación completado!")
        print("   NOTA: Si ves algún error con PyQt6, puedes ignorarlo si la instalación fue exitosa.")
        
    except ImportError as e:
        print(f"✗ Error al importar: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()