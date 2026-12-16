from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QPushButton, QComboBox, QLineEdit,
                             QListWidget, QListWidgetItem, QCheckBox,
                             QSpinBox, QFileDialog, QMessageBox, QProgressBar,
                             QSplitter, QTreeWidget, QTreeWidgetItem, QSizePolicy,
                             QDialog)  # Añadido: QDialog
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QTimer
from PyQt6.QtGui import QFont, QIcon, QColor
import shutil
from pathlib import Path
import yaml
import json
from datetime import datetime
from app.logica.procesador_datos import ProcesadorDataset

class HiloProcesamientoDatos(QThread):
    """Hilo para procesamiento de datos en segundo plano."""
    progreso = pyqtSignal(int, str)
    completado = pyqtSignal(dict)
    
    def __init__(self, procesador, config_procesamiento):
        super().__init__()
        self.procesador = procesador
        self.config_procesamiento = config_procesamiento
    
    def run(self):
        try:
            self.progreso.emit(10, "Validando estructura de datos...")
            
            # Validar dataset
            es_valido = self.procesador.validar_estructura_dataset()
            if not es_valido:
                self.completado.emit({
                    'exito': False,
                    'error': 'Estructura de dataset inválida'
                })
                return
            
            self.progreso.emit(30, "Dividiendo datos en train/val/test...")
            
            # Dividir dataset
            self.procesador.dividir_dataset(
                train_ratio=self.config_procesamiento.get('train_ratio', 0.7),
                val_ratio=self.config_procesamiento.get('val_ratio', 0.15)
            )
            
            self.progreso.emit(60, "Generando archivo data.yaml...")
            
            # Generar configuración YOLO
            self.procesador.generar_config_yaml(
                tipo_cultivo=self.config_procesamiento.get('tipo_cultivo', 'monoclonal')
            )
            
            self.progreso.emit(90, "Creando dataset procesado...")
            
            # Crear dataset procesado
            ruta_procesado = self.procesador.crear_dataset_procesado()
            
            self.progreso.emit(100, "Procesamiento completado")
            
            self.completado.emit({
                'exito': True,
                'ruta_procesado': str(ruta_procesado),
                'estadisticas': self.procesador.obtener_estadisticas()
            })
            
        except Exception as e:
            self.completado.emit({
                'exito': False,
                'error': str(e)
            })

class PanelDatos(QWidget):
    """Panel para gestión de datasets."""
    
    datos_cargados = pyqtSignal(dict)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.procesador = None
        self.hilo_procesamiento = None
        self.ruta_dataset_actual = None
        self.ruta_actual = None
        self.inicializar_ui()
    
    def inicializar_ui(self):
        """Inicializar interfaz de usuario."""
        layout_principal = QVBoxLayout()
        layout_principal.setContentsMargins(5, 5, 5, 5)
        layout_principal.setSpacing(5)
        
        # Título
        titulo = QLabel("📁 Gestión de Datasets de Microalgas")
        titulo_font = QFont()
        titulo_font.setPointSize(16)
        titulo_font.setBold(True)
        titulo.setFont(titulo_font)
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2c3e50, stop:1 #3498db);
                color: white;
                padding: 10px;
                border-radius: 5px;
                margin-bottom: 5px;
            }
        """)
        layout_principal.addWidget(titulo)
        
        # Splitter principal
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setStyleSheet("""
            QSplitter::handle {
                background-color: #bdc3c7;
                width: 3px;
                margin: 0px;
            }
            QSplitter::handle:hover {
                background-color: #3498db;
            }
        """)
        
        # Panel izquierdo: Explorador de archivos
        panel_explorador = QWidget()
        panel_explorador.setMinimumWidth(300)
        layout_explorador = QVBoxLayout(panel_explorador)
        layout_explorador.setContentsMargins(5, 5, 5, 5)
        layout_explorador.setSpacing(5)
        
        grupo_explorador = QGroupBox("📂 Explorador de Datasets")
        grupo_explorador.setStyleSheet(self._get_estilo_grupo())
        layout_grupo_expl = QVBoxLayout(grupo_explorador)
        layout_grupo_expl.setContentsMargins(10, 20, 10, 10)
        layout_grupo_expl.setSpacing(8)
        
        # Botones de navegación
        layout_navegacion = QHBoxLayout()
        layout_navegacion.setSpacing(5)
        
        self.btn_raiz = QPushButton("🏠 Raíz")
        self.btn_raiz.clicked.connect(lambda: self.navegar_a(self.config.directorio_datos))
        self.btn_raiz.setStyleSheet(self._get_estilo_boton("#3498db"))
        self.btn_raiz.setMaximumWidth(80)
        layout_navegacion.addWidget(self.btn_raiz)
        
        self.btn_arriba = QPushButton("⬆️ Subir")
        self.btn_arriba.clicked.connect(self.subir_directorio)
        self.btn_arriba.setStyleSheet(self._get_estilo_boton("#95a5a6"))
        self.btn_arriba.setMaximumWidth(80)
        layout_navegacion.addWidget(self.btn_arriba)
        
        self.btn_refrescar = QPushButton("🔄 Refrescar")
        self.btn_refrescar.clicked.connect(self.refrescar_explorador)
        self.btn_refrescar.setStyleSheet(self._get_estilo_boton("#27ae60"))
        self.btn_refrescar.setMaximumWidth(100)
        layout_navegacion.addWidget(self.btn_refrescar)
        
        layout_grupo_expl.addLayout(layout_navegacion)
        
        # Barra de ruta actual
        self.label_ruta_actual = QLabel(str(self.config.directorio_datos))
        self.label_ruta_actual.setStyleSheet("""
            QLabel {
                background-color: #ecf0f1;
                padding: 8px;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                font-family: Consolas, monospace;
                font-size: 10px;
                margin: 2px 0;
            }
        """)
        self.label_ruta_actual.setWordWrap(True)
        layout_grupo_expl.addWidget(self.label_ruta_actual)
        
        # Tree widget para explorar archivos
        self.tree_archivos = QTreeWidget()
        self.tree_archivos.setHeaderLabels(["Nombre", "Tipo", "Tamaño"])
        self.tree_archivos.itemDoubleClicked.connect(self.item_doble_click)
        self.tree_archivos.setColumnWidth(0, 200)
        self.tree_archivos.setColumnWidth(1, 100)
        self.tree_archivos.setColumnWidth(2, 80)
        self.tree_archivos.setStyleSheet("""
            QTreeWidget {
                background-color: white;
                border: 1px solid #bdc3c7;
                border-radius: 4px;
                font-size: 11px;
            }
            QTreeWidget::item {
                padding: 4px;
                border-bottom: 1px solid #f0f0f0;
            }
            QTreeWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
            QTreeWidget::item:hover {
                background-color: #f8f9fa;
            }
        """)
        self.tree_archivos.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout_grupo_expl.addWidget(self.tree_archivos, 1)  # Factor de estiramiento 1
        
        layout_explorador.addWidget(grupo_explorador)
        splitter.addWidget(panel_explorador)
        
        # Panel derecho: Gestión de dataset
        panel_gestion = QWidget()
        layout_gestion = QVBoxLayout(panel_gestion)
        layout_gestion.setContentsMargins(5, 5, 5, 5)
        layout_gestion.setSpacing(5)
        
        # Grupo: Información del dataset
        grupo_info = QGroupBox("📊 Información del Dataset")
        grupo_info.setStyleSheet(self._get_estilo_grupo())
        layout_info = QVBoxLayout(grupo_info)
        layout_info.setContentsMargins(10, 20, 10, 10)
        
        self.label_dataset_info = QLabel("No hay dataset seleccionado")
        self.label_dataset_info.setWordWrap(True)
        self.label_dataset_info.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.label_dataset_info.setStyleSheet("""
            QLabel {
                padding: 15px;
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 5px;
                font-size: 12px;
                line-height: 1.5;
                min-height: 120px;
            }
        """)
        layout_info.addWidget(self.label_dataset_info)
        layout_gestion.addWidget(grupo_info)
        
        # Grupo: Configuración de procesamiento
        grupo_procesamiento = QGroupBox("⚙️ Configuración de Procesamiento")
        grupo_procesamiento.setStyleSheet(self._get_estilo_grupo())
        layout_proc = QVBoxLayout(grupo_procesamiento)
        layout_proc.setContentsMargins(10, 20, 10, 10)
        layout_proc.setSpacing(10)
        
        # Tipo de cultivo
        layout_tipo = QHBoxLayout()
        layout_tipo.addWidget(QLabel("Tipo de Cultivo:"))
        layout_tipo.addStretch()
        self.combo_tipo_procesamiento = QComboBox()
        self.combo_tipo_procesamiento.addItems(["Monoclonal", "Policlonal"])
        self.combo_tipo_procesamiento.setStyleSheet("""
            QComboBox {
                padding: 5px;
                border: 1px solid #bdc3c7;
                border-radius: 3px;
                min-width: 120px;
            }
        """)
        layout_tipo.addWidget(self.combo_tipo_procesamiento)
        layout_proc.addLayout(layout_tipo)
        
        # División del dataset
        grupo_division = QGroupBox("📊 División del Dataset")
        grupo_division.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 12px;
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: #f8f9fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #2c3e50;
            }
        """)
        layout_division = QVBoxLayout(grupo_division)
        layout_division.setContentsMargins(10, 15, 10, 10)
        
        # Entrenamiento
        layout_train = QHBoxLayout()
        layout_train.addWidget(QLabel("Entrenamiento (%):"))
        layout_train.addStretch()
        self.spin_train_ratio = QSpinBox()
        self.spin_train_ratio.setRange(50, 90)
        self.spin_train_ratio.setValue(70)
        self.spin_train_ratio.setSuffix("%")
        self.spin_train_ratio.setMaximumWidth(80)
        layout_train.addWidget(self.spin_train_ratio)
        layout_division.addLayout(layout_train)
        
        # Validación
        layout_val = QHBoxLayout()
        layout_val.addWidget(QLabel("Validación (%):"))
        layout_val.addStretch()
        self.spin_val_ratio = QSpinBox()
        self.spin_val_ratio.setRange(10, 30)
        self.spin_val_ratio.setValue(15)
        self.spin_val_ratio.setSuffix("%")
        self.spin_val_ratio.setMaximumWidth(80)
        layout_val.addWidget(self.spin_val_ratio)
        layout_division.addLayout(layout_val)
        
        # Prueba (calculada automáticamente)
        layout_test = QHBoxLayout()
        layout_test.addWidget(QLabel("Prueba (%):"))
        layout_test.addStretch()
        self.label_test_ratio = QLabel("15%")
        self.label_test_ratio.setStyleSheet("""
            QLabel {
                font-weight: bold;
                color: #e74c3c;
                font-size: 13px;
            }
        """)
        self.label_test_ratio.setMaximumWidth(80)
        layout_test.addWidget(self.label_test_ratio)
        layout_division.addLayout(layout_test)
        
        # Conectar cambios para actualizar automáticamente
        self.spin_train_ratio.valueChanged.connect(self.actualizar_ratios)
        self.spin_val_ratio.valueChanged.connect(self.actualizar_ratios)
        
        layout_proc.addWidget(grupo_division)
        
        # Opciones de procesamiento
        grupo_opciones = QGroupBox("⚡ Opciones de Procesamiento")
        grupo_opciones.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                font-size: 12px;
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
                background-color: #f8f9fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #2c3e50;
            }
        """)
        layout_opciones = QVBoxLayout(grupo_opciones)
        layout_opciones.setContentsMargins(10, 15, 10, 10)
        
        self.check_normalizar = QCheckBox("Normalizar imágenes")
        self.check_normalizar.setChecked(True)
        layout_opciones.addWidget(self.check_normalizar)
        
        self.check_aumentar = QCheckBox("Preparar para data augmentation")
        self.check_aumentar.setChecked(True)
        layout_opciones.addWidget(self.check_aumentar)
        
        self.check_validar_etiquetas = QCheckBox("Validar etiquetas YOLO")
        self.check_validar_etiquetas.setChecked(True)
        layout_opciones.addWidget(self.check_validar_etiquetas)
        
        layout_proc.addWidget(grupo_opciones)
        
        # Añadir grupo de procesamiento al layout principal
        grupo_procesamiento.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        layout_gestion.addWidget(grupo_procesamiento)
        
        # Grupo: Progreso
        grupo_progreso = QGroupBox("📈 Progreso del Procesamiento")
        grupo_progreso.setStyleSheet(self._get_estilo_grupo())
        layout_progreso = QVBoxLayout(grupo_progreso)
        layout_progreso.setContentsMargins(10, 20, 10, 10)
        
        self.barra_progreso = QProgressBar()
        self.barra_progreso.setVisible(False)
        self.barra_progreso.setTextVisible(True)
        self.barra_progreso.setStyleSheet("""
            QProgressBar {
                border: 1px solid #bdc3c7;
                border-radius: 5px;
                text-align: center;
                height: 20px;
            }
            QProgressBar::chunk {
                background-color: #3498db;
                border-radius: 4px;
            }
        """)
        layout_progreso.addWidget(self.barra_progreso)
        
        self.label_estado = QLabel("Listo para procesar")
        self.label_estado.setStyleSheet("""
            QLabel {
                padding: 5px;
                background-color: #ecf0f1;
                border-radius: 3px;
                font-size: 11px;
                color: #7f8c8d;
            }
        """)
        layout_progreso.addWidget(self.label_estado)
        
        layout_gestion.addWidget(grupo_progreso)
        
        # Botones de acción
        layout_botones = QHBoxLayout()
        layout_botones.setSpacing(10)
        
        self.btn_cargar_dataset = QPushButton("📂 Cargar Dataset")
        self.btn_cargar_dataset.clicked.connect(self.cargar_dataset)
        self.btn_cargar_dataset.setStyleSheet(self._get_estilo_boton("#3498db"))
        self.btn_cargar_dataset.setMinimumHeight(35)
        layout_botones.addWidget(self.btn_cargar_dataset)
        
        self.btn_procesar = QPushButton("⚙️ Procesar Dataset")
        self.btn_procesar.clicked.connect(self.procesar_dataset)
        self.btn_procesar.setEnabled(False)
        self.btn_procesar.setStyleSheet(self._get_estilo_boton("#27ae60"))
        self.btn_procesar.setMinimumHeight(35)
        layout_botones.addWidget(self.btn_procesar)
        
        self.btn_ver_estadisticas = QPushButton("📊 Ver Estadísticas")
        self.btn_ver_estadisticas.clicked.connect(self.ver_estadisticas)
        self.btn_ver_estadisticas.setEnabled(False)
        self.btn_ver_estadisticas.setStyleSheet(self._get_estilo_boton("#9b59b6"))
        self.btn_ver_estadisticas.setMinimumHeight(35)
        layout_botones.addWidget(self.btn_ver_estadisticas)
        
        layout_gestion.addLayout(layout_botones)
        
        splitter.addWidget(panel_gestion)
        
        # Configurar proporciones del splitter
        splitter.setSizes([350, 650])
        layout_principal.addWidget(splitter)
        
        self.setLayout(layout_principal)
        
        # Cargar explorador inicial
        self.navegar_a(self.config.directorio_datos)
    
    def _get_estilo_grupo(self):
        """Obtener estilo CSS para grupos."""
        return """
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                border: 2px solid #3498db;
                border-radius: 8px;
                margin-top: 5px;
                padding-top: 15px;
                background-color: #f8f9fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
                color: #2c3e50;
            }
        """
    
    def _get_estilo_boton(self, color):
        """Obtener estilo CSS para botones."""
        return f"""
            QPushButton {{
                background-color: {color};
                color: white;
                font-weight: bold;
                padding: 8px 15px;
                border-radius: 5px;
                border: none;
                min-width: 100px;
            }}
            QPushButton:hover {{
                background-color: {self._darken_color(color)};
            }}
            QPushButton:disabled {{
                background-color: #95a5a6;
                color: #7f8c8d;
            }}
        """
    
    def _darken_color(self, hex_color):
        """Oscurecer color hexadecimal."""
        import colorsys
        
        if hex_color.startswith('#'):
            hex_color = hex_color[1:]
        
        r = int(hex_color[0:2], 16)
        g = int(hex_color[2:4], 16)
        b = int(hex_color[4:6], 16)
        
        # Convertir a HSL y oscurecer
        h, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
        l = max(0, l * 0.8)  # Oscurecer 20%
        
        # Convertir de vuelta a RGB
        r, g, b = colorsys.hls_to_rgb(h, l, s)
        
        return f"#{int(r*255):02x}{int(g*255):02x}{int(b*255):02x}"
    
    def navegar_a(self, ruta):
        """Navegar a un directorio específico."""
        self.ruta_actual = Path(ruta)
        self.label_ruta_actual.setText(str(self.ruta_actual))
        self.cargar_contenido_directorio()
    
    def cargar_contenido_directorio(self):
        """Cargar contenido del directorio actual en el tree widget."""
        self.tree_archivos.clear()
        
        try:
            # Agregar directorio padre si no estamos en la raíz
            if self.ruta_actual != self.ruta_actual.parent:
                item_padre = QTreeWidgetItem(self.tree_archivos, ["..", "Directorio", ""])
                item_padre.setData(0, Qt.ItemDataRole.UserRole, str(self.ruta_actual.parent))
            
            # Cargar directorios
            for item in sorted(self.ruta_actual.iterdir()):
                if item.is_dir():
                    tree_item = QTreeWidgetItem(self.tree_archivos, [
                        item.name,
                        "Directorio",
                        ""
                    ])
                    tree_item.setIcon(0, QIcon("📁"))
                    tree_item.setData(0, Qt.ItemDataRole.UserRole, str(item))
                    
                    # Contar elementos en subdirectorio
                    try:
                        num_items = len(list(item.iterdir()))
                        tree_item.setText(2, f"{num_items} items")
                    except:
                        pass
            
            # Cargar archivos
            for item in sorted(self.ruta_actual.iterdir()):
                if item.is_file():
                    tamaño = item.stat().st_size
                    tamaño_str = self.formatear_tamaño(tamaño)
                    
                    # Determinar tipo
                    if item.suffix.lower() in ['.jpg', '.jpeg', '.png', '.bmp', '.tiff']:
                        tipo = "Imagen"
                        icono = "🖼️"
                    elif item.suffix.lower() in ['.txt', '.yaml', '.yml', '.json']:
                        tipo = "Archivo de texto"
                        icono = "📄"
                    elif item.suffix.lower() == '.pt':
                        tipo = "Modelo YOLO"
                        icono = "🤖"
                    else:
                        tipo = "Archivo"
                        icono = "📄"
                    
                    tree_item = QTreeWidgetItem(self.tree_archivos, [
                        item.name,
                        tipo,
                        tamaño_str
                    ])
                    tree_item.setIcon(0, QIcon(icono))
                    tree_item.setData(0, Qt.ItemDataRole.UserRole, str(item))
                    
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al cargar directorio: {e}")
    
    def formatear_tamaño(self, bytes_size):
        """Formatear tamaño en bytes a string legible."""
        for unidad in ['B', 'KB', 'MB', 'GB']:
            if bytes_size < 1024.0:
                return f"{bytes_size:.1f} {unidad}"
            bytes_size /= 1024.0
        return f"{bytes_size:.1f} TB"
    
    def item_doble_click(self, item, column):
        """Manejar doble click en item del tree."""
        ruta = item.data(0, Qt.ItemDataRole.UserRole)
        if ruta:
            ruta_path = Path(ruta)
            if ruta_path.is_dir():
                self.navegar_a(ruta_path)
            else:
                # Si es un archivo, intentar abrirlo
                self.abrir_archivo(ruta_path)
    
    def abrir_archivo(self, ruta_archivo):
        """Abrir archivo según su tipo."""
        if ruta_archivo.suffix.lower() in ['.yaml', '.yml']:
            self.ver_yaml(ruta_archivo)
        elif ruta_archivo.suffix.lower() == '.txt':
            self.ver_etiqueta_yolo(ruta_archivo)
        elif ruta_archivo.suffix.lower() in ['.jpg', '.jpeg', '.png']:
            self.ver_imagen(ruta_archivo)
    
    def ver_yaml(self, ruta_archivo):
        """Ver contenido de archivo YAML."""
        try:
            with open(ruta_archivo, 'r') as f:
                contenido = yaml.safe_load(f)
            
            contenido_str = yaml.dump(contenido, default_flow_style=False)
            
            QMessageBox.information(
                self,
                f"Contenido de {ruta_archivo.name}",
                contenido_str
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al leer YAML: {e}")
    
    def ver_etiqueta_yolo(self, ruta_archivo):
        """Ver contenido de etiqueta YOLO."""
        try:
            with open(ruta_archivo, 'r') as f:
                contenido = f.read()
            
            QMessageBox.information(
                self,
                f"Etiqueta YOLO: {ruta_archivo.name}",
                contenido
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al leer etiqueta: {e}")
    
    def ver_imagen(self, ruta_archivo):
        """Ver imagen."""
        try:
            from PIL import Image
            import tempfile
            import os
            
            # Abrir imagen con PIL
            img = Image.open(ruta_archivo)
            
            # Crear archivo temporal para mostrar
            with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
                img.save(tmp.name)
                tmp_path = tmp.name
            
            # Mostrar información de la imagen
            QMessageBox.information(
                self,
                f"Imagen: {ruta_archivo.name}",
                f"Tamaño: {img.size[0]}x{img.size[1]}\n"
                f"Formato: {img.format}\n"
                f"Modo: {img.mode}"
            )
            
            # Limpiar archivo temporal
            os.unlink(tmp_path)
            
        except ImportError:
            QMessageBox.information(
                self,
                f"Imagen: {ruta_archivo.name}",
                f"No se puede previsualizar la imagen. PIL no está disponible."
            )
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al abrir imagen: {e}")
    
    def cargar_dataset(self):
        """Cargar un dataset para procesamiento."""
        ruta = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar Directorio del Dataset",
            str(self.config.directorio_datos)
        )
        
        if ruta:
            self.ruta_dataset_actual = Path(ruta)
            self.analizar_dataset()
    
    def analizar_dataset(self):
        """Analizar el dataset seleccionado."""
        if not self.ruta_dataset_actual:
            return
        
        try:
            # Inicializar procesador
            self.procesador = ProcesadorDataset(
                ruta_dataset=self.ruta_dataset_actual,
                config=self.config
            )
            
            # Obtener información
            info = self.procesador.obtener_informacion_dataset()
            
            # Actualizar interfaz
            self.actualizar_info_dataset(info)
            
            # Habilitar procesamiento
            self.btn_procesar.setEnabled(True)
            self.btn_ver_estadisticas.setEnabled(True)
            
            QMessageBox.information(
                self,
                "Dataset Cargado",
                f"Dataset cargado exitosamente:\n"
                f"Imágenes: {info['num_imagenes']}\n"
                f"Etiquetas: {info['num_etiquetas']}"
            )
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al cargar dataset: {e}")
    
    def actualizar_info_dataset(self, info):
        """Actualizar información del dataset en la interfaz."""
        texto = f"""
        <b>📁 Dataset:</b> {info['nombre_dataset']}<br>
        <b>📍 Ruta:</b> {info['ruta_dataset']}<br><br>
        <b>🖼️ Imágenes:</b> {info['num_imagenes']}<br>
        <b>🏷️ Etiquetas:</b> {info['num_etiquetas']}<br>
        <b>✅ Coincidencias:</b> {info['coincidencias']}<br>
        <b>🏷️ Clases detectadas:</b> {', '.join(map(str, info['clases_detectadas']))}<br>
        <b>📏 Tamaño total imágenes:</b> {self.formatear_tamaño(info['tamano_total_imagenes'])}
        """
        
        self.label_dataset_info.setText(texto)
    
    def actualizar_ratios(self):
        """Actualizar ratios de división del dataset."""
        train = self.spin_train_ratio.value()
        val = self.spin_val_ratio.value()
        test = 100 - train - val
        
        if test < 0:
            # Ajustar automáticamente
            test = 0
            val = 100 - train
            self.spin_val_ratio.setValue(val)
        
        self.label_test_ratio.setText(f"{test}%")
    
    def procesar_dataset(self):
        """Procesar dataset actual."""
        if not self.procesador:
            QMessageBox.warning(self, "Dataset Requerido", "Cargue un dataset primero")
            return
        
        # Obtener configuración
        config_procesamiento = {
            'tipo_cultivo': self.combo_tipo_procesamiento.currentText().lower(),
            'train_ratio': self.spin_train_ratio.value() / 100.0,
            'val_ratio': self.spin_val_ratio.value() / 100.0,
            'normalizar': self.check_normalizar.isChecked(),
            'validar_etiquetas': self.check_validar_etiquetas.isChecked()
        }
        
        # Confirmar procesamiento
        reply = QMessageBox.question(
            self,
            "Procesar Dataset",
            f"¿Procesar dataset '{self.ruta_dataset_actual.name}'?\n"
            f"Esta acción creará un nuevo dataset procesado.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if reply == QMessageBox.StandardButton.Yes:
            # Crear y ejecutar hilo de procesamiento
            self.hilo_procesamiento = HiloProcesamientoDatos(
                self.procesador,
                config_procesamiento
            )
            self.hilo_procesamiento.progreso.connect(self.actualizar_progreso_procesamiento)
            self.hilo_procesamiento.completado.connect(self.procesamiento_finalizado)
            
            # Actualizar UI
            self.btn_procesar.setEnabled(False)
            self.btn_cargar_dataset.setEnabled(False)
            self.btn_ver_estadisticas.setEnabled(False)
            self.barra_progreso.setVisible(True)
            self.barra_progreso.setValue(0)
            self.label_estado.setText("Iniciando procesamiento...")
            
            # Iniciar hilo
            self.hilo_procesamiento.start()
    
    def actualizar_progreso_procesamiento(self, valor, mensaje):
        """Actualizar progreso del procesamiento."""
        self.barra_progreso.setValue(valor)
        self.label_estado.setText(mensaje)
    
    def procesamiento_finalizado(self, resultado):
        """Manejar finalización del procesamiento."""
        self.btn_procesar.setEnabled(True)
        self.btn_cargar_dataset.setEnabled(True)
        self.btn_ver_estadisticas.setEnabled(True)
        self.barra_progreso.setVisible(False)
        
        if resultado['exito']:
            # Actualizar estadísticas
            estadisticas = resultado['estadisticas']
            
            self.label_dataset_info.setText(
                f"<b>✅ Dataset procesado exitosamente!</b><br><br>"
                f"<b>📍 Ruta:</b> {resultado['ruta_procesado']}<br><br>"
                f"<b>📊 Distribución:</b><br>"
                f"&nbsp;&nbsp;• <b>Train:</b> {estadisticas.get('train', 0)} imágenes<br>"
                f"&nbsp;&nbsp;• <b>Val:</b> {estadisticas.get('val', 0)} imágenes<br>"
                f"&nbsp;&nbsp;• <b>Test:</b> {estadisticas.get('test', 0)} imágenes<br><br>"
                f"<b>🏷️ Clases:</b> {estadisticas.get('num_clases', 0)}"
            )
            
            # Emitir señal de datos cargados
            self.datos_cargados.emit({
                'tipo_cultivo': self.combo_tipo_procesamiento.currentText().lower(),
                'ruta_dataset': resultado['ruta_procesado'],
                'estadisticas': estadisticas
            })
            
            QMessageBox.information(
                self,
                "Procesamiento Completado",
                f"✅ Dataset procesado exitosamente.\n\n"
                f"📁 Archivo data.yaml generado en:\n{resultado['ruta_procesado']}"
            )
        else:
            QMessageBox.critical(
                self,
                "Error en Procesamiento",
                f"❌ Error: {resultado.get('error', 'Desconocido')}"
            )
    
    def ver_estadisticas(self):
        """Ver estadísticas detalladas del dataset."""
        if not self.procesador:
            return
        
        try:
            estadisticas = self.procesador.obtener_estadisticas_detalladas()
            
            # Crear ventana de estadísticas como diálogo modal
            from .panel_estadisticas import PanelEstadisticas
            panel_estad = PanelEstadisticas(self.config, self)
            
            # Crear un diccionario con formato compatible
            datos = {
                'exito': True,
                'estadisticas': estadisticas,
                'detalles': [],  # Datos detallados si los tienes
                'timestamp': datetime.now().isoformat()
            }
            panel_estad.actualizar_datos(datos)
            
            # Mostrar como diálogo modal
            panel_estad.exec()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al obtener estadísticas: {e}")
    
    def subir_directorio(self):
        """Subir un nivel en el explorador."""
        if self.ruta_actual and self.ruta_actual.parent != self.ruta_actual:
            self.navegar_a(self.ruta_actual.parent)
    
    def refrescar_explorador(self):
        """Refrescar el explorador actual."""
        if self.ruta_actual:
            self.cargar_contenido_directorio()