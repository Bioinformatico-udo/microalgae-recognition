# app/interfaz_grafica/panel_deteccion.py

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QGroupBox,
                             QLabel, QPushButton, QComboBox, QSlider,
                             QSpinBox, QCheckBox, QFileDialog, QMessageBox,
                             QSplitter, QListWidget, QTableWidget,
                             QTableWidgetItem, QHeaderView, QProgressDialog,
                             QTextEdit, QApplication, QMenu, QGraphicsView,
                             QGraphicsScene, QGraphicsPixmapItem, QSizePolicy,
                             QScrollArea, QFrame, QToolBar, QToolButton, QStyle,
                             QDialog, QLineEdit, QRadioButton, QButtonGroup, 
                             QDialogButtonBox, QGridLayout, QProgressBar)
from PyQt6.QtCore import Qt, pyqtSignal, QThread, QRectF, QPointF, QTimer, QSize
from PyQt6.QtGui import (QImage, QPixmap, QFont, QColor, QPainter, QPen, 
                         QBrush, QFontMetrics, QClipboard, QAction, 
                         QTextCursor, QMouseEvent, QTransform, QKeySequence,
                         QPainterPath, QLinearGradient)

import cv2
from pathlib import Path
import json
import csv
import yaml
from datetime import datetime
import numpy as np
from app.logica.detector import DetectorMicroAlgas
from app.interfaz_grafica.estilos.temas import TemasApp
import traceback

# Solo UNA verificación de Ultralytics
# La importación real se hace en detector.py
print("✓ Módulo de detección inicializado")

# ==== CLASES AUXILIARES =====================================================

class CopiableMessageBox(QMessageBox):
    """MessageBox personalizado que permite copiar el texto."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setup_context_menu()
    
    def setup_context_menu(self):
        """Configurar menú contextual para copiar."""
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.show_context_menu)
    
    def show_context_menu(self, pos):
        """Mostrar menú contextual."""
        menu = QMenu(self)
        
        copy_action = QAction("📋 Copiar mensaje", self)
        copy_action.triggered.connect(self.copy_message)
        
        copy_error_only = QAction("📋 Copiar solo error", self)
        copy_error_only.triggered.connect(lambda: self.copy_message(only_error=True))
        
        menu.addAction(copy_action)
        menu.addAction(copy_error_only)
        menu.exec(self.mapToGlobal(pos))
    
    def copy_message(self, only_error=False):
        """Copiar mensaje al portapapeles."""
        clipboard = QApplication.clipboard()
        
        if only_error:
            text = self.text()
        else:
            text = f"{self.windowTitle()}\n\n{self.text()}"
            if self.informativeText():
                text += f"\n\n{self.informativeText()}"
        
        clipboard.setText(text)

class EnhancedImageViewer(QGraphicsView):
    """Visor de imágenes mejorado con zoom, pan y herramientas de medición."""
    image_clicked = pyqtSignal(float, float)  # Señal con coordenadas normalizadas
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        self.setDragMode(QGraphicsView.DragMode.ScrollHandDrag)
        self.setTransformationAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.ViewportAnchor.AnchorUnderMouse)
        
        self.scene = QGraphicsScene(self)
        self.setScene(self.scene)
        
        self.pixmap_item = QGraphicsPixmapItem()
        self.scene.addItem(self.pixmap_item)
        
        # Variables de estado
        self.zoom_factor = 1.0
        self.max_zoom = 10.0
        self.min_zoom = 0.1
        
        # Elementos de detección
        self.detection_items = []
        self.measurement_items = []
        
        # Configurar tamaño
        self.setMinimumSize(400, 300)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    
    def set_image(self, pixmap):
        """Establecer la imagen a mostrar."""
        self.pixmap_item.setPixmap(pixmap)
        self.scene.setSceneRect(QRectF(pixmap.rect()))
        self.reset_view()
    
    def reset_view(self):
        """Restablecer vista a tamaño original."""
        self.fitInView(self.pixmap_item, Qt.AspectRatioMode.KeepAspectRatio)
        self.zoom_factor = 1.0
    
    def wheelEvent(self, event):
        """Manejar zoom con rueda del mouse."""
        if event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            delta = event.angleDelta().y()
            
            old_pos = self.mapToScene(event.position().toPoint())
            
            if delta > 0:
                self.zoom_in()
            else:
                self.zoom_out()
            
            new_pos = self.mapToScene(event.position().toPoint())
            delta_scene = new_pos - old_pos
            self.translate(delta_scene.x(), delta_scene.y())
            
            event.accept()
        else:
            super().wheelEvent(event)
    
    def zoom_in(self):
        """Aumentar zoom."""
        if self.zoom_factor < self.max_zoom:
            self.zoom_factor *= 1.2
            self.scale(1.2, 1.2)
    
    def zoom_out(self):
        """Disminuir zoom."""
        if self.zoom_factor > self.min_zoom:
            self.zoom_factor /= 1.2
            self.scale(1/1.2, 1/1.2)
    
    def mousePressEvent(self, event):
        """Manejar clics del mouse."""
        if event.button() == Qt.MouseButton.LeftButton:
            scene_pos = self.mapToScene(event.pos())
            img_rect = self.pixmap_item.boundingRect()
            
            if img_rect.contains(scene_pos):
                x_norm = (scene_pos.x() - img_rect.x()) / img_rect.width()
                y_norm = (scene_pos.y() - img_rect.y()) / img_rect.height()
                self.image_clicked.emit(x_norm, y_norm)
        
        super().mousePressEvent(event)
    
    def clear_detections(self):
        """Limpiar todas las detecciones."""
        for item in self.detection_items:
            self.scene.removeItem(item)
        self.detection_items.clear()
    
    def add_detection(self, bbox, label, confidence, color, show_label=True, show_confidence=True):
        """Agregar una detección a la visualización."""
        x1, y1, x2, y2 = bbox
        
        rect_item = self.scene.addRect(x1, y1, x2 - x1, y2 - y1, 
                                       QPen(QColor(*color), 2),
                                       QBrush(QColor(*color[:3] + (30,))))
        self.detection_items.append(rect_item)
        
        # Esquinas decorativas
        corner_size = min(15, (x2 - x1) // 4)
        
        # Esquina superior izquierda
        line1 = self.scene.addLine(x1, y1, x1 + corner_size, y1, QPen(QColor(*color), 2))
        line2 = self.scene.addLine(x1, y1, x1, y1 + corner_size, QPen(QColor(*color), 2))
        self.detection_items.extend([line1, line2])
        
        # Esquina superior derecha
        line3 = self.scene.addLine(x2, y1, x2 - corner_size, y1, QPen(QColor(*color), 2))
        line4 = self.scene.addLine(x2, y1, x2, y1 + corner_size, QPen(QColor(*color), 2))
        self.detection_items.extend([line3, line4])
        
        # Esquina inferior izquierda
        line5 = self.scene.addLine(x1, y2, x1 + corner_size, y2, QPen(QColor(*color), 2))
        line6 = self.scene.addLine(x1, y2, x1, y2 - corner_size, QPen(QColor(*color), 2))
        self.detection_items.extend([line5, line6])
        
        # Esquina inferior derecha
        line7 = self.scene.addLine(x2, y2, x2 - corner_size, y2, QPen(QColor(*color), 2))
        line8 = self.scene.addLine(x2, y2, x2, y2 - corner_size, QPen(QColor(*color), 2))
        self.detection_items.extend([line7, line8])
        
        # Etiqueta
        if show_label or show_confidence:
            label_text = []
            if show_label:
                label_text.append(label)
            if show_confidence:
                label_text.append(f"{confidence:.2f}")
            
            text = " ".join(label_text)
            text_item = self.scene.addText(text, QFont("Arial", 10, QFont.Weight.Bold))
            text_item.setDefaultTextColor(QColor(255, 255, 255))
            
            text_rect = text_item.boundingRect()
            text_x = x1
            text_y = max(y1 - text_rect.height() - 5, 0)
            
            text_item.setPos(text_x, text_y)
            self.detection_items.append(text_item)
            
            bg_rect = self.scene.addRect(text_x - 2, text_y - 2,
                                         text_rect.width() + 4, text_rect.height() + 4,
                                         QPen(QColor(*color), 1),
                                         QBrush(QColor(*color)))
            bg_rect.setZValue(-1)
            self.detection_items.append(bg_rect)


class HiloDeteccionLote(QThread):
    """Hilo para detección por lotes en segundo plano."""
    progreso = pyqtSignal(int, str, str)
    imagen_procesada = pyqtSignal(str, dict, int, int, bool)
    completado = pyqtSignal(dict)
    
    def __init__(self, detector, lista_imagenes, ruta_carpeta):
        super().__init__()
        self.detector = detector
        self.lista_imagenes = lista_imagenes
        self.ruta_carpeta = ruta_carpeta
        self.detener = False
        self.en_pausa = False
        self.esperar_siguiente = False
    
    def run(self):
        """Ejecutar procesamiento por lotes."""
        resultados_totales = {
            'exito': True,
            'total_imagenes': len(self.lista_imagenes),
            'imagenes_procesadas': 0,
            'total_detecciones': 0,
            'resultados_por_imagen': [],
            'errores': []
        }
        
        for i, ruta_imagen in enumerate(self.lista_imagenes):
            if self.detener:
                break
            
            while self.en_pausa and not self.detener:
                self.msleep(100)
            
            while self.esperar_siguiente and not self.detener:
                self.msleep(100)
            
            try:
                porcentaje = int((i / len(self.lista_imagenes)) * 100)
                self.progreso.emit(
                    porcentaje,
                    f"Procesando {i+1}/{len(self.lista_imagenes)}",
                    ruta_imagen
                )
                
                imagen = cv2.imread(ruta_imagen)
                if imagen is None:
                    raise ValueError(f"No se pudo leer la imagen: {ruta_imagen}")
                
                h, w = imagen.shape[:2]
                resultados = self.detector.detectar(imagen)
                
                resultados['imagen_info'] = {
                    'ancho': w,
                    'alto': h,
                    'nombre': Path(ruta_imagen).name
                }
                
                if 'detalles' in resultados:
                    resultados['total_detecciones'] = len(resultados['detalles'])
                
                es_final = (i == len(self.lista_imagenes) - 1) or self.detener
                
                self.imagen_procesada.emit(ruta_imagen, resultados, i, len(self.lista_imagenes), es_final)
                
                resultados_imagen = {
                    'ruta': ruta_imagen,
                    'nombre': Path(ruta_imagen).name,
                    'detecciones': len(resultados.get('detalles', [])),
                    'resultados': resultados
                }
                resultados_totales['resultados_por_imagen'].append(resultados_imagen)
                resultados_totales['total_detecciones'] += len(resultados.get('detalles', []))
                resultados_totales['imagenes_procesadas'] += 1
                
            except Exception as e:
                resultados_totales['errores'].append({
                    'ruta': ruta_imagen,
                    'error': str(e)
                })
                
                es_final = (i == len(self.lista_imagenes) - 1) or self.detener
                self.imagen_procesada.emit(ruta_imagen, {
                    'exito': False,
                    'error': str(e),
                    'detalles': []
                }, i, len(self.lista_imagenes), es_final)
        
        resultados_totales['exito'] = len(resultados_totales['errores']) == 0
        self.completado.emit(resultados_totales)
    
    def stop(self):
        self.detener = True
        self.esperar_siguiente = False
    
    def pausar(self, pausar):
        self.en_pausa = pausar
    
    def siguiente_imagen(self):
        self.esperar_siguiente = False


class DialogoVisualizacionLote(QDialog):
    """Diálogo para visualizar imágenes procesadas durante detección por lotes."""
    
    siguiente_imagen = pyqtSignal()
    anterior_imagen = pyqtSignal()
    ir_a_imagen = pyqtSignal(int)
    pausar_reanudar = pyqtSignal(bool)
    detener_procesamiento = pyqtSignal()
    mostrar_resultado_actual = pyqtSignal(dict, str)
    ver_estadisticas_lote = pyqtSignal(dict, list)
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🎥 Visualización de Procesamiento por Lotes")
        self.setMinimumSize(1200, 800)
        self.en_pausa = False
        self.procesamiento_completado = False
        self.resultados_actuales = None
        self.imagenes_procesadas = []
        self.indice_actual = 0
        self.total_imagenes = 0
        self.resultados_completos = []
        
        self.setSizeGripEnabled(True)
        self.setup_ui()
    
    def setup_ui(self):
        """Configurar la interfaz del diálogo."""
        layout_principal = QVBoxLayout()
        layout_principal.setContentsMargins(10, 10, 10, 10)
        layout_principal.setSpacing(10)
        
        titulo = QLabel("🔬 Procesamiento de imágenes por lotes")
        titulo.setFont(QFont("Arial", 14, QFont.Weight.Bold))
        titulo.setAlignment(Qt.AlignmentFlag.AlignCenter)
        titulo.setStyleSheet("""
            QLabel {
                color: #2c3e50;
                padding: 10px;
                border-bottom: 2px solid #3498db;
                background-color: #f8f9fa;
                border-radius: 5px;
            }
        """)
        layout_principal.addWidget(titulo)
        
        splitter_principal = QSplitter(Qt.Orientation.Horizontal)
        splitter_principal.setChildrenCollapsible(False)
        
        # Panel izquierdo - Visor
        panel_izquierdo = QWidget()
        layout_izquierdo = QVBoxLayout()
        layout_izquierdo.setContentsMargins(5, 5, 5, 5)
        
        grupo_visor = QGroupBox("🖼️ Visor de Imagen")
        grupo_visor.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #3498db;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        layout_visor = QVBoxLayout()
        
        self.image_viewer = EnhancedImageViewer()
        self.image_viewer.setMinimumSize(500, 400)
        self.image_viewer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout_visor.addWidget(self.image_viewer)
        
        toolbar_visor = QHBoxLayout()
        btn_zoom_in = QPushButton("🔍+")
        btn_zoom_in.clicked.connect(self.image_viewer.zoom_in)
        btn_zoom_in.setMaximumWidth(50)
        
        btn_zoom_out = QPushButton("🔍-")
        btn_zoom_out.clicked.connect(self.image_viewer.zoom_out)
        btn_zoom_out.setMaximumWidth(50)
        
        btn_zoom_reset = QPushButton("⟲")
        btn_zoom_reset.clicked.connect(self.image_viewer.reset_view)
        btn_zoom_reset.setMaximumWidth(50)
        
        toolbar_visor.addWidget(btn_zoom_in)
        toolbar_visor.addWidget(btn_zoom_out)
        toolbar_visor.addWidget(btn_zoom_reset)
        toolbar_visor.addStretch()
        
        self.label_info_imagen = QLabel("📄 No hay imagen cargada")
        self.label_info_imagen.setStyleSheet("font-weight: bold; padding: 5px; background-color: #e8f4fc; border-radius: 3px;")
        toolbar_visor.addWidget(self.label_info_imagen)
        
        layout_visor.addLayout(toolbar_visor)
        grupo_visor.setLayout(layout_visor)
        layout_izquierdo.addWidget(grupo_visor)
        panel_izquierdo.setLayout(layout_izquierdo)
        splitter_principal.addWidget(panel_izquierdo)
        
        # Panel derecho - Controles
        panel_derecho = QWidget()
        layout_derecho = QVBoxLayout()
        layout_derecho.setContentsMargins(5, 5, 5, 5)
        layout_derecho.setSpacing(10)
        
        # Grupo Navegación
        grupo_navegacion = QGroupBox("🧭 Navegación")
        grupo_navegacion.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #3498db;
                border-radius: 8px;
                margin-top: 10px;
                padding-top: 15px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px;
            }
        """)
        layout_navegacion = QVBoxLayout()
        
        nav_principal = QHBoxLayout()
        self.btn_inicio = QPushButton("⏮️")
        self.btn_inicio.clicked.connect(self.on_inicio)
        self.btn_inicio.setMaximumWidth(50)
        
        self.btn_anterior = QPushButton("◀")
        self.btn_anterior.clicked.connect(self.on_anterior)
        self.btn_anterior.setMaximumWidth(50)
        
        self.label_navegacion = QLabel("0/0")
        self.label_navegacion.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_navegacion.setStyleSheet("font-weight: bold; font-size: 14px; min-width: 80px;")
        
        self.btn_siguiente = QPushButton("▶")
        self.btn_siguiente.clicked.connect(self.on_siguiente)
        self.btn_siguiente.setMaximumWidth(50)
        
        self.btn_final = QPushButton("⏭️")
        self.btn_final.clicked.connect(self.on_final)
        self.btn_final.setMaximumWidth(50)
        
        nav_principal.addWidget(self.btn_inicio)
        nav_principal.addWidget(self.btn_anterior)
        nav_principal.addWidget(self.label_navegacion)
        nav_principal.addWidget(self.btn_siguiente)
        nav_principal.addWidget(self.btn_final)
        nav_principal.addStretch()
        
        selector_layout = QHBoxLayout()
        selector_layout.addWidget(QLabel("Ir a:"))
        
        self.spin_imagen = QSpinBox()
        self.spin_imagen.setMinimum(1)
        self.spin_imagen.setMaximum(1)
        self.spin_imagen.setEnabled(False)
        self.spin_imagen.setMaximumWidth(80)
        
        self.btn_ir = QPushButton("Ir")
        self.btn_ir.clicked.connect(self.on_ir_a_imagen)
        self.btn_ir.setEnabled(False)
        self.btn_ir.setMaximumWidth(50)
        
        selector_layout.addWidget(self.spin_imagen)
        selector_layout.addWidget(self.btn_ir)
        selector_layout.addStretch()
        
        layout_navegacion.addLayout(nav_principal)
        layout_navegacion.addLayout(selector_layout)
        grupo_navegacion.setLayout(layout_navegacion)
        layout_derecho.addWidget(grupo_navegacion)
        
        # Grupo Estadísticas
        grupo_stats = QGroupBox("📊 Estadísticas de la Imagen")
        grupo_stats.setStyleSheet(grupo_navegacion.styleSheet())
        layout_stats = QVBoxLayout()
        
        grid_metricas = QGridLayout()
        grid_metricas.setSpacing(10)
        
        self.label_total_detecciones = QLabel("🎯 0")
        self.label_total_detecciones.setStyleSheet("font-size: 14px; font-weight: bold; color: #2c3e50; background-color: #f0f0f0; padding: 8px; border-radius: 5px;")
        grid_metricas.addWidget(self.label_total_detecciones, 0, 0)
        
        self.label_cobertura = QLabel("📏 0.0%")
        self.label_cobertura.setStyleSheet("font-size: 13px; color: #27ae60; background-color: #f0f0f0; padding: 8px; border-radius: 5px;")
        grid_metricas.addWidget(self.label_cobertura, 0, 1)
        
        self.label_confianza_prom = QLabel("📊 0.000")
        self.label_confianza_prom.setStyleSheet("font-size: 13px; color: #e74c3c; background-color: #f0f0f0; padding: 8px; border-radius: 5px;")
        grid_metricas.addWidget(self.label_confianza_prom, 1, 0)
        
        self.label_densidad = QLabel("📈 0.000000")
        self.label_densidad.setStyleSheet("font-size: 13px; color: #9b59b6; background-color: #f0f0f0; padding: 8px; border-radius: 5px;")
        grid_metricas.addWidget(self.label_densidad, 1, 1)
        
        layout_stats.addLayout(grid_metricas)
        
        self.tabla_clases = QTableWidget()
        self.tabla_clases.setColumnCount(3)
        self.tabla_clases.setHorizontalHeaderLabels(["Clase", "Cantidad", "%"])
        self.tabla_clases.setMinimumHeight(150)
        self.tabla_clases.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        
        header = self.tabla_clases.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeMode.ResizeToContents)
        
        layout_stats.addWidget(QLabel("📋 Clases detectadas:"))
        layout_stats.addWidget(self.tabla_clases)
        grupo_stats.setLayout(layout_stats)
        layout_derecho.addWidget(grupo_stats)
        
        # Grupo Progreso
        grupo_progreso = QGroupBox("📈 Progreso del Lote")
        grupo_progreso.setStyleSheet(grupo_navegacion.styleSheet())
        layout_progreso = QVBoxLayout()
        
        self.label_progreso = QLabel("0/0 imágenes procesadas")
        self.label_progreso.setStyleSheet("font-weight: bold; font-size: 13px;")
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p% (%v/%m imágenes)")
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid grey;
                border-radius: 5px;
                text-align: center;
                height: 25px;
            }
            QProgressBar::chunk {
                background-color: #3498db;
                width: 10px;
                margin: 0.5px;
            }
        """)
        
        layout_progreso.addWidget(self.label_progreso)
        layout_progreso.addWidget(self.progress_bar)
        grupo_progreso.setLayout(layout_progreso)
        layout_derecho.addWidget(grupo_progreso)
        
        # Grupo Controles
        grupo_controles = QGroupBox("🎮 Controles")
        grupo_controles.setStyleSheet(grupo_navegacion.styleSheet())
        layout_controles = QVBoxLayout()
        
        fila1 = QHBoxLayout()
        self.btn_siguiente_proceso = QPushButton("⏭️ Siguiente")
        self.btn_siguiente_proceso.clicked.connect(self.on_siguiente_proceso)
        self.btn_siguiente_proceso.setStyleSheet("""
            QPushButton {
                background-color: #3498db;
                color: white;
                font-weight: bold;
                padding: 8px;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #2980b9; }
            QPushButton:disabled { background-color: #95a5a6; }
        """)
        
        self.btn_pausa = QPushButton("⏸️ Pausar")
        self.btn_pausa.clicked.connect(self.on_pausa)
        self.btn_pausa.setStyleSheet("""
            QPushButton {
                background-color: #f39c12;
                color: white;
                font-weight: bold;
                padding: 8px;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #e67e22; }
        """)
        fila1.addWidget(self.btn_siguiente_proceso)
        fila1.addWidget(self.btn_pausa)
        
        fila2 = QHBoxLayout()
        self.btn_mostrar_en_principal = QPushButton("📊 Mostrar")
        self.btn_mostrar_en_principal.clicked.connect(self.on_mostrar_en_principal)
        self.btn_mostrar_en_principal.setStyleSheet("""
            QPushButton {
                background-color: #9b59b6;
                color: white;
                font-weight: bold;
                padding: 8px;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #8e44ad; }
            QPushButton:disabled { background-color: #95a5a6; }
        """)
        self.btn_mostrar_en_principal.setEnabled(False)
        
        self.btn_estadisticas_lote = QPushButton("📈 Estadísticas")
        self.btn_estadisticas_lote.clicked.connect(self.on_ver_estadisticas_lote)
        self.btn_estadisticas_lote.setStyleSheet("""
            QPushButton {
                background-color: #1abc9c;
                color: white;
                font-weight: bold;
                padding: 8px;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #16a085; }
            QPushButton:disabled { background-color: #95a5a6; }
        """)
        self.btn_estadisticas_lote.setEnabled(False)
        fila2.addWidget(self.btn_mostrar_en_principal)
        fila2.addWidget(self.btn_estadisticas_lote)
        
        fila3 = QHBoxLayout()
        self.btn_detener = QPushButton("🛑 Detener")
        self.btn_detener.clicked.connect(self.on_detener)
        self.btn_detener.setStyleSheet("""
            QPushButton {
                background-color: #e74c3c;
                color: white;
                font-weight: bold;
                padding: 8px;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #c0392b; }
        """)
        
        self.btn_finalizar = QPushButton("✅ Finalizar")
        self.btn_finalizar.clicked.connect(self.on_finalizar)
        self.btn_finalizar.setStyleSheet("""
            QPushButton {
                background-color: #2ecc71;
                color: white;
                font-weight: bold;
                padding: 8px;
                border-radius: 5px;
            }
            QPushButton:hover { background-color: #27ae60; }
        """)
        self.btn_finalizar.setVisible(False)
        fila3.addWidget(self.btn_detener)
        fila3.addWidget(self.btn_finalizar)
        
        layout_controles.addLayout(fila1)
        layout_controles.addLayout(fila2)
        layout_controles.addLayout(fila3)
        grupo_controles.setLayout(layout_controles)
        layout_derecho.addWidget(grupo_controles)
        
        layout_derecho.addStretch()
        panel_derecho.setLayout(layout_derecho)
        splitter_principal.addWidget(panel_derecho)
        
        splitter_principal.setSizes([700, 500])
        layout_principal.addWidget(splitter_principal)
        self.setLayout(layout_principal)
        
        self.actualizar_estado_botones()
    
    def actualizar_estado_botones(self):
        """Actualizar estado de los botones de navegación."""
        tiene_imagenes = len(self.imagenes_procesadas) > 0
        
        if tiene_imagenes:
            self.btn_inicio.setEnabled(self.indice_actual > 0)
            self.btn_anterior.setEnabled(self.indice_actual > 0)
            self.btn_siguiente.setEnabled(self.indice_actual < len(self.imagenes_procesadas) - 1)
            self.btn_final.setEnabled(self.indice_actual < len(self.imagenes_procesadas) - 1)
            self.spin_imagen.setEnabled(True)
            self.btn_ir.setEnabled(True)
            self.spin_imagen.setMaximum(len(self.imagenes_procesadas))
            self.spin_imagen.setValue(self.indice_actual + 1)
            self.label_navegacion.setText(f"{self.indice_actual + 1}/{len(self.imagenes_procesadas)}")
        else:
            self.btn_inicio.setEnabled(False)
            self.btn_anterior.setEnabled(False)
            self.btn_siguiente.setEnabled(False)
            self.btn_final.setEnabled(False)
            self.spin_imagen.setEnabled(False)
            self.btn_ir.setEnabled(False)
            self.label_navegacion.setText("0/0")
    
    def on_inicio(self):
        if self.imagenes_procesadas:
            self.indice_actual = 0
            self.mostrar_imagen_actual()
            self.actualizar_estado_botones()
    
    def on_anterior(self):
        if self.indice_actual > 0:
            self.indice_actual -= 1
            self.mostrar_imagen_actual()
            self.actualizar_estado_botones()
            self.anterior_imagen.emit()
    
    def on_siguiente(self):
        if self.indice_actual < len(self.imagenes_procesadas) - 1:
            self.indice_actual += 1
            self.mostrar_imagen_actual()
            self.actualizar_estado_botones()
    
    def on_final(self):
        if self.imagenes_procesadas:
            self.indice_actual = len(self.imagenes_procesadas) - 1
            self.mostrar_imagen_actual()
            self.actualizar_estado_botones()
    
    def on_ir_a_imagen(self):
        indice = self.spin_imagen.value() - 1
        if 0 <= indice < len(self.imagenes_procesadas):
            self.indice_actual = indice
            self.mostrar_imagen_actual()
            self.actualizar_estado_botones()
            self.ir_a_imagen.emit(indice)
    
    def on_siguiente_proceso(self):
        self.siguiente_imagen.emit()
    
    def on_pausa(self):
        self.en_pausa = not self.en_pausa
        if self.en_pausa:
            self.btn_pausa.setText("▶️ Reanudar")
            self.btn_pausa.setStyleSheet("""
                QPushButton {
                    background-color: #2ecc71;
                    color: white;
                    font-weight: bold;
                    padding: 8px;
                    border-radius: 5px;
                }
                QPushButton:hover { background-color: #27ae60; }
            """)
        else:
            self.btn_pausa.setText("⏸️ Pausar")
            self.btn_pausa.setStyleSheet("""
                QPushButton {
                    background-color: #f39c12;
                    color: white;
                    font-weight: bold;
                    padding: 8px;
                    border-radius: 5px;
                }
                QPushButton:hover { background-color: #e67e22; }
            """)
        self.pausar_reanudar.emit(self.en_pausa)
    
    def on_mostrar_en_principal(self):
        if self.resultados_actuales and hasattr(self, 'ruta_imagen_actual'):
            self.mostrar_resultado_actual.emit(self.resultados_actuales, self.ruta_imagen_actual)
    
    def on_ver_estadisticas_lote(self):
        if self.imagenes_procesadas:
            datos_lote = {
                'exito': True,
                'total_imagenes': len(self.imagenes_procesadas),
                'total_detecciones': sum(img['resultados'].get('total_detecciones', 0) for img in self.imagenes_procesadas),
                'imagenes_procesadas': self.imagenes_procesadas,
                'timestamp': datetime.now().isoformat()
            }
            self.ver_estadisticas_lote.emit(datos_lote, self.imagenes_procesadas)
    
    def on_detener(self):
        self.detener_procesamiento.emit()
        self.close()
    
    def on_finalizar(self):
        self.procesamiento_completado = True
        self.btn_estadisticas_lote.setEnabled(True)
        self.btn_finalizar.setVisible(False)
        self.btn_siguiente_proceso.setEnabled(False)
        self.on_ver_estadisticas_lote()
        self.accept()
    
    def agregar_imagen_procesada(self, ruta_imagen, resultados):
        self.imagenes_procesadas.append({
            'ruta': ruta_imagen,
            'resultados': resultados,
            'nombre': Path(ruta_imagen).name
        })
        self.resultados_completos.append(resultados)
        self.actualizar_estado_botones()
        if len(self.imagenes_procesadas) > 0:
            self.btn_estadisticas_lote.setEnabled(True)
    
    def mostrar_imagen(self, imagen_path, resultados, imagen_idx, total_imagenes, es_final=False):
        self.agregar_imagen_procesada(imagen_path, resultados)
        self.ruta_imagen_actual = imagen_path
        self.total_imagenes = total_imagenes
        self.indice_actual = len(self.imagenes_procesadas) - 1
        self.mostrar_imagen_actual()
        self.btn_mostrar_en_principal.setEnabled(True)
        
        if es_final:
            self.btn_finalizar.setVisible(True)
            self.btn_siguiente_proceso.setEnabled(False)
            self.btn_pausa.setEnabled(False)
        
        self.label_progreso.setText(f"{imagen_idx + 1}/{total_imagenes} imágenes procesadas")
        progreso_porcentaje = int(((imagen_idx + 1) / total_imagenes) * 100)
        self.progress_bar.setValue(progreso_porcentaje)
    
    def mostrar_imagen_actual(self):
        if not self.imagenes_procesadas or self.indice_actual >= len(self.imagenes_procesadas):
            return
        
        imagen_info = self.imagenes_procesadas[self.indice_actual]
        ruta_imagen = imagen_info['ruta']
        resultados = imagen_info['resultados']
        
        self.resultados_actuales = resultados
        self.ruta_imagen_actual = ruta_imagen
        
        imagen = cv2.imread(ruta_imagen)
        if imagen is not None:
            imagen_rgb = cv2.cvtColor(imagen, cv2.COLOR_BGR2RGB)
            h, w, ch = imagen_rgb.shape
            bytes_per_line = ch * w
            q_img = QImage(imagen_rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            pixmap = QPixmap.fromImage(q_img)
            self.image_viewer.set_image(pixmap)
            
            nombre_archivo = Path(ruta_imagen).name
            self.label_info_imagen.setText(f"📄 {nombre_archivo} ({w}×{h})")
            
            if resultados and resultados.get('exito', False):
                total_detecciones = len(resultados.get('detalles', []))
                self.label_total_detecciones.setText(f"🎯 {total_detecciones}")
                self.actualizar_tabla_clases(resultados)
                self.mostrar_detecciones_en_visor(resultados)
            else:
                self.label_total_detecciones.setText("🎯 0")
                self.label_cobertura.setText("📏 0.0%")
                self.label_confianza_prom.setText("📊 0.000")
                self.label_densidad.setText("📈 0.000000")
                self.tabla_clases.setRowCount(0)
        
        self.actualizar_estado_botones()
    
    def actualizar_tabla_clases(self, resultados):
        self.tabla_clases.setRowCount(0)
        if not resultados.get('exito', False) or not resultados.get('detalles'):
            return
        
        conteo_clases = {}
        for detalle in resultados['detalles']:
            clase = detalle['clase']
            conteo_clases[clase] = conteo_clases.get(clase, 0) + 1
        
        total = len(resultados['detalles'])
        row = 0
        for clase, cantidad in conteo_clases.items():
            porcentaje = (cantidad / total) * 100
            self.tabla_clases.insertRow(row)
            item_clase = QTableWidgetItem(clase)
            self.tabla_clases.setItem(row, 0, item_clase)
            item_cantidad = QTableWidgetItem(str(cantidad))
            item_cantidad.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla_clases.setItem(row, 1, item_cantidad)
            item_porcentaje = QTableWidgetItem(f"{porcentaje:.1f}%")
            item_porcentaje.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla_clases.setItem(row, 2, item_porcentaje)
            row += 1
    
    def mostrar_detecciones_en_visor(self, resultados):
        self.image_viewer.clear_detections()
        for detalle in resultados['detalles']:
            bbox = detalle.get('bbox', {})
            clase = detalle.get('clase', 'desconocida')
            confianza = detalle.get('confianza', 0.0)
            
            x1 = int(bbox.get('x1', 0))
            y1 = int(bbox.get('y1', 0))
            x2 = int(bbox.get('x2', 0))
            y2 = int(bbox.get('y2', 0))
            
            color = self.obtener_color_por_clase(clase)
            self.image_viewer.add_detection(
                (x1, y1, x2, y2),
                clase,
                confianza,
                color,
                True,
                True
            )
    
    def obtener_color_por_clase(self, clase):
        import hashlib
        hash_obj = hashlib.md5(clase.encode())
        hash_int = int(hash_obj.hexdigest(), 16)
        r = (hash_int & 0xFF) % 200 + 55
        g = ((hash_int >> 8) & 0xFF) % 200 + 55
        b = ((hash_int >> 16) & 0xFF) % 200 + 55
        return (r, g, b)


# ==== PANEL PRINCIPAL DE DETECCIÓN ==========================================

class PanelDeteccion(QWidget):
    """Panel principal para detección y conteo de microalgas."""
    
    deteccion_completada = pyqtSignal(dict)
    lote_completado = pyqtSignal(dict)
    
    def __init__(self, config):
        super().__init__()
        self.config = config
        self.detector = None
        self.imagen_original = None
        self.resultados = {}
        self.lista_imagenes = []
        self.indice_imagen_actual = 0
        self.resultados_lote = None
        self.imagenes_procesadas_lote = []
        
        self.mensaje_copiable = CopiableMessageBox()
        self.historial_errores = []
        self.dialogo_lote = None
        
        self.clases_dataset = {
            'names': ['Chlorella', 'Spirulina', 'Dunaliella', 'Haematococcus', 'Diatomea'],
            'nc': 5
        }
        self.colores_clases = self._generar_paleta_colores_desde_clases()
        
        self.inicializar_ui()
    
    def _generar_paleta_colores_desde_clases(self):
        colores = {}
        nombres_clases = self.clases_dataset.get('names', [])
        colores_predefinidos = {
            'chlorella': (0, 255, 0), 'Chlorella': (0, 255, 0),
            'spirulina': (0, 255, 255), 'Spirulina': (0, 255, 255),
            'dunaliella': (255, 165, 0), 'Dunaliella': (255, 165, 0),
            'haematococcus': (255, 0, 0), 'Haematococcus': (255, 0, 0),
            'diatomea': (255, 255, 0), 'Diatomea': (255, 255, 0),
            'microalga': (0, 255, 0), 'Microalga': (0, 255, 0)
        }
        for i, nombre in enumerate(nombres_clases):
            if nombre in colores_predefinidos:
                colores[nombre] = colores_predefinidos[nombre]
            else:
                import hashlib
                hash_obj = hashlib.md5(nombre.encode())
                hash_int = int(hash_obj.hexdigest(), 16)
                r = (hash_int & 0xFF) % 200 + 55
                g = ((hash_int >> 8) & 0xFF) % 200 + 55
                b = ((hash_int >> 16) & 0xFF) % 200 + 55
                colores[nombre] = (r, g, b)
        return colores
    
    def _cargar_clases_desde_data_yaml(self, ruta_dataset=None):
        rutas_posibles = []
        if ruta_dataset and Path(ruta_dataset).exists():
            rutas_posibles.append(Path(ruta_dataset) / "data.yaml")
        rutas_posibles.extend([
            self.config.directorio_datos / "procesados" / "data.yaml",
            self.config.directorio_datos / "crudos" / "data.yaml",
            self.config.directorio_datos / "data.yaml",
            Path("data.yaml")
        ])
        for ruta_yaml in rutas_posibles:
            if ruta_yaml.exists():
                try:
                    with open(ruta_yaml, 'r', encoding='utf-8') as f:
                        data = yaml.safe_load(f)
                    if data and 'names' in data:
                        nombres = data['names']
                        nc = data.get('nc', len(nombres))
                        self.clases_dataset = {
                            'names': nombres,
                            'nc': nc,
                            'path': str(ruta_yaml)
                        }
                        self.colores_clases = self._generar_paleta_colores_desde_clases()
                        print(f"✅ Clases cargadas desde {ruta_yaml}: {nombres}")
                        if hasattr(self, 'label_info_clases'):
                            self.label_info_clases.setText(
                                f"📋 Clases: {', '.join(nombres[:3])}{'...' if len(nombres) > 3 else ''}"
                            )
                        return True
                except Exception as e:
                    print(f"Error cargando {ruta_yaml}: {e}")
        print("⚠️ No se encontró data.yaml, usando clases por defecto")
        return False
    
    def inicializar_ui(self):
        """Inicializar la interfaz de usuario."""
        layout_principal = QVBoxLayout()
        layout_principal.setContentsMargins(10, 10, 10, 10)
        layout_principal.setSpacing(10)
        
        titulo = QLabel("🔬 Detección y Conteo de Microalgas")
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
        
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        
        # Panel izquierdo
        panel_izquierdo = QWidget()
        layout_izquierdo = QVBoxLayout()
        layout_izquierdo.setContentsMargins(5, 5, 5, 5)
        
        grupo_visualizacion = QGroupBox("🔍 Visualización")
        grupo_visualizacion.setStyleSheet(self._get_estilo_grupo())
        layout_visual = QVBoxLayout()
        
        self.image_viewer = EnhancedImageViewer()
        self.image_viewer.setMinimumSize(600, 500)
        self.image_viewer.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout_visual.addWidget(self.image_viewer)
        
        toolbar = QHBoxLayout()
        btn_zoom_in = QPushButton("🔍+")
        btn_zoom_in.clicked.connect(self.image_viewer.zoom_in)
        btn_zoom_in.setMaximumWidth(50)
        btn_zoom_out = QPushButton("🔍-")
        btn_zoom_out.clicked.connect(self.image_viewer.zoom_out)
        btn_zoom_out.setMaximumWidth(50)
        btn_zoom_reset = QPushButton("⟲")
        btn_zoom_reset.clicked.connect(self.image_viewer.reset_view)
        btn_zoom_reset.setMaximumWidth(50)
        toolbar.addWidget(btn_zoom_in)
        toolbar.addWidget(btn_zoom_out)
        toolbar.addWidget(btn_zoom_reset)
        toolbar.addStretch()
        layout_visual.addLayout(toolbar)
        
        info_frame = QFrame()
        info_frame.setFrameStyle(QFrame.Shape.Box | QFrame.Shadow.Raised)
        info_layout = QHBoxLayout()
        self.label_info_imagen = QLabel("📄 No hay imagen cargada")
        self.label_info_imagen.setStyleSheet("font-weight: bold; color: #2c3e50;")
        self.label_resolucion = QLabel("")
        self.label_resolucion.setStyleSheet("color: #7f8c8d; font-style: italic;")
        info_layout.addWidget(self.label_info_imagen)
        info_layout.addStretch()
        info_layout.addWidget(self.label_resolucion)
        info_frame.setLayout(info_layout)
        layout_visual.addWidget(info_frame)
        
        grupo_visualizacion.setLayout(layout_visual)
        layout_izquierdo.addWidget(grupo_visualizacion)
        panel_izquierdo.setLayout(layout_izquierdo)
        splitter.addWidget(panel_izquierdo)
        
        # Panel derecho
        panel_derecho = QWidget()
        layout_derecho = QVBoxLayout()
        layout_derecho.setContentsMargins(5, 5, 5, 5)
        layout_derecho.setSpacing(10)
        
        # Grupo Modelo
        grupo_modelo = QGroupBox("🤖 Selección de Modelo")
        grupo_modelo.setStyleSheet(self._get_estilo_grupo())
        layout_modelo = QVBoxLayout()
        combo_layout = QHBoxLayout()
        combo_layout.addWidget(QLabel("Modelo:"))
        self.combo_modelos = QComboBox()
        self.combo_modelos.setEditable(True)
        self.combo_modelos.setInsertPolicy(QComboBox.InsertPolicy.NoInsert)
        self.cargar_modelos_disponibles()
        combo_layout.addWidget(self.combo_modelos, 1)
        self.btn_cargar_modelo = QPushButton("📥 Cargar")
        self.btn_cargar_modelo.clicked.connect(self.cargar_modelo)
        self.btn_cargar_modelo.setStyleSheet(self._get_estilo_boton("#3498db"))
        self.btn_cargar_modelo.setMaximumWidth(80)
        combo_layout.addWidget(self.btn_cargar_modelo)
        self.btn_explorar_modelo = QPushButton("📂")
        self.btn_explorar_modelo.clicked.connect(self.explorar_modelo)
        self.btn_explorar_modelo.setMaximumWidth(40)
        combo_layout.addWidget(self.btn_explorar_modelo)
        layout_modelo.addLayout(combo_layout)
        
        self.label_info_modelo = QLabel("🔄 Modelo no cargado")
        self.label_info_modelo.setWordWrap(True)
        self.label_info_modelo.setStyleSheet("""
            QLabel {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 4px;
                padding: 8px;
                margin-top: 5px;
                color: #6c757d;
                font-size: 11px;
            }
        """)
        layout_modelo.addWidget(self.label_info_modelo)
        
        self.label_info_clases = QLabel("📋 Clases: No especificadas")
        self.label_info_clases.setWordWrap(True)
        self.label_info_clases.setStyleSheet("""
            QLabel {
                background-color: #e8f4fc;
                border: 1px solid #3498db;
                border-radius: 4px;
                padding: 8px;
                margin-top: 5px;
                color: #2c3e50;
                font-size: 11px;
                font-weight: bold;
            }
        """)
        layout_modelo.addWidget(self.label_info_clases)
        grupo_modelo.setLayout(layout_modelo)
        layout_derecho.addWidget(grupo_modelo)
        
        # Grupo Configuración
        grupo_config = QGroupBox("⚙️ Configuración de Detección")
        grupo_config.setStyleSheet(self._get_estilo_grupo())
        layout_config = QVBoxLayout()
        
        conf_frame = QFrame()
        conf_layout = QVBoxLayout()
        conf_label = QLabel("🔍 Umbral de Confianza")
        conf_label.setStyleSheet("font-weight: bold; color: #2c3e50; font-size: 12px;")
        conf_layout.addWidget(conf_label)
        slider_layout = QHBoxLayout()
        self.slider_conf = QSlider(Qt.Orientation.Horizontal)
        self.slider_conf.setRange(0, 100)
        self.slider_conf.setValue(25)
        self.slider_conf.valueChanged.connect(self.actualizar_umbral_confianza)
        self.label_conf_valor = QLabel("0.25")
        self.label_conf_valor.setMinimumWidth(40)
        self.label_conf_valor.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_conf_valor.setStyleSheet("""
            QLabel {
                background-color: #e8f4fc;
                border: 1px solid #3498db;
                border-radius: 10px;
                padding: 3px 8px;
                font-weight: bold;
            }
        """)
        slider_layout.addWidget(self.slider_conf)
        slider_layout.addWidget(self.label_conf_valor)
        conf_layout.addLayout(slider_layout)
        conf_frame.setLayout(conf_layout)
        layout_config.addWidget(conf_frame)
        
        vis_layout = QHBoxLayout()
        self.check_mostrar_bbox = QCheckBox("📦 BBox")
        self.check_mostrar_bbox.setChecked(True)
        self.check_mostrar_etiquetas = QCheckBox("🏷️ Etiquetas")
        self.check_mostrar_etiquetas.setChecked(True)
        self.check_mostrar_confianza = QCheckBox("📊 Confianza")
        self.check_mostrar_confianza.setChecked(True)
        vis_layout.addWidget(self.check_mostrar_bbox)
        vis_layout.addWidget(self.check_mostrar_etiquetas)
        vis_layout.addWidget(self.check_mostrar_confianza)
        vis_layout.addStretch()
        layout_config.addLayout(vis_layout)
        grupo_config.setLayout(layout_config)
        layout_derecho.addWidget(grupo_config)
        
        # Grupo Acciones
        grupo_acciones = QGroupBox("🚀 Acciones")
        grupo_acciones.setStyleSheet(self._get_estilo_grupo())
        layout_acciones = QVBoxLayout()
        
        carga_layout = QHBoxLayout()
        self.btn_cargar_imagen = QPushButton("📷 Imagen")
        self.btn_cargar_imagen.clicked.connect(self.cargar_imagen)
        self.btn_cargar_imagen.setStyleSheet(self._get_estilo_boton("#3498db"))
        self.btn_cargar_carpeta = QPushButton("📁 Carpeta")
        self.btn_cargar_carpeta.clicked.connect(self.cargar_carpeta)
        self.btn_cargar_carpeta.setStyleSheet(self._get_estilo_boton("#2ecc71"))
        carga_layout.addWidget(self.btn_cargar_imagen)
        carga_layout.addWidget(self.btn_cargar_carpeta)
        layout_acciones.addLayout(carga_layout)
        
        self.btn_cargar_config = QPushButton("📋 Cargar Configuración")
        self.btn_cargar_config.clicked.connect(self.cargar_configuracion_dataset)
        self.btn_cargar_config.setStyleSheet(self._get_estilo_boton("#9b59b6"))
        layout_acciones.addWidget(self.btn_cargar_config)
        
        deteccion_layout = QHBoxLayout()
        self.btn_detectar = QPushButton("🔍 Detectar")
        self.btn_detectar.clicked.connect(self.ejecutar_deteccion)
        self.btn_detectar.setEnabled(False)
        self.btn_detectar.setStyleSheet(self._get_estilo_boton("#9b59b6"))
        self.btn_detectar_lote = QPushButton("📦 Lote")
        self.btn_detectar_lote.clicked.connect(self.ejecutar_deteccion_lote)
        self.btn_detectar_lote.setEnabled(False)
        self.btn_detectar_lote.setStyleSheet(self._get_estilo_boton("#f39c12"))
        deteccion_layout.addWidget(self.btn_detectar)
        deteccion_layout.addWidget(self.btn_detectar_lote)
        layout_acciones.addLayout(deteccion_layout)
        
        export_layout = QHBoxLayout()
        self.btn_guardar_resultados = QPushButton("💾 Guardar")
        self.btn_guardar_resultados.clicked.connect(self.guardar_resultados)
        self.btn_guardar_resultados.setEnabled(False)
        self.btn_guardar_resultados.setStyleSheet(self._get_estilo_boton("#1abc9c"))
        self.btn_exportar_csv = QPushButton("📊 CSV")
        self.btn_exportar_csv.clicked.connect(self.exportar_csv)
        self.btn_exportar_csv.setEnabled(False)
        self.btn_exportar_csv.setStyleSheet(self._get_estilo_boton("#34495e"))
        export_layout.addWidget(self.btn_guardar_resultados)
        export_layout.addWidget(self.btn_exportar_csv)
        layout_acciones.addLayout(export_layout)
        grupo_acciones.setLayout(layout_acciones)
        layout_derecho.addWidget(grupo_acciones)
        
        # Grupo Resultados
        grupo_resultados = QGroupBox("📊 Resultados de Conteo")
        grupo_resultados.setStyleSheet(self._get_estilo_grupo())
        layout_resultados = QVBoxLayout()
        
        self.tabla_resultados = QTableWidget()
        self.tabla_resultados.setColumnCount(7)
        self.tabla_resultados.setHorizontalHeaderLabels([
            "Clase", "Cantidad", "%", "Conf. Prom", "Área Prom", "Color", "Acción"
        ])
        header = self.tabla_resultados.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for i in range(1, 7):
            header.setSectionResizeMode(i, QHeaderView.ResizeMode.ResizeToContents)
        self.tabla_resultados.setAlternatingRowColors(True)
        self.tabla_resultados.setMinimumHeight(200)
        self.tabla_resultados.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout_resultados.addWidget(self.tabla_resultados)
        
        stats_frame = QFrame()
        stats_frame.setFrameStyle(QFrame.Shape.Box | QFrame.Shadow.Sunken)
        stats_frame.setStyleSheet("""
            QFrame {
                background-color: #e8f4fc;
                border: 2px solid #3498db;
                border-radius: 6px;
                padding: 8px;
                margin-top: 5px;
            }
        """)
        stats_layout = QHBoxLayout()
        self.label_contadores = QLabel("🎯 Células: 0")
        self.label_contadores.setStyleSheet("font-weight: bold; font-size: 12px; color: #2c3e50;")
        self.label_estadisticas = QLabel("📊 Cobertura: 0.0% | Confianza: 0.000")
        self.label_estadisticas.setStyleSheet("font-size: 11px; color: #7f8c8d;")
        stats_layout.addWidget(self.label_contadores)
        stats_layout.addStretch()
        stats_layout.addWidget(self.label_estadisticas)
        stats_frame.setLayout(stats_layout)
        layout_resultados.addWidget(stats_frame)
        
        nav_frame = QFrame()
        nav_frame.setFrameStyle(QFrame.Shape.Box | QFrame.Shadow.Raised)
        nav_layout = QHBoxLayout()
        self.btn_anterior = QPushButton("◀ Anterior")
        self.btn_anterior.clicked.connect(self.imagen_anterior)
        self.btn_anterior.setVisible(False)
        self.btn_anterior.setEnabled(False)
        self.label_navegacion = QLabel("")
        self.label_navegacion.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.label_navegacion.setStyleSheet("font-weight: bold; font-size: 13px;")
        self.btn_siguiente = QPushButton("Siguiente ▶")
        self.btn_siguiente.clicked.connect(self.imagen_siguiente)
        self.btn_siguiente.setVisible(False)
        self.btn_siguiente.setEnabled(False)
        nav_layout.addWidget(self.btn_anterior)
        nav_layout.addStretch()
        nav_layout.addWidget(self.label_navegacion)
        nav_layout.addStretch()
        nav_layout.addWidget(self.btn_siguiente)
        nav_frame.setLayout(nav_layout)
        layout_resultados.addWidget(nav_frame)
        
        grupo_resultados.setLayout(layout_resultados)
        layout_derecho.addWidget(grupo_resultados)
        
        panel_derecho.setLayout(layout_derecho)
        splitter.addWidget(panel_derecho)
        
        splitter.setSizes([700, 400])
        layout_principal.addWidget(splitter)
        self.setLayout(layout_principal)
        
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.customContextMenuRequested.connect(self.mostrar_menu_contextual)
        self.image_viewer.image_clicked.connect(self.on_image_clicked)
        
        self._cargar_clases_desde_data_yaml()
    
    def _get_estilo_grupo(self):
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
        return f"""
            QPushButton {{
                background-color: {color};
                color: white;
                font-weight: bold;
                padding: 8px;
                border-radius: 5px;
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
        if hex_color.startswith('#'):
            hex_color = hex_color[1:]
        r = max(0, int(hex_color[0:2], 16) - 30)
        g = max(0, int(hex_color[2:4], 16) - 30)
        b = max(0, int(hex_color[4:6], 16) - 30)
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def cargar_configuracion_dataset(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo de configuración",
            str(self.config.directorio_datos),
            "Archivos YAML (*.yaml *.yml);;Todos los archivos (*)"
        )
        if ruta:
            if self._cargar_clases_desde_data_yaml(Path(ruta).parent):
                self.mostrar_mensaje_exito(
                    "Configuración cargada",
                    f"Clases cargadas desde:\n{ruta}\n\n{', '.join(self.clases_dataset['names'])}"
                )
            else:
                self.mostrar_mensaje_error(
                    "Error",
                    "No se pudo cargar la configuración. Verifique el formato del archivo."
                )
    
    # Métodos para manejo de mensajes
    def mostrar_menu_contextual(self, pos):
        menu = QMenu(self)
        if self.historial_errores:
            copy_action = QAction("📋 Copiar último error", self)
            copy_action.triggered.connect(self.copiar_ultimo_error)
            menu.addAction(copy_action)
            copy_all_action = QAction("📋 Copiar todos los errores", self)
            copy_all_action.triggered.connect(self.copiar_todos_errores)
            menu.addAction(copy_all_action)
            menu.addSeparator()
        export_errors_action = QAction("💾 Exportar errores a archivo", self)
        export_errors_action.triggered.connect(self.exportar_errores)
        menu.addAction(export_errors_action)
        menu.exec(self.mapToGlobal(pos))
    
    def registrar_error(self, titulo, mensaje):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.historial_errores.append({
            'timestamp': timestamp,
            'titulo': titulo,
            'mensaje': mensaje
        })
        if len(self.historial_errores) > 50:
            self.historial_errores.pop(0)
    
    def copiar_ultimo_error(self):
        if self.historial_errores:
            error = self.historial_errores[-1]
            texto = f"{error['titulo']}\n\n{error['mensaje']}\n\n[{error['timestamp']}]"
            QApplication.clipboard().setText(texto)
            self.mostrar_mensaje_info("Copiado", "Último error copiado al portapapeles")
    
    def copiar_todos_errores(self):
        if not self.historial_errores:
            self.mostrar_mensaje_info("Sin errores", "No hay errores registrados")
            return
        texto = "=== HISTORIAL DE ERRORES ===\n\n"
        for error in self.historial_errores:
            texto += f"[{error['timestamp']}] {error['titulo']}\n{error['mensaje']}\n" + "-" * 50 + "\n"
        QApplication.clipboard().setText(texto)
        self.mostrar_mensaje_info("Copiado", f"{len(self.historial_errores)} errores copiados")
    
    def exportar_errores(self):
        if not self.historial_errores:
            self.mostrar_mensaje_info("Sin errores", "No hay errores para exportar")
            return
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar errores",
            str(self.config.directorio_resultados / "errores.txt"),
            "Archivos de texto (*.txt);;Todos los archivos (*)"
        )
        if ruta:
            try:
                with open(ruta, 'w', encoding='utf-8') as f:
                    f.write("=== HISTORIAL DE ERRORES - MicroAlgas Detector ===\n\n")
                    for error in self.historial_errores:
                        f.write(f"[{error['timestamp']}] {error['titulo']}\n{error['mensaje']}\n" + "-" * 60 + "\n")
                self.mostrar_mensaje_info("Exportado", f"Errores exportados a:\n{ruta}")
            except Exception as e:
                self.mostrar_mensaje_error("Error al exportar", f"No se pudo exportar errores: {str(e)}")
    
    def mostrar_mensaje_error(self, titulo, mensaje):
        self.registrar_error(titulo, mensaje)
        msg = CopiableMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Critical)
        msg.setWindowTitle(f"❌ {titulo}")
        msg.setText(mensaje)
        msg.exec()
    
    def mostrar_mensaje_info(self, titulo, mensaje):
        msg = CopiableMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle(f"ℹ️ {titulo}")
        msg.setText(mensaje)
        msg.exec()
    
    def mostrar_mensaje_exito(self, titulo, mensaje):
        msg = CopiableMessageBox(self)
        msg.setIcon(QMessageBox.Icon.Information)
        msg.setWindowTitle(f"✅ {titulo}")
        msg.setText(mensaje)
        msg.setStandardButtons(QMessageBox.StandardButton.Ok)
        msg.exec()
    
    # Métodos de carga de modelos
    def cargar_modelos_disponibles(self):
        self.combo_modelos.clear()
        self.combo_modelos.addItem("-- Seleccionar modelo --", "")
        rutas = self.config.obtener_rutas_modelos()
        if rutas['monoclonales']:
            self.combo_modelos.addItem("--- Monoclonales ---", "")
            for modelo in rutas['monoclonales']:
                nombre = f"🧬 {modelo.stem}"
                if modelo.name == "mejor.pt":
                    nombre = f"🏆 {modelo.stem}"
                self.combo_modelos.addItem(nombre, str(modelo))
        if rutas['policlonales']:
            self.combo_modelos.addItem("--- Policlonales ---", "")
            for modelo in rutas['policlonales']:
                nombre = f"🔬 {modelo.stem}"
                if modelo.name == "mejor.pt":
                    nombre = f"🏆 {modelo.stem}"
                self.combo_modelos.addItem(nombre, str(modelo))
        if rutas['preentrenados']:
            self.combo_modelos.addItem("--- Preentrenados ---", "")
            for modelo in rutas['preentrenados']:
                self.combo_modelos.addItem(f"📦 {modelo.stem}", str(modelo))
        self.combo_modelos.addItem("📂 Explorar archivo...", "explorar")
    
    def cargar_modelo(self):
        modelo_path = self.combo_modelos.currentData()
        if modelo_path == "explorar":
            self.explorar_modelo()
            return
        if not modelo_path:
            self.mostrar_mensaje_error("Selección requerida", 
                                      "Por favor seleccione un modelo de la lista")
            return
        try:
            path_obj = Path(modelo_path)
            if not path_obj.exists():
                self.mostrar_mensaje_error("Archivo no encontrado",
                                          f"El archivo no existe:\n{modelo_path}")
                return
            self.detector = DetectorMicroAlgas(
                modelo_path=modelo_path,
                conf_thres=self.slider_conf.value() / 100.0,
                iou_thres=0.45,
                imgsz=640
            )
            info = self.detector.obtener_informacion()
            self.label_info_modelo.setText(
                f"✅ <b>Modelo cargado:</b> {path_obj.stem}\n"
                f"📊 <b>Clases:</b> {info.get('num_clases', 'Desconocido')}\n"
                f"🔬 <b>Tipo:</b> {info.get('tipo_cultivo', 'Desconocido')}\n"
                f"📁 <b>Ruta:</b> {path_obj.parent.name}/{path_obj.name}"
            )
            self.btn_detectar.setEnabled(True)
            self.btn_detectar_lote.setEnabled(True)
            self.mostrar_mensaje_exito("Modelo cargado",
                                     f"Modelo '{path_obj.stem}' cargado exitosamente")
        except Exception as e:
            error_msg = f"No se pudo cargar el modelo:\n\n{str(e)}\n\n"
            error_msg += "Asegúrate de que:\n"
            error_msg += "1. El archivo .pt es válido\n"
            error_msg += "2. El modelo es compatible con YOLO\n"
            error_msg += "3. Tienes las dependencias instaladas"
            self.mostrar_mensaje_error("Error al cargar modelo", error_msg)
    
    def explorar_modelo(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar archivo de modelo",
            str(self.config.directorio_modelos),
            "Archivos de modelo (*.pt *.pth);;Todos los archivos (*)"
        )
        if ruta:
            path_obj = Path(ruta)
            item_text = f"📂 Personalizado - {path_obj.stem}"
            encontrado = False
            for i in range(self.combo_modelos.count()):
                if self.combo_modelos.itemData(i) == ruta:
                    encontrado = True
                    self.combo_modelos.setCurrentIndex(i)
                    break
            if not encontrado:
                self.combo_modelos.insertItem(1, item_text, ruta)
                self.combo_modelos.setCurrentIndex(1)
            self.cargar_modelo()
    
    # Métodos de carga de imágenes
    def cargar_imagen(self):
        ruta, _ = QFileDialog.getOpenFileName(
            self,
            "Seleccionar imagen",
            str(self.config.directorio_datos / "crudos" / "images"),
            "Imágenes (*.jpg *.jpeg *.png *.bmp *.tiff);;Todos los archivos (*)"
        )
        if ruta:
            self.lista_imagenes = [ruta]
            self.indice_imagen_actual = 0
            self.procesar_imagen(ruta)
            self.actualizar_navegacion()
    
    def cargar_carpeta(self):
        carpeta = QFileDialog.getExistingDirectory(
            self,
            "Seleccionar carpeta de imágenes",
            str(self.config.directorio_datos / "crudos" / "images")
        )
        if carpeta:
            self._cargar_clases_desde_data_yaml(Path(carpeta))
            self.cargar_imagenes_de_carpeta(Path(carpeta))
    
    def cargar_imagenes_de_carpeta(self, carpeta_path):
        extensiones = ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.JPG', '.JPEG', '.PNG', '.BMP', '.TIFF']
        self.lista_imagenes = []
        for ext in extensiones:
            archivos = list(carpeta_path.rglob(f'*{ext}'))
            self.lista_imagenes.extend(archivos)
        self.lista_imagenes = list(set(self.lista_imagenes))
        self.lista_imagenes.sort(key=lambda x: x.name.lower())
        self.lista_imagenes = [str(img) for img in self.lista_imagenes]
        if not self.lista_imagenes:
            self.mostrar_mensaje_error("Carpeta vacía",
                                      "No se encontraron imágenes en la carpeta seleccionada")
            return
        self.indice_imagen_actual = 0
        self.procesar_imagen(self.lista_imagenes[0])
        self.actualizar_navegacion()
        self.mostrar_mensaje_exito("Carpeta cargada",
                                 f"Se cargaron {len(self.lista_imagenes)} imágenes")
    
    def procesar_imagen(self, ruta_imagen):
        try:
            self.imagen_original = cv2.imread(ruta_imagen)
            self.ruta_imagen_actual = ruta_imagen
            if self.imagen_original is None:
                raise ValueError("No se pudo cargar la imagen")
            imagen_rgb = cv2.cvtColor(self.imagen_original, cv2.COLOR_BGR2RGB)
            h, w, ch = imagen_rgb.shape
            bytes_per_line = ch * w
            q_img = QImage(imagen_rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
            pixmap = QPixmap.fromImage(q_img)
            self.image_viewer.set_image(pixmap)
            self.image_viewer.clear_detections()
            nombre_archivo = Path(ruta_imagen).name
            self.label_info_imagen.setText(f"📄 {nombre_archivo}")
            self.label_resolucion.setText(f"{w} × {h} px")
            self.imagen_info = {'ancho': w, 'alto': h, 'nombre': nombre_archivo}
            if self.detector:
                self.btn_detectar.setEnabled(True)
            self.resultados = {}
            self.btn_guardar_resultados.setEnabled(False)
            self.btn_exportar_csv.setEnabled(False)
            self.tabla_resultados.setRowCount(0)
            self.label_contadores.setText("🎯 Células: 0")
            self.label_estadisticas.setText("📊 Cobertura: 0.0% | Confianza: 0.000")
        except Exception as e:
            self.mostrar_mensaje_error("Error al procesar imagen", str(e))
    
    def ejecutar_deteccion(self):
        if self.imagen_original is None:
            self.mostrar_mensaje_error("Imagen requerida", "Cargue una imagen primero")
            return
        if self.detector is None:
            self.mostrar_mensaje_error("Modelo requerido", "Cargue un modelo primero")
            return
        try:
            self.detector.conf_thres = self.slider_conf.value() / 100.0
            h, w = self.imagen_original.shape[:2]
            resultados = self.detector.detectar(self.imagen_original)
            resultados['imagen_info'] = {
                'ancho': w,
                'alto': h,
                'nombre': self.label_info_imagen.text().replace('📄 ', '')
            }
            if 'detalles' in resultados:
                for detalle in resultados['detalles']:
                    if 'clase_id' in detalle and self.clases_dataset['names']:
                        idx = detalle['clase_id']
                        if 0 <= idx < len(self.clases_dataset['names']):
                            detalle['clase'] = self.clases_dataset['names'][idx]
            resultados['total_detecciones'] = len(resultados.get('detalles', []))
            self.resultados = resultados
            self.image_viewer.clear_detections()
            self.dibujar_detecciones_en_visor(resultados)
            self.actualizar_estadisticas(resultados)
            self.actualizar_tabla_resultados(resultados)
            self.btn_guardar_resultados.setEnabled(True)
            self.btn_exportar_csv.setEnabled(True)
            self.deteccion_completada.emit(resultados)
            self.mostrar_mensaje_exito("Detección completada",
                                     f"Se detectaron {len(resultados.get('detalles', []))} células")
        except Exception as e:
            self.mostrar_mensaje_error("Error en detección", str(e))
            traceback.print_exc()
    
    def dibujar_detecciones_en_visor(self, resultados):
        if not resultados.get('exito', True) or not resultados.get('detalles'):
            return
        for detalle in resultados['detalles']:
            bbox = detalle.get('bbox', {})
            clase = detalle.get('clase', 'desconocida')
            confianza = detalle.get('confianza', 0.0)
            x1 = int(bbox.get('x1', 0))
            y1 = int(bbox.get('y1', 0))
            x2 = int(bbox.get('x2', 0))
            y2 = int(bbox.get('y2', 0))
            color = self.colores_clases.get(clase, (128, 128, 128))
            self.image_viewer.add_detection(
                (x1, y1, x2, y2),
                clase,
                confianza,
                color,
                self.check_mostrar_etiquetas.isChecked(),
                self.check_mostrar_confianza.isChecked()
            )
    
    def actualizar_estadisticas(self, resultados):
        total = len(resultados.get('detalles', []))
        self.label_contadores.setText(f"🎯 Células: {total}")
    
    def actualizar_tabla_resultados(self, resultados):
        self.tabla_resultados.setRowCount(0)
        if not resultados.get('detalles'):
            return
        conteo_clases = {}
        for detalle in resultados['detalles']:
            clase = detalle['clase']
            conteo_clases[clase] = conteo_clases.get(clase, 0) + 1
        total = len(resultados['detalles'])
        row = 0
        for clase, cantidad in conteo_clases.items():
            porcentaje = (cantidad / total) * 100
            self.tabla_resultados.insertRow(row)
            item_clase = QTableWidgetItem(clase)
            self.tabla_resultados.setItem(row, 0, item_clase)
            item_cantidad = QTableWidgetItem(str(cantidad))
            item_cantidad.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla_resultados.setItem(row, 1, item_cantidad)
            item_porcentaje = QTableWidgetItem(f"{porcentaje:.1f}%")
            item_porcentaje.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla_resultados.setItem(row, 2, item_porcentaje)
            item_conf = QTableWidgetItem("0.000")
            item_conf.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla_resultados.setItem(row, 3, item_conf)
            item_area = QTableWidgetItem("0.0")
            item_area.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.tabla_resultados.setItem(row, 4, item_area)
            color = self.colores_clases.get(clase, (128, 128, 128))
            color_widget = QLabel()
            color_widget.setStyleSheet(f"background-color: rgb{color}; border: 1px solid black;")
            color_widget.setMinimumSize(20, 20)
            color_widget.setMaximumSize(20, 20)
            self.tabla_resultados.setCellWidget(row, 5, color_widget)
            btn_aislar = QPushButton("👁️")
            btn_aislar.setToolTip(f"Mostrar solo {clase}")
            btn_aislar.setMaximumSize(30, 30)
            btn_aislar.clicked.connect(lambda checked, c=clase: self.aislar_clase(c))
            self.tabla_resultados.setCellWidget(row, 6, btn_aislar)
            row += 1
        self.tabla_resultados.insertRow(row)
        item_total = QTableWidgetItem("TOTAL")
        item_total.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.tabla_resultados.setItem(row, 0, item_total)
        item_total_cant = QTableWidgetItem(str(total))
        item_total_cant.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
        item_total_cant.setFont(QFont("Arial", 10, QFont.Weight.Bold))
        self.tabla_resultados.setItem(row, 1, item_total_cant)
    
    def aislar_clase(self, clase):
        if not self.resultados or not self.resultados.get('detalles'):
            return
        self.image_viewer.clear_detections()
        for detalle in self.resultados['detalles']:
            if detalle['clase'] == clase:
                bbox = detalle.get('bbox', {})
                confianza = detalle.get('confianza', 0.0)
                x1 = int(bbox.get('x1', 0))
                y1 = int(bbox.get('y1', 0))
                x2 = int(bbox.get('x2', 0))
                y2 = int(bbox.get('y2', 0))
                color = self.colores_clases.get(clase, (128, 128, 128))
                self.image_viewer.add_detection(
                    (x1, y1, x2, y2),
                    clase,
                    confianza,
                    color,
                    self.check_mostrar_etiquetas.isChecked(),
                    self.check_mostrar_confianza.isChecked()
                )
    
    # Métodos de detección por lote
    def ejecutar_deteccion_lote(self):
        if not self.lista_imagenes:
            self.mostrar_mensaje_error("Imágenes requeridas",
                                      "Cargue una carpeta de imágenes primero")
            return
        if self.detector is None:
            self.mostrar_mensaje_error("Modelo requerido", "Cargue un modelo primero")
            return
        self.imagenes_procesadas_lote = []
        self.dialogo_lote = DialogoVisualizacionLote(self)
        self.dialogo_lote.siguiente_imagen.connect(self.on_siguiente_imagen_lote)
        self.dialogo_lote.anterior_imagen.connect(self.on_anterior_imagen_lote)
        self.dialogo_lote.ir_a_imagen.connect(self.on_ir_a_imagen_lote)
        self.dialogo_lote.pausar_reanudar.connect(self.on_pausar_reanudar_lote)
        self.dialogo_lote.detener_procesamiento.connect(self.on_detener_procesamiento_lote)
        self.dialogo_lote.mostrar_resultado_actual.connect(self.mostrar_resultado_en_principal)
        self.dialogo_lote.ver_estadisticas_lote.connect(self.ver_estadisticas_lote)
        self.dialogo_lote.finished.connect(self.on_dialogo_lote_cerrado)
        self.hilo_deteccion = HiloDeteccionLote(
            self.detector, 
            self.lista_imagenes,
            self.ruta_imagen_actual if hasattr(self, 'ruta_imagen_actual') else ""
        )
        self.hilo_deteccion.progreso.connect(self.actualizar_progreso_lote)
        self.hilo_deteccion.imagen_procesada.connect(self.mostrar_imagen_procesada_lote)
        self.hilo_deteccion.completado.connect(self.deteccion_lote_completada)
        self.hilo_deteccion.start()
        self.dialogo_lote.show()
    
    def on_siguiente_imagen_lote(self):
        if self.hilo_deteccion:
            self.hilo_deteccion.siguiente_imagen()
    
    def on_anterior_imagen_lote(self):
        pass
    
    def on_ir_a_imagen_lote(self, indice):
        pass
    
    def on_pausar_reanudar_lote(self, pausar):
        if self.hilo_deteccion:
            self.hilo_deteccion.pausar(pausar)
    
    def on_detener_procesamiento_lote(self):
        if self.hilo_deteccion:
            self.hilo_deteccion.stop()
    
    def on_dialogo_lote_cerrado(self, result):
        if self.hilo_deteccion and self.hilo_deteccion.isRunning():
            self.hilo_deteccion.stop()
            self.hilo_deteccion.wait()
    
    def mostrar_imagen_procesada_lote(self, ruta_imagen, resultados, imagen_idx, total_imagenes, es_final):
        if self.dialogo_lote and self.dialogo_lote.isVisible():
            if 'detalles' in resultados and self.clases_dataset['names']:
                for detalle in resultados['detalles']:
                    if 'clase_id' in detalle:
                        idx = detalle['clase_id']
                        if 0 <= idx < len(self.clases_dataset['names']):
                            detalle['clase'] = self.clases_dataset['names'][idx]
            self.dialogo_lote.mostrar_imagen(ruta_imagen, resultados, imagen_idx, total_imagenes, es_final)
            self.imagenes_procesadas_lote.append({
                'ruta': ruta_imagen,
                'resultados': resultados,
                'indice': imagen_idx
            })
    
    def mostrar_resultado_en_principal(self, resultados, ruta_imagen):
        if resultados:
            self.resultados = resultados
            self.ruta_imagen_actual = ruta_imagen
            self.actualizar_panel_principal_con_resultados(resultados)
            self.procesar_imagen(ruta_imagen)
    
    def ver_estadisticas_lote(self, datos_lote, imagenes_procesadas):
        if datos_lote:
            self.resultados_lote = datos_lote
            self.lote_completado.emit(datos_lote)
            self.mostrar_mensaje_exito("Estadísticas del lote", 
                                     f"Se han cargado {len(imagenes_procesadas)} imágenes en el panel de estadísticas.\n"
                                     f"Vaya a la pestaña 'Estadísticas' para ver los detalles del lote.")
    
    def actualizar_panel_principal_con_resultados(self, resultados):
        total = len(resultados.get('detalles', []))
        self.label_contadores.setText(f"🎯 Células: {total}")
        self.actualizar_tabla_resultados(resultados)
        self.btn_guardar_resultados.setEnabled(True)
        self.btn_exportar_csv.setEnabled(True)
    
    def actualizar_progreso_lote(self, valor, mensaje, imagen_actual):
        pass
    
    def deteccion_lote_completada(self, resultados_totales):
        self.resultados_lote = resultados_totales
        self.guardar_resultados_lote(resultados_totales)
        if self.dialogo_lote and self.dialogo_lote.isVisible():
            pass
        else:
            if resultados_totales['exito']:
                self.mostrar_mensaje_exito(
                    "Detección por lotes completada",
                    f"✅ Procesadas: {resultados_totales['imagenes_procesadas']}/{resultados_totales['total_imagenes']} imágenes\n"
                    f"📊 Total detecciones: {resultados_totales['total_detecciones']}\n"
                    f"📁 Resultados guardados en la carpeta de lotes"
                )
            else:
                self.mostrar_mensaje_error(
                    "Detección por lotes con errores",
                    f"⚠️ Completadas: {resultados_totales['imagenes_procesadas']} imágenes\n"
                    f"❌ Errores: {len(resultados_totales['errores'])}\n\n"
                    f"Los errores se han guardado en el archivo de resultados."
                )
        datos_lote_formateados = {
            'exito': resultados_totales.get('exito', False),
            'total_imagenes': resultados_totales.get('total_imagenes', 0),
            'imagenes_procesadas': resultados_totales.get('resultados_por_imagen', []),
            'total_detecciones': resultados_totales.get('total_detecciones', 0),
            'errores': resultados_totales.get('errores', [])
        }
        self.lote_completado.emit(datos_lote_formateados)
    
    def guardar_resultados_lote(self, resultados_totales):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        lotes_dir = self.config.directorio_resultados / "lotes"
        lotes_dir.mkdir(parents=True, exist_ok=True)
        ruta_json = lotes_dir / f"lote_{timestamp}.json"
        try:
            with open(ruta_json, 'w', encoding='utf-8') as f:
                json.dump(resultados_totales, f, indent=2, default=str, ensure_ascii=False)
            ruta_csv = lotes_dir / f"resumen_{timestamp}.csv"
            with open(ruta_csv, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow(['Imagen', 'Detecciones', 'Clases', 'Confianza Promedio', 'Área Promedio', 'Cobertura', 'Densidad'])
                for img_result in resultados_totales['resultados_por_imagen']:
                    resultados = img_result['resultados']
                    if resultados.get('exito', True) and resultados.get('detalles'):
                        clases = set()
                        confianzas = []
                        areas = []
                        for det in resultados['detalles']:
                            clases.add(det['clase'])
                            confianzas.append(det['confianza'])
                            areas.append(det.get('bbox', {}).get('area', 0))
                        conf_promedio = sum(confianzas) / len(confianzas) if confianzas else 0
                        area_promedio = sum(areas) / len(areas) if areas else 0
                        writer.writerow([
                            Path(img_result['ruta']).name,
                            img_result['detecciones'],
                            ','.join(clases),
                            f"{conf_promedio:.3f}",
                            f"{area_promedio:.1f}",
                            "0.0",
                            "0.0"
                        ])
                    else:
                        writer.writerow([
                            Path(img_result['ruta']).name,
                            0,
                            'ERROR' if not resultados.get('exito', True) else 'SIN_DETECCIONES',
                            0,
                            0,
                            0,
                            0
                        ])
        except Exception as e:
            self.mostrar_mensaje_error("Error guardando resultados", f"No se pudieron guardar los resultados: {str(e)}")
    
    # Métodos de exportación
    def guardar_resultados(self):
        if not self.resultados:
            self.mostrar_mensaje_error("Sin resultados", "No hay resultados para guardar")
            return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        nombre_base = Path(self.ruta_imagen_actual).stem if hasattr(self, 'ruta_imagen_actual') else "deteccion"
        detecciones_dir = self.config.directorio_resultados / "detecciones"
        imagenes_dir = detecciones_dir / "imagenes"
        imagenes_dir.mkdir(parents=True, exist_ok=True)
        ruta_imagen = imagenes_dir / f"{nombre_base}_{timestamp}.jpg"
        ruta_json = detecciones_dir / f"{nombre_base}_{timestamp}.json"
        try:
            if self.detector:
                imagen_con_detecciones = self.detector.dibujar_detecciones(
                    self.imagen_original.copy(),
                    self.resultados,
                    mostrar_bbox=True,
                    mostrar_etiquetas=True,
                    mostrar_confianza=True
                )
                cv2.imwrite(str(ruta_imagen), imagen_con_detecciones)
            with open(ruta_json, 'w', encoding='utf-8') as f:
                json.dump(self.resultados, f, indent=2, default=str, ensure_ascii=False)
            self.mostrar_mensaje_exito(
                "Resultados guardados",
                f"✅ Imagen: {ruta_imagen.name}\n"
                f"📁 JSON: {ruta_json.name}"
            )
        except Exception as e:
            self.mostrar_mensaje_error("Error al guardar resultados", str(e))
    
    def exportar_csv(self):
        if not self.resultados:
            self.mostrar_mensaje_error("Sin resultados", "No hay resultados para exportar")
            return
        ruta, _ = QFileDialog.getSaveFileName(
            self,
            "Exportar resultados CSV",
            str(self.config.directorio_resultados / "exportaciones" / "csv"),
            "CSV Files (*.csv);;Todos los archivos (*)"
        )
        if ruta:
            try:
                with open(ruta, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['Clase', 'Confianza', 'X1', 'Y1', 'X2', 'Y2', 
                                    'Area', 'Ancho', 'Alto', 'Centro_X', 'Centro_Y'])
                    for detalle in self.resultados.get('detalles', []):
                        bbox = detalle.get('bbox', {})
                        ancho = bbox.get('x2', 0) - bbox.get('x1', 0)
                        alto = bbox.get('y2', 0) - bbox.get('y1', 0)
                        writer.writerow([
                            detalle['clase'],
                            f"{detalle['confianza']:.4f}",
                            bbox.get('x1', 0),
                            bbox.get('y1', 0),
                            bbox.get('x2', 0),
                            bbox.get('y2', 0),
                            detalle.get('bbox', {}).get('area', 0),
                            ancho,
                            alto,
                            bbox.get('centro_x', 0),
                            bbox.get('centro_y', 0)
                        ])
                self.mostrar_mensaje_exito("CSV exportado", f"Resultados exportados a:\n{ruta}")
            except Exception as e:
                self.mostrar_mensaje_error("Error al exportar CSV", str(e))
    
    # Métodos de navegación
    def imagen_anterior(self):
        if self.lista_imagenes and self.indice_imagen_actual > 0:
            self.indice_imagen_actual -= 1
            self.procesar_imagen(self.lista_imagenes[self.indice_imagen_actual])
            self.actualizar_navegacion()
    
    def imagen_siguiente(self):
        if self.lista_imagenes and self.indice_imagen_actual < len(self.lista_imagenes) - 1:
            self.indice_imagen_actual += 1
            self.procesar_imagen(self.lista_imagenes[self.indice_imagen_actual])
            self.actualizar_navegacion()
    
    def actualizar_navegacion(self):
        tiene_multiple = len(self.lista_imagenes) > 1
        self.btn_anterior.setVisible(tiene_multiple)
        self.btn_siguiente.setVisible(tiene_multiple)
        if tiene_multiple:
            total = len(self.lista_imagenes)
            actual = self.indice_imagen_actual + 1
            self.label_navegacion.setText(f"📄 {actual} de {total}")
            self.btn_anterior.setEnabled(self.indice_imagen_actual > 0)
            self.btn_siguiente.setEnabled(self.indice_imagen_actual < total - 1)
        else:
            self.label_navegacion.setText("")
    
    # Métodos auxiliares
    def actualizar_umbral_confianza(self, valor):
        self.label_conf_valor.setText(f"{valor/100:.2f}")
        if self.detector:
            self.detector.conf_thres = valor / 100.0
    
    def on_image_clicked(self, x_norm, y_norm):
        if self.imagen_original is not None:
            h, w = self.imagen_original.shape[:2]
            x = int(x_norm * w)
            y = int(y_norm * h)
            if self.resultados and self.resultados.get('detalles'):
                for detalle in self.resultados['detalles']:
                    bbox = detalle.get('bbox', {})
                    x1, y1 = bbox.get('x1', 0), bbox.get('y1', 0)
                    x2, y2 = bbox.get('x2', 0), bbox.get('y2', 0)
                    if x1 <= x <= x2 and y1 <= y <= y2:
                        info = (
                            f"📍 Clic en detección:\n"
                            f"• Clase: {detalle['clase']}\n"
                            f"• Confianza: {detalle['confianza']:.3f}\n"
                            f"• Área: {bbox.get('area', 0):.1f} px²\n"
                            f"• Posición: ({x}, {y})"
                        )
                        self.mostrar_mensaje_info("Información de detección", info)
                        return
    
    def capturar_camara(self):
        self.mostrar_mensaje_info("Funcionalidad en desarrollo",
                                 "La captura desde cámara estará disponible en la próxima versión.")


# Exportar la clase principal - SOLO UNA VEZ
__all__ = ['PanelDeteccion']