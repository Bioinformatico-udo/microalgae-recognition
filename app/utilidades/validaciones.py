"""
Módulo de validaciones para el proyecto de microalgas.
Proporciona funciones para validar datos, rutas y configuraciones.
"""

import logging
from pathlib import Path
from typing import Any, List, Optional, Union, Dict
import re

logger = logging.getLogger(__name__)


class Validaciones:
    """
    Clase con métodos de validación para el proyecto.
    """
    
    @staticmethod
    def validar_ruta(ruta: Union[str, Path], debe_existir: bool = True) -> bool:
        """
        Valida que una ruta sea válida y opcionalmente exista.
        
        Args:
            ruta: Ruta a validar
            debe_existir: Si es True, la ruta debe existir
            
        Returns:
            True si la ruta es válida, False en caso contrario
        """
        try:
            ruta_path = Path(ruta) if isinstance(ruta, str) else ruta
            
            if debe_existir and not ruta_path.exists():
                logger.warning(f"La ruta no existe: {ruta_path}")
                return False
                
            return True
            
        except Exception as e:
            logger.error(f"Error validando ruta {ruta}: {e}")
            return False
            
    @staticmethod
    def validar_bbox(bbox: List[float]) -> List[str]:
        """
        Valida un bounding box en formato [x, y, w, h] normalizado.
        
        Args:
            bbox: Lista de 4 valores [x_center, y_center, width, height]
            
        Returns:
            Lista de errores (vacía si es válido)
        """
        errores = []
        
        if not isinstance(bbox, (list, tuple)):
            errores.append("bbox debe ser una lista o tupla")
            return errores
            
        if len(bbox) != 4:
            errores.append(f"bbox debe tener 4 elementos, tiene {len(bbox)}")
            return errores
            
        x, y, w, h = bbox
        
        # Validar tipos
        for i, val in enumerate([x, y, w, h]):
            if not isinstance(val, (int, float)):
                errores.append(f"Valor en posición {i} debe ser número, es {type(val)}")
                
        # Validar rangos
        if not (0 <= x <= 1):
            errores.append(f"x_center ({x}) debe estar entre 0 y 1")
        if not (0 <= y <= 1):
            errores.append(f"y_center ({y}) debe estar entre 0 y 1")
        if not (0 <= w <= 1):
            errores.append(f"width ({w}) debe estar entre 0 y 1")
        if not (0 <= h <= 1):
            errores.append(f"height ({h}) debe estar entre 0 y 1")
            
        # Validar que el bbox no sea demasiado pequeño
        if w < 0.01:
            errores.append(f"width ({w}) es demasiado pequeño (< 0.01)")
        if h < 0.01:
            errores.append(f"height ({h}) es demasiado pequeño (< 0.01)")
            
        return errores
        
    @staticmethod
    def validar_nombre_clase(nombre: str) -> List[str]:
        """
        Valida un nombre de clase.
        
        Args:
            nombre: Nombre de la clase a validar
            
        Returns:
            Lista de errores (vacía si es válido)
        """
        errores = []
        
        if not nombre:
            errores.append("El nombre de clase no puede estar vacío")
            return errores
            
        if len(nombre) > 50:
            errores.append(f"El nombre de clase es demasiado largo ({len(nombre)} > 50)")
            
        # Solo letras, números, espacios y guiones bajos
        if not re.match(r'^[a-zA-Z0-9\s_\-]+$', nombre):
            errores.append("El nombre solo puede contener letras, números, espacios, _ y -")
            
        return errores
        
    @staticmethod
    def validar_archivo_imagen(ruta: Path) -> List[str]:
        """
        Valida que un archivo sea una imagen válida.
        
        Args:
            ruta: Ruta al archivo de imagen
            
        Returns:
            Lista de errores (vacía si es válido)
        """
        errores = []
        
        if not ruta.exists():
            errores.append(f"El archivo no existe: {ruta}")
            return errores
            
        # Extensiones permitidas
        extensiones = ['.jpg', '.jpeg', '.png', '.bmp', '.tif', '.tiff']
        if ruta.suffix.lower() not in extensiones:
            errores.append(f"Extensión no permitida: {ruta.suffix}. Permitidas: {extensiones}")
            
        # Verificar que se puede abrir con OpenCV (opcional)
        try:
            import cv2
            img = cv2.imread(str(ruta))
            if img is None:
                errores.append(f"No se pudo leer la imagen: {ruta}")
        except ImportError:
            pass  # OpenCV no disponible
            
        return errores
        
    @staticmethod
    def validar_configuracion(config: Dict[str, Any], campos_requeridos: List[str]) -> List[str]:
        """
        Valida que una configuración tenga los campos requeridos.
        
        Args:
            config: Diccionario de configuración
            campos_requeridos: Lista de campos obligatorios
            
        Returns:
            Lista de errores (vacía si es válido)
        """
        errores = []
        
        for campo in campos_requeridos:
            if campo not in config:
                errores.append(f"Campo requerido '{campo}' no encontrado")
            elif config[campo] is None:
                errores.append(f"Campo '{campo}' no puede ser nulo")
                
        return errores
        
    @staticmethod
    def validar_numero_positivo(valor: Union[int, float], nombre: str, 
                                 puede_ser_cero: bool = False) -> List[str]:
        """
        Valida que un número sea positivo.
        
        Args:
            valor: Valor a validar
            nombre: Nombre del campo para mensajes de error
            puede_ser_cero: Si True, permite valor cero
            
        Returns:
            Lista de errores (vacía si es válido)
        """
        errores = []
        
        if not isinstance(valor, (int, float)):
            errores.append(f"{nombre} debe ser un número")
            return errores
            
        if puede_ser_cero:
            if valor < 0:
                errores.append(f"{nombre} debe ser mayor o igual a 0")
        else:
            if valor <= 0:
                errores.append(f"{nombre} debe ser mayor a 0")
                
        return errores
        
    @staticmethod
    def validar_extension_archivo(ruta: Path, extensiones_permitidas: List[str]) -> bool:
        """
        Valida que un archivo tenga una extensión permitida.
        
        Args:
            ruta: Ruta al archivo
            extensiones_permitidas: Lista de extensiones válidas (con punto)
            
        Returns:
            True si la extensión es válida, False en caso contrario
        """
        return ruta.suffix.lower() in [ext.lower() for ext in extensiones_permitidas]
        
    @staticmethod
    def sanitizar_nombre_archivo(nombre: str) -> str:
        """
        Sanitiza un nombre de archivo eliminando caracteres no válidos.
        
        Args:
            nombre: Nombre original
            
        Returns:
            Nombre sanitizado
        """
        # Caracteres no permitidos en Windows
        caracteres_prohibidos = r'<>:"/\|?*'
        for char in caracteres_prohibidos:
            nombre = nombre.replace(char, '_')
            
        # Eliminar espacios al inicio y final
        nombre = nombre.strip()
        
        # No puede terminar en punto
        if nombre.endswith('.'):
            nombre = nombre[:-1] + '_'
            
        # No puede estar vacío
        if not nombre:
            nombre = 'sin_nombre'
            
        return nombre