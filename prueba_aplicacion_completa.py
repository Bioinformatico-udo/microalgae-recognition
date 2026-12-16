# Crear archivo: prueba_aplicacion_completa.py
import sys
import os
from pathlib import Path
import subprocess

def ejecutar_prueba_interactiva():
    """Ejecutar pruebas interactivas de la aplicación."""
    
    print("=== MODO DE PRUEBA INTERACTIVA ===\n")
    print("Este modo te guiará por las funcionalidades principales.\n")
    
    opciones = {
        '1': "Probar gestión de datos",
        '2': "Probar entrenamiento (simulado)",
        '3': "Probar detección con modelo preentrenado",
        '4': "Probar estadísticas",
        '5': "Ejecutar aplicación completa",
        '6': "Salir"
    }
    
    while True:
        print("\n" + "="*50)
        print("MENÚ DE PRUEBAS")
        print("="*50)
        
        for key, value in opciones.items():
            print(f"{key}. {value}")
        
        opcion = input("\nSelecciona una opción (1-6): ").strip()
        
        if opcion == '1':
            probar_gestion_datos()
        elif opcion == '2':
            probar_entrenamiento()
        elif opcion == '3':
            probar_deteccion()
        elif opcion == '4':
            probar_estadisticas()
        elif opcion == '5':
            ejecutar_aplicacion_completa()
        elif opcion == '6':
            print("\n¡Gracias por probar la aplicación!")
            break
        else:
            print("Opción no válida. Intenta de nuevo.")

def probar_gestion_datos():
    """Probar funcionalidad de gestión de datos."""
    print("\n=== PRUEBA: Gestión de Datos ===")
    
    # Crear dataset de prueba si no existe
    dataset_prueba = Path("datos/crudos/dataset_prueba")
    
    if not dataset_prueba.exists():
        print("Creando dataset de prueba...")
        from crear_datos_prueba import crear_dataset_prueba
        crear_dataset_prueba()
    
    print(f"Dataset de prueba disponible en: {dataset_prueba}")
    print("\nPara probar manualmente:")
    print("1. Ejecuta: python app/main.py")
    print("2. Ve a la pestaña 'Gestión de Datos'")
    print("3. Carga el dataset de prueba")
    print("4. Procesa el dataset")
    
    input("\nPresiona Enter para continuar...")

def probar_entrenamiento():
    """Probar funcionalidad de entrenamiento (simulado)."""
    print("\n=== PRUEBA: Entrenamiento Simulado ===")
    
    # Verificar si tenemos modelo preentrenado YOLO11
    modelo_path = Path("modelos/preentrenados/yolo11m.pt")
    
    if not modelo_path.exists():
        print("Descargando modelo YOLO11m preentrenado...")
        
        # Crear directorio si no existe
        modelo_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Descargar modelo (esto puede tardar)
        try:
            from ultralytics import YOLO
            print("Descargando modelo desde ultralytics...")
            modelo = YOLO('yolo11m.pt')
            modelo.save(str(modelo_path))
            print(f"Modelo descargado en: {modelo_path}")
        except Exception as e:
            print(f"Error descargando modelo: {e}")
            print("Puedes descargarlo manualmente desde:")
            print("https://github.com/ultralytics/assets/releases/download/v8.1.0/yolo11m.pt")
    
    print(f"Modelo disponible en: {modelo_path}")
    print("\nPara probar entrenamiento:")
    print("1. Primero carga y procesa un dataset")
    print("2. Ve a la pestaña 'Entrenamiento'")
    print("3. Configura los hiperparámetros")
    print("4. Inicia el entrenamiento")
    
    # Mostrar configuración de ejemplo
    print("\nConfiguración de ejemplo para entrenamiento:")
    print("  - Épocas: 10 (para prueba rápida)")
    print("  - Batch size: 4")
    print("  - Tamaño imagen: 320")
    
    input("\nPresiona Enter para continuar...")

def probar_deteccion():
    """Probar funcionalidad de detección."""
    print("\n=== PRUEBA: Detección y Conteo ===")
    
    # Verificar si tenemos imágenes de prueba
    imagenes_prueba = list(Path("datos/crudos/dataset_prueba/images").glob("*.jpg"))
    
    if imagenes_prueba:
        print(f"Imágenes de prueba disponibles: {len(imagenes_prueba)}")
        print(f"Primera imagen: {imagenes_prueba[0].name}")
    else:
        print("No hay imágenes de prueba. Ejecuta primero 'Probar gestión de datos'")
        return
    
    print("\nPara probar detección:")
    print("1. Ve a la pestaña 'Detección y Conteo'")
    print("2. Carga un modelo (puede ser el preentrenado)")
    print("3. Carga una imagen de prueba")
    print("4. Ejecuta la detección")
    print("5. Observa los resultados y el conteo")
    
    input("\nPresiona Enter para continuar...")

def probar_estadisticas():
    """Probar funcionalidad de estadísticas."""
    print("\n=== PRUEBA: Análisis Estadístico ===")
    
    print("Las estadísticas se generan automáticamente después de:")
    print("1. Procesar un dataset")
    print("2. Ejecutar detecciones")
    
    print("\nTipos de estadísticas disponibles:")
    print("  - Conteo por clase")
    print("  - Distribución de tamaños")
    print("  - Evolución temporal")
    print("  - Comparativas entre muestras")
    
    print("\nPara probar:")
    print("1. Ejecuta algunas detecciones")
    print("2. Ve a la pestaña 'Estadísticas'")
    print("3. Explora las diferentes visualizaciones")
    
    input("\nPresiona Enter para continuar...")

def ejecutar_aplicacion_completa():
    """Ejecutar la aplicación completa."""
    print("\n=== EJECUTANDO APLICACIÓN COMPLETA ===")
    print("La aplicación se iniciará en una nueva ventana.")
    print("Cierra la ventana para regresar a este menú.\n")
    
    input("Presiona Enter para iniciar la aplicación...")
    
    try:
        # Ejecutar la aplicación
        subprocess.run([sys.executable, "app/main.py"])
    except KeyboardInterrupt:
        print("\nAplicación cerrada por el usuario.")
    except Exception as e:
        print(f"Error al ejecutar la aplicación: {e}")

if __name__ == "__main__":
    # Primero verificar que todo esté configurado
    print("=== PREPARACIÓN DEL ENTORNO ===")
    
    # Verificar estructura
    from test_estructura import verificar_estructura
    verificar_estructura()
    
    # Ejecutar pruebas básicas
    from tests_basicos import main as pruebas_basicas
    if pruebas_basicas():
        # Si las pruebas básicas pasan, mostrar menú interactivo
        ejecutar_prueba_interactiva()
    else:
        print("\n⚠️  Corrige los errores antes de continuar.")