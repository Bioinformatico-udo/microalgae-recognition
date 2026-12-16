#!/usr/bin/env python3
"""
Script para crear todos los archivos necesarios del proyecto.
Ejecutar: python crear_archivos.py
"""

import os
from pathlib import Path

# Directorio base
BASE_DIR = Path.cwd()

# Estructura de archivos a crear
archivos = {
    "app/logica/datos/__init__.py": """\"\"\"
Paquete de lógica de datos para el proyecto de microalgas.
\"\"\"
from .gestor_anotaciones import GestorAnotaciones
from .cargador_dataset import CargadorDataset

__all__ = ['GestorAnotaciones', 'CargadorDataset']
""",
    
    "app/logica/__init__.py": """\"\"\"
Paquete de lógica de negocio para el proyecto de microalgas.
\"\"\"
from .datos import GestorAnotaciones, CargadorDataset

__all__ = ['GestorAnotaciones', 'CargadorDataset']
""",
    
    "app/utilidades/__init__.py": """\"\"\"
Paquete de utilidades para el proyecto de microalgas.
\"\"\"
from .validaciones import Validaciones

__all__ = ['Validaciones']
""",
    
    "app/interfaz_grafica/__init__.py": """\"\"\"
Paquete de interfaz gráfica para el proyecto de microalgas.
\"\"\"
from .panel_anotacion import PanelAnotacion

__all__ = ['PanelAnotacion']
""",
    
    "app/logica/datos/gestor_anotaciones.py": """\"\"\"
Gestor de anotaciones para bounding boxes en formato YOLO.
\"\"\"

import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class GestorAnotaciones:
    \"\"\"
    Clase para gestionar anotaciones de bounding boxes en formato YOLO.
    \"\"\"
    
    def __init__(self):
        \"\"\"Inicializa el gestor de anotaciones.\"\"\"
        logger.info("Gestor de anotaciones inicializado")
        
    def cargar_anotaciones(self, ruta_archivo: Path) -> List[Dict[str, Any]]:
        \"\"\"
        Carga anotaciones desde un archivo .txt en formato YOLO.
        \"\"\"
        anotaciones = []
        
        if not ruta_archivo.exists():
            return anotaciones
            
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as f:
                for linea in f:
                    linea = linea.strip()
                    if not linea or linea.startswith('#'):
                        continue
                        
                    partes = linea.split()
                    if len(partes) >= 5:
                        class_id = int(partes[0])
                        x = float(partes[1])
                        y = float(partes[2])
                        w = float(partes[3])
                        h = float(partes[4])
                        
                        anotacion = {
                            'bbox': [x, y, w, h],
                            'clase': f"clase_{class_id}",
                            'class_id': class_id,
                            'confianza': float(partes[5]) if len(partes) >= 6 else 1.0
                        }
                        anotaciones.append(anotacion)
        except Exception as e:
            logger.error(f"Error cargando anotaciones: {e}")
            
        return anotaciones
        
    def guardar_anotaciones(self, ruta_archivo: Path, anotaciones: List[Dict[str, Any]]) -> bool:
        \"\"\"
        Guarda anotaciones en un archivo .txt en formato YOLO.
        \"\"\"
        try:
            ruta_archivo.parent.mkdir(parents=True, exist_ok=True)
            
            with open(ruta_archivo, 'w', encoding='utf-8') as f:
                for anot in anotaciones:
                    if 'bbox' not in anot:
                        continue
                        
                    x, y, w, h = anot['bbox']
                    class_id = anot.get('class_id', 0)
                    
                    f.write(f"{class_id} {x:.6f} {y:.6f} {w:.6f} {h:.6f}\\n")
                    
            logger.info(f"Guardadas {len(anotaciones)} anotaciones")
            return True
            
        except Exception as e:
            logger.error(f"Error guardando anotaciones: {e}")
            return False
""",
    
    "app/logica/datos/cargador_dataset.py": """\"\"\"
Cargador de datasets para imágenes y anotaciones.
\"\"\"

import logging
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger(__name__)


class CargadorDataset:
    \"\"\"
    Clase para cargar datasets de imágenes y sus anotaciones.
    \"\"\"
    
    def __init__(self):
        \"\"\"Inicializa el cargador de datasets.\"\"\"
        self.formatos_imagen = ['.jpg', '.jpeg', '.png', '.bmp', '.tif']
        logger.info("Cargador de dataset inicializado")
        
    def cargar_dataset(self, ruta: Path) -> Dict[str, Any]:
        \"\"\"
        Carga un dataset completo desde una ruta.
        \"\"\"
        resultado = {
            'ruta': ruta,
            'imagenes': [],
            'anotaciones': {}
        }
        
        if not ruta.exists():
            return resultado
            
        # Buscar imágenes
        for ext in self.formatos_imagen:
            resultado['imagenes'].extend(ruta.glob(f"*{ext}"))
            
        return resultado
""",
    
    "app/utilidades/validaciones.py": """\"\"\"
Módulo de validaciones para el proyecto de microalgas.
\"\"\"

import logging
from pathlib import Path
from typing import List, Any, Union
import re

logger = logging.getLogger(__name__)


class Validaciones:
    \"\"\"
    Clase con métodos de validación para el proyecto.
    \"\"\"
    
    @staticmethod
    def validar_bbox(bbox: List[float]) -> List[str]:
        \"\"\"
        Valida un bounding box en formato [x, y, w, h] normalizado.
        \"\"\"
        errores = []
        
        if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
            errores.append("bbox debe ser una lista de 4 elementos")
            return errores
            
        x, y, w, h = bbox
        
        if not (0 <= x <= 1):
            errores.append(f"x_center ({x}) debe estar entre 0 y 1")
        if not (0 <= y <= 1):
            errores.append(f"y_center ({y}) debe estar entre 0 y 1")
        if not (0 <= w <= 1):
            errores.append(f"width ({w}) debe estar entre 0 y 1")
        if not (0 <= h <= 1):
            errores.append(f"height ({h}) debe estar entre 0 y 1")
            
        return errores
        
    @staticmethod
    def validar_nombre_clase(nombre: str) -> List[str]:
        \"\"\"
        Valida un nombre de clase.
        \"\"\"
        errores = []
        
        if not nombre:
            errores.append("El nombre de clase no puede estar vacío")
        elif len(nombre) > 50:
            errores.append("El nombre es demasiado largo")
        elif not re.match(r'^[a-zA-Z0-9\s_\-]+$', nombre):
            errores.append("El nombre contiene caracteres no válidos")
            
        return errores
"""
}

# Crear los archivos
for ruta, contenido in archivos.items():
    archivo_path = BASE_DIR / ruta
    archivo_path.parent.mkdir(parents=True, exist_ok=True)
    
    with open(archivo_path, 'w', encoding='utf-8') as f:
        f.write(contenido)
        
    print(f"✅ Creado: {archivo_path}")

print("\n🎉 ¡Todos los archivos creados correctamente!")
print("\nAhora ejecuta:")
print("python app/main.py")