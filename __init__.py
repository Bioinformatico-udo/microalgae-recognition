"""
Paquete principal de MicroAlgas Detector.
"""

import os
import sys
import logging

__version__ = "1.0.0"
__author__ = "LabMicroAlgas"
__description__ = "Sistema de detección y conteo automático de microalgas"

# Configuración crítica para evitar bloqueos en Windows
if sys.platform == 'win32':
    # Variables de entorno para bibliotecas numéricas
    os.environ.setdefault('KMP_DUPLICATE_LIB_OK', 'TRUE')
    os.environ.setdefault('OMP_NUM_THREADS', '1')
    os.environ.setdefault('MKL_NUM_THREADS', '1')

def info_inicial():
    """Muestra información inicial de la aplicación."""
    print(f"[APP] MicroAlgas Detector v{__version__}")
    print(f"[APP] {__description__}")
    print(f"[APP] Python {sys.version.split()[0]} en {sys.platform}")
    
    # Información de dependencias (sin importarlas aún)
    try:
        import torch
        print(f"[APP] PyTorch {torch.__version__} disponible")
        if torch.cuda.is_available():
            print(f"[APP] CUDA disponible: {torch.cuda.get_device_name(0)}")
        else:
            print("[APP] CUDA no disponible (modo CPU)")
    except ImportError:
        print("[APP] PyTorch no instalado")
    except Exception as e:
        print(f"[APP] PyTorch: {e}")
    
    # Verificar si estamos en modo debug
    if os.environ.get('MICROALGAS_DEBUG'):
        print("[APP] Modo DEBUG activado")
    
    print("[APP] Paquete inicializado")

# Ejecutar información solo si no estamos en modo silencioso
if not os.environ.get('MICROALGAS_SILENT'):
    info_inicial()