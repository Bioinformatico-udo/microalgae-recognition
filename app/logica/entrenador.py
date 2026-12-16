"""
Módulo para entrenamiento de modelos YOLO para detección de microalgas.
"""
import os
import warnings
import yaml
from pathlib import Path
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
import sys

# ============================================
# IMPORTACIONES SEGURAS
# ============================================

# Configuración para suprimir advertencias
os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
os.environ['OPENCV_IO_ENABLE_JASPER'] = '0'
os.environ['PYTHONWARNINGS'] = 'ignore'

warnings.filterwarnings('ignore', message='iCCP')
warnings.filterwarnings('ignore', message='known incorrect sRGB profile')
warnings.filterwarnings('ignore', category=UserWarning)

# Intentar importar ultralytics
try:
    from ultralytics import YOLO
    ULTRALYTICS_AVAILABLE = True
    print("✓ Ultralytics importado correctamente")
except ImportError as e:
    ULTRALYTICS_AVAILABLE = False
    print(f"✗ Error importando ultralytics: {e}")
    print("Ejecute: pip install ultralytics")
    raise

logger = logging.getLogger(__name__)

class EntrenadorMicroAlgas:
    """Clase para entrenar modelos YOLO personalizados para microalgas."""
    
    def __init__(self, config):
        """
        Inicializar entrenador.
        
        Args:
            config: Objeto de configuración de la aplicación
        """
        self.config = config
        self.dataset_path = None
        self.resultado_entrenamiento = None
        self.logger = logging.getLogger(__name__)
    
    def preparar_dataset(self, ruta_dataset: str, tipo_cultivo: str = "monoclonal") -> bool:
        """
        Verificar y preparar dataset.
        """
        try:
            self.dataset_path = Path(ruta_dataset)
            
            logger.info(f"Preparando dataset en: {self.dataset_path}")
            logger.info(f"Tipo de cultivo: {tipo_cultivo}")
            
            if not self.dataset_path.exists():
                logger.error(f"La ruta no existe: {self.dataset_path}")
                return False
            
            # Verificar data.yaml
            yaml_path = self.dataset_path / "data.yaml"
            if not yaml_path.exists():
                logger.error(f"No se encontró data.yaml")
                return False
            
            with open(yaml_path, 'r', encoding='utf-8') as f:
                data_config = yaml.safe_load(f)
            
            nc = data_config.get('nc', 0)
            names = data_config.get('names', [])
            
            logger.info(f"Dataset válido: {nc} clases")
            logger.info(f"Clases: {names}")
            
            # Verificar directorios
            train_dir = self.dataset_path / data_config.get('train', 'images/train')
            val_dir = self.dataset_path / data_config.get('val', 'images/val')
            
            if train_dir.exists():
                train_images = len(list(train_dir.glob("*.jpg"))) + len(list(train_dir.glob("*.png")))
                logger.info(f"Train: {train_images} imágenes")
            
            if val_dir.exists():
                val_images = len(list(val_dir.glob("*.jpg"))) + len(list(val_dir.glob("*.png")))
                logger.info(f"Val: {val_images} imágenes")
            
            return True
            
        except Exception as e:
            logger.error(f"Error preparando dataset: {e}")
            return False
    
    def iniciar_entrenamiento(self, 
                             modelo_base: str = 'yolo11m.pt',
                             epochs: int = 30,
                             batch: int = 16,
                             imgsz: int = 640,
                             lr0: float = 0.01,
                             optimizer: str = 'SGD',
                             patience: int = 10,
                             augment: bool = True,
                             name: Optional[str] = None,
                             project: Optional[str] = None,
                             device: str = '',
                             tipo_cultivo: str = "monoclonal") -> Dict:
        """
        Iniciar entrenamiento.
        """
        try:
            if self.dataset_path is None:
                raise ValueError("Primero debe preparar el dataset")
            
            data_yaml = self.dataset_path / "data.yaml"
            if not data_yaml.exists():
                raise FileNotFoundError(f"No se encontró {data_yaml}")
            
            # Configurar proyecto y nombre
            if project is None:
                project = str(self.config.directorio_modelos / "entrenados")
            
            if name is None:
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                name = f"{tipo_cultivo}_{timestamp}"
            
            logger.info(f"Iniciando entrenamiento: {name}")
            logger.info(f"Modelo base: {modelo_base}")
            logger.info(f"Épocas: {epochs}, Batch: {batch}")
            
            print(f"\n🚀 Iniciando entrenamiento para modelo: {name}")
            print(f"📊 Dataset: {data_yaml}")
            print(f"📈 Parámetros: epochs={epochs}, batch={batch}, imgsz={imgsz}")
            
            # Verificar modelo base
            modelo_base_path = self.config.directorio_modelos / "preentrenados" / modelo_base
            if not modelo_base_path.exists():
                logger.info("Descargando modelo base...")
                print("📥 Descargando modelo base...")
            
            # Cargar modelo
            try:
                model = YOLO(modelo_base)
            except Exception as e:
                logger.error(f"Error cargando modelo: {e}")
                print(f"⚠️ Error cargando {modelo_base}, usando yolo11m.pt")
                model = YOLO('yolo11m.pt')
            
            # Configurar argumentos
            args = {
                'data': str(data_yaml),
                'epochs': epochs,
                'imgsz': imgsz,
                'batch': batch,
                'workers': 4,
                'lr0': lr0,
                'optimizer': optimizer,
                'patience': patience,
                'project': project,
                'name': name,
                'exist_ok': True,
                'pretrained': True,
                'verbose': True,
                'seed': 42,
                'single_cls': (tipo_cultivo == "monoclonal"),
            }
            
            # Aumentación
            if augment:
                args.update({
                    'hsv_h': 0.015, 'hsv_s': 0.7, 'hsv_v': 0.4,
                    'translate': 0.1, 'scale': 0.5, 'fliplr': 0.5,
                })
            
            if device:
                args['device'] = device
            
            print("⚙️ Iniciando entrenamiento YOLO...")
            print("⏳ Esto puede tomar varios minutos/horas...\n")
            
            # Ejecutar entrenamiento
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                results = model.train(**args)
            
            # Resultados
            ruta_modelo_final = Path(project) / name / 'weights' / 'best.pt'
            ruta_ultimo = Path(project) / name / 'weights' / 'last.pt'
            
            self.resultado_entrenamiento = {
                'exito': True,
                'modelo_base': modelo_base,
                'epochs': epochs,
                'batch': batch,
                'imgsz': imgsz,
                'ruta_modelo': str(ruta_modelo_final),
                'ruta_ultimo': str(ruta_ultimo),
                'timestamp': datetime.now().isoformat()
            }
            
            print(f"\n✅ Entrenamiento completado exitosamente")
            print(f"📁 Modelo guardado en: {ruta_modelo_final}")
            
            return self.resultado_entrenamiento
            
        except Exception as e:
            logger.error(f"Error durante el entrenamiento: {e}")
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return {'exito': False, 'error': str(e)}

# Alias para compatibilidad
EntrenadorYOLO = EntrenadorMicroAlgas