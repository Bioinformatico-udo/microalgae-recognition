import shutil
import yaml
import random
from pathlib import Path
from typing import Dict, List, Tuple, Any
import logging
from PIL import Image
import json

class ProcesadorDataset:
    """Clase para procesar datasets de microalgas para YOLO."""
    
    def __init__(self, ruta_dataset: Path, config: Dict[str, Any]):
        self.ruta_dataset = ruta_dataset
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.estadisticas = {}
        
        # Directorios esperados en el dataset original
        self.directorios_origen = ['images', 'labels']
        
        # Directorios para el dataset procesado
        self.directorios_procesados = ['images/train', 'images/val', 'images/test',
                                      'labels/train', 'labels/val', 'labels/test']
        
        # Variables para almacenar información de clases
        self.clases_detectadas = set()
        self.nombres_clases = []
    
    def obtener_informacion_dataset(self) -> Dict[str, Any]:
        """Obtener información básica del dataset."""
        try:
            self.logger.info(f"Analizando dataset en: {self.ruta_dataset}")
            
            # Verificar estructura básica
            estructura_valida = self.validar_estructura_dataset()
            
            # Contar imágenes y etiquetas
            num_imagenes = 0
            num_etiquetas = 0
            tamano_total_imagenes = 0
            coincidencias = 0
            
            if estructura_valida:
                # Buscar imágenes
                extensiones_imagen = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
                for ext in extensiones_imagen:
                    imagenes = list(self.ruta_dataset.rglob(f'*{ext}'))
                    num_imagenes += len(imagenes)
                    
                    # Calcular tamaño total
                    for img_path in imagenes:
                        try:
                            tamano_total_imagenes += img_path.stat().st_size
                        except:
                            pass
                
                # Buscar etiquetas
                etiquetas = list(self.ruta_dataset.rglob('*.txt'))
                num_etiquetas = len(etiquetas)
                
                # Verificar coincidencias
                coincidencias = self._contar_coincidencias()
                
                # Detectar clases en etiquetas
                self.clases_detectadas = self._detectar_clases()
            
            info = {
                'nombre_dataset': self.ruta_dataset.name,
                'ruta_dataset': str(self.ruta_dataset),
                'estructura_valida': estructura_valida,
                'num_imagenes': num_imagenes,
                'num_etiquetas': num_etiquetas,
                'coincidencias': coincidencias,
                'clases_detectadas': sorted(list(self.clases_detectadas)),
                'tamano_total_imagenes': tamano_total_imagenes
            }
            
            self.logger.info(f"Información del dataset: {info}")
            return info
            
        except Exception as e:
            self.logger.error(f"Error al obtener información: {e}")
            return {
                'nombre_dataset': self.ruta_dataset.name,
                'ruta_dataset': str(self.ruta_dataset),
                'estructura_valida': False,
                'num_imagenes': 0,
                'num_etiquetas': 0,
                'coincidencias': 0,
                'clases_detectadas': [],
                'tamano_total_imagenes': 0
            }
    
    def _contar_coincidencias(self) -> int:
        """Contar coincidencias entre imágenes y etiquetas."""
        try:
            # Buscar todas las imágenes
            extensiones_imagen = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
            todas_imagenes = []
            for ext in extensiones_imagen:
                imagenes = list(self.ruta_dataset.rglob(f'*{ext}'))
                todas_imagenes.extend(imagenes)
            
            # Buscar todas las etiquetas
            todas_etiquetas = list(self.ruta_dataset.rglob('*.txt'))
            
            # Contar coincidencias (mismo nombre base)
            coincidencias = 0
            for img_path in todas_imagenes:
                nombre_base = img_path.stem
                etiqueta_path = img_path.parent / f"{nombre_base}.txt"
                
                # Buscar en cualquier ubicación
                for etiqueta in todas_etiquetas:
                    if etiqueta.stem == nombre_base:
                        coincidencias += 1
                        break
            
            self.logger.info(f"Coincidencias encontradas: {coincidencias} de {len(todas_imagenes)} imágenes")
            return coincidencias
            
        except Exception as e:
            self.logger.error(f"Error al contar coincidencias: {e}")
            return 0
    
    def _detectar_clases(self) -> set:
        """Detectar clases únicas en las etiquetas."""
        clases = set()
        try:
            etiquetas = list(self.ruta_dataset.rglob('*.txt'))
            
            for etiqueta_path in etiquetas:
                try:
                    with open(etiqueta_path, 'r') as f:
                        lineas = f.readlines()
                    
                    for linea in lineas:
                        partes = linea.strip().split()
                        if partes:
                            clase_id = int(partes[0])
                            clases.add(clase_id)
                except:
                    continue
            
            self.logger.info(f"Clases detectadas: {sorted(clases)}")
            return clases
            
        except Exception as e:
            self.logger.error(f"Error al detectar clases: {e}")
            return set()
    
    def _detectar_distribucion_clases(self) -> Dict[int, int]:
        """Detectar distribución de clases en las etiquetas."""
        distribucion = {}
        try:
            etiquetas = list(self.ruta_dataset.rglob('*.txt'))
            
            for etiqueta_path in etiquetas:
                try:
                    with open(etiqueta_path, 'r') as f:
                        lineas = f.readlines()
                    
                    for linea in lineas:
                        partes = linea.strip().split()
                        if partes:
                            clase_id = int(partes[0])
                            distribucion[clase_id] = distribucion.get(clase_id, 0) + 1
                except:
                    continue
            
            self.logger.info(f"Distribución de clases: {dict(sorted(distribucion.items()))}")
            return dict(sorted(distribucion.items()))
            
        except Exception as e:
            self.logger.error(f"Error al detectar distribución: {e}")
            return {}
    
    def _generar_nombres_clases(self, tipo_cultivo: str) -> List[str]:
        """Generar nombres de clases según tipo de cultivo y clases detectadas."""
        try:
            # Ordenar clases detectadas
            clases_ordenadas = sorted(list(self.clases_detectadas))
            
            # Si no hay clases detectadas, usar clases por defecto según tipo
            if not clases_ordenadas:
                if tipo_cultivo.lower() == 'monoclonal':
                    return ['Chlorella_vulgaris']
                else:  # policlonal
                    return ['Chlorella', 'Spirulina', 'Dunaliella']
            
            # Si hay clases detectadas, mapearlas a nombres
            nombres = []
            if tipo_cultivo.lower() == 'monoclonal':
                # Para monoclonal, todas las clases son Chlorella_vulgaris
                nombres = ['Chlorella_vulgaris' for _ in clases_ordenadas]
            else:
                # Para policlonal, usar nombres específicos
                nombres_microalgas = ['Chlorella', 'Spirulina', 'Dunaliella', 
                                     'Scenedesmus', 'Haematococcus', 'Nannochloropsis']
                
                # Asignar nombres según el ID de clase
                for clase_id in clases_ordenadas:
                    if clase_id < len(nombres_microalgas):
                        nombres.append(nombres_microalgas[clase_id])
                    else:
                        nombres.append(f'Microalga_{clase_id}')
            
            self.logger.info(f"Nombres generados para {tipo_cultivo}: {nombres}")
            return nombres
            
        except Exception as e:
            self.logger.error(f"Error generando nombres de clases: {e}")
            if tipo_cultivo.lower() == 'monoclonal':
                return ['Chlorella_vulgaris']
            else:
                return ['Chlorella', 'Spirulina', 'Dunaliella']
    
    def validar_estructura_dataset(self) -> bool:
        """Validar estructura básica del dataset."""
        try:
            self.logger.info(f"Validando estructura en: {self.ruta_dataset}")
            
            # Verificar que el directorio exista
            if not self.ruta_dataset.exists():
                self.logger.error(f"El directorio no existe: {self.ruta_dataset}")
                return False
            
            # Verificar que sea un directorio
            if not self.ruta_dataset.is_dir():
                self.logger.error(f"La ruta no es un directorio: {self.ruta_dataset}")
                return False
            
            # Listar contenido
            contenido = list(self.ruta_dataset.iterdir())
            self.logger.info(f"Contenido del dataset: {[item.name for item in contenido]}")
            
            # Buscar imágenes y etiquetas en cualquier ubicación
            extensiones_imagen = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
            imagenes_encontradas = []
            for ext in extensiones_imagen:
                imagenes = list(self.ruta_dataset.rglob(f'*{ext}'))
                imagenes_encontradas.extend(imagenes)
            
            etiquetas_encontradas = list(self.ruta_dataset.rglob('*.txt'))
            
            self.logger.info(f"Imágenes encontradas: {len(imagenes_encontradas)}")
            self.logger.info(f"Etiquetas encontradas: {len(etiquetas_encontradas)}")
            
            # Para YOLO, necesitamos al menos algunas imágenes y etiquetas
            if len(imagenes_encontradas) == 0:
                self.logger.error("No se encontraron imágenes en el dataset")
                return False
            
            # Detectar clases
            self.clases_detectadas = self._detectar_clases()
            self.logger.info(f"Clases únicas detectadas: {len(self.clases_detectadas)}")
            
            # Considerar válido si hay imágenes
            return len(imagenes_encontradas) > 0
            
        except Exception as e:
            self.logger.error(f"Error en validación: {e}")
            return False
    
    def dividir_dataset(self, train_ratio: float = 0.7, val_ratio: float = 0.15):
        """Dividir dataset en train, val y test."""
        try:
            self.logger.info(f"Dividiendo dataset: train={train_ratio}, val={val_ratio}, test={1-train_ratio-val_ratio}")
            
            # Buscar todas las imágenes
            extensiones_imagen = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']
            todas_imagenes = []
            for ext in extensiones_imagen:
                imagenes = list(self.ruta_dataset.rglob(f'*{ext}'))
                todas_imagenes.extend(imagenes)
            
            if not todas_imagenes:
                self.logger.error("No se encontraron imágenes para dividir")
                return False
            
            # Ordenar para reproducibilidad
            todas_imagenes.sort()
            
            # Mezclar con semilla fija para reproducibilidad
            random.seed(42)
            random.shuffle(todas_imagenes)
            
            # Calcular índices de división
            n_total = len(todas_imagenes)
            n_train = int(n_total * train_ratio)
            n_val = int(n_total * val_ratio)
            
            # Ajustar para que no queden imágenes sin asignar
            n_test = n_total - n_train - n_val
            if n_test < 0:
                # Ajustar proporciones
                n_test = 0
                n_val = n_total - n_train
            
            self.logger.info(f"Total imágenes: {n_total}")
            self.logger.info(f"Train: {n_train} ({n_train/n_total*100:.1f}%)")
            self.logger.info(f"Val: {n_val} ({n_val/n_total*100:.1f}%)")
            self.logger.info(f"Test: {n_test} ({n_test/n_total*100:.1f}%)")
            
            # Dividir
            imagenes_train = todas_imagenes[:n_train]
            imagenes_val = todas_imagenes[n_train:n_train + n_val]
            imagenes_test = todas_imagenes[n_train + n_val:]
            
            # Guardar las divisiones
            self.divisiones = {
                'train': imagenes_train,
                'val': imagenes_val,
                'test': imagenes_test,
                'total': n_total
            }
            
            # Verificar que haya elementos en cada conjunto
            if len(imagenes_train) == 0:
                self.logger.warning("¡Cuidado! Conjunto de entrenamiento vacío")
            
            if len(imagenes_val) == 0:
                self.logger.warning("¡Cuidado! Conjunto de validación vacío")
            
            if len(imagenes_test) == 0:
                self.logger.warning("¡Cuidado! Conjunto de prueba vacío")
            
            # Crear estructura de mapeo para etiquetas
            self._mapear_etiquetas()
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error al dividir dataset: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def _mapear_etiquetas(self):
        """Mapear etiquetas correspondientes a cada imagen."""
        try:
            # Buscar todas las etiquetas
            todas_etiquetas = {}
            etiquetas_paths = list(self.ruta_dataset.rglob('*.txt'))
            
            for etiqueta_path in etiquetas_paths:
                todas_etiquetas[etiqueta_path.stem] = etiqueta_path
            
            # Mapear etiquetas para cada conjunto
            self.etiquetas_divisiones = {'train': [], 'val': [], 'test': []}
            
            for conjunto in ['train', 'val', 'test']:
                imagenes = self.divisiones[conjunto]
                etiquetas_conjunto = []
                
                for img_path in imagenes:
                    nombre_base = img_path.stem
                    if nombre_base in todas_etiquetas:
                        etiquetas_conjunto.append(todas_etiquetas[nombre_base])
                    else:
                        # Crear etiqueta vacía si no existe
                        etiqueta_vacia = img_path.parent / f"{nombre_base}.txt"
                        etiqueta_vacia.touch()
                        etiquetas_conjunto.append(etiqueta_vacia)
                        self.logger.info(f"Etiqueta vacía creada para: {nombre_base}")
                
                self.etiquetas_divisiones[conjunto] = etiquetas_conjunto
            
            # Contar estadísticas
            for conjunto in ['train', 'val', 'test']:
                imagenes = len(self.divisiones[conjunto])
                etiquetas = len(self.etiquetas_divisiones[conjunto])
                self.logger.info(f"{conjunto}: {imagenes} imágenes, {etiquetas} etiquetas")
                
        except Exception as e:
            self.logger.error(f"Error al mapear etiquetas: {e}")
    
    def generar_config_yaml(self, tipo_cultivo: str = 'monoclonal'):
        """Generar archivo de configuración YAML para YOLO."""
        try:
            # Detectar clases si no se han detectado
            if not self.clases_detectadas:
                self.clases_detectadas = self._detectar_clases()
            
            # Generar nombres de clases según tipo de cultivo y clases detectadas
            self.nombres_clases = self._generar_nombres_clases(tipo_cultivo)
            
            # Número de clases es el número de clases únicas detectadas
            # Si no hay clases detectadas, usar 1 para monoclonal o 3 para policlonal
            if self.clases_detectadas:
                num_clases = len(self.clases_detectadas)
            else:
                if tipo_cultivo.lower() == 'monoclonal':
                    num_clases = 1
                else:  # policlonal
                    num_clases = 3
            
            # Crear configuración
            config = {
                'path': '.',  # Ruta relativa al dataset
                'train': 'images/train',
                'val': 'images/val',
                'test': 'images/test',
                'nc': num_clases,
                'names': self.nombres_clases
            }
            
            # Guardar configuración
            config_path = self.ruta_dataset / 'data.yaml'
            with open(config_path, 'w') as f:
                yaml.dump(config, f, default_flow_style=False, sort_keys=False)
            
            self.logger.info(f"Archivo data.yaml generado: {config_path}")
            self.logger.info(f"Configuración: {config}")
            
            # Guardar tipo de cultivo para referencia futura
            self.tipo_cultivo_actual = tipo_cultivo
            
            return config_path
            
        except Exception as e:
            self.logger.error(f"Error al generar YAML: {e}")
            return None
    
    def crear_dataset_procesado(self) -> Path:
        """Crear dataset procesado con estructura YOLO estándar."""
        try:
            # Verificar que se hayan hecho las divisiones
            if not hasattr(self, 'divisiones'):
                self.logger.error("Primero debe dividir el dataset")
                return None
            
            # Crear directorio para dataset procesado
            nombre_procesado = f"{self.ruta_dataset.name}_procesado"
            ruta_procesado = self.config.directorio_datos / nombre_procesado
            
            # Eliminar si ya existe
            if ruta_procesado.exists():
                shutil.rmtree(ruta_procesado)
            
            # Crear estructura de directorios
            for directorio in self.directorios_procesados:
                dir_path = ruta_procesado / directorio
                dir_path.mkdir(parents=True, exist_ok=True)
            
            self.logger.info(f"Creando dataset procesado en: {ruta_procesado}")
            
            # Copiar imágenes y etiquetas
            total_copiados = 0
            
            for conjunto in ['train', 'val', 'test']:
                imagenes = self.divisiones[conjunto]
                etiquetas = self.etiquetas_divisiones[conjunto]
                
                self.logger.info(f"Procesando conjunto {conjunto}: {len(imagenes)} imágenes")
                
                for i, (img_path, label_path) in enumerate(zip(imagenes, etiquetas)):
                    try:
                        # Nuevos nombres manteniendo la extensión
                        nuevo_nombre = f"{conjunto}_{i:04d}{img_path.suffix}"
                        
                        # Ruta destino para imagen
                        img_destino = ruta_procesado / 'images' / conjunto / nuevo_nombre
                        
                        # Copiar imagen
                        shutil.copy2(img_path, img_destino)
                        
                        # Ruta destino para etiqueta
                        label_destino = ruta_procesado / 'labels' / conjunto / f"{conjunto}_{i:04d}.txt"
                        
                        # Copiar o crear etiqueta
                        if label_path.exists() and label_path.stat().st_size > 0:
                            shutil.copy2(label_path, label_destino)
                        else:
                            # Crear etiqueta vacía
                            label_destino.touch()
                        
                        total_copiados += 1
                        
                        # Mostrar progreso cada 10 archivos
                        if (i + 1) % 10 == 0:
                            self.logger.info(f"  Copiados {i + 1}/{len(imagenes)} archivos para {conjunto}")
                            
                    except Exception as e:
                        self.logger.warning(f"Error copiando {img_path.name}: {e}")
                        continue
            
            # Generar archivo data.yaml para el dataset procesado
            if hasattr(self, 'tipo_cultivo_actual'):
                self.generar_config_yaml(self.tipo_cultivo_actual)
            
            # Mover data.yaml al directorio procesado
            data_yaml_original = self.ruta_dataset / 'data.yaml'
            if data_yaml_original.exists():
                shutil.copy2(data_yaml_original, ruta_procesado / 'data.yaml')
            else:
                # Generar uno nuevo
                if hasattr(self, 'tipo_cultivo_actual'):
                    self.generar_config_yaml(self.tipo_cultivo_actual)
                else:
                    self.generar_config_yaml('monoclonal')
                shutil.copy2(self.ruta_dataset / 'data.yaml', ruta_procesado / 'data.yaml')
            
            # Actualizar ruta en data.yaml del procesado
            data_yaml_procesado = ruta_procesado / 'data.yaml'
            if data_yaml_procesado.exists():
                try:
                    with open(data_yaml_procesado, 'r') as f:
                        config = yaml.safe_load(f)
                    
                    # Actualizar ruta absoluta
                    config['path'] = str(ruta_procesado.absolute())
                    
                    with open(data_yaml_procesado, 'w') as f:
                        yaml.dump(config, f, default_flow_style=False, sort_keys=False)
                    
                    self.logger.info(f"data.yaml actualizado con path: {ruta_procesado}")
                except:
                    pass
            
            self.logger.info(f"Dataset procesado creado: {total_copiados} archivos copiados")
            
            # Guardar estadísticas
            self.estadisticas = self.obtener_estadisticas()
            
            return ruta_procesado
            
        except Exception as e:
            self.logger.error(f"Error creando dataset procesado: {e}")
            import traceback
            traceback.print_exc()
            return None
    
    def obtener_estadisticas(self) -> Dict[str, Any]:
        """Obtener estadísticas del dataset procesado."""
        try:
            if not hasattr(self, 'divisiones'):
                return {
                    'train': 0,
                    'val': 0,
                    'test': 0,
                    'total': 0,
                    'num_clases': 1 if not hasattr(self, 'tipo_cultivo_actual') or self.tipo_cultivo_actual.lower() == 'monoclonal' else 3
                }
            
            # Determinar número de clases reales
            if self.clases_detectadas:
                num_clases = len(self.clases_detectadas)
            else:
                if hasattr(self, 'tipo_cultivo_actual'):
                    if self.tipo_cultivo_actual.lower() == 'monoclonal':
                        num_clases = 1
                    else:
                        num_clases = 3
                else:
                    num_clases = 1
            
            estadisticas = {
                'train': len(self.divisiones.get('train', [])),
                'val': len(self.divisiones.get('val', [])),
                'test': len(self.divisiones.get('test', [])),
                'total': self.divisiones.get('total', 0),
                'num_clases': num_clases,
                'clases_detectadas': sorted(list(self.clases_detectadas)) if self.clases_detectadas else []
            }
            
            # Añadir distribución de clases si está disponible
            distribucion = self._detectar_distribucion_clases()
            if distribucion:
                estadisticas['distribucion_clases'] = distribucion
            
            self.logger.info(f"Estadísticas: {estadisticas}")
            return estadisticas
            
        except Exception as e:
            self.logger.error(f"Error obteniendo estadísticas: {e}")
            return {
                'train': 0,
                'val': 0,
                'test': 0,
                'total': 0,
                'num_clases': 1
            }
    
    def obtener_estadisticas_detalladas(self) -> Dict[str, Any]:
        """Obtener estadísticas detalladas del dataset."""
        try:
            # Información básica
            info = self.obtener_informacion_dataset()
            
            # Estadísticas de divisiones si están disponibles
            if hasattr(self, 'divisiones'):
                info['divisiones'] = {
                    'train': len(self.divisiones.get('train', [])),
                    'val': len(self.divisiones.get('val', [])),
                    'test': len(self.divisiones.get('test', [])),
                    'total': self.divisiones.get('total', 0)
                }
            
            # Detectar distribución de clases
            distribucion = self._detectar_distribucion_clases()
            if distribucion:
                info['distribucion_clases'] = distribucion
                info['total_instancias'] = sum(distribucion.values())
            
            # Información de nombres de clases si están disponibles
            if hasattr(self, 'nombres_clases') and self.nombres_clases:
                info['nombres_clases'] = self.nombres_clases
            
            # Tipo de cultivo si está disponible
            if hasattr(self, 'tipo_cultivo_actual'):
                info['tipo_cultivo'] = self.tipo_cultivo_actual
            
            return info
            
        except Exception as e:
            self.logger.error(f"Error obteniendo estadísticas detalladas: {e}")
            return self.obtener_informacion_dataset()