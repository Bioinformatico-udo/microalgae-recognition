"""
Panel de anotación manual para microalgas.
Permite cargar imágenes, dibujar bounding boxes y etiquetar microalgas.
Usa formato YOLO: coordenadas de centro (x_center, y_center, width, height) normalizadas.
Permite edición con 8 puntos de control.
"""

import logging
import random
import shutil
import copy
import math
from pathlib import Path

import cv2
import numpy as np
import yaml
from PyQt6.QtCore import Qt, QRectF, QPointF, pyqtSignal, QTimer, QLineF
from PyQt6.QtGui import QPixmap, QImage, QPainter, QPen, QColor, QFont, QBrush, QAction, QIcon, QCursor
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QListWidget, QListWidgetItem, QComboBox,
    QSpinBox, QDoubleSpinBox, QGroupBox, QGridLayout,
    QMessageBox, QSlider, QCheckBox, QSplitter, QScrollArea,
    QProgressBar, QApplication, QMenu, QInputDialog, QDialog,
    QFrame
)

# Imports absolutos
from app.logica.datos.gestor_anotaciones import GestorAnotaciones
from app.logica.datos.cargador_dataset import CargadorDataset
from app.utilidades.validaciones import Validaciones

logger = logging.getLogger(__name__)


class GraphicsView(QWidget):
    """Widget personalizado para visualizar y anotar imágenes."""
    
    # Señales
    anotacion_creada = pyqtSignal(dict)
    anotacion_modificada = pyqtSignal(dict)
    anotacion_eliminada = pyqtSignal(int)
    zoom_cambiado = pyqtSignal(float)
    modo_cambiado = pyqtSignal(str)
    
    # Constantes para puntos de control
    PUNTO_NINGUNO = -1
    PUNTO_SUP_IZQ = 0
    PUNTO_SUP_CEN = 1
    PUNTO_SUP_DER = 2
    PUNTO_MED_IZQ = 3
    PUNTO_MED_DER = 4
    PUNTO_INF_IZQ = 5
    PUNTO_INF_CEN = 6
    PUNTO_INF_DER = 7
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        # Referencia al panel padre (se establecerá después)
        self.panel_padre = parent
        
        # Variables de estado
        self.imagen_original = None  # Imagen original (sin escalar) en QImage
        self.imagen_original_size = None  # Tamaño original (ancho, alto)
        self.imagen_escalada = None  # Imagen escalada para visualización
        self.escala_visualizacion = 1.0  # Escala aplicada para visualización
        self.offset = QPointF(0, 0)  # Offset para centrar la imagen
        
        self.anotaciones = []  # Lista de bounding boxes en formato YOLO (x_center, y_center, width, height) normalizado
        self.anotacion_actual = None
        self.modo = "seleccion"  # "seleccion", "dibujo"
        self.dibujando = False
        self.rect_inicio = None  # En coordenadas de la imagen escalada (esquina)
        self.rect_fin = None
        self.seleccion_actual = -1
        self.punto_seleccionado = self.PUNTO_NINGUNO  # Punto de control seleccionado para edición
        self.arrastrando = False  # Si está arrastrando un punto de control
        self.historial = []
        self.historial_idx = -1
        
        # Configuración visual
        self.color_bbox = QColor(0, 255, 0, 180)
        self.color_seleccion = QColor(255, 255, 0, 180)
        self.color_texto = QColor(255, 255, 255)
        self.color_hover = QColor(255, 128, 0, 180)
        self.color_puntos = QColor(0, 0, 255, 200)
        self.color_punto_seleccionado = QColor(255, 0, 0, 255)
        self.grosor_linea = 2
        self.tamanio_punto = 8
        self.hover_actual = -1
        
        # Configurar seguimiento del mouse
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setMinimumSize(400, 300)
        
    def paintEvent(self, event):
        """Dibuja la imagen y las anotaciones."""
        if self.imagen_escalada is None:
            # Mostrar mensaje si no hay imagen
            painter = QPainter(self)
            painter.setPen(QPen(QColor(150, 150, 150)))
            font = QFont()
            font.setPointSize(14)
            painter.setFont(font)
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, 
                           "Carga una imagen para comenzar a anotar")
            return
            
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Dibujar imagen escalada
        painter.drawImage(self.offset.toPoint(), self.imagen_escalada)
        
        # Dibujar anotaciones
        for i, anotacion in enumerate(self.anotaciones):
            # Determinar color según estado
            if i == self.seleccion_actual:
                color = self.color_seleccion
                grosor = self.grosor_linea + 1
                estilo = Qt.PenStyle.DashLine
            elif i == self.hover_actual:
                color = self.color_hover
                grosor = self.grosor_linea
                estilo = Qt.PenStyle.SolidLine
            else:
                color = self.color_bbox
                grosor = self.grosor_linea
                estilo = Qt.PenStyle.SolidLine
                
            self._dibujar_bbox(painter, anotacion, color, grosor, estilo, i == self.seleccion_actual)
        
        # Dibujar rectángulo en curso (dibujo)
        if self.dibujando and self.rect_inicio and self.rect_fin:
            painter.setPen(QPen(QColor(255, 255, 0), self.grosor_linea, Qt.PenStyle.DashLine))
            painter.setBrush(QBrush(QColor(255, 255, 0, 50)))
            rect = QRectF(self.rect_inicio, self.rect_fin).normalized()
            painter.drawRect(rect)
            
    def _dibujar_bbox(self, painter, anotacion, color, grosor, estilo, seleccionado=False):
        """
        Dibuja un bounding box individual.
        Convierte de coordenadas YOLO (x_center, y_center, width, height) normalizadas
        a coordenadas de píxeles (esquina superior izquierda) en la imagen escalada.
        """
        if self.imagen_escalada is None or self.imagen_original_size is None:
            return
            
        # YOLO: x_center, y_center, width, height (normalizados)
        x_center_norm, y_center_norm, w_norm, h_norm = anotacion['bbox']
        ancho_original, alto_original = self.imagen_original_size
        
        # Convertir de centro a esquina superior izquierda en píxeles originales
        x_orig_pix = (x_center_norm - w_norm/2) * ancho_original
        y_orig_pix = (y_center_norm - h_norm/2) * alto_original
        w_orig_pix = w_norm * ancho_original
        h_orig_pix = h_norm * alto_original
        
        # Aplicar escala de visualización
        x_scaled_pix = x_orig_pix * self.escala_visualizacion
        y_scaled_pix = y_orig_pix * self.escala_visualizacion
        w_scaled_pix = w_orig_pix * self.escala_visualizacion
        h_scaled_pix = h_orig_pix * self.escala_visualizacion
        
        # Aplicar offset para centrado
        rect = QRectF(
            self.offset.x() + x_scaled_pix,
            self.offset.y() + y_scaled_pix,
            w_scaled_pix,
            h_scaled_pix
        )
        
        # Dibujar rectángulo
        pen = QPen(color, grosor)
        pen.setStyle(estilo)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor(color.red(), color.green(), color.blue(), 50)))
        painter.drawRect(rect)
        
        # Dibujar un punto en el centro
        painter.setPen(QPen(Qt.GlobalColor.red, 2))
        painter.setBrush(QBrush(Qt.GlobalColor.red))
        centro = rect.center()
        painter.drawEllipse(centro, 4, 4)
        
        # Si está seleccionado, dibujar 8 puntos de control
        if seleccionado:
            self._dibujar_puntos_control(painter, rect)
        
        # Dibujar etiqueta
        painter.setPen(QPen(self.color_texto))
        painter.setBrush(QBrush(QColor(0, 0, 0, 180)))
        font = QFont()
        font.setPointSize(10)
        font.setBold(seleccionado)
        painter.setFont(font)
        
        texto = f"{anotacion['clase']}"
        if 'confianza' in anotacion:
            texto += f" ({anotacion['confianza']:.2f})"
            
        metrics = painter.fontMetrics()
        texto_ancho = metrics.horizontalAdvance(texto)
        texto_alto = metrics.height()
        
        texto_rect = QRectF(
            rect.x(),
            rect.y() - texto_alto - 5,
            texto_ancho + 10,
            texto_alto + 5
        )
        if texto_rect.y() < 0:
            texto_rect.moveTop(rect.y())
            
        painter.drawRect(texto_rect)
        painter.drawText(texto_rect.adjusted(5, 2, -5, -2), Qt.AlignmentFlag.AlignCenter, texto)
    
    def _dibujar_puntos_control(self, painter, rect):
        """Dibuja los 8 puntos de control alrededor del rectángulo."""
        puntos = [
            rect.topLeft(),      # Superior izquierdo
            (rect.topLeft() + rect.topRight()) / 2,  # Superior centro
            rect.topRight(),     # Superior derecho
            (rect.topLeft() + rect.bottomLeft()) / 2,  # Medio izquierdo
            (rect.topRight() + rect.bottomRight()) / 2,  # Medio derecho
            rect.bottomLeft(),   # Inferior izquierdo
            (rect.bottomLeft() + rect.bottomRight()) / 2,  # Inferior centro
            rect.bottomRight()   # Inferior derecho
        ]
        
        for i, punto in enumerate(puntos):
            if i == self.punto_seleccionado and self.arrastrando:
                color = self.color_punto_seleccionado
                tamanio = self.tamanio_punto + 2
            else:
                color = self.color_puntos
                tamanio = self.tamanio_punto
            
            painter.setPen(QPen(Qt.GlobalColor.white, 1))
            painter.setBrush(QBrush(color))
            painter.drawEllipse(punto, tamanio/2, tamanio/2)
    
    def _encontrar_punto_cercano(self, pos, rect):
        """
        Encuentra qué punto de control está cerca de la posición dada.
        Retorna el índice del punto o PUNTO_NINGUNO si no hay ninguno cerca.
        """
        puntos = [
            rect.topLeft(),
            (rect.topLeft() + rect.topRight()) / 2,
            rect.topRight(),
            (rect.topLeft() + rect.bottomLeft()) / 2,
            (rect.topRight() + rect.bottomRight()) / 2,
            rect.bottomLeft(),
            (rect.bottomLeft() + rect.bottomRight()) / 2,
            rect.bottomRight()
        ]
        
        distancia_minima = 15  # Píxeles de tolerancia
        punto_cercano = self.PUNTO_NINGUNO
        distancia_min = float('inf')
        
        for i, punto in enumerate(puntos):
            distancia = math.hypot(pos.x() - punto.x(), pos.y() - punto.y())
            if distancia < distancia_minima and distancia < distancia_min:
                distancia_min = distancia
                punto_cercano = i
        
        return punto_cercano
    
    def mouseMoveEvent(self, event):
        """Maneja movimiento del mouse para hover, dibujo y arrastre de puntos."""
        if self.imagen_escalada is None or self.imagen_original_size is None:
            return
            
        # Obtener posición relativa a la imagen (considerando offset)
        pos_img = event.position() - self.offset
        
        # Verificar si está dentro de la imagen escalada
        if 0 <= pos_img.x() < self.imagen_escalada.width() and 0 <= pos_img.y() < self.imagen_escalada.height():
            ancho_original, alto_original = self.imagen_original_size
            
            # Convertir de píxeles en imagen escalada a coordenadas normalizadas YOLO
            x_orig_pix = pos_img.x() / self.escala_visualizacion
            y_orig_pix = pos_img.y() / self.escala_visualizacion
            
            x_norm = x_orig_pix / ancho_original
            y_norm = y_orig_pix / alto_original
            
            # Si estamos arrastrando un punto de control
            if self.arrastrando and self.seleccion_actual >= 0 and self.punto_seleccionado != self.PUNTO_NINGUNO:
                self._actualizar_bbox_desde_punto(x_norm, y_norm)
                self.update()
                return
            
            # Actualizar hover (solo si no estamos arrastrando)
            antiguo_hover = self.hover_actual
            self.hover_actual = self._encontrar_bbox_en_posicion_norm(x_norm, y_norm)
            if antiguo_hover != self.hover_actual:
                self.update()
            
            # Actualizar coordenadas en la barra de estado
            if hasattr(self.panel_padre, 'actualizar_coordenadas'):
                self.panel_padre.actualizar_coordenadas(x_norm, y_norm)
        
        # Actualizar dibujo
        if self.dibujando and self.rect_inicio:
            self.rect_fin = pos_img
            self.update()
    
    def _actualizar_bbox_desde_punto(self, x_norm, y_norm):
        """Actualiza el bounding box arrastrando un punto de control."""
        if self.seleccion_actual < 0:
            return
            
        anotacion = self.anotaciones[self.seleccion_actual]
        x_center, y_center, w, h = anotacion['bbox']
        
        # Calcular esquinas
        x_min = x_center - w/2
        x_max = x_center + w/2
        y_min = y_center - h/2
        y_max = y_center + h/2
        
        # Actualizar según el punto arrastrado
        if self.punto_seleccionado == self.PUNTO_SUP_IZQ:
            x_min = min(x_norm, x_max - 0.01)
            y_min = min(y_norm, y_max - 0.01)
        elif self.punto_seleccionado == self.PUNTO_SUP_CEN:
            y_min = min(y_norm, y_max - 0.01)
        elif self.punto_seleccionado == self.PUNTO_SUP_DER:
            x_max = max(x_norm, x_min + 0.01)
            y_min = min(y_norm, y_max - 0.01)
        elif self.punto_seleccionado == self.PUNTO_MED_IZQ:
            x_min = min(x_norm, x_max - 0.01)
        elif self.punto_seleccionado == self.PUNTO_MED_DER:
            x_max = max(x_norm, x_min + 0.01)
        elif self.punto_seleccionado == self.PUNTO_INF_IZQ:
            x_min = min(x_norm, x_max - 0.01)
            y_max = max(y_norm, y_min + 0.01)
        elif self.punto_seleccionado == self.PUNTO_INF_CEN:
            y_max = max(y_norm, y_min + 0.01)
        elif self.punto_seleccionado == self.PUNTO_INF_DER:
            x_max = max(x_norm, x_min + 0.01)
            y_max = max(y_norm, y_min + 0.01)
        
        # Asegurar que las esquinas están en orden
        x_min, x_max = min(x_min, x_max), max(x_min, x_max)
        y_min, y_max = min(y_min, y_max), max(y_min, y_max)
        
        # Actualizar centro y dimensiones
        nuevo_x_center = (x_min + x_max) / 2
        nuevo_y_center = (y_min + y_max) / 2
        nuevo_w = x_max - x_min
        nuevo_h = y_max - y_min
        
        # Actualizar anotación
        anotacion['bbox'] = [nuevo_x_center, nuevo_y_center, nuevo_w, nuevo_h]
        self.anotacion_modificada.emit(anotacion)
        self.modificado = True
    
    def _encontrar_bbox_en_posicion_norm(self, x_norm, y_norm):
        """
        Encuentra el índice del bbox en la posición normalizada dada.
        Para YOLO, necesitamos convertir de centro a esquinas para la comparación.
        """
        for i in range(len(self.anotaciones) - 1, -1, -1):
            anotacion = self.anotaciones[i]
            x_center, y_center, w, h = anotacion['bbox']
            
            # Calcular esquinas a partir del centro
            x_min = x_center - w/2
            x_max = x_center + w/2
            y_min = y_center - h/2
            y_max = y_center + h/2
            
            if x_min <= x_norm <= x_max and y_min <= y_norm <= y_max:
                return i
        return -1
        
    def mousePressEvent(self, event):
        """Maneja eventos de mouse."""
        if self.imagen_escalada is None or self.imagen_original_size is None:
            return
            
        pos_img = event.position() - self.offset
        
        if event.button() == Qt.MouseButton.LeftButton:
            if self.modo == "dibujo":
                # Iniciar dibujo
                if 0 <= pos_img.x() < self.imagen_escalada.width() and 0 <= pos_img.y() < self.imagen_escalada.height():
                    self.dibujando = True
                    self.rect_inicio = pos_img
                    self.rect_fin = pos_img
                    self.setCursor(Qt.CursorShape.CrossCursor)
            else:
                # Modo selección - verificar si estamos sobre un punto de control
                if self.seleccion_actual >= 0:
                    # Obtener rectángulo del bbox seleccionado
                    anotacion = self.anotaciones[self.seleccion_actual]
                    x_center, y_center, w, h = anotacion['bbox']
                    ancho_original, alto_original = self.imagen_original_size
                    
                    # Calcular rectángulo en coordenadas de imagen escalada
                    x_orig_pix = (x_center - w/2) * ancho_original
                    y_orig_pix = (y_center - h/2) * alto_original
                    w_orig_pix = w * ancho_original
                    h_orig_pix = h * alto_original
                    
                    x_scaled_pix = x_orig_pix * self.escala_visualizacion
                    y_scaled_pix = y_orig_pix * self.escala_visualizacion
                    w_scaled_pix = w_orig_pix * self.escala_visualizacion
                    h_scaled_pix = h_orig_pix * self.escala_visualizacion
                    
                    rect = QRectF(
                        self.offset.x() + x_scaled_pix,
                        self.offset.y() + y_scaled_pix,
                        w_scaled_pix,
                        h_scaled_pix
                    )
                    
                    # Verificar si el click es en un punto de control
                    punto = self._encontrar_punto_cercano(pos_img + self.offset, rect)
                    if punto != self.PUNTO_NINGUNO:
                        self.punto_seleccionado = punto
                        self.arrastrando = True
                        self.setCursor(Qt.CursorShape.SizeAllCursor)
                        return
                
                # Si no es un punto de control, seleccionar anotación
                if 0 <= pos_img.x() < self.imagen_escalada.width() and 0 <= pos_img.y() < self.imagen_escalada.height():
                    ancho_original, alto_original = self.imagen_original_size
                    x_orig_pix = pos_img.x() / self.escala_visualizacion
                    y_orig_pix = pos_img.y() / self.escala_visualizacion
                    
                    x_norm = x_orig_pix / ancho_original
                    y_norm = y_orig_pix / alto_original
                    
                    self.seleccionar_anotacion_en_posicion_norm(x_norm, y_norm)
                
        elif event.button() == Qt.MouseButton.RightButton:
            # Menú contextual
            if 0 <= pos_img.x() < self.imagen_escalada.width() and 0 <= pos_img.y() < self.imagen_escalada.height():
                ancho_original, alto_original = self.imagen_original_size
                x_orig_pix = pos_img.x() / self.escala_visualizacion
                y_orig_pix = pos_img.y() / self.escala_visualizacion
                
                x_norm = x_orig_pix / ancho_original
                y_norm = y_orig_pix / alto_original
                
                indice = self._encontrar_bbox_en_posicion_norm(x_norm, y_norm)
                
                if indice >= 0:
                    self.seleccion_actual = indice
                    self.update()
                    self._mostrar_menu_contextual(event.position(), indice)
                else:
                    self._mostrar_menu_general(event.position())
            else:
                self._mostrar_menu_general(event.position())
    
    def mouseReleaseEvent(self, event):
        """Finaliza el dibujo o arrastre."""
        if event.button() == Qt.MouseButton.LeftButton:
            if self.arrastrando:
                # Finalizar arrastre de punto
                self.arrastrando = False
                self.punto_seleccionado = self.PUNTO_NINGUNO
                self.setCursor(Qt.CursorShape.ArrowCursor)
                self._guardar_estado()
                self.update()
            elif self.dibujando:
                # Finalizar dibujo
                self.dibujando = False
                if self.rect_inicio and self.rect_fin:
                    self._crear_anotacion_desde_dibujo()
                self.rect_inicio = None
                self.rect_fin = None
                self.setCursor(Qt.CursorShape.ArrowCursor)
                self.update()
                
    def seleccionar_anotacion_en_posicion_norm(self, x_norm, y_norm):
        """Selecciona la anotación en la posición normalizada dada."""
        indice = self._encontrar_bbox_en_posicion_norm(x_norm, y_norm)
        
        if indice >= 0:
            self.seleccion_actual = indice
            self.punto_seleccionado = self.PUNTO_NINGUNO
            self.anotacion_modificada.emit(self.anotaciones[indice])
            self.setCursor(Qt.CursorShape.ArrowCursor)
        else:
            self.seleccion_actual = -1
            self.punto_seleccionado = self.PUNTO_NINGUNO
            
        self.update()
            
    def _crear_anotacion_desde_dibujo(self):
        """
        Crea una nueva anotación a partir del rectángulo dibujado.
        Convierte de rectángulo por esquinas (píxeles en imagen escalada)
        a formato YOLO (x_center, y_center, width, height) normalizado.
        """
        if not self.rect_inicio or not self.rect_fin or self.imagen_escalada is None or self.imagen_original_size is None:
            return
            
        # Normalizar rectángulo en coordenadas de la imagen escalada (esquinas)
        rect_scaled = QRectF(self.rect_inicio, self.rect_fin).normalized()
        
        # Verificar tamaño mínimo
        if rect_scaled.width() < 10 or rect_scaled.height() < 10:
            logger.warning("Rectángulo demasiado pequeño, ignorado")
            if hasattr(self.panel_padre, 'mostrar_mensaje_temporal'):
                self.panel_padre.mostrar_mensaje_temporal("⚠️ Rectángulo demasiado pequeño")
            return
        
        ancho_original, alto_original = self.imagen_original_size
        
        # Convertir de píxeles en imagen escalada a píxeles en imagen original
        x_orig_min = rect_scaled.x() / self.escala_visualizacion
        y_orig_min = rect_scaled.y() / self.escala_visualizacion
        w_orig = rect_scaled.width() / self.escala_visualizacion
        h_orig = rect_scaled.height() / self.escala_visualizacion
        
        # Calcular centro en píxeles originales
        x_orig_center = x_orig_min + w_orig/2
        y_orig_center = y_orig_min + h_orig/2
        
        # Convertir a coordenadas normalizadas YOLO
        x_center_norm = x_orig_center / ancho_original
        y_center_norm = y_orig_center / alto_original
        w_norm = w_orig / ancho_original
        h_norm = h_orig / alto_original
        
        # Asegurar que están dentro de [0,1]
        x_center_norm = max(0, min(1, x_center_norm))
        y_center_norm = max(0, min(1, y_center_norm))
        w_norm = max(0, min(1, w_norm))
        h_norm = max(0, min(1, h_norm))
        
        # Ajustar centro si el ancho/alto se salen de los bordes
        if x_center_norm - w_norm/2 < 0:
            x_center_norm = w_norm/2
        if x_center_norm + w_norm/2 > 1:
            x_center_norm = 1 - w_norm/2
        if y_center_norm - h_norm/2 < 0:
            y_center_norm = h_norm/2
        if y_center_norm + h_norm/2 > 1:
            y_center_norm = 1 - h_norm/2
        
        # Obtener clase actual del panel padre
        clase_actual = "Desconocida"
        if hasattr(self.panel_padre, 'obtener_clase_actual'):
            clase_actual = self.panel_padre.obtener_clase_actual()
        
        # Crear anotación en formato YOLO
        anotacion = {
            'bbox': [x_center_norm, y_center_norm, w_norm, h_norm],
            'clase': clase_actual,
            'confianza': 1.0
        }
        
        self.agregar_anotacion(anotacion)
        if hasattr(self.panel_padre, 'mostrar_mensaje_temporal'):
            self.panel_padre.mostrar_mensaje_temporal(f"✅ {clase_actual} añadida")
        
    def _mostrar_menu_contextual(self, pos, indice):
        """Muestra menú contextual para un bbox específico."""
        menu = QMenu(self)
        
        editar_action = menu.addAction("✏️ Editar clase")
        eliminar_action = menu.addAction("🗑️ Eliminar")
        menu.addSeparator()
        traer_frente_action = menu.addAction("⬆️ Traer al frente")
        enviar_fondo_action = menu.addAction("⬇️ Enviar al fondo")
        menu.addSeparator()
        copiar_action = menu.addAction("📋 Copiar")
        
        action = menu.exec(self.mapToGlobal(pos.toPoint()))
        
        if action == editar_action:
            self.editar_anotacion_seleccionada()
        elif action == eliminar_action:
            self.eliminar_anotacion_seleccionada()
        elif action == traer_frente_action:
            self._traer_al_frente(indice)
        elif action == enviar_fondo_action:
            self._enviar_al_fondo(indice)
        elif action == copiar_action:
            self._copiar_anotacion(indice)
            
    def _mostrar_menu_general(self, pos):
        """Muestra menú contextual general."""
        menu = QMenu(self)
        
        if self.modo == "seleccion":
            menu.addAction("🔍 Modo selección (S)").setEnabled(False)
        else:
            menu.addAction("✏️ Modo dibujo (W)").setEnabled(False)
            
        menu.addSeparator()
        limpiar_action = menu.addAction("🧹 Limpiar todas")
        menu.addSeparator()
        cambiar_color_action = menu.addAction("🎨 Cambiar color")
        
        action = menu.exec(self.mapToGlobal(pos.toPoint()))
        
        if action == limpiar_action:
            self.limpiar()
        elif action == cambiar_color_action:
            self._cambiar_color()
            
    def _traer_al_frente(self, indice):
        """Trae un bbox al frente."""
        if 0 <= indice < len(self.anotaciones):
            anotacion = self.anotaciones.pop(indice)
            self.anotaciones.append(anotacion)
            self.seleccion_actual = len(self.anotaciones) - 1
            self._guardar_estado()
            self.update()
            
    def _enviar_al_fondo(self, indice):
        """Envía un bbox al fondo."""
        if 0 <= indice < len(self.anotaciones):
            anotacion = self.anotaciones.pop(indice)
            self.anotaciones.insert(0, anotacion)
            self.seleccion_actual = 0
            self._guardar_estado()
            self.update()
            
    def _copiar_anotacion(self, indice):
        """Copia una anotación."""
        if 0 <= indice < len(self.anotaciones):
            anotacion = copy.deepcopy(self.anotaciones[indice])
            # Desplazar ligeramente el centro
            anotacion['bbox'][0] += 0.02
            anotacion['bbox'][1] += 0.02
            self.agregar_anotacion(anotacion)
            
    def _cambiar_color(self):
        """Cambia el color de los bounding boxes."""
        from PyQt6.QtGui import QColorDialog
        
        color = QColorDialog.getColor(self.color_bbox, self, "Seleccionar color")
        if color.isValid():
            self.color_bbox = color
            self.update()
            
    def agregar_anotacion(self, anotacion):
        """Agrega una nueva anotación."""
        self.anotaciones.append(anotacion)
        self.seleccion_actual = len(self.anotaciones) - 1
        self.punto_seleccionado = self.PUNTO_NINGUNO
        self._guardar_estado()
        self.anotacion_creada.emit(anotacion)
        self.update()
        logger.debug(f"Anotación agregada: {anotacion['clase']}")
        
    def eliminar_anotacion_seleccionada(self):
        """Elimina la anotación seleccionada."""
        if self.seleccion_actual >= 0:
            self.eliminar_anotacion(self.seleccion_actual)
            
    def eliminar_anotacion(self, indice):
        """Elimina una anotación por su índice."""
        if 0 <= indice < len(self.anotaciones):
            anotacion = self.anotaciones.pop(indice)
            self.seleccion_actual = -1
            self.punto_seleccionado = self.PUNTO_NINGUNO
            self._guardar_estado()
            self.anotacion_eliminada.emit(indice)
            self.update()
            logger.info(f"Anotación eliminada: {anotacion['clase']}")
            
            if hasattr(self.panel_padre, 'mostrar_mensaje_temporal'):
                self.panel_padre.mostrar_mensaje_temporal("🗑️ Anotación eliminada")
                
    def editar_anotacion_seleccionada(self):
        """Edita la anotación seleccionada."""
        if self.seleccion_actual < 0:
            return
            
        anotacion = self.anotaciones[self.seleccion_actual]
        
        # Obtener clases del panel padre
        clases = ["Chlorella", "Spirulina", "Dunaliella"]
        if hasattr(self.panel_padre, 'obtener_lista_clases'):
            clases = self.panel_padre.obtener_lista_clases()
        
        clase, ok = QInputDialog.getItem(
            self, "Editar Clase", "Seleccionar clase:", clases,
            clases.index(anotacion['clase']) if anotacion['clase'] in clases else 0, False
        )
        
        if ok and clase:
            anotacion['clase'] = clase
            self._guardar_estado()
            self.anotacion_modificada.emit(anotacion)
            self.update()
            logger.info(f"Anotación editada: {anotacion['clase']}")
            
    def _guardar_estado(self):
        """Guarda el estado actual para deshacer/rehacer."""
        if self.historial_idx < len(self.historial) - 1:
            self.historial = self.historial[:self.historial_idx + 1]
            
        self.historial.append(copy.deepcopy(self.anotaciones))
        self.historial_idx = len(self.historial) - 1
        
        if len(self.historial) > 50:
            self.historial.pop(0)
            self.historial_idx -= 1
            
    def deshacer(self):
        """Deshace la última acción."""
        if self.historial_idx > 0:
            self.historial_idx -= 1
            self.anotaciones = copy.deepcopy(self.historial[self.historial_idx])
            self.seleccion_actual = -1
            self.punto_seleccionado = self.PUNTO_NINGUNO
            self.update()
            logger.info("Deshacer")
            if hasattr(self.panel_padre, 'mostrar_mensaje_temporal'):
                self.panel_padre.mostrar_mensaje_temporal("↩️ Deshecho")
            
    def rehacer(self):
        """Rehace la última acción deshecha."""
        if self.historial_idx < len(self.historial) - 1:
            self.historial_idx += 1
            self.anotaciones = copy.deepcopy(self.historial[self.historial_idx])
            self.seleccion_actual = -1
            self.punto_seleccionado = self.PUNTO_NINGUNO
            self.update()
            logger.info("Rehacer")
            if hasattr(self.panel_padre, 'mostrar_mensaje_temporal'):
                self.panel_padre.mostrar_mensaje_temporal("↪️ Rehecho")
            
    def aplicar_zoom(self, factor, centro=None):
        """Aplica zoom a la imagen manteniendo las coordenadas normalizadas."""
        if self.imagen_original is None:
            return
            
        nueva_escala = self.escala_visualizacion * factor
        if 0.1 <= nueva_escala <= 5.0:
            self.escala_visualizacion = nueva_escala
            self._actualizar_imagen_escalada()
            self.zoom_cambiado.emit(self.escala_visualizacion)
            self.update()
            
    def ajustar_zoom(self):
        """Ajusta el zoom para que la imagen quepa en el widget."""
        if self.imagen_original is None or self.imagen_original_size is None:
            return
            
        ancho_original, alto_original = self.imagen_original_size
        
        escala_ancho = self.width() / ancho_original
        escala_alto = self.height() / alto_original
        self.escala_visualizacion = min(escala_ancho, escala_alto) * 0.9
        
        self._actualizar_imagen_escalada()
        self.zoom_cambiado.emit(self.escala_visualizacion)
        self.update()
        
    def _actualizar_imagen_escalada(self):
        """Actualiza la imagen escalada manteniendo la relación de aspecto."""
        if self.imagen_original is None or self.imagen_original_size is None:
            return
            
        ancho_original, alto_original = self.imagen_original_size
        
        nuevo_ancho = int(ancho_original * self.escala_visualizacion)
        nuevo_alto = int(alto_original * self.escala_visualizacion)
        
        self.imagen_escalada = self.imagen_original.scaled(
            nuevo_ancho, nuevo_alto,
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        
        # Centrar imagen
        self.offset = QPointF(
            (self.width() - self.imagen_escalada.width()) / 2,
            (self.height() - self.imagen_escalada.height()) / 2
        )
        
    def set_imagen(self, imagen_cv2):
        """Establece la imagen a mostrar desde OpenCV."""
        if imagen_cv2 is None:
            self.imagen_original = None
            self.imagen_original_size = None
            self.imagen_escalada = None
            self.anotaciones = []
            self.seleccion_actual = -1
            self.punto_seleccionado = self.PUNTO_NINGUNO
            self.update()
            return
            
        # Guardar tamaño original
        alto, ancho = imagen_cv2.shape[:2]
        self.imagen_original_size = (ancho, alto)
        
        # Convertir de BGR a RGB para Qt
        rgb_image = cv2.cvtColor(imagen_cv2, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb_image.shape
        bytes_per_line = ch * w
        self.imagen_original = QImage(rgb_image.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        
        # Ajustar zoom inicial
        self.ajustar_zoom()
        
    def set_anotaciones(self, anotaciones):
        """Establece la lista de anotaciones (en formato YOLO: x_center, y_center, width, height)."""
        self.anotaciones = anotaciones.copy()
        self.seleccion_actual = -1
        self.punto_seleccionado = self.PUNTO_NINGUNO
        self._guardar_estado()
        self.update()
        
    def obtener_anotaciones(self):
        """Retorna la lista de anotaciones (en formato YOLO)."""
        return self.anotaciones.copy()
        
    def limpiar(self):
        """Limpia todas las anotaciones."""
        if self.anotaciones:
            reply = QMessageBox.question(self, "Confirmar", 
                                        "¿Eliminar todas las anotaciones?",
                                        QMessageBox.StandardButton.Yes | 
                                        QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.anotaciones = []
                self.seleccion_actual = -1
                self.punto_seleccionado = self.PUNTO_NINGUNO
                self._guardar_estado()
                self.update()
                if hasattr(self.panel_padre, 'mostrar_mensaje_temporal'):
                    self.panel_padre.mostrar_mensaje_temporal("🧹 Anotaciones limpiadas")
    
    def obtener_tamano_original(self):
        """Retorna el tamaño original de la imagen."""
        return self.imagen_original_size
    
    def cambiar_modo(self, modo):
        """Cambia el modo de interacción (dibujo/selección)."""
        self.modo = modo
        if modo == "dibujo":
            self.setCursor(Qt.CursorShape.CrossCursor)
        else:
            self.setCursor(Qt.CursorShape.ArrowCursor)
        self.modo_cambiado.emit(modo)


class PanelAnotacion(QWidget):
    """Panel principal de anotación."""
    
    # Señales
    anotaciones_guardadas = pyqtSignal(str)  # Ruta del archivo guardado
    dataset_exportado = pyqtSignal(str)  # Ruta del dataset exportado
    
    def __init__(self, config, parent=None):
        super().__init__(parent)
        
        self.config = config
        
        # Inicializar componentes
        self.gestor_anotaciones = GestorAnotaciones()
        self.cargador = CargadorDataset()
        self.validaciones = Validaciones()
        
        # Variables de estado del dataset
        self.ruta_dataset = None
        self.estructura_dataset = {
            'tipo': None,
            'ruta_imagenes': None,
            'ruta_etiquetas': None,
            'clases': [],
            'mapa_clases': {}
        }
        
        # Variables de estado de imágenes
        self.imagenes = []
        self.indice_actual = -1
        self.imagen_actual = None
        self.ruta_imagen_actual = None
        self.tamano_imagen_actual = None
        self.anotaciones_actuales = []
        
        # Clases
        self.lista_clases = ['Chlorella', 'Spirulina', 'Dunaliella']
        self.clase_actual = self.lista_clases[0] if self.lista_clases else ""
        
        # Estado
        self.modificado = False
        self.cache_imagenes = {}
        self.cache_anotaciones = {}
        
        # Estadísticas
        self.estadisticas = {
            'total_imagenes': 0,
            'imagenes_anotadas': 0,
            'total_anotaciones': 0
        }
        
        # Configurar UI
        self._inicializar_ui()
        self._conectar_senales()
        
        logger.info("Panel de anotación inicializado")
        
    def _inicializar_ui(self):
        """Inicializa la interfaz de usuario."""
        layout_principal = QVBoxLayout()
        layout_principal.setContentsMargins(5, 5, 5, 5)
        
        splitter = QSplitter(Qt.Orientation.Horizontal)
        
        panel_izquierdo = self._crear_panel_izquierdo()
        splitter.addWidget(panel_izquierdo)
        
        panel_central = self._crear_panel_central()
        splitter.addWidget(panel_central)
        
        panel_derecho = self._crear_panel_derecho()
        splitter.addWidget(panel_derecho)
        
        splitter.setSizes([250, 600, 250])
        layout_principal.addWidget(splitter)
        
        self.barra_estado = self._crear_barra_estado()
        layout_principal.addWidget(self.barra_estado)
        
        self.setLayout(layout_principal)
        
    def _crear_panel_izquierdo(self):
        """Crea el panel izquierdo con controles."""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Grupo de archivos
        grupo_archivos = QGroupBox("📁 Archivos")
        layout_archivos = QVBoxLayout()
        
        self.btn_cargar_dataset = QPushButton("📁 Cargar Dataset YOLO")
        self.btn_cargar_dataset.clicked.connect(self.cargar_dataset_yolo)
        layout_archivos.addWidget(self.btn_cargar_dataset)
        
        self.btn_cargar_imagenes = QPushButton("📂 Cargar Imágenes (simple)")
        self.btn_cargar_imagenes.clicked.connect(self.cargar_imagenes)
        layout_archivos.addWidget(self.btn_cargar_imagenes)
        
        self.label_info_dataset = QLabel("ℹ️ Ningún dataset cargado")
        self.label_info_dataset.setWordWrap(True)
        layout_archivos.addWidget(self.label_info_dataset)
        
        layout_archivos.addWidget(QLabel("Imágenes:"))
        self.lista_imagenes = QListWidget()
        self.lista_imagenes.currentRowChanged.connect(self.ir_a_imagen)
        layout_archivos.addWidget(self.lista_imagenes)
        
        grupo_archivos.setLayout(layout_archivos)
        layout.addWidget(grupo_archivos)
        
        # Grupo de navegación
        grupo_navegacion = QGroupBox("🧭 Navegación")
        layout_navegacion = QGridLayout()
        
        self.btn_anterior = QPushButton("◀ Anterior")
        self.btn_anterior.clicked.connect(self.imagen_anterior)
        layout_navegacion.addWidget(self.btn_anterior, 0, 0)
        
        self.btn_siguiente = QPushButton("Siguiente ▶")
        self.btn_siguiente.clicked.connect(self.imagen_siguiente)
        layout_navegacion.addWidget(self.btn_siguiente, 0, 1)
        
        self.spin_imagen = QSpinBox()
        self.spin_imagen.setMinimum(1)
        self.spin_imagen.valueChanged.connect(self.ir_a_indice)
        layout_navegacion.addWidget(QLabel("Imagen:"), 1, 0)
        layout_navegacion.addWidget(self.spin_imagen, 1, 1)
        
        self.label_total_imagenes = QLabel("/ 0")
        layout_navegacion.addWidget(self.label_total_imagenes, 1, 2)
        
        grupo_navegacion.setLayout(layout_navegacion)
        layout.addWidget(grupo_navegacion)
        
        # Grupo de anotaciones
        grupo_anotaciones = QGroupBox("✏️ Anotaciones")
        layout_anotaciones = QVBoxLayout()
        
        self.btn_guardar = QPushButton("💾 Guardar Anotaciones")
        self.btn_guardar.clicked.connect(self.guardar_anotaciones)
        layout_anotaciones.addWidget(self.btn_guardar)
        
        self.btn_exportar = QPushButton("📤 Exportar como Nuevo Dataset")
        self.btn_exportar.clicked.connect(self.exportar_dataset)
        layout_anotaciones.addWidget(self.btn_exportar)
        
        self.check_auto_save = QCheckBox("Auto-guardar al cambiar imagen")
        self.check_auto_save.setChecked(True)
        layout_anotaciones.addWidget(self.check_auto_save)
        
        grupo_anotaciones.setLayout(layout_anotaciones)
        layout.addWidget(grupo_anotaciones)
        
        # Grupo de información de imagen
        grupo_info = QGroupBox("ℹ️ Info Imagen")
        layout_info = QVBoxLayout()
        
        self.label_info_tamano = QLabel("Tamaño: -")
        layout_info.addWidget(self.label_info_tamano)
        
        self.label_info_anotaciones = QLabel("Anotaciones: 0")
        layout_info.addWidget(self.label_info_anotaciones)
        
        grupo_info.setLayout(layout_info)
        layout.addWidget(grupo_info)
        
        # Grupo de estadísticas
        grupo_stats = QGroupBox("📊 Estadísticas")
        layout_stats = QGridLayout()
        
        self.label_stats_imagenes = QLabel("Total: 0")
        layout_stats.addWidget(self.label_stats_imagenes, 0, 0)
        
        self.label_stats_anotadas = QLabel("Anotadas: 0")
        layout_stats.addWidget(self.label_stats_anotadas, 0, 1)
        
        self.label_stats_bboxes = QLabel("Bboxes: 0")
        layout_stats.addWidget(self.label_stats_bboxes, 1, 0)
        
        self.label_stats_clases = QLabel("Clases: 0")
        layout_stats.addWidget(self.label_stats_clases, 1, 1)
        
        grupo_stats.setLayout(layout_stats)
        layout.addWidget(grupo_stats)
        
        layout.addStretch()
        
        widget.setLayout(layout)
        return widget
        
    def _crear_panel_central(self):
        """Crea el panel central con el visualizador."""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Barra de herramientas
        toolbar = QHBoxLayout()
        
        self.btn_modo_dibujo = QPushButton("✏️ Dibujar")
        self.btn_modo_dibujo.setCheckable(True)
        self.btn_modo_dibujo.clicked.connect(lambda: self.cambiar_modo("dibujo"))
        toolbar.addWidget(self.btn_modo_dibujo)
        
        self.btn_modo_seleccion = QPushButton("🔍 Seleccionar")
        self.btn_modo_seleccion.setCheckable(True)
        self.btn_modo_seleccion.setChecked(True)
        self.btn_modo_seleccion.clicked.connect(lambda: self.cambiar_modo("seleccion"))
        toolbar.addWidget(self.btn_modo_seleccion)
        
        separador = QFrame()
        separador.setFrameShape(QFrame.Shape.VLine)
        separador.setFrameShadow(QFrame.Shadow.Sunken)
        separador.setLineWidth(1)
        separador.setMaximumWidth(2)
        toolbar.addWidget(separador)
        
        self.btn_zoom_in = QPushButton("🔍+")
        self.btn_zoom_in.clicked.connect(lambda: self.viewer.aplicar_zoom(1.2))
        toolbar.addWidget(self.btn_zoom_in)
        
        self.btn_zoom_out = QPushButton("🔍-")
        self.btn_zoom_out.clicked.connect(lambda: self.viewer.aplicar_zoom(0.8))
        toolbar.addWidget(self.btn_zoom_out)
        
        self.btn_zoom_fit = QPushButton("🔍 Ajustar")
        self.btn_zoom_fit.clicked.connect(lambda: self.viewer.ajustar_zoom())
        toolbar.addWidget(self.btn_zoom_fit)
        
        toolbar.addStretch()
        
        self.label_zoom = QLabel("100%")
        toolbar.addWidget(self.label_zoom)
        
        layout.addLayout(toolbar)
        
        # Visualizador
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setAlignment(Qt.AlignmentFlag.AlignCenter)
        
        self.viewer = GraphicsView(self)
        scroll_area.setWidget(self.viewer)
        
        layout.addWidget(scroll_area)
        
        # Barra de coordenadas
        coord_bar = QHBoxLayout()
        coord_bar.addWidget(QLabel("Posición normalizada:"))
        self.label_coords = QLabel("(0.000, 0.000)")
        coord_bar.addWidget(self.label_coords)
        coord_bar.addStretch()
        self.label_ayuda = QLabel("W: dibujar | S: seleccionar | Del: eliminar | Click der: menú | Puntos: arrastrar")
        coord_bar.addWidget(self.label_ayuda)
        
        layout.addLayout(coord_bar)
        
        widget.setLayout(layout)
        return widget
        
    def _crear_panel_derecho(self):
        """Crea el panel derecho con propiedades."""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        # Grupo de clases
        grupo_clases = QGroupBox("🏷️ Clases")
        layout_clases = QVBoxLayout()
        
        self.combo_clases = QComboBox()
        self.combo_clases.addItems(self.lista_clases)
        self.combo_clases.currentTextChanged.connect(self.cambiar_clase_actual)
        layout_clases.addWidget(QLabel("Clase actual:"))
        layout_clases.addWidget(self.combo_clases)
        
        self.btn_gestionar_clases = QPushButton("⚙️ Gestionar Clases")
        self.btn_gestionar_clases.clicked.connect(self.gestionar_clases)
        layout_clases.addWidget(self.btn_gestionar_clases)
        
        grupo_clases.setLayout(layout_clases)
        layout.addWidget(grupo_clases)
        
        # Grupo de herramientas
        grupo_herramientas = QGroupBox("🛠️ Herramientas")
        layout_herramientas = QGridLayout()
        
        self.btn_deshacer = QPushButton("↩ Deshacer")
        self.btn_deshacer.clicked.connect(self.viewer.deshacer)
        layout_herramientas.addWidget(self.btn_deshacer, 0, 0)
        
        self.btn_rehacer = QPushButton("↪ Rehacer")
        self.btn_rehacer.clicked.connect(self.viewer.rehacer)
        layout_herramientas.addWidget(self.btn_rehacer, 0, 1)
        
        self.btn_eliminar = QPushButton("🗑️ Eliminar seleccionado")
        self.btn_eliminar.clicked.connect(self.eliminar_anotacion_seleccionada)
        layout_herramientas.addWidget(self.btn_eliminar, 1, 0, 1, 2)
        
        self.btn_limpiar = QPushButton("🧹 Limpiar todo")
        self.btn_limpiar.clicked.connect(self.viewer.limpiar)
        layout_herramientas.addWidget(self.btn_limpiar, 2, 0, 1, 2)
        
        grupo_herramientas.setLayout(layout_herramientas)
        layout.addWidget(grupo_herramientas)
        
        # Grupo de configuración visual
        grupo_visual = QGroupBox("🎨 Visualización")
        layout_visual = QGridLayout()
        
        layout_visual.addWidget(QLabel("Opacidad:"), 0, 0)
        self.slider_opacidad = QSlider(Qt.Orientation.Horizontal)
        self.slider_opacidad.setRange(30, 255)
        self.slider_opacidad.setValue(180)
        self.slider_opacidad.valueChanged.connect(self.cambiar_opacidad)
        layout_visual.addWidget(self.slider_opacidad, 0, 1)
        
        layout_visual.addWidget(QLabel("Grosor:"), 1, 0)
        self.spin_grosor = QSpinBox()
        self.spin_grosor.setRange(1, 10)
        self.spin_grosor.setValue(2)
        self.spin_grosor.valueChanged.connect(self.cambiar_grosor)
        layout_visual.addWidget(self.spin_grosor, 1, 1)
        
        self.btn_cambiar_color = QPushButton("🎨 Cambiar Color")
        self.btn_cambiar_color.clicked.connect(self.viewer._cambiar_color)
        layout_visual.addWidget(self.btn_cambiar_color, 2, 0, 1, 2)
        
        grupo_visual.setLayout(layout_visual)
        layout.addWidget(grupo_visual)
        
        # Lista de anotaciones
        grupo_lista = QGroupBox("📋 Anotaciones")
        layout_lista = QVBoxLayout()
        
        self.lista_anotaciones = QListWidget()
        self.lista_anotaciones.itemClicked.connect(self.seleccionar_anotacion_desde_lista)
        self.lista_anotaciones.setContextMenuPolicy(Qt.ContextMenuPolicy.CustomContextMenu)
        self.lista_anotaciones.customContextMenuRequested.connect(self._menu_contextual_lista)
        layout_lista.addWidget(self.lista_anotaciones)
        
        lista_buttons = QHBoxLayout()
        self.btn_eliminar_lista = QPushButton("🗑️ Eliminar seleccionado")
        self.btn_eliminar_lista.clicked.connect(self.eliminar_anotacion_desde_lista)
        lista_buttons.addWidget(self.btn_eliminar_lista)
        
        self.btn_limpiar_lista = QPushButton("🧹 Limpiar todo")
        self.btn_limpiar_lista.clicked.connect(self.viewer.limpiar)
        lista_buttons.addWidget(self.btn_limpiar_lista)
        
        layout_lista.addLayout(lista_buttons)
        
        grupo_lista.setLayout(layout_lista)
        layout.addWidget(grupo_lista)
        
        widget.setLayout(layout)
        return widget
        
    def _crear_barra_estado(self):
        """Crea la barra de estado."""
        barra = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.label_modo = QLabel("Modo: Selección")
        layout.addWidget(self.label_modo)
        
        layout.addWidget(QLabel("|"))
        
        self.label_progreso = QLabel("Listo")
        layout.addWidget(self.label_progreso)
        
        layout.addStretch()
        
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setMaximumWidth(200)
        layout.addWidget(self.progress_bar)
        
        barra.setLayout(layout)
        return barra
        
    def _conectar_senales(self):
        """Conecta las señales entre componentes."""
        self.viewer.anotacion_creada.connect(self.anotacion_creada)
        self.viewer.anotacion_modificada.connect(self.anotacion_modificada)
        self.viewer.anotacion_eliminada.connect(self.anotacion_eliminada)
        self.viewer.zoom_cambiado.connect(self.actualizar_label_zoom)
        self.viewer.modo_cambiado.connect(self.actualizar_modo)
        
    def anotacion_creada(self, anotacion):
        """Maneja cuando se crea una nueva anotación."""
        self.actualizar_lista_anotaciones()
        self.modificado = True
        self.actualizar_info_imagen()
        
    def anotacion_modificada(self, anotacion):
        """Maneja cuando se modifica una anotación."""
        self.actualizar_lista_anotaciones()
        self.modificado = True
        
    def anotacion_eliminada(self, indice):
        """Maneja cuando se elimina una anotación."""
        self.actualizar_lista_anotaciones()
        self.modificado = True
        self.actualizar_info_imagen()
        
    def _menu_contextual_lista(self, pos):
        """Muestra menú contextual en la lista de anotaciones."""
        item = self.lista_anotaciones.itemAt(pos)
        if not item:
            return
            
        menu = QMenu()
        eliminar_action = menu.addAction("🗑️ Eliminar")
        
        action = menu.exec(self.lista_anotaciones.mapToGlobal(pos))
        
        if action == eliminar_action:
            self.eliminar_anotacion_desde_lista()
            
    def eliminar_anotacion_desde_lista(self):
        """Elimina la anotación seleccionada en la lista."""
        fila = self.lista_anotaciones.currentRow()
        if fila >= 0:
            self.viewer.eliminar_anotacion(fila)
            
    def actualizar_modo(self, modo):
        """Actualiza la UI según el modo."""
        self.btn_modo_dibujo.setChecked(modo == "dibujo")
        self.btn_modo_seleccion.setChecked(modo == "seleccion")
        self.label_modo.setText(f"Modo: {'Dibujo' if modo == 'dibujo' else 'Selección'}")
        
    def actualizar_coordenadas(self, x_norm, y_norm):
        """Actualiza las coordenadas normalizadas en la barra de estado."""
        self.label_coords.setText(f"({x_norm:.3f}, {y_norm:.3f})")
    
    def cargar_dataset_yolo(self):
        """Carga un dataset en formato YOLO respetando su estructura."""
        ruta = QFileDialog.getExistingDirectory(
            self, "Seleccionar carpeta del dataset YOLO",
            str(self.config.ruta_datos) if hasattr(self.config, 'ruta_datos') else "datos"
        )
        
        if not ruta:
            return
            
        self.ruta_dataset = Path(ruta)
        self.setCursor(Qt.CursorShape.WaitCursor)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        
        try:
            # Cargar data.yaml
            yaml_path = self.ruta_dataset / "data.yaml"
            clases = []
            mapa_clases = {}
            
            if yaml_path.exists():
                try:
                    with open(yaml_path, 'r', encoding='utf-8') as f:
                        data = yaml.safe_load(f)
                    
                    clases = data.get('names', [])
                    if clases:
                        self.lista_clases = clases
                        self.combo_clases.clear()
                        self.combo_clases.addItems(self.lista_clases)
                        self.clase_actual = self.lista_clases[0] if self.lista_clases else ""
                        mapa_clases = {nombre: i for i, nombre in enumerate(self.lista_clases)}
                        
                    logger.info(f"Clases cargadas: {clases}")
                except Exception as e:
                    logger.error(f"Error cargando data.yaml: {e}")
            
            # Buscar imágenes en estructura YOLO
            imagenes = []
            ruta_imagenes = None
            ruta_etiquetas = None
            
            posibles_estructuras = [
                (self.ruta_dataset / "images" / "train", self.ruta_dataset / "labels" / "train"),
                (self.ruta_dataset / "images" / "val", self.ruta_dataset / "labels" / "val"),
                (self.ruta_dataset / "train" / "images", self.ruta_dataset / "train" / "labels"),
                (self.ruta_dataset / "val" / "images", self.ruta_dataset / "val" / "labels"),
            ]
            
            for img_dir, lbl_dir in posibles_estructuras:
                if img_dir.exists():
                    for ext in ['*.jpg', '*.jpeg', '*.png', '*.bmp']:
                        imagenes.extend(img_dir.glob(ext))
                        imagenes.extend(img_dir.glob(ext.upper()))
                    
                    if imagenes:
                        ruta_imagenes = img_dir
                        ruta_etiquetas = lbl_dir if lbl_dir.exists() else img_dir
                        break
            
            # Si no se encontró, buscar en toda la carpeta
            if not imagenes:
                for ext in ['*.jpg', '*.jpeg', '*.png']:
                    imagenes.extend(self.ruta_dataset.rglob(ext))
                ruta_imagenes = self.ruta_dataset
                ruta_etiquetas = self.ruta_dataset
            
            self.imagenes = sorted(list(set(imagenes)))
            
            if not self.imagenes:
                QMessageBox.warning(self, "Sin imágenes", "No se encontraron imágenes")
                return
            
            self.estructura_dataset = {
                'tipo': 'yolo',
                'ruta_imagenes': ruta_imagenes,
                'ruta_etiquetas': ruta_etiquetas,
                'clases': self.lista_clases,
                'mapa_clases': mapa_clases
            }
            
            # Cargar anotaciones
            self.cache_anotaciones = {}
            imagenes_con_anotaciones = 0
            
            for img_path in self.imagenes:
                txt_path = self._buscar_archivo_anotacion(img_path)
                
                if txt_path and txt_path.exists():
                    anotaciones = self._cargar_anotaciones(txt_path, mapa_clases)
                    if anotaciones:
                        self.cache_anotaciones[img_path] = anotaciones
                        imagenes_con_anotaciones += 1
            
            # Actualizar UI
            self._actualizar_lista_imagenes()
            
            self.indice_actual = 0
            self.spin_imagen.setMaximum(len(self.imagenes))
            self.label_total_imagenes.setText(f"/ {len(self.imagenes)}")
            
            info_text = f"📁 Dataset: {self.ruta_dataset.name}\n📸 {len(self.imagenes)} imágenes\n🏷️ {len(self.lista_clases)} clases"
            self.label_info_dataset.setText(info_text)
            
            self.cargar_imagen_actual()
            self.actualizar_estadisticas()
            
            total_anotaciones = sum(len(a) for a in self.cache_anotaciones.values())
            
            QMessageBox.information(
                self, "Dataset cargado",
                f"✅ Dataset cargado correctamente\n\n"
                f"📸 Imágenes: {len(self.imagenes)}\n"
                f"🏷️ Con anotaciones: {imagenes_con_anotaciones}\n"
                f"📝 Total anotaciones: {total_anotaciones}\n"
                f"📊 Clases: {', '.join(self.lista_clases)}"
            )
            
        except Exception as e:
            logger.error(f"Error cargando dataset: {e}")
            QMessageBox.critical(self, "Error", f"No se pudo cargar el dataset:\n{str(e)}")
            
        finally:
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.progress_bar.setVisible(False)
    
    def _buscar_archivo_anotacion(self, img_path):
        """Busca el archivo de anotación para una imagen."""
        nombre_txt = img_path.with_suffix('.txt').name
        
        # Posibles ubicaciones
        posibles = [
            # Misma carpeta
            img_path.parent / nombre_txt,
            # Carpeta labels al mismo nivel
            img_path.parent.parent / "labels" / img_path.parent.name / nombre_txt,
            # Carpeta labels en raíz
            self.ruta_dataset / "labels" / img_path.parent.name / nombre_txt,
            # Búsqueda recursiva
            None
        ]
        
        for ruta in posibles:
            if ruta and ruta.exists():
                return ruta
        
        # Búsqueda recursiva como último recurso
        for txt in self.ruta_dataset.rglob(nombre_txt):
            return txt
        
        return None
    
    def _cargar_anotaciones(self, txt_path, mapa_clases):
        """Carga anotaciones desde un archivo .txt en formato YOLO."""
        anotaciones = []
        
        try:
            with open(txt_path, 'r', encoding='utf-8') as f:
                for linea in f:
                    linea = linea.strip()
                    if not linea or linea.startswith('#'):
                        continue
                    
                    partes = linea.split()
                    if len(partes) >= 5:
                        class_id = int(partes[0])
                        x_center = float(partes[1])
                        y_center = float(partes[2])
                        width = float(partes[3])
                        height = float(partes[4])
                        
                        # Validar coordenadas normalizadas YOLO
                        if not (0 <= x_center <= 1 and 0 <= y_center <= 1 and 0 <= width <= 1 and 0 <= height <= 1):
                            logger.warning(f"Coordenadas YOLO inválidas en {txt_path.name}: {linea}")
                            continue
                        
                        # Obtener nombre de clase
                        clase = f"clase_{class_id}"
                        if mapa_clases:
                            for nombre, idx in mapa_clases.items():
                                if idx == class_id:
                                    clase = nombre
                                    break
                        elif self.lista_clases and class_id < len(self.lista_clases):
                            clase = self.lista_clases[class_id]
                        
                        anotacion = {
                            'bbox': [x_center, y_center, width, height],
                            'class_id': class_id,
                            'clase': clase,
                            'confianza': float(partes[5]) if len(partes) >= 6 else 1.0
                        }
                        anotaciones.append(anotacion)
        except Exception as e:
            logger.error(f"Error en {txt_path}: {e}")
        
        return anotaciones
    
    def cargar_imagenes(self):
        """Carga imágenes desde una carpeta (sin estructura YOLO)."""
        ruta = QFileDialog.getExistingDirectory(
            self, "Seleccionar carpeta con imágenes",
            str(self.config.ruta_datos) if hasattr(self.config, 'ruta_datos') else ""
        )
        
        if not ruta:
            return
            
        self.ruta_dataset = None
        self.estructura_dataset = {'tipo': 'simple'}
        
        self.setCursor(Qt.CursorShape.WaitCursor)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)
        
        try:
            ruta_path = Path(ruta)
            self.imagenes = []
            
            for ext in ['*.jpg', '*.jpeg', '*.png', '*.bmp', '*.tif']:
                self.imagenes.extend(ruta_path.glob(ext))
                self.imagenes.extend(ruta_path.glob(ext.upper()))
                
            self.imagenes = sorted(list(set(self.imagenes)))
            
            if not self.imagenes:
                QMessageBox.warning(self, "Sin imágenes", "No se encontraron imágenes")
                return
                
            # Cargar anotaciones
            self.cache_anotaciones = {}
            for img_path in self.imagenes:
                txt_path = img_path.with_suffix('.txt')
                if txt_path.exists():
                    anotaciones = self._cargar_anotaciones(txt_path, {})
                    if anotaciones:
                        self.cache_anotaciones[img_path] = anotaciones
            
            self._actualizar_lista_imagenes()
            
            self.indice_actual = 0
            self.spin_imagen.setMaximum(len(self.imagenes))
            self.label_total_imagenes.setText(f"/ {len(self.imagenes)}")
            
            self.label_info_dataset.setText(f"📁 Carpeta: {ruta_path.name}\n📸 {len(self.imagenes)} imágenes")
            
            self.cargar_imagen_actual()
            self.actualizar_estadisticas()
            
        finally:
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.progress_bar.setVisible(False)
    
    def _actualizar_lista_imagenes(self):
        """Actualiza la lista de imágenes en la UI."""
        self.lista_imagenes.clear()
        for img_path in self.imagenes:
            item = QListWidgetItem(img_path.name)
            if img_path in self.cache_anotaciones:
                item.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_DialogApplyButton))
                item.setToolTip(f"✅ {len(self.cache_anotaciones[img_path])} anotaciones")
            else:
                item.setToolTip("⏳ Sin anotaciones")
            self.lista_imagenes.addItem(item)
    
    def cargar_imagen_actual(self):
        """Carga la imagen en el índice actual."""
        if not self.imagenes or self.indice_actual < 0 or self.indice_actual >= len(self.imagenes):
            return
            
        ruta_img = self.imagenes[self.indice_actual]
        
        self.setCursor(Qt.CursorShape.WaitCursor)
        
        try:
            # Cargar imagen
            if ruta_img in self.cache_imagenes:
                imagen = self.cache_imagenes[ruta_img]
            else:
                imagen = cv2.imread(str(ruta_img))
                if imagen is not None:
                    self.cache_imagenes[ruta_img] = imagen
                    
            if imagen is None:
                logger.error(f"No se pudo cargar: {ruta_img}")
                return
                
            self.imagen_actual = imagen
            self.ruta_imagen_actual = ruta_img
            
            # Obtener tamaño original
            alto, ancho = imagen.shape[:2]
            self.tamano_imagen_actual = (ancho, alto)
            
            # Actualizar info de tamaño
            self.label_info_tamano.setText(f"Tamaño: {ancho} x {alto}")
            
            # Enviar imagen al viewer
            self.viewer.set_imagen(imagen)
            
            # Cargar anotaciones
            if ruta_img in self.cache_anotaciones:
                self.anotaciones_actuales = self.cache_anotaciones[ruta_img]
            else:
                self.anotaciones_actuales = []
                    
            self.viewer.set_anotaciones(self.anotaciones_actuales)
            self.actualizar_lista_anotaciones()
            self.actualizar_info_imagen()
            
            # Actualizar UI
            self.spin_imagen.setValue(self.indice_actual + 1)
            self.lista_imagenes.setCurrentRow(self.indice_actual)
            
            self.modificado = False
            
        finally:
            self.setCursor(Qt.CursorShape.ArrowCursor)
    
    def actualizar_info_imagen(self):
        """Actualiza la información de la imagen actual."""
        if self.anotaciones_actuales:
            self.label_info_anotaciones.setText(f"Anotaciones: {len(self.anotaciones_actuales)}")
        else:
            self.label_info_anotaciones.setText("Anotaciones: 0")
    
    def guardar_anotaciones(self):
        """Guarda las anotaciones en formato YOLO."""
        if not self.ruta_imagen_actual:
            return
            
        anotaciones = self.viewer.obtener_anotaciones()
        
        # Determinar ruta de guardado
        if self.estructura_dataset and self.estructura_dataset.get('ruta_etiquetas'):
            txt_path = self.estructura_dataset['ruta_etiquetas'] / self.ruta_imagen_actual.with_suffix('.txt').name
        else:
            txt_path = self.ruta_imagen_actual.with_suffix('.txt')
        
        try:
            txt_path.parent.mkdir(parents=True, exist_ok=True)
            
            with open(txt_path, 'w', encoding='utf-8') as f:
                for anot in anotaciones:
                    class_id = 0
                    if self.estructura_dataset and self.estructura_dataset.get('mapa_clases'):
                        class_id = self.estructura_dataset['mapa_clases'].get(anot['clase'], 0)
                    elif self.lista_clases and anot['clase'] in self.lista_clases:
                        class_id = self.lista_clases.index(anot['clase'])
                    
                    # Formato YOLO: class_id x_center y_center width height
                    x_center, y_center, width, height = anot['bbox']
                    f.write(f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}\n")
            
            # Actualizar caché
            self.cache_anotaciones[self.ruta_imagen_actual] = anotaciones
            self.anotaciones_actuales = anotaciones
            self.modificado = False
            
            # Actualizar icono en lista
            item = self.lista_imagenes.item(self.indice_actual)
            if item:
                if anotaciones:
                    item.setIcon(self.style().standardIcon(self.style().StandardPixmap.SP_DialogApplyButton))
                    item.setToolTip(f"✅ {len(anotaciones)} anotaciones")
                else:
                    item.setIcon(QIcon())
                    item.setToolTip("⏳ Sin anotaciones")
            
            self.actualizar_estadisticas()
            self.actualizar_info_imagen()
            self.mostrar_mensaje_temporal(f"✅ Guardado en: {txt_path.name}")
            
        except Exception as e:
            logger.error(f"Error guardando: {e}")
            QMessageBox.critical(self, "Error", f"No se pudo guardar:\n{str(e)}")
    
    def ir_a_imagen(self, indice):
        """Navega a la imagen en el índice especificado."""
        if indice < 0 or indice >= len(self.imagenes):
            return
            
        if self.check_auto_save.isChecked() and self.modificado:
            self.guardar_anotaciones()
            
        self.indice_actual = indice
        self.cargar_imagen_actual()
    
    def ir_a_indice(self, valor):
        """Navega a la imagen por número."""
        self.ir_a_imagen(valor - 1)
    
    def imagen_anterior(self):
        """Navega a la imagen anterior."""
        if self.indice_actual > 0:
            self.ir_a_imagen(self.indice_actual - 1)
    
    def imagen_siguiente(self):
        """Navega a la imagen siguiente."""
        if self.indice_actual < len(self.imagenes) - 1:
            self.ir_a_imagen(self.indice_actual + 1)
    
    def cambiar_modo(self, modo):
        """Cambia el modo del visualizador."""
        if hasattr(self.viewer, 'cambiar_modo'):
            self.viewer.cambiar_modo(modo)
    
    def cambiar_clase_actual(self, clase):
        """Cambia la clase actual."""
        self.clase_actual = clase
    
    def obtener_clase_actual(self):
        """Retorna la clase actual."""
        return self.clase_actual
    
    def obtener_lista_clases(self):
        """Retorna la lista de clases."""
        return self.lista_clases
    
    def gestionar_clases(self):
        """Abre el diálogo de gestión de clases."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Gestionar Clases")
        dialog.setModal(True)
        layout = QVBoxLayout()
        
        lista = QListWidget()
        lista.addItems(self.lista_clases)
        layout.addWidget(lista)
        
        btn_nueva = QPushButton("➕ Nueva Clase")
        btn_editar = QPushButton("✏️ Editar")
        btn_eliminar = QPushButton("🗑️ Eliminar")
        btn_cerrar = QPushButton("Cerrar")
        
        layout_buttons = QHBoxLayout()
        layout_buttons.addWidget(btn_nueva)
        layout_buttons.addWidget(btn_editar)
        layout_buttons.addWidget(btn_eliminar)
        layout_buttons.addStretch()
        layout_buttons.addWidget(btn_cerrar)
        
        layout.addLayout(layout_buttons)
        dialog.setLayout(layout)
        
        def nueva_clase():
            texto, ok = QInputDialog.getText(dialog, "Nueva Clase", "Nombre:")
            if ok and texto and texto not in self.lista_clases:
                self.lista_clases.append(texto)
                lista.addItem(texto)
                self.combo_clases.addItem(texto)
                
        def editar_clase():
            item = lista.currentItem()
            if item:
                texto_original = item.text()
                texto, ok = QInputDialog.getText(dialog, "Editar", "Nuevo nombre:", text=texto_original)
                if ok and texto and texto != texto_original:
                    idx = self.lista_clases.index(texto_original)
                    self.lista_clases[idx] = texto
                    item.setText(texto)
                    
                    idx_combo = self.combo_clases.findText(texto_original)
                    if idx_combo >= 0:
                        self.combo_clases.setItemText(idx_combo, texto)
                        
        def eliminar_clase():
            item = lista.currentItem()
            if item:
                texto = item.text()
                if texto in self.lista_clases:
                    self.lista_clases.remove(texto)
                    lista.takeItem(lista.row(item))
                    
                    idx = self.combo_clases.findText(texto)
                    if idx >= 0:
                        self.combo_clases.removeItem(idx)
                        
        btn_nueva.clicked.connect(nueva_clase)
        btn_editar.clicked.connect(editar_clase)
        btn_eliminar.clicked.connect(eliminar_clase)
        btn_cerrar.clicked.connect(dialog.accept)
        
        dialog.exec()
    
    def eliminar_anotacion_seleccionada(self):
        """Elimina la anotación seleccionada."""
        self.viewer.eliminar_anotacion_seleccionada()
        self.modificado = True
    
    def cambiar_opacidad(self, valor):
        """Cambia la opacidad de los bounding boxes."""
        self.viewer.color_bbox.setAlpha(valor)
        self.viewer.color_seleccion.setAlpha(valor)
        self.viewer.color_hover.setAlpha(valor)
        self.viewer.update()
    
    def cambiar_grosor(self, valor):
        """Cambia el grosor de las líneas."""
        self.viewer.grosor_linea = valor
        self.viewer.update()
    
    def actualizar_lista_anotaciones(self):
        """Actualiza la lista de anotaciones."""
        self.lista_anotaciones.clear()
        anotaciones = self.viewer.obtener_anotaciones()
        
        for i, anot in enumerate(anotaciones):
            texto = f"{i+1}. {anot['clase']}"
            item = QListWidgetItem(texto)
            
            if i == self.viewer.seleccion_actual:
                font = QFont()
                font.setBold(True)
                item.setFont(font)
                item.setBackground(QColor(255, 255, 0, 50))
                
            self.lista_anotaciones.addItem(item)
    
    def seleccionar_anotacion_desde_lista(self, item):
        """Selecciona una anotación desde la lista."""
        idx = self.lista_anotaciones.row(item)
        self.viewer.seleccion_actual = idx
        self.viewer.update()
        self.actualizar_lista_anotaciones()
    
    def actualizar_label_zoom(self, escala):
        """Actualiza el label de zoom."""
        porcentaje = int(escala * 100)
        self.label_zoom.setText(f"{porcentaje}%")
    
    def actualizar_estadisticas(self):
        """Actualiza las estadísticas."""
        total_imagenes = len(self.imagenes)
        imagenes_con_anotaciones = len(self.cache_anotaciones)
        total_bboxes = sum(len(a) for a in self.cache_anotaciones.values())
        
        self.label_stats_imagenes.setText(f"Total: {total_imagenes}")
        self.label_stats_anotadas.setText(f"Anotadas: {imagenes_con_anotaciones}")
        self.label_stats_bboxes.setText(f"Bboxes: {total_bboxes}")
        self.label_stats_clases.setText(f"Clases: {len(self.lista_clases)}")
    
    def mostrar_mensaje_temporal(self, mensaje, tiempo=2000):
        """Muestra un mensaje temporal."""
        self.label_progreso.setText(mensaje)
        QTimer.singleShot(tiempo, lambda: self.label_progreso.setText("Listo"))
    
    def exportar_dataset(self):
        """Exporta el dataset actual como nuevo dataset YOLO."""
        if not self.imagenes:
            QMessageBox.warning(self, "Sin datos", "No hay imágenes para exportar")
            return
            
        nombre, ok = QInputDialog.getText(
            self, "Exportar Dataset",
            "Nombre del nuevo dataset:",
            text="dataset_exportado"
        )
        
        if not ok or not nombre:
            return
            
        self.setCursor(Qt.CursorShape.WaitCursor)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, len(self.imagenes))
        
        try:
            if self.modificado:
                self.guardar_anotaciones()
            
            base_path = Path("datos") / nombre
            train_img = base_path / "images" / "train"
            train_lbl = base_path / "labels" / "train"
            val_img = base_path / "images" / "val"
            val_lbl = base_path / "labels" / "val"
            
            for carpeta in [train_img, train_lbl, val_img, val_lbl]:
                carpeta.mkdir(parents=True, exist_ok=True)
            
            indices = list(range(len(self.imagenes)))
            random.shuffle(indices)
            split_idx = int(len(indices) * 0.8)
            train_indices = indices[:split_idx]
            val_indices = indices[split_idx:]
            
            mapa_clases = {clase: i for i, clase in enumerate(self.lista_clases)}
            
            # Exportar train
            for idx, i in enumerate(train_indices):
                img_path = self.imagenes[i]
                shutil.copy2(img_path, train_img / img_path.name)
                
                if img_path in self.cache_anotaciones:
                    anotaciones = self.cache_anotaciones[img_path]
                    if anotaciones:
                        txt_path = train_lbl / img_path.with_suffix('.txt').name
                        with open(txt_path, 'w', encoding='utf-8') as f:
                            for anot in anotaciones:
                                class_id = mapa_clases.get(anot['clase'], 0)
                                x_center, y_center, width, height = anot['bbox']
                                f.write(f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}\n")
                
                self.progress_bar.setValue(idx + 1)
                QApplication.processEvents()
            
            # Exportar val
            for idx, i in enumerate(val_indices):
                img_path = self.imagenes[i]
                shutil.copy2(img_path, val_img / img_path.name)
                
                if img_path in self.cache_anotaciones:
                    anotaciones = self.cache_anotaciones[img_path]
                    if anotaciones:
                        txt_path = val_lbl / img_path.with_suffix('.txt').name
                        with open(txt_path, 'w', encoding='utf-8') as f:
                            for anot in anotaciones:
                                class_id = mapa_clases.get(anot['clase'], 0)
                                x_center, y_center, width, height = anot['bbox']
                                f.write(f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}\n")
                
                self.progress_bar.setValue(split_idx + idx + 1)
                QApplication.processEvents()
            
            # Crear data.yaml
            yaml_content = f"""# Dataset: {nombre}
path: {base_path.absolute().as_posix()}
train: images/train
val: images/val

nc: {len(self.lista_clases)}
names: {self.lista_clases}
"""
            with open(base_path / "data.yaml", "w", encoding='utf-8') as f:
                f.write(yaml_content)
            
            QMessageBox.information(
                self, "Exportación completada",
                f"✅ Dataset '{nombre}' exportado\n\n"
                f"📁 Train: {len(train_indices)} imágenes\n"
                f"📁 Val: {len(val_indices)} imágenes\n"
                f"📍 {base_path}"
            )
            
        except Exception as e:
            logger.error(f"Error exportando: {e}")
            QMessageBox.critical(self, "Error", f"No se pudo exportar:\n{str(e)}")
            
        finally:
            self.setCursor(Qt.CursorShape.ArrowCursor)
            self.progress_bar.setVisible(False)
    
    def keyPressEvent(self, event):
        """Maneja eventos de teclado."""
        key = event.key()
        
        if key == Qt.Key.Key_N and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.imagen_siguiente()
        elif key == Qt.Key.Key_P and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.imagen_anterior()
        elif key == Qt.Key.Key_S and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
            self.guardar_anotaciones()
        else:
            super().keyPressEvent(event)