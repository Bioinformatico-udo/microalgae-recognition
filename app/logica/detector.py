"""
Módulo detector para microalgas usando YOLO.
"""
import cv2
import numpy as np
from typing import Dict, List, Tuple, Optional, Any
import logging
from pathlib import Path
from datetime import datetime
import sys
import warnings

# ============================================
# IMPORTACIONES SEGURAS
# ============================================

# Intentar importar torch con manejo de errores
try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False
    print("⚠️ torch no disponible, algunas funcionalidades pueden estar limitadas")

# Intentar importar ultralytics con manejo de errores
try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
    print("✓ Ultralytics importado correctamente")
except ImportError as e:
    ULTRALYTICS_AVAILABLE = False
    print(f"⚠️ Ultralytics no disponible: {e}")
    
    # Definir YOLO dummy como fallback
    class YOLO:
        def __init__(self, *args, **kwargs):
            pass
        def __call__(self, *args, **kwargs):
            return []
        def train(self, **kwargs):
            return None
# ============================================

logger = logging.getLogger(__name__)

class DetectorMicroAlgas:
    """Clase para detección de microalgas usando YOLO."""
    
    def __init__(self, modelo_path: str, conf_thres: float = 0.25, 
                 iou_thres: float = 0.45, imgsz: int = 640):
        """
        Inicializar detector.
        
        Args:
            modelo_path: Ruta al modelo .pt
            conf_thres: Umbral de confianza
            iou_thres: Umbral de IOU para NMS
            imgsz: Tamaño de imagen para inferencia
        """
        self.logger = logging.getLogger(__name__)
        self.modelo_path = Path(modelo_path) if modelo_path else None
        self.conf_thres = conf_thres
        self.iou_thres = iou_thres
        self.imgsz = imgsz
        
        if not ULTRALYTICS_AVAILABLE:
            self.logger.error("Ultralytics no está disponible. No se puede crear el detector.")
            self.modelo = None
            return
        
        # Aplicar parches adicionales
        self._aplicar_parches_compatibilidad()
        
        # Cargar modelo
        self.modelo = self.cargar_modelo()
        
        # Determinar tipo de cultivo
        self.tipo_cultivo = self.determinar_tipo_cultivo()
        
        # Colores para clases
        self.colores_clases = self.generar_colores_clases()
    
    def _aplicar_parches_compatibilidad(self):
        """Aplicar parches para compatibilidad."""
        if not TORCH_AVAILABLE:
            return
            
        try:
            # Parche para PyTorch 2.6
            original_torch_load = torch.load
            
            def patched_torch_load(*args, **kwargs):
                if 'weights_only' not in kwargs:
                    file_arg = args[0] if args else kwargs.get('f', '')
                    if isinstance(file_arg, (str, Path)) and str(file_arg).endswith('.pt'):
                        kwargs['weights_only'] = False
                return original_torch_load(*args, **kwargs)
            
            torch.load = patched_torch_load
            self.logger.info("Parche de torch.load aplicado")
            
        except Exception as e:
            self.logger.warning(f"Error aplicando parches: {e}")
    
    def cargar_modelo(self) -> Any:
        """Cargar modelo YOLO."""
        if not ULTRALYTICS_AVAILABLE:
            return None
            
        try:
            self.logger.info(f"Cargando modelo desde: {self.modelo_path}")
            
            if not self.modelo_path or not self.modelo_path.exists():
                raise FileNotFoundError(f"Archivo no encontrado: {self.modelo_path}")
            
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                modelo = YOLO(self.modelo_path)
            
            if modelo is None:
                raise ValueError("No se pudo cargar el modelo")
            
            if hasattr(modelo, 'names') and modelo.names:
                self.logger.info(f"Modelo cargado con {len(modelo.names)} clases")
                self.logger.info(f"Clases: {modelo.names}")
            
            return modelo
            
        except Exception as e:
            self.logger.error(f"Error cargando modelo: {e}")
            
            # Intentar método alternativo
            if TORCH_AVAILABLE:
                try:
                    self.logger.info("Intentando método alternativo...")
                    checkpoint = torch.load(self.modelo_path, map_location='cpu', weights_only=False)
                    modelo_base = YOLO('yolo11m.pt')
                    
                    if 'model' in checkpoint:
                        try:
                            modelo_base.model.load_state_dict(checkpoint['model'], strict=False)
                            self.logger.info("Modelo cargado con método alternativo")
                            return modelo_base
                        except Exception as e2:
                            self.logger.error(f"Error cargando state_dict: {e2}")
                    
                    return modelo_base
                    
                except Exception as e2:
                    self.logger.error(f"Método alternativo falló: {e2}")
            
            return None
    
    def determinar_tipo_cultivo(self) -> str:
        """Determinar tipo de cultivo."""
        try:
            if not self.modelo_path:
                return "desconocido"
                
            ruta_str = str(self.modelo_path).lower()
            
            if "monoclonal" in ruta_str or "monoclonales" in ruta_str:
                return "monoclonal"
            elif "policlonal" in ruta_str or "policlonales" in ruta_str:
                return "policlonal"
            elif "preentrenado" in ruta_str:
                return "preentrenado"
            else:
                if hasattr(self.modelo, 'names') and self.modelo.names:
                    num_clases = len(self.modelo.names)
                    return "monoclonal" if num_clases == 1 else "policlonal"
                return "desconocido"
        except:
            return "desconocido"
    
    def generar_colores_clases(self) -> Dict[int, Tuple[int, int, int]]:
        """Generar colores para clases."""
        colores_base = [
            (0, 255, 0), (255, 0, 0), (0, 0, 255), (255, 255, 0),
            (255, 0, 255), (0, 255, 255), (180, 105, 255), (0, 165, 255),
            (128, 0, 128), (0, 128, 128), (128, 128, 0), (128, 0, 0)
        ]
        
        num_clases = 1
        if hasattr(self.modelo, 'names') and self.modelo.names:
            num_clases = len(self.modelo.names)
        
        colores = {}
        for i in range(num_clases):
            color_index = i % len(colores_base)
            colores[i] = colores_base[color_index]
        
        return colores
    
    def obtener_informacion(self) -> Dict:
        """Obtener información del modelo."""
        try:
            info = {
                'ruta_modelo': str(self.modelo_path) if self.modelo_path else None,
                'nombre_modelo': self.modelo_path.stem if self.modelo_path else None,
                'tipo_cultivo': getattr(self, 'tipo_cultivo', 'desconocido'),
                'conf_thres': self.conf_thres,
                'iou_thres': self.iou_thres,
                'imgsz': self.imgsz,
                'num_clases': 0,
                'nombres_clases': {},
                'cargado_en': datetime.now().isoformat(),
            }
            
            if hasattr(self.modelo, 'names') and self.modelo.names:
                info['num_clases'] = len(self.modelo.names)
                info['nombres_clases'] = self.modelo.names
            
            return info
        except Exception as e:
            return {'error': str(e)}
    
    def detectar(self, imagen: np.ndarray) -> Dict:
        """Ejecutar detección."""
        if self.modelo is None:
            return self._crear_resultado_error("Modelo no cargado", imagen)
            
        try:
            if imagen is None:
                raise ValueError("Imagen inválida")
            
            h_original, w_original = imagen.shape[:2]
            
            resultados = self.modelo(
                imagen,
                conf=self.conf_thres,
                iou=self.iou_thres,
                imgsz=self.imgsz,
                verbose=False,
                agnostic_nms=True,
                max_det=1000
            )
            
            if len(resultados) == 0 or resultados[0].boxes is None:
                return self._crear_resultado_vacio(imagen)
            
            resultado = resultados[0]
            boxes = resultado.boxes
            
            detalles = []
            for i, (box, conf, cls_id) in enumerate(zip(
                boxes.xyxy.cpu().numpy(),
                boxes.conf.cpu().numpy(),
                boxes.cls.cpu().numpy().astype(int)
            )):
                x1, y1, x2, y2 = map(float, box)
                
                nombre_clase = str(cls_id)
                if hasattr(self.modelo, 'names') and self.modelo.names:
                    if cls_id < len(self.modelo.names):
                        nombre_clase = self.modelo.names[cls_id]
                
                detalle = {
                    'id': i + 1,
                    'clase': nombre_clase,
                    'clase_id': int(cls_id),
                    'confianza': float(conf),
                    'bbox': {
                        'x1': x1, 'y1': y1, 'x2': x2, 'y2': y2,
                        'centro_x': (x1 + x2) / 2,
                        'centro_y': (y1 + y2) / 2,
                        'ancho': x2 - x1,
                        'alto': y2 - y1,
                        'area': (x2 - x1) * (y2 - y1),
                    }
                }
                detalles.append(detalle)
            
            estadisticas = self._calcular_estadisticas(detalles, w_original, h_original)
            
            return {
                'exito': True,
                'total_detecciones': len(detalles),
                'detalles': detalles,
                'estadisticas': estadisticas,
                'timestamp': datetime.now().isoformat(),
            }
            
        except Exception as e:
            self.logger.error(f"Error en detección: {e}")
            return self._crear_resultado_error(str(e), imagen)
    
    def _calcular_estadisticas(self, detalles: List[Dict], ancho_img: int, alto_img: int) -> Dict:
        """Calcular estadísticas."""
        if not detalles:
            return {'conteo_total': 0, 'cobertura': 0, 'densidad': 0}
        
        areas = [d['bbox']['area'] for d in detalles]
        area_imagen = ancho_img * alto_img
        area_total = sum(areas)
        
        return {
            'conteo_total': len(detalles),
            'cobertura': (area_total / area_imagen) * 100 if area_imagen > 0 else 0,
            'densidad': len(detalles) / area_imagen if area_imagen > 0 else 0,
            'area_total': area_total,
        }
    
    def _crear_resultado_vacio(self, imagen: np.ndarray) -> Dict:
        """Resultado vacío."""
        h, w = imagen.shape[:2] if imagen is not None else (0, 0)
        return {
            'exito': True,
            'total_detecciones': 0,
            'detalles': [],
            'estadisticas': {'conteo_total': 0, 'cobertura': 0, 'densidad': 0},
            'timestamp': datetime.now().isoformat(),
        }
    
    def _crear_resultado_error(self, error: str, imagen=None) -> Dict:
        """Resultado de error."""
        return {
            'exito': False,
            'error': error,
            'total_detecciones': 0,
            'detalles': [],
            'timestamp': datetime.now().isoformat(),
        }
    
    def dibujar_detecciones(self, imagen: np.ndarray, resultados: Dict,
                           mostrar_bbox=True, mostrar_etiquetas=True,
                           mostrar_confianza=True, **kwargs) -> np.ndarray:
        """Dibujar detecciones."""
        img = imagen.copy()
        
        if not resultados.get('exito', False) or not resultados.get('detalles'):
            return img
        
        for detalle in resultados['detalles']:
            bbox = detalle['bbox']
            x1, y1 = int(bbox['x1']), int(bbox['y1'])
            x2, y2 = int(bbox['x2']), int(bbox['y2'])
            
            clase_id = detalle['clase_id']
            color = self.colores_clases.get(clase_id, (0, 255, 0))
            
            if mostrar_bbox:
                cv2.rectangle(img, (x1, y1), (x2, y2), color, 2)
            
            if mostrar_etiquetas or mostrar_confianza:
                texto = detalle['clase']
                if mostrar_confianza:
                    texto += f" {detalle['confianza']:.2f}"
                cv2.putText(img, texto, (x1, y1-5), cv2.FONT_HERSHEY_SIMPLEX, 0.5, color, 1)
        
        return img