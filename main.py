#!/usr/bin/env python3
"""
Módulo principal de la aplicación MicroAlgas Detector.
Punto de entrada para la interfaz gráfica con splash screen ÉPICO S.A.R.C.M.
"""

import sys
import os
import time
from pathlib import Path

# --- CONFIGURACIÓN CRÍTICA PARA EVITAR BLOQUEOS EN WINDOWS ---
# Estas variables deben ir ANTES de cualquier import de PyTorch/Ultralytics
os.environ['KMP_DUPLICATE_LIB_OK'] = 'TRUE'  # Evita conflictos con bibliotecas OpenMP
os.environ['OMP_NUM_THREADS'] = '1'  # Limita threads para evitar sobrecarga
os.environ['MKL_NUM_THREADS'] = '1'  # Limita threads de Intel MKL
os.environ['OPENBLAS_NUM_THREADS'] = '1'  # Limita threads de OpenBLAS
os.environ['VECLIB_MAXIMUM_THREADS'] = '1'  # Limita threads de VecLib
os.environ['NUMEXPR_NUM_THREADS'] = '1'  # Limita threads de NumExpr

# --- CONFIGURACIÓN DE RUTAS DE PYTHON ---
DIR_RAIZ = Path(__file__).parent.parent  # Subir dos niveles desde app/main.py

if str(DIR_RAIZ) not in sys.path:
    sys.path.insert(0, str(DIR_RAIZ))
    print(f"[INFO] Directorio raíz añadido a sys.path: {DIR_RAIZ}")

DIR_APP = Path(__file__).parent
if str(DIR_APP) not in sys.path:
    sys.path.insert(0, str(DIR_APP))
    print(f"[INFO] Directorio app añadido a sys.path: {DIR_APP}")

# --- IMPORTACIÓN DE PANTALLA DE INICIO ÉPICA ---
try:
    from app.interfaz_grafica.splash_screen_epico import SplashScreenEpico
    TIENE_SPLASH_EPICO = True
    print("✨ Modo ÉPICO S.A.R.C.M. activado")
except ImportError:
    print("[INFO] Pantalla épica no disponible")
    TIENE_SPLASH_EPICO = False

# --- IMPORTACIÓN DIRECTA CON MANEJO DE ERRORES MEJORADO ---
print("[INFO] Iniciando importación de módulos (esto puede tomar varios segundos)...")

try:
    # Importaciones estándar primero
    import logging
    
    # Importaciones de PyQt
    from PyQt6.QtWidgets import QApplication
    from PyQt6.QtCore import Qt
    from PyQt6.QtGui import QGuiApplication
    
    # Importaciones del proyecto
    from app.configuracion.config import Configuracion
    from app.utilidades.logger import configurar_logging
    from app.interfaz_grafica.estilos.temas import TemasApp
    from app.interfaz_grafica.ventana_principal import VentanaPrincipal
    
    print("[INFO] Módulos importados correctamente")
    
except ImportError as e:
    print(f"[ERROR] No se puede importar módulos: {e}")
    print(f"[DEBUG] Directorio raíz configurado: {DIR_RAIZ}")
    print(f"[DEBUG] Directorio actual: {os.getcwd()}")
    
    # Verificar si el error es por PyTorch/Ultralytics
    try:
        import torch
        print(f"[INFO] PyTorch versión {torch.__version__} está instalado")
    except ImportError:
        print("[INFO] PyTorch no está instalado. Ejecuta: pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cpu")
    except Exception as torch_err:
        print(f"[INFO] Error específico de PyTorch: {torch_err}")
    
    sys.exit(1)
    
except Exception as e:
    print(f"[ERROR] Error inesperado durante importación: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

def verificar_dependencias_pesadas():
    """
    Verifica específicamente las dependencias pesadas (PyTorch, Ultralytics)
    y muestra información útil.
    """
    print("[INFO] Verificando dependencias pesadas...")
    
    # Verificar PyTorch
    try:
        import torch
        print(f"  ✅ PyTorch {torch.__version__} cargado")
        print(f"     - CUDA disponible: {torch.cuda.is_available()}")
        if torch.cuda.is_available():
            print(f"     - Dispositivo CUDA: {torch.cuda.get_device_name(0)}")
    except ImportError:
        print("  ⚠️  PyTorch no está instalado")
    except Exception as e:
        print(f"  ⚠️  PyTorch: {e}")
    
    # Verificar Ultralytics/YOLO
    try:
        from ultralytics import YOLO
        print(f"  ✅ Ultralytics cargado")
    except ImportError:
        print("  ⚠️  Ultralytics no está instalado")
    except Exception as e:
        print(f"  ⚠️  Ultralytics: {e}")
    
    print("[INFO] Verificación completada")

def mostrar_splash_epico():
    """Crea y muestra la pantalla de inicio épica."""
    if not TIENE_SPLASH_EPICO:
        return None
    
    app_temp = QApplication.instance()
    if app_temp is None:
        app_temp = QApplication(sys.argv)
    
    splash = SplashScreenEpico()
    splash.show()
    
    # Pequeña pausa para que el splash se dibuje
    QApplication.processEvents()
    time.sleep(0.2)
    
    return splash

def animar_carga_con_splash(splash):
    """Anima la carga con mensajes épicos."""
    if splash is None:
        return
    
    mensajes_epicos = [
        "🔥 Iniciando S.A.R.C.M. - Sistema Automatizado de Reconocimiento y Cuantificación de Microalgas...",
        "⚡ Cargando configuración del sistema...",
        "🧠 Inicializando redes neuronales...",
        "📦 Preparando PyTorch...",
        "🎯 Cargando Ultralytics YOLO...",
        "🔍 Inicializando OpenCV...",
        "📊 Cargando módulos de análisis...",
        "✨ Preparando interfaz gráfica...",
        "🎨 Aplicando tema visual...",
        "�¡S.A.R.C.M. listo para la acción!"
    ]
    
    for i, msg in enumerate(mensajes_epicos):
        splash.mensaje_actualizado.emit(msg)
        splash.progreso_actualizado.emit((i + 1) * 10)
        QApplication.processEvents()
        time.sleep(0.3)  # Pausa para apreciar la animación

def main():
    """Función principal de la aplicación con splash épico."""
    try:
        # --- VERIFICAR DEPENDENCIAS (tu código original) ---
        verificar_dependencias_pesadas()
        
        # --- CONFIGURAR LOGGING (tu código original) ---
        configurar_logging()
        logger = logging.getLogger(__name__)
        logger.info("Iniciando aplicación MicroAlgas Detector con S.A.R.C.M.")
        
        # --- CARGAR CONFIGURACIÓN (tu código original) ---
        config = Configuracion()
        
        # --- CREAR APLICACIÓN QT ---
        app = QApplication.instance()
        if app is None:
            app = QApplication(sys.argv)
        
        # --- MOSTRAR SPLASH ÉPICO (NUEVO) ---
        splash = mostrar_splash_epico()
        
        # --- ANIMAR CARGA CON SPLASH (NUEVO) ---
        if splash:
            animar_carga_con_splash(splash)
        
        # --- CONFIGURAR APLICACIÓN (tu código original) ---
        app.setApplicationName("MicroAlgas Detector")
        app.setOrganizationName("LabMicroAlgas")
        
        # Configurar High DPI de manera compatible
        if hasattr(Qt.ApplicationAttribute, 'AA_EnableHighDpiScaling'):
            app.setAttribute(Qt.ApplicationAttribute.AA_EnableHighDpiScaling, True)
        if hasattr(Qt.ApplicationAttribute, 'AA_UseHighDpiPixmaps'):
            app.setAttribute(Qt.ApplicationAttribute.AA_UseHighDpiPixmaps, True)
        
        # Configurar el estilo de la aplicación
        try:
            TemasApp.aplicar_tema_aplicacion(app, config.tema_aplicacion)
            logger.info(f"Tema '{config.tema_aplicacion}' aplicado correctamente")
            if splash:
                splash.mensaje_actualizado.emit("🎨 Tema aplicado...")
                splash.progreso_actualizado.emit(95)
                QApplication.processEvents()
                time.sleep(0.3)
        except Exception as e:
            logger.warning(f"No se pudo aplicar el tema: {e}")
        
        # --- CREAR VENTANA PRINCIPAL (tu código original) ---
        print("[INFO] Creando ventana principal...")
        if splash:
            splash.mensaje_actualizado.emit("🚀 Creando ventana principal...")
            splash.progreso_actualizado.emit(98)
            QApplication.processEvents()
            time.sleep(0.3)
        
        ventana = VentanaPrincipal(config)
        
        # --- CERRAR SPLASH Y MOSTRAR VENTANA ---
        if splash:
            splash.mensaje_actualizado.emit("✨ ¡S.A.R.C.M. listo!")
            splash.progreso_actualizado.emit(100)
            QApplication.processEvents()
            time.sleep(0.5)
            splash.cerrar_cuando_listo(ventana)
        else:
            ventana.show()
        
        logger.info("Aplicación iniciada correctamente")
        print("[INFO] Ventana principal creada y mostrada")
        print(f"[INFO] Tema aplicado: {config.tema_aplicacion}")
        
        # --- EJECUTAR LOOP PRINCIPAL (tu código original) ---
        return_code = app.exec()
        logger.info(f"Aplicación finalizada con código: {return_code}")
        return return_code
        
    except KeyboardInterrupt:
        print("\n[INFO] Aplicación interrumpida por el usuario")
        return 0
        
    except Exception as e:
        print(f"\n[ERROR CRÍTICO] Error al iniciar la aplicación: {e}")
        import traceback
        traceback.print_exc()
        
        try:
            logger = logging.getLogger(__name__)
            logger.error(f"Error al iniciar la aplicación: {e}", exc_info=True)
        except:
            pass
            
        # Pausa para que el usuario pueda leer el error
        print("\nPresiona Enter para salir...")
        try:
            input()
        except:
            pass
            
        return 1

if __name__ == "__main__":
    # Registrar el tiempo de inicio
    tiempo_inicio = time.time()
    
    exit_code = main()
    
    tiempo_total = time.time() - tiempo_inicio
    print(f"[INFO] Tiempo total de ejecución: {tiempo_total:.2f} segundos")
    sys.exit(exit_code)