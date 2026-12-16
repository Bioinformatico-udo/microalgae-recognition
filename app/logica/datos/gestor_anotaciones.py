"""
Gestor de anotaciones para bounding boxes en formato YOLO.
Maneja la carga, guardado y validación de anotaciones.
"""

import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

logger = logging.getLogger(__name__)


class GestorAnotaciones:
    """
    Clase para gestionar anotaciones de bounding boxes en formato YOLO.
    
    Formato YOLO: <class_id> <x_center> <y_center> <width> <height>
    Todos los valores están normalizados (0-1).
    """
    
    def __init__(self):
        """Inicializa el gestor de anotaciones."""
        logger.info("Gestor de anotaciones inicializado")
        
    def cargar_anotaciones(self, ruta_archivo: Path) -> List[Dict[str, Any]]:
        """
        Carga anotaciones desde un archivo .txt en formato YOLO.
        
        Args:
            ruta_archivo: Ruta al archivo .txt de anotaciones
            
        Returns:
            Lista de diccionarios con las anotaciones
        """
        anotaciones = []
        
        if not ruta_archivo.exists():
            logger.debug(f"Archivo de anotaciones no existe: {ruta_archivo}")
            return anotaciones
            
        try:
            with open(ruta_archivo, 'r', encoding='utf-8') as f:
                for linea_num, linea in enumerate(f, 1):
                    linea = linea.strip()
                    if not linea or linea.startswith('#'):
                        continue
                        
                    try:
                        partes = linea.split()
                        if len(partes) >= 5:
                            class_id = int(partes[0])
                            x_center = float(partes[1])
                            y_center = float(partes[2])
                            width = float(partes[3])
                            height = float(partes[4])
                            
                            # Validar rangos
                            if not (0 <= x_center <= 1 and 0 <= y_center <= 1 and 
                                   0 <= width <= 1 and 0 <= height <= 1):
                                logger.warning(f"Valores fuera de rango en línea {linea_num}: {linea}")
                                continue
                                
                            # Convertir a formato de la aplicación
                            anotacion = {
                                'bbox': [x_center, y_center, width, height],
                                'clase': f"clase_{class_id}",  # Se mapeará después
                                'class_id': class_id,
                                'confianza': 1.0
                            }
                            
                            # Si hay más valores, podría ser confianza
                            if len(partes) >= 6:
                                anotacion['confianza'] = float(partes[5])
                                
                            anotaciones.append(anotacion)
                            
                    except ValueError as e:
                        logger.warning(f"Error parseando línea {linea_num}: {e}")
                        
            logger.debug(f"Cargadas {len(anotaciones)} anotaciones de {ruta_archivo}")
            
        except Exception as e:
            logger.error(f"Error cargando anotaciones de {ruta_archivo}: {e}")
            
        return anotaciones
        
    def guardar_anotaciones(self, ruta_archivo: Path, anotaciones: List[Dict[str, Any]], 
                           mapa_clases: Optional[Dict[str, int]] = None) -> bool:
        """
        Guarda anotaciones en un archivo .txt en formato YOLO.
        
        Args:
            ruta_archivo: Ruta donde guardar el archivo
            anotaciones: Lista de anotaciones a guardar
            mapa_clases: Diccionario que mapea nombres de clase a IDs
            
        Returns:
            True si se guardó correctamente, False en caso contrario
        """
        try:
            # Crear directorio si no existe
            ruta_archivo.parent.mkdir(parents=True, exist_ok=True)
            
            with open(ruta_archivo, 'w', encoding='utf-8') as f:
                for anotacion in anotaciones:
                    bbox = anotacion['bbox']
                    
                    # Obtener class_id
                    if mapa_clases and 'clase' in anotacion:
                        class_id = mapa_clases.get(anotacion['clase'], 0)
                    elif 'class_id' in anotacion:
                        class_id = anotacion['class_id']
                    else:
                        class_id = 0  # Por defecto
                        
                    x_center, y_center, width, height = bbox
                    
                    # Validar valores
                    x_center = max(0, min(1, x_center))
                    y_center = max(0, min(1, y_center))
                    width = max(0, min(1, width))
                    height = max(0, min(1, height))
                    
                    # Escribir línea en formato YOLO
                    linea = f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}"
                    
                    # Añadir confianza si existe y no es 1.0
                    if 'confianza' in anotacion and anotacion['confianza'] != 1.0:
                        linea += f" {anotacion['confianza']:.6f}"
                        
                    f.write(linea + '\n')
                    
            logger.info(f"Guardadas {len(anotaciones)} anotaciones en {ruta_archivo}")
            return True
            
        except Exception as e:
            logger.error(f"Error guardando anotaciones en {ruta_archivo}: {e}")
            return False
            
    def validar_anotaciones(self, anotaciones: List[Dict[str, Any]]) -> List[str]:
        """
        Valida una lista de anotaciones y retorna los errores encontrados.
        
        Args:
            anotaciones: Lista de anotaciones a validar
            
        Returns:
            Lista de mensajes de error (vacía si no hay errores)
        """
        errores = []
        
        for i, anot in enumerate(anotaciones):
            # Verificar campos requeridos
            if 'bbox' not in anot:
                errores.append(f"Anotación {i+1}: falta campo 'bbox'")
                continue
                
            bbox = anot['bbox']
            
            # Verificar formato de bbox
            if not isinstance(bbox, (list, tuple)) or len(bbox) != 4:
                errores.append(f"Anotación {i+1}: bbox debe ser lista de 4 elementos")
                continue
                
            # Verificar rangos
            x, y, w, h = bbox
            if not (0 <= x <= 1):
                errores.append(f"Anotación {i+1}: x_center ({x}) fuera de rango [0,1]")
            if not (0 <= y <= 1):
                errores.append(f"Anotación {i+1}: y_center ({y}) fuera de rango [0,1]")
            if not (0 <= w <= 1):
                errores.append(f"Anotación {i+1}: width ({w}) fuera de rango [0,1]")
            if not (0 <= h <= 1):
                errores.append(f"Anotación {i+1}: height ({h}) fuera de rango [0,1]")
                
            # Verificar clase
            if 'clase' not in anot:
                errores.append(f"Anotación {i+1}: falta campo 'clase'")
                
        return errores
        
    def convertir_a_formato_yolo(self, anotaciones: List[Dict[str, Any]], 
                                 mapa_clases: Dict[str, int]) -> List[str]:
        """
        Convierte anotaciones a líneas de texto en formato YOLO.
        
        Args:
            anotaciones: Lista de anotaciones
            mapa_clases: Diccionario para mapear nombres a IDs
            
        Returns:
            Lista de líneas en formato YOLO
        """
        lineas = []
        
        for anot in anotaciones:
            if 'bbox' not in anot or 'clase' not in anot:
                continue
                
            bbox = anot['bbox']
            class_id = mapa_clases.get(anot['clase'], 0)
            
            x, y, w, h = bbox
            linea = f"{class_id} {x:.6f} {y:.6f} {w:.6f} {h:.6f}"
            
            if 'confianza' in anot and anot['confianza'] != 1.0:
                linea += f" {anot['confianza']:.6f}"
                
            lineas.append(linea)
            
        return lineas
        
    def convertir_desde_formato_yolo(self, lineas: List[str], 
                                     clases: List[str]) -> List[Dict[str, Any]]:
        """
        Convierte líneas en formato YOLO a anotaciones de la aplicación.
        
        Args:
            lineas: Lista de líneas en formato YOLO
            clases: Lista de nombres de clases (índice = class_id)
            
        Returns:
            Lista de anotaciones
        """
        anotaciones = []
        
        for linea in lineas:
            linea = linea.strip()
            if not linea or linea.startswith('#'):
                continue
                
            partes = linea.split()
            if len(partes) < 5:
                continue
                
            try:
                class_id = int(partes[0])
                x = float(partes[1])
                y = float(partes[2])
                w = float(partes[3])
                h = float(partes[4])
                
                # Obtener nombre de clase
                clase = clases[class_id] if 0 <= class_id < len(clases) else f"clase_{class_id}"
                
                anotacion = {
                    'bbox': [x, y, w, h],
                    'clase': clase,
                    'class_id': class_id,
                    'confianza': 1.0
                }
                
                if len(partes) >= 6:
                    anotacion['confianza'] = float(partes[5])
                    
                anotaciones.append(anotacion)
                
            except (ValueError, IndexError) as e:
                logger.warning(f"Error convirtiendo línea '{linea}': {e}")
                
        return anotaciones