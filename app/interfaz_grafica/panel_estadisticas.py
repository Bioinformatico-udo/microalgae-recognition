from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QPushButton, QComboBox, QTableWidget,
                             QTableWidgetItem, QHeaderView, QTabWidget,
                             QFrame, QTextEdit, QMessageBox,
                             QSplitter, QSizePolicy, QCheckBox,
                             QFileDialog, QListWidget, QListWidgetItem, QGridLayout,
                             QScrollArea)
from PyQt6.QtCore import Qt, pyqtSignal, QSize
from PyQt6.QtGui import QFont, QColor, QPalette
import matplotlib
matplotlib.use('Qt5Agg')
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure
import numpy as np
from pathlib import Path
import json
import csv
from datetime import datetime
import traceback

# Necesario para matplotlib
import matplotlib.pyplot as plt

class MetricWidget(QFrame):
    """Widget personalizado para métricas con diseño responsivo."""
    
    def __init__(self, titulo, valor_inicial="0", unidad="", color="#3498db", icono="📊", parent=None):
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.Box)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {color}15;
                border: 2px solid {color};
                border-radius: 8px;
                margin: 2px;
                padding: 5px;
            }}
            QFrame:hover {{
                background-color: {color}30;
                border-width: 3px;
            }}
        """)
        
        # Layout principal vertical
        layout = QVBoxLayout()
        layout.setSpacing(2)
        layout.setContentsMargins(5, 5, 5, 5)
        
        # Encabezado con icono y título
        header_layout = QHBoxLayout()
        header_layout.setSpacing(2)
        
        self.icon_label = QLabel(icono)
        self.icon_label.setStyleSheet("font-size: 16px;")
        
        self.titulo_label = QLabel(titulo)
        self.titulo_label.setStyleSheet(f"""
            font-weight: bold; 
            color: {color}; 
            font-size: 11px;
        """)
        self.titulo_label.setWordWrap(True)
        
        header_layout.addWidget(self.icon_label)
        header_layout.addWidget(self.titulo_label, 1)
        header_layout.addStretch()
        
        # Valor
        self.valor_label = QLabel(valor_inicial)
        self.valor_label.setStyleSheet(f"""
            font-weight: bold; 
            font-size: 24px; 
            color: {color};
            margin: 2px 0;
        """)
        self.valor_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        # Unidad
        self.unidad_label = QLabel(unidad)
        self.unidad_label.setStyleSheet("""
            color: #7f8c8d; 
            font-size: 10px;
        """)
        self.unidad_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        layout.addLayout(header_layout)
        layout.addWidget(self.valor_label)
        layout.addWidget(self.unidad_label)
        
        self.setLayout(layout)
        
        # Política de tamaño
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.setMinimumHeight(80)
    
    def actualizar_valor(self, valor):
        """Actualizar el valor mostrado."""
        self.valor_label.setText(str(valor))


class ResponsiveFigureCanvas(FigureCanvas):
    """Canvas de matplotlib que se adapta al tamaño disponible."""
    
    def __init__(self, figure, parent=None):
        if parent is None:
            super().__init__(figure)
        else:
            super().__init__(figure)
            self.setParent(parent)
        
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.updateGeometry()
    
    def resizeEvent(self, event):
        """Ajustar la figura al redimensionar."""
        super().resizeEvent(event)
        try:
            self.figure.tight_layout()
        except:
            pass
        self.draw_idle()


class PanelEstadisticas(QWidget):
    """Panel para visualización de estadísticas avanzadas de microalgas con diseño responsivo."""
    
    datos_actualizados = pyqtSignal(dict)
    
    def __init__(self, config, parent=None):
        super().__init__(parent)
        self.config = config
        self.datos_actuales = {
            'exito': False,
            'detalles': [],
            'total_detecciones': 0
        }
        self.datos_lote_actual = None
        self.imagenes_lote = []
        self.indice_imagen_lote = 0
        
        # Configurar política de tamaño
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        self.inicializar_ui()
        self.cargar_datos_historicos()
    
    def inicializar_ui(self):
        """Inicializar interfaz de usuario con diseño responsivo."""
        # Layout principal
        layout_principal = QVBoxLayout(self)
        layout_principal.setContentsMargins(5, 5, 5, 5)
        layout_principal.setSpacing(5)
        
        # Título principal
        titulo = QLabel("📊 Análisis Estadístico de Microalgas")
        titulo_font = QFont()
        titulo_font.setPointSize(16)
        titulo_font.setBold(True)
        titulo.setFont(titulo_font)
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        titulo.setStyleSheet("""
            QLabel {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 #2c3e50, stop:1 #3498db);
                color: white;
                padding: 8px;
                border-radius: 6px;
                margin-bottom: 5px;
            }
        """)
        layout_principal.addWidget(titulo)
        
        # Splitter principal
        splitter_principal = QSplitter(Qt.Orientation.Horizontal)
        splitter_principal.setChildrenCollapsible(False)
        splitter_principal.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        # === PANEL IZQUIERDO: MÉTRICAS RÁPIDAS ===
        panel_izquierdo = QWidget()
        panel_izquierdo.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        layout_izquierdo = QVBoxLayout()
        layout_izquierdo.setContentsMargins(2, 2, 2, 2)
        layout_izquierdo.setSpacing(5)
        
        # Grupo: Métricas rápidas
        grupo_metricas = QGroupBox("⚡ Métricas Rápidas")
        grupo_metricas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        grupo_metricas.setStyleSheet(self._get_estilo_grupo())
        
        # Layout para métricas
        layout_metricas = QGridLayout()
        layout_metricas.setSpacing(5)
        layout_metricas.setContentsMargins(5, 10, 5, 5)
        
        # Crear widgets de métricas
        self.metricas_widgets = self._crear_widgets_metricas()
        
        # Posiciones en grid
        posiciones = [
            (0, 0), (0, 1),
            (1, 0), (1, 1),
            (2, 0), (2, 1)
        ]
        
        for i, (widget, pos) in enumerate(zip(self.metricas_widgets, posiciones)):
            layout_metricas.addWidget(widget, pos[0], pos[1])
        
        grupo_metricas.setLayout(layout_metricas)
        layout_izquierdo.addWidget(grupo_metricas)
        
        # Grupo: Información Actual
        grupo_info = QGroupBox("📋 Información Actual")
        grupo_info.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        grupo_info.setStyleSheet(self._get_estilo_grupo())
        layout_info = QVBoxLayout()
        layout_info.setContentsMargins(5, 10, 5, 5)
        
        self.label_info_actual = QLabel("No hay datos cargados")
        self.label_info_actual.setWordWrap(True)
        self.label_info_actual.setStyleSheet("""
            QLabel {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 8px;
                font-size: 11px;
            }
        """)
        layout_info.addWidget(self.label_info_actual)
        
        grupo_info.setLayout(layout_info)
        layout_izquierdo.addWidget(grupo_info)
        
        # Grupo: Exportación
        grupo_export = QGroupBox("💾 Exportación")
        grupo_export.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        grupo_export.setStyleSheet(self._get_estilo_grupo())
        layout_export = QVBoxLayout()
        layout_export.setContentsMargins(5, 10, 5, 5)
        layout_export.setSpacing(5)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(5)
        
        self.btn_exportar_csv = QPushButton("📄 CSV")
        self.btn_exportar_csv.clicked.connect(self.exportar_csv)
        self.btn_exportar_csv.setStyleSheet(self._get_estilo_boton("#2ecc71"))
        self.btn_exportar_csv.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        
        self.btn_exportar_json = QPushButton("📁 JSON")
        self.btn_exportar_json.clicked.connect(self.exportar_json)
        self.btn_exportar_json.setStyleSheet(self._get_estilo_boton("#3498db"))
        self.btn_exportar_json.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        
        btn_layout.addWidget(self.btn_exportar_csv)
        btn_layout.addWidget(self.btn_exportar_json)
        
        layout_export.addLayout(btn_layout)
        grupo_export.setLayout(layout_export)
        layout_izquierdo.addWidget(grupo_export)
        
        layout_izquierdo.addStretch()
        panel_izquierdo.setLayout(layout_izquierdo)
        splitter_principal.addWidget(panel_izquierdo)
        
        # === PANEL DERECHO: TABS DE VISUALIZACIÓN ===
        panel_derecho = QWidget()
        panel_derecho.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout_derecho = QVBoxLayout()
        layout_derecho.setContentsMargins(2, 2, 2, 2)
        layout_derecho.setSpacing(2)
        
        # Widget de pestañas
        self.tabs = QTabWidget()
        self.tabs.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabs.setDocumentMode(True)
        
        # Crear pestañas
        self.tab_distribucion = self._crear_tab_distribucion()
        self.tab_lote = self._crear_tab_lote()
        self.tab_detalle = self._crear_tab_detalle()
        
        self.tabs.addTab(self.tab_distribucion, "📊 Distribución")
        self.tabs.addTab(self.tab_lote, "📦 Análisis de Lote")
        self.tabs.addTab(self.tab_detalle, "📋 Detalle por Clase")
        
        layout_derecho.addWidget(self.tabs)
        panel_derecho.setLayout(layout_derecho)
        splitter_principal.addWidget(panel_derecho)
        
        splitter_principal.setSizes([300, 700])
        layout_principal.addWidget(splitter_principal)
        
        # Dibujar gráficos iniciales
        self._dibujar_graficos_iniciales()
    
    def _crear_tab_distribucion(self):
        """Crear pestaña de análisis de distribución."""
        widget = QWidget()
        widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout()
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(3)
        
        # Splitter vertical
        splitter_vertical = QSplitter(Qt.Orientation.Vertical)
        splitter_vertical.setChildrenCollapsible(False)
        splitter_vertical.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        # Panel superior
        panel_superior = QWidget()
        panel_superior.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout_superior = QVBoxLayout()
        layout_superior.setContentsMargins(2, 2, 2, 2)
        
        # Controles
        controles_layout = QHBoxLayout()
        controles_layout.addWidget(QLabel("Gráfico:"))
        
        self.combo_tipo_dist = QComboBox()
        self.combo_tipo_dist.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.combo_tipo_dist.addItems([
            "Distribución por Clase",
            "Distribución de Confianza",
            "Distribución de Áreas",
            "Relación Confianza-Área"
        ])
        self.combo_tipo_dist.currentTextChanged.connect(self.actualizar_grafico_distribucion)
        
        self.check_log_scale = QCheckBox("Escala Log")
        self.check_log_scale.stateChanged.connect(self.actualizar_grafico_distribucion)
        
        controles_layout.addWidget(self.combo_tipo_dist, 1)
        controles_layout.addWidget(self.check_log_scale)
        controles_layout.addStretch()
        
        layout_superior.addLayout(controles_layout)
        
        # Figura principal
        self.fig_distribucion = Figure(figsize=(8, 4), dpi=100, tight_layout=True)
        self.canvas_distribucion = ResponsiveFigureCanvas(self.fig_distribucion, self)
        self.toolbar_distribucion = NavigationToolbar(self.canvas_distribucion, self)
        self.toolbar_distribucion.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        
        layout_superior.addWidget(self.toolbar_distribucion)
        layout_superior.addWidget(self.canvas_distribucion, 1)
        
        panel_superior.setLayout(layout_superior)
        splitter_vertical.addWidget(panel_superior)
        
        # Panel inferior (gráficos pequeños)
        panel_inferior = QWidget()
        panel_inferior.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout_inferior = QHBoxLayout()
        layout_inferior.setContentsMargins(2, 2, 2, 2)
        layout_inferior.setSpacing(5)
        
        # Gráfico de torta
        grupo_torta = QGroupBox("🥧 Distribución %")
        grupo_torta.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        grupo_torta.setStyleSheet(self._get_estilo_grupo())
        layout_torta = QVBoxLayout()
        layout_torta.setContentsMargins(2, 5, 2, 2)
        
        self.fig_torta = Figure(figsize=(4, 3), dpi=80, tight_layout=True)
        self.canvas_torta = ResponsiveFigureCanvas(self.fig_torta, self)
        layout_torta.addWidget(self.canvas_torta)
        
        grupo_torta.setLayout(layout_torta)
        layout_inferior.addWidget(grupo_torta)
        
        # Gráfico de caja
        grupo_caja = QGroupBox("📦 Confianza")
        grupo_caja.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        grupo_caja.setStyleSheet(self._get_estilo_grupo())
        layout_caja = QVBoxLayout()
        layout_caja.setContentsMargins(2, 5, 2, 2)
        
        self.fig_caja = Figure(figsize=(4, 3), dpi=80, tight_layout=True)
        self.canvas_caja = ResponsiveFigureCanvas(self.fig_caja, self)
        layout_caja.addWidget(self.canvas_caja)
        
        grupo_caja.setLayout(layout_caja)
        layout_inferior.addWidget(grupo_caja)
        
        panel_inferior.setLayout(layout_inferior)
        splitter_vertical.addWidget(panel_inferior)
        
        splitter_vertical.setSizes([400, 250])
        layout.addWidget(splitter_vertical)
        widget.setLayout(layout)
        return widget
    
    def _crear_tab_lote(self):
        """Crear pestaña para análisis de lotes."""
        widget = QWidget()
        widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout()
        layout.setContentsMargins(3, 3, 3, 3)
        
        # Splitter horizontal
        splitter_lote = QSplitter(Qt.Orientation.Horizontal)
        splitter_lote.setChildrenCollapsible(False)
        splitter_lote.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        # Panel izquierdo: Lista de imágenes
        panel_lista = QWidget()
        panel_lista.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)
        layout_lista = QVBoxLayout()
        layout_lista.setContentsMargins(2, 2, 2, 2)
        
        grupo_lista = QGroupBox("📋 Imágenes del Lote")
        grupo_lista.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        grupo_lista.setStyleSheet(self._get_estilo_grupo())
        layout_grupo_lista = QVBoxLayout()
        layout_grupo_lista.setContentsMargins(3, 10, 3, 3)
        
        self.lista_imagenes_lote = QListWidget()
        self.lista_imagenes_lote.itemClicked.connect(self.on_imagen_lote_seleccionada)
        self.lista_imagenes_lote.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.lista_imagenes_lote.setMinimumHeight(150)
        self.lista_imagenes_lote.setStyleSheet("""
            QListWidget {
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 3px;
            }
            QListWidget::item {
                padding: 5px;
                border-bottom: 1px solid #eee;
            }
            QListWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
        """)
        
        layout_grupo_lista.addWidget(self.lista_imagenes_lote, 1)
        
        # Estadísticas del lote
        self.label_stats_lote = QLabel("📊 Estadísticas del Lote:\n• Total imágenes: 0\n• Total detecciones: 0\n• Promedio por imagen: 0")
        self.label_stats_lote.setWordWrap(True)
        self.label_stats_lote.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.label_stats_lote.setStyleSheet("""
            QLabel {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 8px;
                margin-top: 5px;
                font-size: 11px;
            }
        """)
        layout_grupo_lista.addWidget(self.label_stats_lote)
        
        grupo_lista.setLayout(layout_grupo_lista)
        layout_lista.addWidget(grupo_lista)
        panel_lista.setLayout(layout_lista)
        splitter_lote.addWidget(panel_lista)
        
        # Panel derecho: Detalles de imagen seleccionada
        panel_detalle = QWidget()
        panel_detalle.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout_detalle = QVBoxLayout()
        layout_detalle.setContentsMargins(2, 2, 2, 2)
        layout_detalle.setSpacing(5)
        
        # Figura para la imagen seleccionada
        grupo_grafico = QGroupBox("📊 Distribución por Clase")
        grupo_grafico.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        grupo_grafico.setStyleSheet(self._get_estilo_grupo())
        layout_grafico = QVBoxLayout()
        layout_grafico.setContentsMargins(2, 5, 2, 2)
        
        self.fig_imagen_lote = Figure(figsize=(6, 3), dpi=80, tight_layout=True)
        self.canvas_imagen_lote = ResponsiveFigureCanvas(self.fig_imagen_lote, self)
        layout_grafico.addWidget(self.canvas_imagen_lote)
        grupo_grafico.setLayout(layout_grafico)
        layout_detalle.addWidget(grupo_grafico, 2)
        
        # Tabla de clases
        grupo_tabla = QGroupBox("📋 Detalle por Clase")
        grupo_tabla.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        grupo_tabla.setStyleSheet(self._get_estilo_grupo())
        layout_tabla = QVBoxLayout()
        layout_tabla.setContentsMargins(2, 5, 2, 2)
        
        self.tabla_imagen_lote = QTableWidget()
        self.tabla_imagen_lote.setColumnCount(4)
        self.tabla_imagen_lote.setHorizontalHeaderLabels(["Clase", "Cantidad", "%", "Confianza Prom"])
        self.tabla_imagen_lote.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_imagen_lote.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabla_imagen_lote.setMinimumHeight(120)
        layout_tabla.addWidget(self.tabla_imagen_lote)
        
        grupo_tabla.setLayout(layout_tabla)
        layout_detalle.addWidget(grupo_tabla, 1)
        
        panel_detalle.setLayout(layout_detalle)
        splitter_lote.addWidget(panel_detalle)
        
        splitter_lote.setSizes([250, 450])
        layout.addWidget(splitter_lote)
        widget.setLayout(layout)
        return widget
    
    def _crear_tab_detalle(self):
        """Crear pestaña de análisis detallado."""
        widget = QWidget()
        widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout()
        layout.setContentsMargins(3, 3, 3, 3)
        layout.setSpacing(5)
        
        # Tabla de detalle por clase
        grupo_tabla = QGroupBox("📋 Detalle por Clase")
        grupo_tabla.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        grupo_tabla.setStyleSheet(self._get_estilo_grupo())
        layout_tabla = QVBoxLayout()
        layout_tabla.setContentsMargins(3, 10, 3, 3)
        
        self.tabla_detalle_clases = QTableWidget()
        self.tabla_detalle_clases.setColumnCount(6)
        self.tabla_detalle_clases.setHorizontalHeaderLabels([
            "Clase", "Cantidad", "%", "Confianza Prom", "Confianza Min", "Confianza Max"
        ])
        self.tabla_detalle_clases.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.tabla_detalle_clases.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.tabla_detalle_clases.setAlternatingRowColors(True)
        self.tabla_detalle_clases.setMinimumHeight(250)
        self.tabla_detalle_clases.setStyleSheet("""
            QTableWidget {
                gridline-color: #dee2e6;
                border: 1px solid #dee2e6;
            }
            QTableWidget::item {
                padding: 3px;
            }
            QTableWidget::item:selected {
                background-color: #3498db;
                color: white;
            }
            QHeaderView::section {
                background-color: #2c3e50;
                color: white;
                padding: 4px;
                border: none;
                font-weight: bold;
            }
        """)
        
        layout_tabla.addWidget(self.tabla_detalle_clases)
        grupo_tabla.setLayout(layout_tabla)
        layout.addWidget(grupo_tabla, 3)
        
        # Estadísticas avanzadas
        grupo_estadisticas = QGroupBox("📊 Estadísticas Avanzadas")
        grupo_estadisticas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        grupo_estadisticas.setStyleSheet(self._get_estilo_grupo())
        layout_estad = QVBoxLayout()
        layout_estad.setContentsMargins(3, 10, 3, 3)
        
        self.texto_estadisticas = QTextEdit()
        self.texto_estadisticas.setReadOnly(True)
        self.texto_estadisticas.setMaximumHeight(150)
        self.texto_estadisticas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.texto_estadisticas.setStyleSheet("""
            QTextEdit {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 8px;
                font-family: Consolas, monospace;
                font-size: 11pt;
            }
        """)
        
        layout_estad.addWidget(self.texto_estadisticas)
        grupo_estadisticas.setLayout(layout_estad)
        layout.addWidget(grupo_estadisticas, 1)
        
        widget.setLayout(layout)
        return widget
    
    def _get_estilo_grupo(self):
        """Obtener estilo CSS para grupos."""
        return """
            QGroupBox {
                font-weight: bold;
                font-size: 12px;
                border: 2px solid #3498db;
                border-radius: 6px;
                margin-top: 8px;
                padding-top: 10px;
                background-color: #f8f9fa;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 4px 0 4px;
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
                padding: 6px;
                border-radius: 4px;
                border: none;
                margin: 1px;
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
        if hex_color.startswith('#'):
            hex_color = hex_color[1:]
        
        r = max(0, int(hex_color[0:2], 16) - 30)
        g = max(0, int(hex_color[2:4], 16) - 30)
        b = max(0, int(hex_color[4:6], 16) - 30)
        
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def _crear_widgets_metricas(self):
        """Crear widgets personalizados para métricas rápidas."""
        metricas_info = [
            {"titulo": "Total Detectado", "unidad": "células", "color": "#2ecc71", "icono": "🔬"},
            {"titulo": "Cobertura", "unidad": "%", "color": "#3498db", "icono": "📊"},
            {"titulo": "Confianza Media", "unidad": "", "color": "#9b59b6", "icono": "🎯"},
            {"titulo": "Área Media", "unidad": "px²", "color": "#e74c3c", "icono": "📏"},
            {"titulo": "Densidad", "unidad": "cél/px²", "color": "#f39c12", "icono": "📈"},
            {"titulo": "Clases", "unidad": "tipos", "color": "#1abc9c", "icono": "🏷️"}
        ]
        
        widgets = []
        for info in metricas_info:
            widget = MetricWidget(
                titulo=info["titulo"],
                valor_inicial="0",
                unidad=info["unidad"],
                color=info["color"],
                icono=info["icono"],
                parent=self
            )
            widgets.append(widget)
        
        return widgets
    
    def _dibujar_graficos_iniciales(self):
        """Dibujar gráficos iniciales."""
        # Figura distribución
        self.fig_distribucion.clear()
        ax = self.fig_distribucion.add_subplot(111)
        ax.text(0.5, 0.5, 'Cargue datos de detección\npara visualizar estadísticas',
                horizontalalignment='center', verticalalignment='center',
                transform=ax.transAxes, fontsize=12, color='gray')
        ax.set_axis_off()
        self.canvas_distribucion.draw()
        
        # Figura torta
        self.fig_torta.clear()
        ax = self.fig_torta.add_subplot(111)
        ax.text(0.5, 0.5, 'Sin datos',
                horizontalalignment='center', verticalalignment='center',
                transform=ax.transAxes, fontsize=10, color='gray')
        ax.set_axis_off()
        self.canvas_torta.draw()
        
        # Figura caja
        self.fig_caja.clear()
        ax = self.fig_caja.add_subplot(111)
        ax.text(0.5, 0.5, 'Sin datos',
                horizontalalignment='center', verticalalignment='center',
                transform=ax.transAxes, fontsize=10, color='gray')
        ax.set_axis_off()
        self.canvas_caja.draw()
        
        # Figura lote
        self.fig_imagen_lote.clear()
        ax = self.fig_imagen_lote.add_subplot(111)
        ax.text(0.5, 0.5, 'Seleccione una imagen del lote',
                horizontalalignment='center', verticalalignment='center',
                transform=ax.transAxes, fontsize=10, color='gray')
        ax.set_axis_off()
        self.canvas_imagen_lote.draw()
    
    def cargar_datos_historicos(self):
        """Cargar datos históricos."""
        try:
            self.datos_historicos = []
            resultados_dir = self.config.directorio_resultados / "detecciones"
            
            if not resultados_dir.exists():
                return
            
            for archivo in resultados_dir.glob("*.json"):
                try:
                    with open(archivo, 'r', encoding='utf-8') as f:
                        datos = json.load(f)
                    
                    if datos.get('exito', False):
                        datos['nombre_archivo'] = archivo.name
                        datos['fecha'] = datetime.fromtimestamp(archivo.stat().st_mtime)
                        self.datos_historicos.append(datos)
                except:
                    continue
            
            print(f"[ESTADÍSTICAS] {len(self.datos_historicos)} conjuntos históricos cargados")
            
        except Exception as e:
            print(f"Error cargando datos históricos: {e}")
    
    def actualizar_datos(self, resultados):
        """
        Actualizar datos con nuevos resultados de detección individual.
        """
        try:
            if not resultados or not isinstance(resultados, dict):
                print("[ERROR] Resultados inválidos")
                return
            
            print(f"[ESTADÍSTICAS] ===== ACTUALIZANDO DATOS =====")
            print(f"[ESTADÍSTICAS] Total detecciones: {resultados.get('total_detecciones', 0)}")
            
            self.datos_actuales = resultados
            
            if not resultados.get('detalles'):
                print("[ESTADÍSTICAS] No hay detalles en los resultados")
                self._dibujar_graficos_iniciales()
                self._actualizar_metricas_rapidas()
                self._actualizar_info_actual("Sin detecciones")
                return
            
            self._actualizar_metricas_rapidas()
            self._actualizar_tabla_detalle()
            self.actualizar_grafico_distribucion()
            self._actualizar_graficos_pequenos()
            self._actualizar_info_actual("Detección individual")
            self._actualizar_estadisticas_avanzadas()
            
            self.canvas_distribucion.draw()
            self.canvas_torta.draw()
            self.canvas_caja.draw()
            
            print(f"[ESTADÍSTICAS] Datos actualizados correctamente")
            
        except Exception as e:
            print(f"[ERROR] Error actualizando datos: {e}")
            traceback.print_exc()
    
    def actualizar_datos_lote(self, datos_lote):
        """
        Actualizar datos con resultados de un lote completo.
        """
        try:
            if not datos_lote or not isinstance(datos_lote, dict):
                print("[ERROR] Datos de lote inválidos")
                return
            
            print(f"[ESTADÍSTICAS] ===== INICIANDO ACTUALIZACIÓN DE LOTE =====")
            print(f"[ESTADÍSTICAS] Claves en datos_lote: {list(datos_lote.keys())}")
            
            # Guardar datos del lote
            self.datos_lote_actual = datos_lote
            
            # Obtener imágenes procesadas
            self.imagenes_lote = []
            
            if 'imagenes_procesadas' in datos_lote:
                self.imagenes_lote = datos_lote['imagenes_procesadas']
                print(f"[ESTADÍSTICAS] Encontradas {len(self.imagenes_lote)} imágenes en 'imagenes_procesadas'")
            elif 'resultados_por_imagen' in datos_lote:
                self.imagenes_lote = datos_lote['resultados_por_imagen']
                print(f"[ESTADÍSTICAS] Encontradas {len(self.imagenes_lote)} imágenes en 'resultados_por_imagen'")
            
            if not self.imagenes_lote:
                print("[ESTADÍSTICAS] ⚠️ No se encontraron imágenes")
                self.label_stats_lote.setText("📊 Estadísticas del Lote:\n• No hay imágenes en este lote")
                return
            
            # Limpiar lista
            self.lista_imagenes_lote.clear()
            
            # Agregar imágenes a la lista y acumular datos globales
            total_detecciones_lote = 0
            todas_las_detecciones = []
            
            for i, img_data in enumerate(self.imagenes_lote):
                if not isinstance(img_data, dict):
                    continue
                
                # Extraer nombre
                nombre = f"Imagen {i+1}"
                if 'nombre' in img_data:
                    nombre = img_data['nombre']
                elif 'ruta' in img_data:
                    nombre = Path(img_data['ruta']).name
                
                # Extraer detecciones
                detecciones = 0
                resultados_img = {}
                
                if 'resultados' in img_data and isinstance(img_data['resultados'], dict):
                    resultados_img = img_data['resultados']
                    detecciones = len(resultados_img.get('detalles', []))
                elif 'detecciones' in img_data:
                    detecciones = img_data['detecciones']
                    resultados_img = img_data.get('resultados', {})
                
                total_detecciones_lote += detecciones
                
                # Acumular todas las detecciones para estadísticas globales
                if resultados_img and 'detalles' in resultados_img:
                    todas_las_detecciones.extend(resultados_img['detalles'])
                
                item_text = f"{i+1}. {nombre} ({detecciones} células)"
                item = QListWidgetItem(item_text)
                item.setData(Qt.ItemDataRole.UserRole, i)
                self.lista_imagenes_lote.addItem(item)
            
            # Actualizar estadísticas del lote
            total_imagenes = len(self.imagenes_lote)
            promedio = total_detecciones_lote / total_imagenes if total_imagenes > 0 else 0
            
            self.label_stats_lote.setText(
                f"📊 Estadísticas del Lote:\n"
                f"• Total imágenes: {total_imagenes}\n"
                f"• Total detecciones: {total_detecciones_lote}\n"
                f"• Promedio por imagen: {promedio:.1f}"
            )
            
            # Si hay detecciones globales, actualizar las pestañas de distribución y detalle
            if todas_las_detecciones:
                # Crear un resultado global temporal para mostrar en las pestañas
                resultados_globales = {
                    'exito': True,
                    'total_detecciones': len(todas_las_detecciones),
                    'detalles': todas_las_detecciones
                }
                
                # Guardar como datos actuales para las otras pestañas
                self.datos_actuales = resultados_globales
                
                # Actualizar todas las visualizaciones con los datos globales
                self._actualizar_metricas_rapidas()
                self._actualizar_tabla_detalle()
                self.actualizar_grafico_distribucion()
                self._actualizar_graficos_pequenos()
                self._actualizar_info_actual("Lote completo")
                self._actualizar_estadisticas_avanzadas()
                
                self.canvas_distribucion.draw()
                self.canvas_torta.draw()
                self.canvas_caja.draw()
            
            # Seleccionar primera imagen
            if self.imagenes_lote:
                self.lista_imagenes_lote.setCurrentRow(0)
                self._mostrar_detalle_imagen_lote(0)
            
            print(f"[ESTADÍSTICAS] ✅ Lote actualizado: {total_imagenes} imágenes, {total_detecciones_lote} detecciones")
            
        except Exception as e:
            print(f"[ERROR] Error actualizando datos de lote: {e}")
            traceback.print_exc()
    
    def _actualizar_metricas_rapidas(self):
        """Actualizar widgets de métricas rápidas."""
        try:
            detalles = self.datos_actuales.get('detalles', [])
            
            if not detalles:
                valores = ["0", "0.0", "0.000", "0.0", "0.0", "0"]
            else:
                total = len(detalles)
                
                # Calcular confianza media
                confianzas = [d.get('confianza', 0) for d in detalles if d.get('confianza') is not None]
                confianza_media = np.mean(confianzas) if confianzas else 0
                
                # Calcular área media
                areas = [d.get('bbox', {}).get('area', 0) for d in detalles if d.get('bbox', {}).get('area', 0) > 0]
                area_media = np.mean(areas) if areas else 0
                
                # Número de clases
                clases = len(set(d.get('clase', '') for d in detalles))
                
                # Cobertura aproximada (simplificada)
                area_total = sum(areas) if areas else 0
                # Asumimos un tamaño de imagen aproximado de 640x480 = 307200 px²
                cobertura = (area_total / 307200) * 100 if area_total > 0 else 0
                
                # Densidad aproximada
                densidad = total / 307200 if total > 0 else 0
                
                valores = [
                    str(total),
                    f"{cobertura:.1f}",
                    f"{confianza_media:.3f}",
                    f"{area_media:.1f}",
                    f"{densidad:.6f}",
                    str(clases)
                ]
            
            for i, widget in enumerate(self.metricas_widgets):
                if i < len(valores):
                    widget.actualizar_valor(valores[i])
                
        except Exception as e:
            print(f"[ERROR] Actualizando métricas: {e}")
    
    def _actualizar_tabla_detalle(self):
        """Actualizar tabla de detalle por clase."""
        try:
            self.tabla_detalle_clases.setRowCount(0)
            
            detalles = self.datos_actuales.get('detalles', [])
            if not detalles:
                return
            
            # Agrupar por clase
            conteo_clases = {}
            confianza_por_clase = {}
            
            for detalle in detalles:
                clase = detalle.get('clase', 'desconocida')
                confianza = detalle.get('confianza', 0)
                
                if clase not in conteo_clases:
                    conteo_clases[clase] = 0
                    confianza_por_clase[clase] = []
                
                conteo_clases[clase] += 1
                confianza_por_clase[clase].append(confianza)
            
            total = len(detalles)
            row = 0
            
            for clase, cantidad in conteo_clases.items():
                porcentaje = (cantidad / total) * 100
                confianzas = confianza_por_clase[clase]
                
                conf_prom = np.mean(confianzas) if confianzas else 0
                conf_min = np.min(confianzas) if confianzas else 0
                conf_max = np.max(confianzas) if confianzas else 0
                
                self.tabla_detalle_clases.insertRow(row)
                
                item_clase = QTableWidgetItem(clase)
                self.tabla_detalle_clases.setItem(row, 0, item_clase)
                
                item_cantidad = QTableWidgetItem(str(cantidad))
                item_cantidad.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tabla_detalle_clases.setItem(row, 1, item_cantidad)
                
                item_porcentaje = QTableWidgetItem(f"{porcentaje:.1f}%")
                item_porcentaje.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tabla_detalle_clases.setItem(row, 2, item_porcentaje)
                
                item_conf_prom = QTableWidgetItem(f"{conf_prom:.3f}")
                item_conf_prom.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                
                # Color según confianza
                if conf_prom > 0.8:
                    item_conf_prom.setBackground(QColor(200, 255, 200))
                elif conf_prom > 0.5:
                    item_conf_prom.setBackground(QColor(255, 255, 200))
                else:
                    item_conf_prom.setBackground(QColor(255, 200, 200))
                
                self.tabla_detalle_clases.setItem(row, 3, item_conf_prom)
                
                item_conf_min = QTableWidgetItem(f"{conf_min:.3f}")
                item_conf_min.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tabla_detalle_clases.setItem(row, 4, item_conf_min)
                
                item_conf_max = QTableWidgetItem(f"{conf_max:.3f}")
                item_conf_max.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.tabla_detalle_clases.setItem(row, 5, item_conf_max)
                
                row += 1
            
            # Fila de total
            self.tabla_detalle_clases.insertRow(row)
            
            item_total = QTableWidgetItem("TOTAL")
            item_total.setFont(QFont("Arial", 10, QFont.Weight.Bold))
            self.tabla_detalle_clases.setItem(row, 0, item_total)
            
            item_total_cant = QTableWidgetItem(str(total))
            item_total_cant.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            item_total_cant.setFont(QFont("Arial", 10, QFont.Weight.Bold))
            self.tabla_detalle_clases.setItem(row, 1, item_total_cant)
            
        except Exception as e:
            print(f"[ERROR] Actualizando tabla detalle: {e}")
    
    def _actualizar_info_actual(self, tipo):
        """Actualizar información del dataset actual."""
        try:
            total = self.datos_actuales.get('total_detecciones', 0)
            detalles = self.datos_actuales.get('detalles', [])
            clases = len(set(d.get('clase', '') for d in detalles))
            
            info = f"""
            <b>Tipo:</b> {tipo}<br>
            <b>Total detecciones:</b> {total}<br>
            <b>Clases detectadas:</b> {clases}<br>
            <b>Timestamp:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
            """
            
            self.label_info_actual.setText(info)
            
        except Exception as e:
            print(f"[ERROR] Actualizando info actual: {e}")
    
    def _actualizar_estadisticas_avanzadas(self):
        """Actualizar estadísticas avanzadas."""
        try:
            detalles = self.datos_actuales.get('detalles', [])
            
            if not detalles:
                self.texto_estadisticas.setText("📊 No hay datos para mostrar")
                return
            
            total = len(detalles)
            confianzas = [d.get('confianza', 0) for d in detalles if d.get('confianza') is not None]
            areas = [d.get('bbox', {}).get('area', 0) for d in detalles if d.get('bbox', {}).get('area', 0) > 0]
            clases = set(d.get('clase', '') for d in detalles)
            
            texto = "📊 RESUMEN ESTADÍSTICO\n"
            texto += "=" * 50 + "\n\n"
            
            texto += f"📌 TOTALES:\n"
            texto += f"• Total células detectadas: {total}\n"
            texto += f"• Número de clases: {len(clases)}\n"
            texto += f"• Clases: {', '.join(clases) if clases else 'Ninguna'}\n\n"
            
            if confianzas:
                texto += f"🎯 ESTADÍSTICAS DE CONFIANZA:\n"
                texto += f"• Promedio: {np.mean(confianzas):.3f}\n"
                texto += f"• Mínimo: {np.min(confianzas):.3f}\n"
                texto += f"• Máximo: {np.max(confianzas):.3f}\n"
                texto += f"• Desviación estándar: {np.std(confianzas):.3f}\n"
                texto += f"• Mediana: {np.median(confianzas):.3f}\n\n"
            
            if areas:
                texto += f"📏 ESTADÍSTICAS DE ÁREA (px²):\n"
                texto += f"• Promedio: {np.mean(areas):.1f}\n"
                texto += f"• Mínimo: {np.min(areas):.1f}\n"
                texto += f"• Máximo: {np.max(areas):.1f}\n"
                texto += f"• Desviación estándar: {np.std(areas):.1f}\n"
            
            self.texto_estadisticas.setText(texto)
            
        except Exception as e:
            print(f"[ERROR] Actualizando estadísticas avanzadas: {e}")
    
    def _actualizar_graficos_pequenos(self):
        """Actualizar gráficos pequeños (torta y caja)."""
        try:
            detalles = self.datos_actuales.get('detalles', [])
            
            # Gráfico de torta
            self.fig_torta.clear()
            ax_pie = self.fig_torta.add_subplot(111)
            
            if detalles:
                # Agrupar por clase
                conteo_clases = {}
                for detalle in detalles:
                    clase = detalle.get('clase', 'desconocida')
                    conteo_clases[clase] = conteo_clases.get(clase, 0) + 1
                
                clases = list(conteo_clases.keys())
                valores = list(conteo_clases.values())
                
                # Limitar a 8 clases para mejor visualización
                if len(clases) > 8:
                    indices_ordenados = np.argsort(valores)[::-1]
                    clases_top = [clases[i] for i in indices_ordenados[:7]]
                    valores_top = [valores[i] for i in indices_ordenados[:7]]
                    
                    otras_val = sum(valores[i] for i in indices_ordenados[7:])
                    if otras_val > 0:
                        clases_top.append("Otras")
                        valores_top.append(otras_val)
                    
                    clases, valores = clases_top, valores_top
                
                colores = plt.cm.Set3(np.linspace(0, 1, len(clases)))
                
                wedges, texts, autotexts = ax_pie.pie(valores, labels=clases, colors=colores,
                                                      autopct='%1.1f%%', startangle=90,
                                                      textprops={'fontsize': 8})
                
                for autotext in autotexts:
                    autotext.set_color('white')
                    autotext.set_fontweight('bold')
                
                ax_pie.set_title('Distribución por Clase', fontsize=10, fontweight='bold')
            else:
                ax_pie.text(0.5, 0.5, 'Sin datos', ha='center', va='center', transform=ax_pie.transAxes)
                ax_pie.set_axis_off()
            
            self.fig_torta.tight_layout()
            self.canvas_torta.draw()
            
            # Gráfico de caja
            self.fig_caja.clear()
            ax_box = self.fig_caja.add_subplot(111)
            
            if detalles:
                confianzas = [d.get('confianza', 0) for d in detalles if d.get('confianza') is not None]
                if confianzas:
                    bp = ax_box.boxplot(confianzas, patch_artist=True, widths=0.5)
                    
                    # Personalizar colores
                    for box in bp['boxes']:
                        box.set_facecolor('lightblue')
                        box.set_alpha(0.7)
                    
                    for median in bp['medians']:
                        median.set_color('red')
                        median.set_linewidth(2)
                    
                    ax_box.set_title('Distribución de Confianza', fontsize=10, fontweight='bold')
                    ax_box.set_ylabel('Confianza', fontsize=8)
                    ax_box.set_xticks([])
                    ax_box.set_ylim(0, 1)
                    ax_box.grid(True, alpha=0.3, axis='y')
                    
                    # Línea de promedio
                    mean_val = np.mean(confianzas)
                    ax_box.axhline(mean_val, color='green', linestyle='--', linewidth=1,
                                  label=f'Media: {mean_val:.3f}')
                    ax_box.legend(fontsize=7, loc='upper right')
                else:
                    ax_box.text(0.5, 0.5, 'Sin datos de confianza', ha='center', va='center', transform=ax_box.transAxes)
                    ax_box.set_axis_off()
            else:
                ax_box.text(0.5, 0.5, 'Sin datos', ha='center', va='center', transform=ax_box.transAxes)
                ax_box.set_axis_off()
            
            self.fig_caja.tight_layout()
            self.canvas_caja.draw()
            
        except Exception as e:
            print(f"[ERROR] Actualizando gráficos pequeños: {e}")
            traceback.print_exc()
    
    def actualizar_grafico_distribucion(self):
        """Actualizar gráfico de distribución."""
        try:
            tipo = self.combo_tipo_dist.currentText()
            detalles = self.datos_actuales.get('detalles', [])
            
            self.fig_distribucion.clear()
            ax = self.fig_distribucion.add_subplot(111)
            
            if not detalles:
                ax.text(0.5, 0.5, 'No hay datos para graficar', ha='center', va='center', transform=ax.transAxes)
                ax.set_axis_off()
                self.canvas_distribucion.draw()
                return
            
            if tipo == "Distribución por Clase":
                # Agrupar por clase
                conteo_clases = {}
                for detalle in detalles:
                    clase = detalle.get('clase', 'desconocida')
                    conteo_clases[clase] = conteo_clases.get(clase, 0) + 1
                
                clases = list(conteo_clases.keys())
                valores = list(conteo_clases.values())
                
                # Ordenar
                indices_ordenados = np.argsort(valores)[::-1]
                clases = [clases[i] for i in indices_ordenados]
                valores = [valores[i] for i in indices_ordenados]
                
                colores = plt.cm.Set3(np.linspace(0, 1, len(clases)))
                bars = ax.bar(range(len(clases)), valores, color=colores, edgecolor='black')
                
                ax.set_title('Distribución por Clase', fontsize=14, fontweight='bold')
                ax.set_xlabel('Clase', fontsize=12)
                ax.set_ylabel('Cantidad', fontsize=12)
                ax.set_xticks(range(len(clases)))
                ax.set_xticklabels(clases, rotation=45, ha='right')
                
                # Valores en barras
                for bar, val in zip(bars, valores):
                    if val > 0:
                        ax.text(bar.get_x() + bar.get_width()/2., bar.get_height(),
                               f'{int(val)}', ha='center', va='bottom', fontsize=9)
                
                ax.grid(True, alpha=0.3)
                
            elif tipo == "Distribución de Confianza":
                confianzas = [d.get('confianza', 0) for d in detalles if d.get('confianza') is not None]
                if confianzas:
                    n, bins, patches = ax.hist(confianzas, bins=20, edgecolor='black',
                                              alpha=0.7, color='green')
                    ax.set_title('Distribución de Confianza', fontsize=14, fontweight='bold')
                    ax.set_xlabel('Confianza', fontsize=12)
                    ax.set_ylabel('Frecuencia', fontsize=12)
                    ax.set_xlim(0, 1)
                    
                    # Línea de promedio
                    promedio = np.mean(confianzas)
                    ax.axvline(promedio, color='red', linestyle='--', linewidth=2,
                              label=f'Promedio: {promedio:.3f}')
                    ax.legend()
                    
                    if self.check_log_scale.isChecked():
                        ax.set_yscale('log')
                    
                    ax.grid(True, alpha=0.3)
                else:
                    ax.text(0.5, 0.5, 'Sin datos de confianza', ha='center', va='center', transform=ax.transAxes)
                    ax.set_axis_off()
                    
            elif tipo == "Distribución de Áreas":
                areas = [d.get('bbox', {}).get('area', 0) for d in detalles if d.get('bbox', {}).get('area', 0) > 0]
                if areas:
                    n, bins, patches = ax.hist(areas, bins=20, edgecolor='black',
                                              alpha=0.7, color='blue')
                    ax.set_title('Distribución de Áreas', fontsize=14, fontweight='bold')
                    ax.set_xlabel('Área (px²)', fontsize=12)
                    ax.set_ylabel('Frecuencia', fontsize=12)
                    
                    # Línea de promedio
                    promedio = np.mean(areas)
                    ax.axvline(promedio, color='red', linestyle='--', linewidth=2,
                              label=f'Promedio: {promedio:.1f}')
                    ax.legend()
                    
                    if self.check_log_scale.isChecked():
                        ax.set_yscale('log')
                        ax.set_xscale('log')
                    
                    ax.grid(True, alpha=0.3)
                else:
                    ax.text(0.5, 0.5, 'Sin datos de áreas', ha='center', va='center', transform=ax.transAxes)
                    ax.set_axis_off()
                    
            elif tipo == "Relación Confianza-Área":
                confianzas = []
                areas = []
                
                for d in detalles:
                    conf = d.get('confianza', 0)
                    area = d.get('bbox', {}).get('area', 0)
                    if conf is not None and area > 0:
                        confianzas.append(conf)
                        areas.append(area)
                
                if confianzas and areas:
                    scatter = ax.scatter(confianzas, areas, c=confianzas, cmap='viridis',
                                        alpha=0.6, edgecolors='black', linewidth=0.5, s=50)
                    
                    ax.set_title('Relación Confianza vs Área', fontsize=14, fontweight='bold')
                    ax.set_xlabel('Confianza', fontsize=12)
                    ax.set_ylabel('Área (px²)', fontsize=12)
                    ax.set_xlim(0, 1)
                    
                    plt.colorbar(scatter, ax=ax, label='Confianza')
                    
                    if self.check_log_scale.isChecked():
                        ax.set_yscale('log')
                    
                    ax.grid(True, alpha=0.3)
                else:
                    ax.text(0.5, 0.5, 'Sin datos válidos', ha='center', va='center', transform=ax.transAxes)
                    ax.set_axis_off()
            
            self.fig_distribucion.tight_layout()
            self.canvas_distribucion.draw()
            
        except Exception as e:
            print(f"[ERROR] Actualizando gráfico: {e}")
            traceback.print_exc()
    
    def on_imagen_lote_seleccionada(self, item):
        """Manejar selección de imagen en lista de lote."""
        indice = item.data(Qt.ItemDataRole.UserRole)
        self._mostrar_detalle_imagen_lote(indice)
    
    def _mostrar_detalle_imagen_lote(self, indice):
        """Mostrar detalle de imagen específica del lote."""
        try:
            if not self.imagenes_lote or indice >= len(self.imagenes_lote):
                return
            
            print(f"[ESTADÍSTICAS] Mostrando detalle de imagen {indice}")
            imagen_info = self.imagenes_lote[indice]
            
            # Extraer resultados
            resultados = {}
            if isinstance(imagen_info, dict):
                if 'resultados' in imagen_info:
                    resultados = imagen_info['resultados']
                elif 'detalles' in imagen_info:
                    resultados = imagen_info
                else:
                    resultados = {'detalles': []}
            else:
                resultados = {'detalles': []}
            
            self._actualizar_tabla_imagen_lote(resultados)
            self._actualizar_grafico_imagen_lote(resultados)
            
        except Exception as e:
            print(f"[ERROR] Mostrando detalle imagen lote: {e}")
    
    def _actualizar_tabla_imagen_lote(self, resultados):
        """Actualizar tabla para imagen de lote."""
        self.tabla_imagen_lote.setRowCount(0)
        
        if not resultados or not resultados.get('detalles'):
            return
        
        # Agrupar por clase
        conteo_clases = {}
        confianza_por_clase = {}
        
        for detalle in resultados['detalles']:
            clase = detalle.get('clase', 'desconocida')
            confianza = detalle.get('confianza', 0)
            
            if clase not in conteo_clases:
                conteo_clases[clase] = 0
                confianza_por_clase[clase] = []
            
            conteo_clases[clase] += 1
            confianza_por_clase[clase].append(confianza)
        
        total = len(resultados['detalles'])
        row = 0
        
        for clase, cantidad in conteo_clases.items():
            porcentaje = (cantidad / total) * 100
            conf_prom = np.mean(confianza_por_clase[clase]) if confianza_por_clase[clase] else 0
            
            self.tabla_imagen_lote.insertRow(row)
            
            item_clase = QTableWidgetItem(clase)
            self.tabla_imagen_lote.setItem(row, 0, item_clase)
            
            item_cantidad = QTableWidgetItem(str(cantidad))
            item_cantidad.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla_imagen_lote.setItem(row, 1, item_cantidad)
            
            item_porcentaje = QTableWidgetItem(f"{porcentaje:.1f}%")
            item_porcentaje.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla_imagen_lote.setItem(row, 2, item_porcentaje)
            
            item_conf = QTableWidgetItem(f"{conf_prom:.3f}")
            item_conf.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            
            if conf_prom > 0.8:
                item_conf.setBackground(QColor(200, 255, 200))
            elif conf_prom > 0.5:
                item_conf.setBackground(QColor(255, 255, 200))
            else:
                item_conf.setBackground(QColor(255, 200, 200))
            
            self.tabla_imagen_lote.setItem(row, 3, item_conf)
            
            row += 1
        
        # Fila de total
        self.tabla_imagen_lote.insertRow(row)
        item_total = QTableWidgetItem("TOTAL")
        item_total.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.tabla_imagen_lote.setItem(row, 0, item_total)
        
        item_total_cant = QTableWidgetItem(str(total))
        item_total_cant.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item_total_cant.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.tabla_imagen_lote.setItem(row, 1, item_total_cant)
    
    def _actualizar_grafico_imagen_lote(self, resultados):
        """Actualizar gráfico para imagen de lote."""
        self.fig_imagen_lote.clear()
        ax = self.fig_imagen_lote.add_subplot(111)
        
        if not resultados or not resultados.get('detalles'):
            ax.text(0.5, 0.5, 'Sin datos para graficar', ha='center', va='center', transform=ax.transAxes)
            ax.set_axis_off()
            self.canvas_imagen_lote.draw()
            return
        
        # Agrupar por clase
        conteo_clases = {}
        for detalle in resultados['detalles']:
            clase = detalle.get('clase', 'desconocida')
            conteo_clases[clase] = conteo_clases.get(clase, 0) + 1
        
        clases = list(conteo_clases.keys())
        valores = list(conteo_clases.values())
        
        if not clases:
            ax.text(0.5, 0.5, 'Sin clases', ha='center', va='center', transform=ax.transAxes)
            ax.set_axis_off()
            self.canvas_imagen_lote.draw()
            return
        
        colores = plt.cm.Set3(np.linspace(0, 1, len(clases)))
        bars = ax.bar(range(len(clases)), valores, color=colores, edgecolor='black')
        
        ax.set_title('Distribución por Clase', fontsize=10, fontweight='bold')
        ax.set_xlabel('Clase', fontsize=8)
        ax.set_ylabel('Cantidad', fontsize=8)
        ax.set_xticks(range(len(clases)))
        ax.set_xticklabels(clases, rotation=45, ha='right', fontsize=7)
        
        # Valores en barras
        for i, (bar, val) in enumerate(zip(bars, valores)):
            if val > 0:
                ax.text(bar.get_x() + bar.get_width()/2., bar.get_height(),
                       f'{int(val)}', ha='center', va='bottom', fontsize=7)
        
        ax.grid(True, alpha=0.3)
        
        self.fig_imagen_lote.tight_layout()
        self.canvas_imagen_lote.draw()
    
    def exportar_csv(self):
        """Exportar datos a CSV."""
        if not self.datos_actuales or not self.datos_actuales.get('detalles'):
            QMessageBox.warning(self, "Sin datos", "No hay datos para exportar")
            return
        
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar a CSV",
            str(self.config.directorio_resultados / "exportaciones" / f"estadisticas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"),
            "CSV Files (*.csv)"
        )
        
        if ruta:
            try:
                with open(ruta, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Clase', 'Confianza', 'X1', 'Y1', 'X2', 'Y2', 'Area'])
                    
                    for detalle in self.datos_actuales.get('detalles', []):
                        bbox = detalle.get('bbox', {})
                        writer.writerow([
                            detalle.get('clase', 'desconocida'),
                            f"{detalle.get('confianza', 0):.4f}",
                            bbox.get('x1', 0),
                            bbox.get('y1', 0),
                            bbox.get('x2', 0),
                            bbox.get('y2', 0),
                            bbox.get('area', 0)
                        ])
                
                QMessageBox.information(self, "Exportación exitosa", f"Datos exportados a:\n{ruta}")
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Error exportando: {e}")
    
    def exportar_json(self):
        """Exportar datos a JSON."""
        if not self.datos_actuales:
            QMessageBox.warning(self, "Sin datos", "No hay datos para exportar")
            return
        
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar a JSON",
            str(self.config.directorio_resultados / "exportaciones" / f"estadisticas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"),
            "JSON Files (*.json)"
        )
        
        if ruta:
            try:
                with open(ruta, 'w', encoding='utf-8') as f:
                    json.dump(self.datos_actuales, f, indent=2, ensure_ascii=False)
                
                QMessageBox.information(self, "Exportación exitosa", f"Datos exportados a:\n{ruta}")
                
            except Exception as e:
                QMessageBox.critical(self, "Error", f"Error exportando: {e}")