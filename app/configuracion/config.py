import os
import yaml
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Any, List, Optional
import json

@dataclass
class Configuracion:
    """Clase para manejar la configuración de la aplicación."""
    
    # Rutas principales - RESPETANDO ESTRUCTURA ORIGINAL
    directorio_base: Path = field(default_factory=lambda: Path(__file__).parent.parent.parent)
    directorio_datos: Path = field(default_factory=lambda: Path(__file__).parent.parent.parent / "datos")
    directorio_modelos: Path = field(default_factory=lambda: Path(__file__).parent.parent.parent / "modelos")
    directorio_resultados: Path = field(default_factory=lambda: Path(__file__).parent.parent.parent / "resultados")
    
    # Configuración YOLO
    modelo_preentrenado: str = "yolo11m.pt"
    hiperparametros: Dict[str, Any] = field(default_factory=dict)
    clases_microalgas: Dict[str, Dict[str, str]] = field(default_factory=dict)
    
    # Configuración de la aplicación
    tema_aplicacion: str = "moderno"  # moderno, oscuro, cientifico
    idioma: str = "es"
    unidad_area: str = "px²"  # px², μm², mm²
    
    # Configuración de visualización
    mostrar_bbox_por_defecto: bool = True
    mostrar_etiquetas_por_defecto: bool = True
    mostrar_confianza_por_defecto: bool = True
    mostrar_areas_por_defecto: bool = False
    mostrar_centros_por_defecto: bool = False
    
    # Configuración de detección por defecto
    conf_thres_defecto: float = 0.25
    iou_thres_defecto: float = 0.45
    imgsz_defecto: int = 640
    
    # Configuración de exportación
    formato_exportacion: str = "json"  # json, csv, excel
    incluir_estadisticas_exportacion: bool = True
    comprimir_exportaciones: bool = False
    
    def __post_init__(self):
        """Inicialización posterior a la creación."""
        self._crear_directorios()
        self._cargar_configuracion()
        self._verificar_estructura()
    
    def _crear_directorios(self):
        """Crear directorios necesarios según estructura original."""
        directorios = [
            # Datos crudos
            self.directorio_datos / "crudos" / "imagenes",
            self.directorio_datos / "crudos" / "etiquetas",
            
            # Datos procesados
            self.directorio_datos / "procesados" / "entrenamiento" / "imagenes",
            self.directorio_datos / "procesados" / "entrenamiento" / "etiquetas",
            self.directorio_datos / "procesados" / "validacion" / "imagenes",
            self.directorio_datos / "procesados" / "validacion" / "etiquetas",
            self.directorio_datos / "procesados" / "prueba" / "imagenes",
            self.directorio_datos / "procesados" / "prueba" / "etiquetas",
            
            # Configuraciones de datos
            self.directorio_datos / "configuraciones" / "monoclonales",
            self.directorio_datos / "configuraciones" / "policlonales",
            
            # Modelos
            self.directorio_modelos / "preentrenados",
            self.directorio_modelos / "entrenados" / "monoclonales" / "resultados",
            self.directorio_modelos / "entrenados" / "policlonales" / "resultados",
            self.directorio_modelos / "configuraciones",
            
            # Resultados
            self.directorio_resultados / "detecciones" / "imagenes",
            self.directorio_resultados / "detecciones" / "videos",
            self.directorio_resultados / "detecciones" / "exportaciones" / "csv",
            self.directorio_resultados / "detecciones" / "exportaciones" / "excel",
            self.directorio_resultados / "detecciones" / "exportaciones" / "pdf",
            
            # Resultados por lotes
            self.directorio_resultados / "lotes",
            
            # Estadísticas
            self.directorio_resultados / "estadisticas" / "diarios",
            self.directorio_resultados / "estadisticas" / "semanales",
            self.directorio_resultados / "estadisticas" / "mensuales",
            
            # Reportes
            self.directorio_resultados / "reportes",
        ]
        
        for directorio in directorios:
            directorio.mkdir(parents=True, exist_ok=True)
        
        print(f"[CONFIG] Directorios creados/verificados en: {self.directorio_base}")
    
    def _verificar_estructura(self):
        """Verificar que la estructura de directorios sea correcta."""
        print("[CONFIG] Verificando estructura de directorios:")
        
        # Verificar directorios críticos
        directorios_criticos = [
            (self.directorio_datos, "datos"),
            (self.directorio_modelos, "modelos"),
            (self.directorio_resultados, "resultados"),
        ]
        
        for directorio, nombre in directorios_criticos:
            if directorio.exists():
                print(f"  ✓ {nombre}: {directorio}")
            else:
                print(f"  ✗ {nombre}: NO EXISTE - Creando...")
                directorio.mkdir(parents=True, exist_ok=True)
        
        # Verificar modelos preentrenados
        modelo_pre = self.directorio_modelos / "preentrenados" / self.modelo_preentrenado
        if modelo_pre.exists():
            print(f"  ✓ Modelo preentrenado: {self.modelo_preentrenado}")
        else:
            print(f"  ⚠ Modelo preentrenado no encontrado: {modelo_pre}")
    
    def _cargar_configuracion(self):
        """Cargar configuración desde archivos YAML."""
        try:
            # Cargar hiperparámetros
            ruta_hiperparametros = self.directorio_modelos / "configuraciones" / "hiperparametros.yaml"
            if ruta_hiperparametros.exists():
                with open(ruta_hiperparametros, 'r', encoding='utf-8') as f:
                    self.hiperparametros = yaml.safe_load(f) or {}
                print(f"[CONFIG] Hiperparámetros cargados desde: {ruta_hiperparametros}")
            else:
                # Crear configuración por defecto
                self.hiperparametros = self._crear_hiperparametros_defecto()
                self._guardar_hiperparametros()
                print(f"[CONFIG] Hiperparámetros por defecto creados")
            
            # Cargar configuración de clases
            self._cargar_configuracion_clases()
            
        except Exception as e:
            print(f"[ERROR] Error cargando configuración: {e}")
            self.hiperparametros = self._crear_hiperparametros_defecto()
            self.clases_microalgas = self._crear_clases_defecto()
    
    def _cargar_configuracion_clases(self):
        """Cargar configuración de clases desde archivos YAML."""
        self.clases_microalgas = {}
        
        # Cargar configuración monoclonales
        ruta_mono = self.directorio_datos / "configuraciones" / "monoclonales" / "data.yaml"
        if ruta_mono.exists():
            try:
                with open(ruta_mono, 'r', encoding='utf-8') as f:
                    config_mono = yaml.safe_load(f)
                    if config_mono and 'names' in config_mono:
                        self.clases_microalgas['monoclonales'] = {
                            str(i): name for i, name in enumerate(config_mono['names'])
                        }
            except Exception as e:
                print(f"[ERROR] Error cargando clases monoclonales: {e}")
        
        # Cargar configuración policlonales
        ruta_poli = self.directorio_datos / "configuraciones" / "policlonales" / "data.yaml"
        if ruta_poli.exists():
            try:
                with open(ruta_poli, 'r', encoding='utf-8') as f:
                    config_poli = yaml.safe_load(f)
                    if config_poli and 'names' in config_poli:
                        self.clases_microalgas['policlonales'] = {
                            str(i): name for i, name in enumerate(config_poli['names'])
                        }
            except Exception as e:
                print(f"[ERROR] Error cargando clases policlonales: {e}")
        
        # Si no se cargaron clases, usar valores por defecto
        if not self.clases_microalgas:
            self.clases_microalgas = self._crear_clases_defecto()
            print("[CONFIG] Usando clases de microalgas por defecto")
    
    def _crear_hiperparametros_defecto(self) -> Dict[str, Any]:
        """Crear hiperparámetros por defecto."""
        return {
            'entrenamiento': {
                'epocas': 100,
                'batch_size': 16,
                'imgsz': 640,
                'patience': 50,
                'optimizer': 'auto',
                'lr0': 0.01,
                'lrf': 0.01,
                'momentum': 0.937,
                'weight_decay': 0.0005,
                'warmup_epochs': 3,
                'warmup_momentum': 0.8,
                'warmup_bias_lr': 0.1,
            },
            'deteccion': {
                'conf_thres': 0.25,
                'iou_thres': 0.45,
                'max_det': 300,
                'agnostic_nms': False,
                'augment': False,
            },
            'validacion': {
                'conf_thres': 0.001,
                'iou_thres': 0.6,
                'max_det': 300,
                'task': 'val',
                'save_json': False,
                'save_hybrid': False,
            },
            'exportacion': {
                'format': 'torchscript',
                'imgsz': [640, 640],
                'batch': 1,
                'simplify': True,
                'opset': 12,
            }
        }
    
    def _crear_clases_defecto(self) -> Dict[str, Dict[str, str]]:
        """Crear clases por defecto."""
        return {
            "monoclonales": {
                "0": "Chlorella vulgaris"
            },
            "policlonales": {
                "0": "Chlorella vulgaris",
                "1": "Spirulina maxima",
                "2": "Dunaliella salina",
                "3": "Nannochloropsis",
                "4": "Haematococcus pluvialis",
                "5": "Tetraselmis",
                "6": "Isochrysis",
                "7": "Phaeodactylum tricornutum"
            }
        }
    
    def _guardar_hiperparametros(self):
        """Guardar hiperparámetros en archivo YAML."""
        try:
            ruta = self.directorio_modelos / "configuraciones" / "hiperparametros.yaml"
            ruta.parent.mkdir(parents=True, exist_ok=True)
            
            with open(ruta, 'w', encoding='utf-8') as f:
                yaml.dump(self.hiperparametros, f, default_flow_style=False, allow_unicode=True)
            
            print(f"[CONFIG] Hiperparámetros guardados en: {ruta}")
            
        except Exception as e:
            print(f"[ERROR] Error guardando hiperparámetros: {e}")
    
    def guardar_configuracion(self, ruta: Optional[Path] = None):
        """Guardar configuración completa en archivo JSON."""
        try:
            if ruta is None:
                ruta = self.directorio_base / "configuracion_aplicacion.json"
            
            config_dict = {
                'directorios': {
                    'base': str(self.directorio_base),
                    'datos': str(self.directorio_datos),
                    'modelos': str(self.directorio_modelos),
                    'resultados': str(self.directorio_resultados),
                },
                'modelo_preentrenado': self.modelo_preentrenado,
                'tema_aplicacion': self.tema_aplicacion,
                'idioma': self.idioma,
                'unidad_area': self.unidad_area,
                'visualizacion': {
                    'mostrar_bbox': self.mostrar_bbox_por_defecto,
                    'mostrar_etiquetas': self.mostrar_etiquetas_por_defecto,
                    'mostrar_confianza': self.mostrar_confianza_por_defecto,
                    'mostrar_areas': self.mostrar_areas_por_defecto,
                    'mostrar_centros': self.mostrar_centros_por_defecto,
                },
                'deteccion': {
                    'conf_thres': self.conf_thres_defecto,
                    'iou_thres': self.iou_thres_defecto,
                    'imgsz': self.imgsz_defecto,
                },
                'exportacion': {
                    'formato': self.formato_exportacion,
                    'incluir_estadisticas': self.incluir_estadisticas_exportacion,
                    'comprimir': self.comprimir_exportaciones,
                },
                'clases_microalgas': self.clases_microalgas,
                'hiperparametros': self.hiperparametros,
            }
            
            with open(ruta, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)
            
            print(f"[CONFIG] Configuración guardada en: {ruta}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Error guardando configuración: {e}")
            return False
    
    def cargar_configuracion(self, ruta: Path) -> bool:
        """Cargar configuración desde archivo JSON."""
        try:
            if not ruta.exists():
                print(f"[ERROR] Archivo de configuración no encontrado: {ruta}")
                return False
            
            with open(ruta, 'r', encoding='utf-8') as f:
                config_dict = json.load(f)
            
            # Actualizar configuración
            if 'directorios' in config_dict:
                dirs = config_dict['directorios']
                self.directorio_base = Path(dirs.get('base', str(self.directorio_base)))
                self.directorio_datos = Path(dirs.get('datos', str(self.directorio_datos)))
                self.directorio_modelos = Path(dirs.get('modelos', str(self.directorio_modelos)))
                self.directorio_resultados = Path(dirs.get('resultados', str(self.directorio_resultados)))
            
            self.modelo_preentrenado = config_dict.get('modelo_preentrenado', self.modelo_preentrenado)
            self.tema_aplicacion = config_dict.get('tema_aplicacion', self.tema_aplicacion)
            self.idioma = config_dict.get('idioma', self.idioma)
            self.unidad_area = config_dict.get('unidad_area', self.unidad_area)
            
            if 'visualizacion' in config_dict:
                vis = config_dict['visualizacion']
                self.mostrar_bbox_por_defecto = vis.get('mostrar_bbox', self.mostrar_bbox_por_defecto)
                self.mostrar_etiquetas_por_defecto = vis.get('mostrar_etiquetas', self.mostrar_etiquetas_por_defecto)
                self.mostrar_confianza_por_defecto = vis.get('mostrar_confianza', self.mostrar_confianza_por_defecto)
                self.mostrar_areas_por_defecto = vis.get('mostrar_areas', self.mostrar_areas_por_defecto)
                self.mostrar_centros_por_defecto = vis.get('mostrar_centros', self.mostrar_centros_por_defecto)
            
            if 'deteccion' in config_dict:
                det = config_dict['deteccion']
                self.conf_thres_defecto = det.get('conf_thres', self.conf_thres_defecto)
                self.iou_thres_defecto = det.get('iou_thres', self.iou_thres_defecto)
                self.imgsz_defecto = det.get('imgsz', self.imgsz_defecto)
            
            if 'exportacion' in config_dict:
                exp = config_dict['exportacion']
                self.formato_exportacion = exp.get('formato', self.formato_exportacion)
                self.incluir_estadisticas_exportacion = exp.get('incluir_estadisticas', self.incluir_estadisticas_exportacion)
                self.comprimir_exportaciones = exp.get('comprimir', self.comprimir_exportaciones)
            
            self.clases_microalgas = config_dict.get('clases_microalgas', self.clases_microalgas)
            self.hiperparametros = config_dict.get('hiperparametros', self.hiperparametros)
            
            print(f"[CONFIG] Configuración cargada desde: {ruta}")
            return True
            
        except Exception as e:
            print(f"[ERROR] Error cargando configuración: {e}")
            return False
    
    def obtener_rutas_modelos(self) -> Dict[str, List[Path]]:
        """Obtener rutas de todos los modelos disponibles."""
        rutas = {
            'preentrenados': [],
            'monoclonales': [],
            'policlonales': [],
            'otros': [],
        }
        
        # Buscar modelos preentrenados
        pre_dir = self.directorio_modelos / "preentrenados"
        if pre_dir.exists():
            for archivo in pre_dir.glob("*.pt"):
                rutas['preentrenados'].append(archivo)
        
        # Buscar modelos monoclonales
        mono_dir = self.directorio_modelos / "entrenados" / "monoclonales"
        if mono_dir.exists():
            for archivo in mono_dir.glob("*.pt"):
                if archivo.name not in ["ultimo.pt"]:
                    rutas['monoclonales'].append(archivo)
            # Agregar "mejor.pt" si existe
            mejor_pt = mono_dir / "mejor.pt"
            if mejor_pt.exists():
                rutas['monoclonales'].insert(0, mejor_pt)
        
        # Buscar modelos policlonales
        poli_dir = self.directorio_modelos / "entrenados" / "policlonales"
        if poli_dir.exists():
            for archivo in poli_dir.glob("*.pt"):
                if archivo.name not in ["ultimo.pt"]:
                    rutas['policlonales'].append(archivo)
            # Agregar "mejor.pt" si existe
            mejor_pt = poli_dir / "mejor.pt"
            if mejor_pt.exists():
                rutas['policlonales'].insert(0, mejor_pt)
        
        # Buscar en directorio raíz de modelos
        for archivo in self.directorio_modelos.glob("*.pt"):
            rutas['otros'].append(archivo)
        
        return rutas
    
    def obtener_ruta_modelo_preferido(self) -> Optional[Path]:
        """Obtener ruta del modelo preferido (mejor.pt si existe, sino el primero)."""
        rutas = self.obtener_rutas_modelos()
        
        # Prioridad: mejor.pt monoclonal > mejor.pt policlonal > cualquier .pt
        if rutas['monoclonales']:
            for modelo in rutas['monoclonales']:
                if modelo.name == "mejor.pt":
                    return modelo
            return rutas['monoclonales'][0]
        
        if rutas['policlonales']:
            for modelo in rutas['policlonales']:
                if modelo.name == "mejor.pt":
                    return modelo
            return rutas['policlonales'][0]
        
        if rutas['preentrenados']:
            return rutas['preentrenados'][0]
        
        if rutas['otros']:
            return rutas['otros'][0]
        
        return None
    
    def __str__(self) -> str:
        """Representación en string de la configuración."""
        return (
            f"Configuración de MicroAlgas Detector:\n"
            f"  Directorio base: {self.directorio_base}\n"
            f"  Directorio datos: {self.directorio_datos}\n"
            f"  Directorio modelos: {self.directorio_modelos}\n"
            f"  Directorio resultados: {self.directorio_resultados}\n"
            f"  Modelo preentrenado: {self.modelo_preentrenado}\n"
            f"  Tema: {self.tema_aplicacion}\n"
            f"  Idioma: {self.idioma}\n"
            f"  Clases cargadas: {sum(len(v) for v in self.clases_microalgas.values())}"
        )