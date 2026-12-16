from PyQt6.QtWidgets import (QMainWindow, QTabWidget, QWidget, 
                             QVBoxLayout, QHBoxLayout, QStatusBar, QMessageBox,
                             QSplitter, QSizePolicy, QFrame, QLabel, QPushButton,
                             QToolBar, QToolButton, QMenu, QMenuBar)
from PyQt6.QtCore import Qt, pyqtSlot, QSize, QTimer
from PyQt6.QtGui import QFont, QIcon, QAction
from .panel_entrenamiento import PanelEntrenamiento
from .panel_datos import PanelDatos
from .panel_deteccion import PanelDeteccion
from .panel_estadisticas import PanelEstadisticas
from .panel_anotacion import PanelAnotacion
from app.configuracion.config import Configuracion
import logging
import traceback
from pathlib import Path

logger = logging.getLogger(__name__)

class VentanaPrincipal(QMainWindow):
    """Ventana principal de la aplicación con diseño totalmente responsivo."""
    
    def __init__(self, config: Configuracion):
        super().__init__()
        self.config = config
        self.modelos = {}
        
        # Configurar temporizador para verificar cambios de tamaño
        self.resize_timer = QTimer()
        self.resize_timer.setSingleShot(True)
        self.resize_timer.timeout.connect(self.on_resize_finished)
        
        # Tamaño mínimo de la ventana
        self.setMinimumSize(1024, 768)
        
        self.inicializar_interfaz()
    
    def inicializar_interfaz(self):
        """Inicializar todos los componentes de la interfaz."""
        self.setWindowTitle("MicroAlgas Detector - Sistema de Conteo Automático")
        
        # Crear menú
        self._crear_menu()
        
        # Crear barra de herramientas
        self._crear_toolbar()
        
        # Widget central
        widget_central = QWidget()
        layout_principal = QVBoxLayout()
        layout_principal.setContentsMargins(5, 5, 5, 5)
        layout_principal.setSpacing(5)
        
        # Widget de pestañas
        self.tab_widget = QTabWidget()
        self.tab_widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tab_widget.setDocumentMode(True)
        
        # Crear paneles
        try:
            self.panel_datos = PanelDatos(self.config)
            self.panel_datos.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            
            self.panel_anotacion = PanelAnotacion(self.config)
            self.panel_anotacion.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            
            self.panel_entrenamiento = PanelEntrenamiento(self.config)
            self.panel_entrenamiento.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            
            self.panel_deteccion = PanelDeteccion(self.config)
            self.panel_deteccion.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            
            self.panel_estadisticas = PanelEstadisticas(self.config)
            self.panel_estadisticas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            
            logger.info("Paneles creados exitosamente")
            
        except Exception as e:
            logger.error(f"Error al crear paneles: {e}")
            logger.error(traceback.format_exc())
            QMessageBox.critical(self, "Error", f"Error al crear paneles: {e}")
            raise
        
        # Agregar pestañas
        self.tab_widget.addTab(self.panel_datos, "📁 Gestión de Datos")
        self.tab_widget.addTab(self.panel_anotacion, "✏️ Anotación")
        self.tab_widget.addTab(self.panel_entrenamiento, "⚙️ Entrenamiento")
        self.tab_widget.addTab(self.panel_deteccion, "🔍 Detección y Conteo")
        self.tab_widget.addTab(self.panel_estadisticas, "📊 Estadísticas")
        
        self.tab_widget.currentChanged.connect(self.on_tab_changed)
        
        layout_principal.addWidget(self.tab_widget)
        
        # Barra de estado
        self.barra_estado = QStatusBar()
        self.barra_estado.setSizeGripEnabled(True)
        self.setStatusBar(self.barra_estado)
        
        self.label_estado = QLabel("✅ Listo")
        self.label_estado.setStyleSheet("padding: 2px 10px;")
        self.barra_estado.addWidget(self.label_estado, 1)
        
        self.label_tiempo = QLabel("")
        self.label_tiempo.setStyleSheet("padding: 2px 10px; color: #666;")
        self.barra_estado.addPermanentWidget(self.label_tiempo)
        
        self.label_version = QLabel("v1.0.0")
        self.label_version.setStyleSheet("padding: 2px 10px; color: #999; font-style: italic;")
        self.barra_estado.addPermanentWidget(self.label_version)
        
        widget_central.setLayout(layout_principal)
        self.setCentralWidget(widget_central)
        
        # Conectar señales
        self._conectar_señales()
        
        self.showMaximized()
        
        # Actualizar hora
        self.actualizar_hora()
        self.timer_hora = QTimer()
        self.timer_hora.timeout.connect(self.actualizar_hora)
        self.timer_hora.start(1000)
    
    def _crear_menu(self):
        """Crear menú principal."""
        menubar = self.menuBar()
        
        # Menú Archivo
        menu_archivo = menubar.addMenu("📁 Archivo")
        
        accion_salir = QAction("🚪 Salir", self)
        accion_salir.setShortcut("Ctrl+Q")
        accion_salir.triggered.connect(self.close)
        menu_archivo.addAction(accion_salir)
        
        # Menú Ver
        menu_ver = menubar.addMenu("👁️ Ver")
        
        accion_pantalla_completa = QAction("🖥️ Pantalla completa", self)
        accion_pantalla_completa.setShortcut("F11")
        accion_pantalla_completa.triggered.connect(self.toggle_fullscreen)
        menu_ver.addAction(accion_pantalla_completa)
        
        # Menú Herramientas
        menu_herramientas = menubar.addMenu("🛠️ Herramientas")
        
        accion_verificar_dataset = QAction("✓ Verificar dataset actual", self)
        accion_verificar_dataset.triggered.connect(self._verificar_dataset_actual)
        menu_herramientas.addAction(accion_verificar_dataset)
        
        accion_exportar_resultados = QAction("📤 Exportar resultados", self)
        accion_exportar_resultados.triggered.connect(self._exportar_resultados)
        menu_herramientas.addAction(accion_exportar_resultados)
        
        # Menú Ayuda
        menu_ayuda = menubar.addMenu("❓ Ayuda")
        
        accion_acerca = QAction("ℹ️ Acerca de", self)
        accion_acerca.triggered.connect(self.mostrar_acerca_de)
        menu_ayuda.addAction(accion_acerca)
        
        accion_ayuda_rapida = QAction("📖 Ayuda rápida", self)
        accion_ayuda_rapida.triggered.connect(self.mostrar_ayuda)
        menu_ayuda.addAction(accion_ayuda_rapida)
    
    def _crear_toolbar(self):
        """Crear barra de herramientas con todos los accesos directos."""
        toolbar = QToolBar("Barra de herramientas principal")
        toolbar.setIconSize(QSize(32, 32))
        toolbar.setMovable(True)
        toolbar.setFloatable(False)
        toolbar.setStyleSheet("""
            QToolBar {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                spacing: 5px;
                padding: 3px;
            }
            QToolButton {
                background-color: transparent;
                border: none;
                border-radius: 4px;
                padding: 5px;
                min-width: 70px;
            }
            QToolButton:hover {
                background-color: #e9ecef;
            }
            QToolButton:pressed {
                background-color: #dee2e6;
            }
            QToolButton:checked {
                background-color: #cfe2ff;
                border: 1px solid #0d6efd;
            }
        """)
        self.addToolBar(toolbar)
        
        # Botón Gestión de Datos
        btn_datos = QToolButton()
        btn_datos.setText("📁 Datos")
        btn_datos.setToolTip("Gestión de Datasets")
        btn_datos.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_datos.clicked.connect(lambda: self.tab_widget.setCurrentIndex(0))
        btn_datos.setMinimumWidth(70)
        toolbar.addWidget(btn_datos)
        
        # Botón Anotación (NUEVO)
        btn_anotacion = QToolButton()
        btn_anotacion.setText("✏️ Anotar")
        btn_anotacion.setToolTip("Anotar imágenes manualmente")
        btn_anotacion.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_anotacion.clicked.connect(lambda: self.tab_widget.setCurrentIndex(1))
        btn_anotacion.setMinimumWidth(70)
        btn_anotacion.setStyleSheet("""
            QToolButton {
                background-color: #e67e22;
                color: white;
                border-radius: 4px;
            }
            QToolButton:hover {
                background-color: #d35400;
            }
        """)
        toolbar.addWidget(btn_anotacion)
        
        # Botón Entrenamiento
        btn_entrenamiento = QToolButton()
        btn_entrenamiento.setText("⚙️ Entrenar")
        btn_entrenamiento.setToolTip("Entrenar modelos YOLO")
        btn_entrenamiento.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_entrenamiento.clicked.connect(lambda: self.tab_widget.setCurrentIndex(2))
        btn_entrenamiento.setMinimumWidth(70)
        toolbar.addWidget(btn_entrenamiento)
        
        # Botón Detección
        btn_deteccion = QToolButton()
        btn_deteccion.setText("🔍 Detectar")
        btn_deteccion.setToolTip("Detección de microalgas")
        btn_deteccion.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_deteccion.clicked.connect(lambda: self.tab_widget.setCurrentIndex(3))
        btn_deteccion.setMinimumWidth(70)
        toolbar.addWidget(btn_deteccion)
        
        # Botón Estadísticas
        btn_estadisticas = QToolButton()
        btn_estadisticas.setText("📊 Estadísticas")
        btn_estadisticas.setToolTip("Análisis estadístico")
        btn_estadisticas.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_estadisticas.clicked.connect(lambda: self.tab_widget.setCurrentIndex(4))
        btn_estadisticas.setMinimumWidth(70)
        toolbar.addWidget(btn_estadisticas)
        
        toolbar.addSeparator()
        
        # Botón Ayuda
        btn_ayuda = QToolButton()
        btn_ayuda.setText("❓ Ayuda")
        btn_ayuda.setToolTip("Ayuda y documentación")
        btn_ayuda.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
        btn_ayuda.clicked.connect(self.mostrar_ayuda)
        btn_ayuda.setMinimumWidth(70)
        toolbar.addWidget(btn_ayuda)
    
    def _conectar_señales(self):
        """Conectar señales entre paneles."""
        try:
            if hasattr(self.panel_datos, 'datos_cargados'):
                self.panel_datos.datos_cargados.connect(self._on_datos_cargados)
                logger.info("✅ Señal datos_cargados conectada")
        except Exception as e:
            logger.warning(f"⚠️ No se pudo conectar datos_cargados: {e}")
        
        try:
            if hasattr(self.panel_anotacion, 'anotaciones_guardadas'):
                self.panel_anotacion.anotaciones_guardadas.connect(self._on_anotaciones_guardadas)
                logger.info("✅ Señal anotaciones_guardadas conectada")
        except Exception as e:
            logger.warning(f"⚠️ No se pudo conectar anotaciones_guardadas: {e}")
        
        try:
            if hasattr(self.panel_deteccion, 'deteccion_completada'):
                self.panel_deteccion.deteccion_completada.connect(self._on_deteccion_completada)
                logger.info("✅ Señal deteccion_completada conectada")
        except Exception as e:
            logger.warning(f"⚠️ No se pudo conectar deteccion_completada: {e}")
        
        try:
            if hasattr(self.panel_deteccion, 'lote_completado'):
                self.panel_deteccion.lote_completado.connect(self._on_lote_completado)
                logger.info("✅ Señal lote_completado conectada")
        except Exception as e:
            logger.warning(f"⚠️ No se pudo conectar lote_completado: {e}")
        
        try:
            if hasattr(self.panel_entrenamiento, 'entrenamiento_completado'):
                self.panel_entrenamiento.entrenamiento_completado.connect(self._on_entrenamiento_completado)
                logger.info("✅ Señal entrenamiento_completado conectada")
        except Exception as e:
            logger.warning(f"⚠️ No se pudo conectar entrenamiento_completado: {e}")
    
    @pyqtSlot(object)
    def _on_datos_cargados(self, datos):
        """Manejar datos cargados desde panel de datos."""
        try:
            if hasattr(self.panel_entrenamiento, 'actualizar_datos'):
                self.panel_entrenamiento.actualizar_datos(datos)
                self.label_estado.setText("✅ Datos cargados en panel de entrenamiento")
        except Exception as e:
            logger.error(f"Error en _on_datos_cargados: {e}")
    
    @pyqtSlot(str)
    def _on_anotaciones_guardadas(self, ruta_dataset):
        """
        Manejar anotaciones guardadas desde panel de anotación.
        Ahora recibe solo la ruta (str), no el diccionario.
        """
        try:
            self.label_estado.setText(f"✅ Dataset anotado guardado: {Path(ruta_dataset).name}")
            
            # Opcional: actualizar panel de datos
            if hasattr(self.panel_datos, 'refrescar_explorador'):
                self.panel_datos.refrescar_explorador()
                
            logger.info(f"Anotaciones guardadas en: {ruta_dataset}")
            
        except Exception as e:
            logger.error(f"Error en _on_anotaciones_guardadas: {e}")
    
    @pyqtSlot(object)
    def _on_deteccion_completada(self, resultados):
        """Manejar detección completada."""
        try:
            logger.info(f"🔍 Detección completada recibida")
            
            if isinstance(resultados, dict) and self.panel_estadisticas:
                self.panel_estadisticas.actualizar_datos(resultados)
                total = resultados.get('total_detecciones', 0)
                self.label_estado.setText(f"✅ Detección completada: {total} células detectadas")
                
        except Exception as e:
            logger.error(f"Error en _on_deteccion_completada: {e}")
    
    @pyqtSlot(object)
    def _on_lote_completado(self, resultados_lote):
        """Manejar lote completado."""
        try:
            logger.info(f"📦 Lote completado recibido")
            
            if isinstance(resultados_lote, dict) and self.panel_estadisticas:
                logger.info(f"Enviando datos de lote al panel de estadísticas")
                self.panel_estadisticas.actualizar_datos_lote(resultados_lote)
                
                total_imagenes = resultados_lote.get('total_imagenes', 0)
                total_detecciones = resultados_lote.get('total_detecciones', 0)
                
                self.label_estado.setText(f"✅ Lote completado: {total_imagenes} imágenes, {total_detecciones} células")
                self.tab_widget.setCurrentWidget(self.panel_estadisticas)
                
        except Exception as e:
            logger.error(f"Error en _on_lote_completado: {e}")
    
    @pyqtSlot(object)
    def _on_entrenamiento_completado(self, resultados):
        """Manejar entrenamiento completado."""
        try:
            logger.info(f"⚙️ Entrenamiento completado")
            self.label_estado.setText("✅ Entrenamiento completado exitosamente")
            
            # Actualizar lista de modelos en panel de detección
            if hasattr(self.panel_deteccion, 'cargar_modelos_disponibles'):
                self.panel_deteccion.cargar_modelos_disponibles()
                
        except Exception as e:
            logger.error(f"Error en _on_entrenamiento_completado: {e}")
    
    def on_tab_changed(self, index):
        """Manejar cambio de pestaña."""
        nombres = ["Gestión de Datos", "Anotación", "Entrenamiento", "Detección", "Estadísticas"]
        if index < len(nombres):
            self.label_estado.setText(f"📌 Pestaña: {nombres[index]}")
    
    def on_resize_finished(self):
        """Manejar finalización de redimensionamiento."""
        size = self.size()
        logger.info(f"Ventana redimensionada a: {size.width()}x{size.height()}")
    
    def resizeEvent(self, event):
        """Manejar evento de redimensionamiento."""
        super().resizeEvent(event)
        if hasattr(self, 'resize_timer'):
            self.resize_timer.start(300)
    
    def toggle_fullscreen(self):
        """Alternar pantalla completa."""
        if self.isFullScreen():
            self.showMaximized()
        else:
            self.showFullScreen()
    
    def actualizar_hora(self):
        """Actualizar hora en la barra de estado."""
        from datetime import datetime
        hora_actual = datetime.now().strftime("%H:%M:%S")
        self.label_tiempo.setText(f"🕐 {hora_actual}")
    
    def _verificar_dataset_actual(self):
        """Verificar el dataset actual (desde cualquier panel)."""
        # Intentar verificar desde panel de anotación primero
        if hasattr(self.panel_anotacion, 'verificar_dataset'):
            self.panel_anotacion.verificar_dataset()
        elif hasattr(self.panel_datos, 'analizar_dataset'):
            # Si no, desde panel de datos
            if self.panel_datos.ruta_dataset_actual:
                self.panel_datos.analizar_dataset()
            else:
                QMessageBox.information(self, "Info", "No hay dataset seleccionado")
    
    def _exportar_resultados(self):
        """Exportar resultados actuales."""
        pestaña_actual = self.tab_widget.currentIndex()
        
        if pestaña_actual == 3:  # Detección
            if hasattr(self.panel_deteccion, 'exportar_csv'):
                self.panel_deteccion.exportar_csv()
        elif pestaña_actual == 4:  # Estadísticas
            if hasattr(self.panel_estadisticas, 'exportar_csv'):
                self.panel_estadisticas.exportar_csv()
        else:
            QMessageBox.information(
                self,
                "Exportar resultados",
                "Vaya a la pestaña de Detección o Estadísticas para exportar resultados."
            )
    
    def mostrar_acerca_de(self):
        """Mostrar diálogo Acerca de."""
        QMessageBox.about(
            self,
            "Acerca de MicroAlgas Detector",
            "<h2>MicroAlgas Detector v1.0.0</h2>"
            "<p>Sistema de conteo automático de microalgas mediante visión por computadora.</p>"
            "<p><b>Características:</b></p>"
            "<ul>"
            "<li>Gestión de datasets y anotación manual de imágenes</li>"
            "<li>Detección y clasificación de microalgas</li>"
            "<li>Entrenamiento de modelos personalizados YOLOv11</li>"
            "<li>Procesamiento por lotes</li>"
            "<li>Estadísticas avanzadas y visualización</li>"
            "</ul>"
            "<p><b>Tecnologías:</b> Python, PyQt6, YOLOv11, OpenCV, NumPy, Matplotlib</p>"
            "<p>© 2025 - Todos los derechos reservados</p>"
        )
    
    def mostrar_ayuda(self):
        """Mostrar ayuda rápida."""
        QMessageBox.information(
            self,
            "Ayuda Rápida",
            "<h3>📖 Guía Rápida de Uso</h3>"
            "<p><b>1. Gestión de Datos:</b> Cargue y organice sus imágenes y datasets.</p>"
            "<p><b>2. Anotación:</b> <font color='#e67e22'><b>✏️ NUEVO</b></font> - Anote manualmente las imágenes:</p>"
            "<ul>"
            "<li>Cree un nuevo dataset o abra uno existente</li>"
            "<li>Defina las clases según el tipo de cultivo</li>"
            "<li>Dibuje bounding boxes sobre las microalgas</li>"
            "<li>Asigne clases a cada anotación</li>"
            "<li>Guarde en formato YOLO para entrenamiento</li>"
            "</ul>"
            "<p><b>3. Entrenamiento:</b> Entrene modelos personalizados con sus datasets anotados.</p>"
            "<p><b>4. Detección:</b> Detecte microalgas en imágenes individuales o por lotes.</p>"
            "<p><b>5. Estadísticas:</b> Visualice resultados y análisis detallados.</p>"
            "<hr>"
            "<p><b>Atajos:</b> F11: Pantalla completa | Ctrl+Q: Salir</p>"
        )