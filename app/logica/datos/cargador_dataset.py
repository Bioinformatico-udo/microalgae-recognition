"""
Cargador de datasets para imágenes y anotaciones.
Maneja la carga de datasets en diferentes formatos.
"""

import logging
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
import random

logger = logging.getLogger(__name__)


class CargadorDataset:
    """
    Clase para cargar datasets de imágenes y sus anotaciones.
    Soporta diferentes estructuras de carpetas.
    """
    
    def __init__(self):
        """Inicializa el cargador de datasets."""
        self.formatos_imagen = ['.jpg', '.jpeg', '.png', '.bmp', '.tif']
        logger.info("Cargador de dataset inicializado")
        
    def cargar_dataset(self, ruta: Path) -> Dict[str, Any]:
        """
        Carga un dataset completo desde una ruta.
        
        Args:
            ruta: Ruta al dataset
            
        Returns:
            Diccionario con información del dataset
        """
        resultado = {
            'ruta': ruta,
            'imagenes': [],
            'anotaciones': {},
            'clases': set(),
            'estadisticas': {
                'total_imagenes': 0,
                'imagenes_con_anotaciones': 0,
                'total_anotaciones': 0
            }
        }
        
        if not ruta.exists():
            logger.error(f"La ruta no existe: {ruta}")
            return resultado
            
        # Buscar imágenes en diferentes estructuras
        imagenes = self._buscar_imagenes(ruta)
        resultado['imagenes'] = imagenes
        resultado['estadisticas']['total_imagenes'] = len(imagenes)
        
        # Buscar anotaciones para cada imagen
        for img_path in imagenes:
            anotaciones = self._buscar_anotaciones(img_path)
            if anotaciones:
                resultado['anotaciones'][img_path] = anotaciones
                resultado['estadisticas']['imagenes_con_anotaciones'] += 1
                resultado['estadisticas']['total_anotaciones'] += len(anotaciones)
                
                # Recolectar clases
                for anot in anotaciones:
                    if 'clase' in anot:
                        resultado['clases'].add(anot['clase'])
                        
        logger.info(f"Dataset cargado: {len(imagenes)} imágenes, "
                   f"{resultado['estadisticas']['total_anotaciones']} anotaciones")
        
        return resultado
        
    def _buscar_imagenes(self, ruta: Path) -> List[Path]:
        """
        Busca imágenes en diferentes estructuras de carpetas.
        
        Args:
            ruta: Ruta base de búsqueda
            
        Returns:
            Lista de rutas de imágenes encontradas
        """
        imagenes = []
        ruta = Path(ruta)
        
        # Estrategia 1: Todas las imágenes en la misma carpeta
        for ext in self.formatos_imagen:
            imagenes.extend(ruta.glob(f"*{ext}"))
            imagenes.extend(ruta.glob(f"*{ext.upper()}"))
            
        # Estrategia 2: Estructura YOLO (images/train, images/val)
        if not imagenes:
            for subcarpeta in ['train', 'val', 'test']:
                carpeta = ruta / 'images' / subcarpeta
                if carpeta.exists():
                    for ext in self.formatos_imagen:
                        imagenes.extend(carpeta.glob(f"*{ext}"))
                        imagenes.extend(carpeta.glob(f"*{ext.upper()}"))
                        
        # Estrategia 3: Subcarpetas con imágenes
        if not imagenes:
            for subdir in ruta.iterdir():
                if subdir.is_dir():
                    for ext in self.formatos_imagen:
                        imagenes.extend(subdir.glob(f"*{ext}"))
                        imagenes.extend(subdir.glob(f"*{ext.upper()}"))
                        
        # Eliminar duplicados y ordenar
        return sorted(list(set(imagenes)))
        
    def _buscar_anotaciones(self, ruta_imagen: Path) -> List[Dict[str, Any]]:
        """
        Busca anotaciones para una imagen en diferentes ubicaciones.
        
        Args:
            ruta_imagen: Ruta de la imagen
            
        Returns:
            Lista de anotaciones o lista vacía si no hay
        """
        anotaciones = []
        
        # Posibles ubicaciones del archivo de anotaciones
        posibles_txt = [
            # Misma carpeta, mismo nombre
            ruta_imagen.with_suffix('.txt'),
            
            # Carpeta labels, mismo nombre
            ruta_imagen.parent / 'labels' / ruta_imagen.with_suffix('.txt').name,
            
            # Estructura YOLO inversa
            ruta_imagen.parent.parent / 'labels' / ruta_imagen.parent.name / ruta_imagen.with_suffix('.txt').name,
        ]
        
        for txt_path in posibles_txt:
            if txt_path.exists():
                try:
                    with open(txt_path, 'r', encoding='utf-8') as f:
                        for linea in f:
                            linea = linea.strip()
                            if not linea or linea.startswith('#'):
                                continue
                                
                            partes = linea.split()
                            if len(partes) >= 5:
                                try:
                                    class_id = int(partes[0])
                                    x = float(partes[1])
                                    y = float(partes[2])
                                    w = float(partes[3])
                                    h = float(partes[4])
                                    
                                    anotacion = {
                                        'bbox': [x, y, w, h],
                                        'class_id': class_id,
                                        'clase': f"clase_{class_id}",
                                        'confianza': float(partes[5]) if len(partes) >= 6 else 1.0
                                    }
                                    anotaciones.append(anotacion)
                                except (ValueError, IndexError):
                                    continue
                                    
                    if anotaciones:
                        logger.debug(f"Encontradas {len(anotaciones)} anotaciones en {txt_path}")
                        break
                        
                except Exception as e:
                    logger.warning(f"Error leyendo {txt_path}: {e}")
                    
        return anotaciones
        
    def crear_estructura_yolo(self, imagenes: List[Path], 
                              anotaciones: Dict[Path, List[Dict]],
                              clases: List[str],
                              output_dir: Path,
                              train_ratio: float = 0.8) -> Dict[str, Any]:
        """
        Crea una estructura de dataset en formato YOLO.
        
        Args:
            imagenes: Lista de rutas de imágenes
            anotaciones: Diccionario de anotaciones por imagen
            clases: Lista de nombres de clases
            output_dir: Directorio de salida
            train_ratio: Proporción para entrenamiento (resto para validación)
            
        Returns:
            Diccionario con información del dataset creado
        """
        resultado = {
            'output_dir': output_dir,
            'train': [],
            'val': [],
            'clases': clases,
            'estadisticas': {
                'train_imagenes': 0,
                'val_imagenes': 0,
                'train_anotaciones': 0,
                'val_anotaciones': 0
            }
        }
        
        # Crear directorios
        train_img_dir = output_dir / 'images' / 'train'
        train_lbl_dir = output_dir / 'labels' / 'train'
        val_img_dir = output_dir / 'images' / 'val'
        val_lbl_dir = output_dir / 'labels' / 'val'
        
        for dir_path in [train_img_dir, train_lbl_dir, val_img_dir, val_lbl_dir]:
            dir_path.mkdir(parents=True, exist_ok=True)
            
        # Crear mapa de clases
        mapa_clases = {clase: i for i, clase in enumerate(clases)}
        
        # Dividir imágenes
        indices = list(range(len(imagenes)))
        random.shuffle(indices)
        split_idx = int(len(indices) * train_ratio)
        train_indices = indices[:split_idx]
        val_indices = indices[split_idx:]
        
        # Procesar entrenamiento
        import shutil
        for idx in train_indices:
            img_path = imagenes[idx]
            
            # Copiar imagen
            dest_img = train_img_dir / img_path.name
            shutil.copy2(img_path, dest_img)
            resultado['train'].append(dest_img)
            resultado['estadisticas']['train_imagenes'] += 1
            
            # Guardar anotaciones
            if img_path in anotaciones:
                anots = anotaciones[img_path]
                resultado['estadisticas']['train_anotaciones'] += len(anots)
                
                # Crear archivo de anotaciones
                txt_path = train_lbl_dir / img_path.with_suffix('.txt').name
                with open(txt_path, 'w', encoding='utf-8') as f:
                    for anot in anots:
                        class_id = mapa_clases.get(anot['clase'], 0)
                        x, y, w, h = anot['bbox']
                        f.write(f"{class_id} {x:.6f} {y:.6f} {w:.6f} {h:.6f}\n")
                        
        # Procesar validación
        for idx in val_indices:
            img_path = imagenes[idx]
            
            dest_img = val_img_dir / img_path.name
            shutil.copy2(img_path, dest_img)
            resultado['val'].append(dest_img)
            resultado['estadisticas']['val_imagenes'] += 1
            
            if img_path in anotaciones:
                anots = anotaciones[img_path]
                resultado['estadisticas']['val_anotaciones'] += len(anots)
                
                txt_path = val_lbl_dir / img_path.with_suffix('.txt').name
                with open(txt_path, 'w', encoding='utf-8') as f:
                    for anot in anots:
                        class_id = mapa_clases.get(anot['clase'], 0)
                        x, y, w, h = anot['bbox']
                        f.write(f"{class_id} {x:.6f} {y:.6f} {w:.6f} {h:.6f}\n")
                        
        # Crear archivo data.yaml
        yaml_content = f"""# Dataset generado automáticamente
path: {output_dir.absolute().as_posix()}
train: images/train
val: images/val

nc: {len(clases)}
names: {clases}
"""
        with open(output_dir / 'data.yaml', 'w', encoding='utf-8') as f:
            f.write(yaml_content)
            
        logger.info(f"Estructura YOLO creada en {output_dir}")
        return resultado