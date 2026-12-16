"""
Panel de entrenamiento para la interfaz gráfica.
"""
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QPushButton, QComboBox, QSpinBox,
                             QDoubleSpinBox, QCheckBox, QFileDialog, QMessageBox,
                             QTextEdit, QProgressBar, QSplitter, QTabWidget,
                             QTableWidget, QTableWidgetItem, QHeaderView,
                             QScrollArea, QFrame, QGridLayout, QLineEdit)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QTimer
from PyQt6.QtGui import QFont, QColor, QPalette

from pathlib import Path
import logging
import json
from datetime import datetime

from app.logica.entrenador import EntrenadorMicroAlgas, EntrenadorYOLO

logger = logging.getLogger(__name__)

class HiloEntrenamiento(QThread):
    """Hilo para ejecutar entrenamiento en segundo plano."""
    
    progreso = pyqtSignal(int, str)
    log = pyqtSignal(str)
    completado = pyqtSignal(dict)
    error = pyqtSignal(str)
    
    def __init__(self, entrenador, params):
        super().__init__()
        self.entrenador = entrenador
        self.params = params
    
    def run(self):
        """Ejecutar entrenamiento."""
        try:
            self.log.emit("🚀 Iniciando entrenamiento...")
            self.log.emit(f"📊 Parámetros: {self.params}")
            
            # Simular progreso para feedback visual
            for i in range(101):
                if i % 10 == 0:
                    self.progreso.emit(i, f"Preparando... {i}%")
                    self.msleep(50)  # Pequeña pausa para simulación
            
            # Ejecutar entrenamiento real
            resultado = self.entrenador.iniciar_entrenamiento(**self.params)
            
            if resultado.get('exito'):
                self.log.emit("✅ Entrenamiento completado exitosamente")
                self.log.emit(f"📁 Modelo guardado en: {resultado.get('ruta_modelo')}")
                self.completado.emit(resultado)
            else:
                error_msg = resultado.get('error', 'Error desconocido')
                self.log.emit(f"❌ Error: {error_msg}")
                self.error.emit(error_msg)
            
            self.progreso.emit(100, "Completado")
            
        except Exception as e:
            logger.error(f"Error en hilo de entrenamiento: {e}")
            self.error.emit(str(e))

class PanelEntrenamiento(QWidget):
    """Panel para configuración y ejecución de entrenamiento."""
    
    entrenamiento_completado = pyqtSignal(dict)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.entrenador = EntrenadorMicroAlgas(config)
        self.dataset_path = None
        self.hilo_entrenamiento = None
        
        self.inicializar_ui()
    
    def inicializar_ui(self):
        """Inicializar la interfaz de usuario."""
        layout_principal = QVBoxLayout()
        
        # Título
        titulo = QLabel("⚙️ Entrenamiento de Modelos YOLO")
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
                padding: 12px;
                border-radius: 8px;
                margin-bottom: 10px;
            }
        """)
        layout_principal.addWidget(titulo)
        
        # Splitter principal
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        # Panel izquierdo: Configuración
        panel_izquierdo = QWidget()
        layout_izquierdo = QVBoxLayout()
        
        # Grupo: Dataset
        grupo_dataset = QGroupBox("📁 Selección de Dataset")
        grupo_dataset.setStyleSheet(self._get_estilo_grupo())
        layout_dataset = QVBoxLayout()
        
        # Selector de dataset
        selector_layout = QHBoxLayout()
        self.label_ruta_dataset = QLabel("📂 No hay dataset seleccionado")
        self.label_ruta_dataset.setWordWrap(True)
        self.label_ruta_dataset.setStyleSheet("color: #7f8c8d; font-style: italic;")
        
        self.btn_seleccionar_dataset = QPushButton("📂 Seleccionar Dataset")
        self.btn_seleccionar_dataset.clicked.connect(self.seleccionar_dataset)
        self.btn_seleccionar_dataset.setStyleSheet(self._get_estilo_boton("#3498db"))
        
        selector_layout.addWidget(self.label_ruta_dataset, 1)
        selector_layout.addWidget(self.btn_seleccionar_dataset)
        
        # Tipo de cultivo
        tipo_layout = QHBoxLayout()
        tipo_layout.addWidget(QLabel("🧬 Tipo de cultivo:"))
        self.combo_tipo_cultivo = QComboBox()
        self.combo_tipo_cultivo.addItems(["monoclonal", "policlonal"])
        tipo_layout.addWidget(self.combo_tipo_cultivo)
        tipo_layout.addStretch()
        
        # Información del dataset
        self.info_dataset = QTextEdit()
        self.info_dataset.setReadOnly(True)
        self.info_dataset.setMaximumHeight(100)
        self.info_dataset.setPlaceholderText("Información del dataset aparecerá aquí...")
        self.info_dataset.setStyleSheet("""
            QTextEdit {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 5px;
                font-family: Consolas, monospace;
                font-size: 10pt;
            }
        """)
        
        layout_dataset.addLayout(selector_layout)
        layout_dataset.addLayout(tipo_layout)
        layout_dataset.addWidget(self.info_dataset)
        
        grupo_dataset.setLayout(layout_dataset)
        layout_izquierdo.addWidget(grupo_dataset)
        
        # Grupo: Parámetros de entrenamiento
        grupo_params = QGroupBox("⚙️ Parámetros de Entrenamiento")
        grupo_params.setStyleSheet(self._get_estilo_grupo())
        layout_params = QGridLayout()
        
        # Modelo base
        layout_params.addWidget(QLabel("🤖 Modelo base:"), 0, 0)
        self.combo_modelo_base = QComboBox()
        self.combo_modelo_base.addItems([
            "yolo11n.pt", "yolo11s.pt", "yolo11m.pt", "yolo11l.pt", "yolo11x.pt"
        ])
        self.combo_modelo_base.setCurrentText("yolo11m.pt")
        layout_params.addWidget(self.combo_modelo_base, 0, 1)
        
        # Épocas
        layout_params.addWidget(QLabel("📊 Épocas:"), 1, 0)
        self.spin_epochs = QSpinBox()
        self.spin_epochs.setRange(1, 1000)
        self.spin_epochs.setValue(30)
        self.spin_epochs.setSuffix(" épocas")
        layout_params.addWidget(self.spin_epochs, 1, 1)
        
        # Batch size
        layout_params.addWidget(QLabel("📦 Batch size:"), 2, 0)
        self.spin_batch = QSpinBox()
        self.spin_batch.setRange(1, 128)
        self.spin_batch.setValue(16)
        layout_params.addWidget(self.spin_batch, 2, 1)
        
        # Tamaño de imagen
        layout_params.addWidget(QLabel("🖼️ Tamaño imagen:"), 3, 0)
        self.spin_imgsz = QSpinBox()
        self.spin_imgsz.setRange(320, 1280)
        self.spin_imgsz.setValue(640)
        self.spin_imgsz.setSuffix(" px")
        layout_params.addWidget(self.spin_imgsz, 3, 1)
        
        # Learning rate
        layout_params.addWidget(QLabel("🎯 Learning rate:"), 4, 0)
        self.spin_lr = QDoubleSpinBox()
        self.spin_lr.setRange(0.0001, 0.1)
        self.spin_lr.setValue(0.01)
        self.spin_lr.setSingleStep(0.001)
        self.spin_lr.setDecimals(4)
        layout_params.addWidget(self.spin_lr, 4, 1)
        
        # Optimizador
        layout_params.addWidget(QLabel("⚡ Optimizador:"), 5, 0)
        self.combo_optimizer = QComboBox()
        self.combo_optimizer.addItems(["SGD", "Adam", "AdamW", "RMSprop"])
        layout_params.addWidget(self.combo_optimizer, 5, 1)
        
        # Paciencia
        layout_params.addWidget(QLabel("⏱️ Paciencia:"), 6, 0)
        self.spin_patience = QSpinBox()
        self.spin_patience.setRange(0, 100)
        self.spin_patience.setValue(10)
        self.spin_patience.setSuffix(" épocas")
        layout_params.addWidget(self.spin_patience, 6, 1)
        
        # Dispositivo
        layout_params.addWidget(QLabel("💻 Dispositivo:"), 7, 0)
        self.combo_device = QComboBox()
        self.combo_device.addItems(["auto", "cpu", "cuda:0"])
        layout_params.addWidget(self.combo_device, 7, 1)
        
        # Aumentación de datos
        self.check_augment = QCheckBox("Usar aumentación de datos")
        self.check_augment.setChecked(True)
        layout_params.addWidget(self.check_augment, 8, 0, 1, 2)
        
        grupo_params.setLayout(layout_params)
        layout_izquierdo.addWidget(grupo_params)
        
        # Grupo: Acciones
        grupo_acciones = QGroupBox("🚀 Acciones")
        grupo_acciones.setStyleSheet(self._get_estilo_grupo())
        layout_acciones = QVBoxLayout()
        
        self.btn_iniciar = QPushButton("🎯 Iniciar Entrenamiento")
        self.btn_iniciar.clicked.connect(self.iniciar_entrenamiento)
        self.btn_iniciar.setEnabled(False)
        self.btn_iniciar.setStyleSheet(self._get_estilo_boton("#2ecc71"))
        
        self.btn_cancelar = QPushButton("⏹️ Cancelar")
        self.btn_cancelar.clicked.connect(self.cancelar_entrenamiento)
        self.btn_cancelar.setEnabled(False)
        self.btn_cancelar.setStyleSheet(self._get_estilo_boton("#e74c3c"))
        
        layout_acciones.addWidget(self.btn_iniciar)
        layout_acciones.addWidget(self.btn_cancelar)
        
        grupo_acciones.setLayout(layout_acciones)
        layout_izquierdo.addWidget(grupo_acciones)
        
        panel_izquierdo.setLayout(layout_izquierdo)
        splitter.addWidget(panel_izquierdo)
        
        # Panel derecho: Logs y resultados
        panel_derecho = QWidget()
        layout_derecho = QVBoxLayout()
        
        # Grupo: Progreso
        grupo_progreso = QGroupBox("📊 Progreso")
        grupo_progreso.setStyleSheet(self._get_estilo_grupo())
        layout_progreso = QVBoxLayout()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        
        self.label_progreso = QLabel("Esperando para iniciar...")
        self.label_progreso.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        layout_progreso.addWidget(self.progress_bar)
        layout_progreso.addWidget(self.label_progreso)
        
        grupo_progreso.setLayout(layout_progreso)
        layout_derecho.addWidget(grupo_progreso)
        
        # Grupo: Logs
        grupo_logs = QGroupBox("📋 Log de Entrenamiento")
        grupo_logs.setStyleSheet(self._get_estilo_grupo())
        layout_logs = QVBoxLayout()
        
        self.text_log = QTextEdit()
        self.text_log.setReadOnly(True)
        self.text_log.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #00ff00;
                font-family: 'Consolas', 'Monaco', monospace;
                font-size: 10pt;
                border: 1px solid #444;
            }
        """)
        
        layout_logs.addWidget(self.text_log)
        grupo_logs.setLayout(layout_logs)
        layout_derecho.addWidget(grupo_logs)
        
        # Grupo: Resultados
        grupo_resultados = QGroupBox("✅ Resultados")
        grupo_resultados.setStyleSheet(self._get_estilo_grupo())
        layout_resultados = QVBoxLayout()
        
        self.text_resultados = QTextEdit()
        self.text_resultados.setReadOnly(True)
        self.text_resultados.setMaximumHeight(150)
        self.text_resultados.setPlaceholderText("Los resultados del entrenamiento aparecerán aquí...")
        
        layout_resultados.addWidget(self.text_resultados)
        grupo_resultados.setLayout(layout_resultados)
        layout_derecho.addWidget(grupo_resultados)
        
        panel_derecho.setLayout(layout_derecho)
        splitter.addWidget(panel_derecho)
        
        splitter.setSizes([500, 500])
        layout_principal.addWidget(splitter)
        
        self.setLayout(layout_principal)
    
    def _get_estilo_grupo(self):
        """Obtener estilo CSS para grupos."""
        return """
            QGroupBox {
                font-weight: bold;
                font-size: 13px;
                border: 2px solid #3498db;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 12px;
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
                padding: 10px;
                border-radius: 5px;
                border: none;
                margin: 2px;
                min-height: 40px;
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
        """Oscurecer un color hexadecimal."""
        if hex_color.startswith('#'):
            hex_color = hex_color[1:]
        
        r = max(0, int(hex_color[0:2], 16) - 30)
        g = max(0, int(hex_color[2:4], 16) - 30)
        b = max(0, int(hex_color[4:6], 16) - 30)
        
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def seleccionar_dataset(self):
        """Seleccionar directorio del dataset."""
        carpeta = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar directorio del dataset",
            str(self.config.directorio_datos / "procesados")
        )
        
        if carpeta:
            self.dataset_path = Path(carpeta)
            self.label_ruta_dataset.setText(f"📁 {self.dataset_path.name}")
            self.label_ruta_dataset.setStyleSheet("color: #2c3e50; font-weight: bold;")
            
            # Verificar dataset
            self.verificar_dataset()
    
    def verificar_dataset(self):
        """Verificar y mostrar información del dataset."""
        if not self.dataset_path:
            return
        
        tipo_cultivo = self.combo_tipo_cultivo.currentText()
        
        # CORRECCIÓN: Pasar primero la ruta, luego el tipo de cultivo
        valido = self.entrenador.preparar_dataset(str(self.dataset_path), tipo_cultivo)
        
        if valido:
            self.info_dataset.setText(
                f"✓ Dataset válido: {self.dataset_path.name}\n"
                f"✓ Tipo: {tipo_cultivo}\n"
                f"✓ Listo para entrenamiento"
            )
            self.btn_iniciar.setEnabled(True)
        else:
            self.info_dataset.setText(
                f"✗ Dataset inválido\n"
                f"Verifique la estructura y archivos"
            )
            self.btn_iniciar.setEnabled(False)
    
    def iniciar_entrenamiento(self):
        """Iniciar el proceso de entrenamiento."""
        if not self.dataset_path:
            QMessageBox.warning(self, "Dataset requerido", 
                               "Por favor seleccione un dataset primero.")
            return
        
        # Confirmar inicio
        respuesta = QMessageBox.question(
            self,
            "Confirmar entrenamiento",
            "¿Está seguro de iniciar el entrenamiento?\n\n"
            "Esto puede tomar varios minutos/horas dependiendo del tamaño del dataset.",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
        )
        
        if respuesta != QMessageBox.StandardButton.Yes:
            return
        
        # Preparar parámetros
        params = {
            'modelo_base': self.combo_modelo_base.currentText(),
            'epochs': self.spin_epochs.value(),
            'batch': self.spin_batch.value(),
            'imgsz': self.spin_imgsz.value(),
            'lr0': self.spin_lr.value(),
            'optimizer': self.combo_optimizer.currentText(),
            'patience': self.spin_patience.value(),
            'augment': self.check_augment.isChecked(),
            'tipo_cultivo': self.combo_tipo_cultivo.currentText(),
            'device': self.combo_device.currentText() if self.combo_device.currentText() != "auto" else ""
        }
        
        # Limpiar logs
        self.text_log.clear()
        self.text_resultados.clear()
        
        # Deshabilitar controles
        self.btn_iniciar.setEnabled(False)
        self.btn_seleccionar_dataset.setEnabled(False)
        self.btn_cancelar.setEnabled(True)
        
        # Crear y iniciar hilo
        self.hilo_entrenamiento = HiloEntrenamiento(self.entrenador, params)
        self.hilo_entrenamiento.progreso.connect(self.actualizar_progreso)
        self.hilo_entrenamiento.log.connect(self.agregar_log)
        self.hilo_entrenamiento.completado.connect(self.entrenamiento_completado_handler)
        self.hilo_entrenamiento.error.connect(self.entrenamiento_error)
        self.hilo_entrenamiento.start()
        
        self.agregar_log("🚀 Iniciando entrenamiento...")
    
    def cancelar_entrenamiento(self):
        """Cancelar el entrenamiento en curso."""
        if self.hilo_entrenamiento and self.hilo_entrenamiento.isRunning():
            respuesta = QMessageBox.question(
                self,
                "Cancelar entrenamiento",
                "¿Está seguro de cancelar el entrenamiento?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            
            if respuesta == QMessageBox.StandardButton.Yes:
                self.hilo_entrenamiento.terminate()
                self.hilo_entrenamiento.wait()
                self.agregar_log("⏹️ Entrenamiento cancelado por el usuario")
                self.reiniciar_controles()
    
    def actualizar_progreso(self, valor, mensaje):
        """Actualizar barra de progreso."""
        self.progress_bar.setValue(valor)
        self.label_progreso.setText(mensaje)
    
    def agregar_log(self, mensaje):
        """Agregar mensaje al log."""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.text_log.append(f"[{timestamp}] {mensaje}")
        # Auto-scroll al final
        scrollbar = self.text_log.verticalScrollBar()
        scrollbar.setValue(scrollbar.maximum())
    
    def entrenamiento_completado_handler(self, resultados):
        """Manejar finalización exitosa del entrenamiento."""
        self.agregar_log("✅ Entrenamiento completado exitosamente")
        
        # Mostrar resultados
        texto_resultados = f"""
        🎯 Entrenamiento Completado
        ===========================
        📁 Modelo guardado: {resultados.get('ruta_modelo', 'N/A')}
        📊 Épocas: {resultados.get('epochs', 'N/A')}
        📦 Batch: {resultados.get('batch', 'N/A')}
        
        📈 Métricas:
        {json.dumps(resultados.get('metricas', {}), indent=2, default=str)}
        """
        self.text_resultados.setText(texto_resultados)
        
        # Emitir señal
        self.entrenamiento_completado.emit(resultados)
        
        self.reiniciar_controles()
    
    def entrenamiento_error(self, mensaje_error):
        """Manejar error en entrenamiento."""
        self.agregar_log(f"❌ Error: {mensaje_error}")
        self.text_resultados.setText(f"Error: {mensaje_error}")
        self.reiniciar_controles()
    
    def reiniciar_controles(self):
        """Reiniciar estado de los controles."""
        self.btn_iniciar.setEnabled(True)
        self.btn_seleccionar_dataset.setEnabled(True)
        self.btn_cancelar.setEnabled(False)
        
        if self.hilo_entrenamiento:
            self.hilo_entrenamiento = None