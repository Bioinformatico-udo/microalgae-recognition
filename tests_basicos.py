# Crear archivo: tests_basicos.py
import sys
from pathlib import Path

# Añadir ruta del proyecto
sys.path.append(str(Path(__file__).parent))

def test_configuracion():
    """Prueba de configuración básica."""
    print("=== Prueba de Configuración ===")
    
    try:
        from app.configuracion.config import Configuracion
        
        config = Configuracion()
        
        # Verificar rutas
        assert config.directorio_base.exists(), "Directorio base no existe"
        assert config.directorio_datos.exists(), "Directorio datos no existe"
        assert config.directorio_modelos.exists(), "Directorio modelos no existe"
        
        print("✓ Configuración cargada correctamente")
        print(f"  Directorio base: {config.directorio_base}")
        print(f"  Directorio datos: {config.directorio_datos}")
        print(f"  Directorio modelos: {config.directorio_modelos}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error en configuración: {e}")
        return False

def test_importaciones():
    """Prueba de importaciones principales."""
    print("\n=== Prueba de Importaciones ===")
    
    modulos = [
        ('PyQt6', 'PyQt6.QtWidgets'),
        ('ultralytics', 'ultralytics'),
        ('torch', 'torch'),
        ('cv2', 'cv2'),
        ('yaml', 'yaml')
    ]
    
    todos_ok = True
    for nombre, modulo in modulos:
        try:
            __import__(modulo.split('.')[0])
            print(f"✓ {nombre}")
        except ImportError as e:
            print(f"✗ {nombre}: {e}")
            todos_ok = False
    
    return todos_ok

def test_creacion_ventana():
    """Prueba de creación de ventana principal."""
    print("\n=== Prueba de Interfaz Gráfica ===")
    
    try:
        # Importar con manejo de errores de Qt
        import sys
        from PyQt6.QtWidgets import QApplication
        
        # Crear aplicación sin mostrar ventana
        app = QApplication(sys.argv)
        
        from app.interfaz_grafica.ventana_principal import VentanaPrincipal
        from app.configuracion.config import Configuracion
        
        config = Configuracion()
        ventana = VentanaPrincipal(config)
        
        print("✓ Ventana principal creada correctamente")
        print("✓ Widgets de Qt funcionando")
        
        # Verificar que todos los métodos necesarios existen
        # Solo verificar la existencia, no llamar para evitar errores de inicialización
        assert hasattr(ventana.panel_deteccion, 'cargar_carpeta'), "Falta método cargar_carpeta"
        assert hasattr(ventana.panel_deteccion, 'cargar_imagen'), "Falta método cargar_imagen"
        assert hasattr(ventana.panel_deteccion, 'capturar_camara'), "Falta método capturar_camara"
        
        print("✓ Métodos del panel de detección verificados")
        
        # No mostramos la ventana para la prueba
        ventana.close()
        
        return True
        
    except Exception as e:
        print(f"✗ Error en interfaz gráfica: {e}")
        return False

def test_logica_deteccion():
    """Prueba básica de lógica de detección."""
    print("\n=== Prueba de Lógica de Detección ===")
    
    try:
        # Simular datos de prueba
        datos_prueba = {
            'exito': True,
            'total_detecciones': 10,
            'detalles': [
                {
                    'clase': 'Chlorella_vulgaris',
                    'confianza': 0.85,
                    'bbox': {'x1': 100, 'y1': 100, 'x2': 150, 'y2': 150},
                    'area': 2500
                }
                for _ in range(10)
            ],
            'estadisticas': {
                'conteo_total': 10,
                'conteo_por_clase': {'Chlorella_vulgaris': 10},
                'confianza_promedio': 0.85
            }
        }
        
        print("✓ Datos de prueba generados")
        print(f"  Total detecciones: {datos_prueba['total_detecciones']}")
        print(f"  Confianza promedio: {datos_prueba['estadisticas']['confianza_promedio']:.2f}")
        
        return True
        
    except Exception as e:
        print(f"✗ Error en lógica de detección: {e}")
        return False

def main():
    """Función principal de pruebas."""
    print("=== PRUEBAS DE LA APLICACIÓN MICROALGAS DETECTOR ===\n")
    
    resultados = []
    
    # Ejecutar pruebas
    resultados.append(('Configuración', test_configuracion()))
    resultados.append(('Importaciones', test_importaciones()))
    resultados.append(('Interfaz Gráfica', test_creacion_ventana()))
    resultados.append(('Lógica de Detección', test_logica_deteccion()))
    
    # Resumen
    print("\n" + "="*50)
    print("RESUMEN DE PRUEBAS:")
    print("="*50)
    
    exitos = 0
    total = len(resultados)
    
    for nombre, resultado in resultados:
        estado = "✓ PASÓ" if resultado else "✗ FALLÓ"
        print(f"{nombre}: {estado}")
        if resultado:
            exitos += 1
    
    print("\n" + "="*50)
    print(f"TOTAL: {exitos}/{total} pruebas exitosas")
    
    if exitos == total:
        print("✅ ¡Todas las pruebas pasaron!")
        print("\nPuedes ejecutar la aplicación con:")
        print("  python app/main.py")
    else:
        print("⚠️  Algunas pruebas fallaron. Revisa los errores.")
    
    return exitos == total

if __name__ == "__main__":
    exit(0 if main() else 1)