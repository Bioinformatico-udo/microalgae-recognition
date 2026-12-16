# Crear archivo de prueba: test_estructura.py
import os
from pathlib import Path

def verificar_estructura():
    estructura_esperada = [
        'app/__init__.py',
        'app/main.py',
        'app/configuracion/config.py',
        'app/interfaz_grafica/ventana_principal.py',
        'datos/',
        'modelos/',
        'requirements.txt'
    ]
    
    print("=== Verificando estructura del proyecto ===")
    
    for item in estructura_esperada:
        ruta = Path(item)
        if ruta.exists():
            print(f"✓ {item}")
        else:
            print(f"✗ {item} - NO ENCONTRADO")
    
    # Crear directorios faltantes automáticamente
    directorios_necesarios = [
        'datos/crudos/imagenes',
        'datos/crudos/etiquetas',
        'datos/procesados/entrenamiento/images',
        'datos/procesados/entrenamiento/labels',
        'datos/procesados/validacion/images',
        'datos/procesados/validacion/labels',
        'datos/procesados/prueba/images',
        'datos/procesados/prueba/labels',
        'modelos/preentrenados',
        'modelos/entrenados/monoclonales/resultados',
        'modelos/entrenados/policlonales/resultados',
        'modelos/configuraciones',
        'resultados/detecciones/exportaciones',
        'resultados/estadisticas'
    ]
    
    print("\n=== Creando directorios faltantes ===")
    for directorio in directorios_necesarios:
        ruta = Path(directorio)
        ruta.mkdir(parents=True, exist_ok=True)
        print(f"✓ {directorio}")
    
    print("\n✅ Estructura verificada y creada")

if __name__ == "__main__":
    verificar_estructura()