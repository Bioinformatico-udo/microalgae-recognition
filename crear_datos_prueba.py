# Crear archivo: crear_datos_prueba.py
import cv2
import numpy as np
from pathlib import Path
import random
import yaml

def crear_dataset_prueba():
    """Crear un dataset de prueba con imágenes sintéticas."""
    print("=== Creando dataset de prueba ===")
    
    # Ruta para dataset de prueba
    dataset_path = Path("datos/crudos/dataset_prueba")
    dataset_path.mkdir(parents=True, exist_ok=True)
    
    # Crear subdirectorios
    (dataset_path / "images").mkdir(exist_ok=True)
    (dataset_path / "labels").mkdir(exist_ok=True)
    
    # Parámetros
    num_imagenes = 20
    clases = ['0', '1', '2']  # 3 clases para policlonal
    
    print(f"Generando {num_imagenes} imágenes de prueba...")
    
    for i in range(num_imagenes):
        # Crear imagen de fondo (simulando microscopio)
        img = np.ones((640, 640, 3), dtype=np.uint8) * 150  # Fondo gris
        
        # Añadir ruido - CORRECCIÓN: usar valores entre 0-40 y restar 20
        # Alternativa más simple: usar random.randint con dtype int32 y luego convertir
        ruido = np.random.randint(0, 40, (640, 640, 3), dtype=np.int32) - 20
        img = np.clip(img.astype(np.int32) + ruido, 0, 255).astype(np.uint8)
        
        # Generar etiquetas YOLO
        etiquetas = []
        num_objetos = random.randint(5, 15)
        
        for j in range(num_objetos):
            # Posición aleatoria
            x_center = random.uniform(0.1, 0.9)
            y_center = random.uniform(0.1, 0.9)
            
            # Tamaño aleatorio (microalgas pequeñas)
            width = random.uniform(0.02, 0.08)
            height = random.uniform(0.02, 0.08)
            
            # Clase aleatoria
            clase = random.choice(clases)
            
            # Añadir a etiquetas
            etiquetas.append(f"{clase} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}")
            
            # Dibujar círculo en la imagen (para visualización)
            x_pixel = int(x_center * 640)
            y_pixel = int(y_center * 640)
            radio = int(max(width, height) * 640 / 2)
            
            # Color según clase
            if clase == '0':
                color = (0, 255, 0)  # Verde - Chlorella
            elif clase == '1':
                color = (255, 0, 0)  # Azul - Spirulina
            else:
                color = (0, 0, 255)  # Rojo - Dunaliella
            
            cv2.circle(img, (x_pixel, y_pixel), radio, color, -1)
            cv2.circle(img, (x_pixel, y_pixel), radio, (255, 255, 255), 2)
        
        # Guardar imagen
        nombre_imagen = f"microalga_{i:03d}.jpg"
        ruta_imagen = dataset_path / "images" / nombre_imagen
        cv2.imwrite(str(ruta_imagen), img)
        
        # Guardar etiquetas
        nombre_etiqueta = f"microalga_{i:03d}.txt"
        ruta_etiqueta = dataset_path / "labels" / nombre_etiqueta
        
        with open(ruta_etiqueta, 'w') as f:
            f.write("\n".join(etiquetas))
        
        print(f"  Generada: {nombre_imagen} con {num_objetos} objetos")
    
    # Crear archivo data.yaml
    config_yaml = {
        'path': str(dataset_path.absolute()),
        'train': 'images',
        'val': 'images',  # Para prueba usamos las mismas
        'nc': len(clases),
        'names': ['Chlorella_vulgaris', 'Spirulina_maxima', 'Dunaliella_salina']
    }
    
    ruta_yaml = dataset_path / "data.yaml"
    with open(ruta_yaml, 'w') as f:
        yaml.dump(config_yaml, f, default_flow_style=False)
    
    print(f"\n✅ Dataset de prueba creado en: {dataset_path}")
    print(f"   - Imágenes: {dataset_path / 'images'}")
    print(f"   - Etiquetas: {dataset_path / 'labels'}")
    print(f"   - Configuración: {ruta_yaml}")
    
    return dataset_path

if __name__ == "__main__":
    crear_dataset_prueba()