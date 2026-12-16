# app/interfaz_grafica/widgets_anotacion.py

from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QListWidget, QListWidgetItem,
                             QTableWidget, QTableWidgetItem, QHeaderView,
                             QGroupBox, QSpinBox, QDoubleSpinBox, QCheckBox,
                             QMessageBox, QMenu, QApplication)
from PyQt6.QtCore import Qt, pyqtSignal, QRectF, QPointF
from PyQt6.QtGui import (QPainter, QPen, QBrush, QColor, QFont,
                         QMouseEvent, QPixmap, QImage, QPainterPath)
import cv2
import numpy as np
from pathlib import Path


class BoundingBoxItem:
    """Representa una anotación de bounding box."""
    
    # Constantes para puntos de control
    ESQUINA_SUP_IZQ = 0
    ESQUINA_SUP_DER = 1
    ESQUINA_INF_IZQ = 2
    ESQUINA_INF_DER = 3
    CENTRO_SUP = 4
    CENTRO_INF = 5
    CENTRO_IZQ = 6
    CENTRO_DER = 7
    NINGUNO = -1
    
    def __init__(self, x1, y1, x2, y2, clase, color=None, confianza=1.0):
        self.x1 = x1
        self.y1 = y1
        self.x2 = x2
        self.y2 = y2
        self.clase = clase
        self.color = color or (0, 255, 0)
        self.confianza = confianza
        self.seleccionado = False
        self.id = id(self)
        self.punto_redimension_activo = self.NINGUNO
    
    @property
    def ancho(self):
        return abs(self.x2 - self.x1)
    
    @property
    def alto(self):
        return abs(self.y2 - self.y1)
    
    @property
    def centro(self):
        return ((self.x1 + self.x2) / 2, (self.y1 + self.y2) / 2)
    
    @property
    def area(self):
        return self.ancho * self.alto
    
    def contiene_punto(self, x, y, margen=5):
        """Verificar si un punto está dentro del bbox (con margen)."""
        x_min = min(self.x1, self.x2)
        x_max = max(self.x1, self.x2)
        y_min = min(self.y1, self.y2)
        y_max = max(self.y1, self.y2)
        
        return (x_min - margen <= x <= x_max + margen and
                y_min - margen <= y <= y_max + margen)
    
    def obtener_punto_control(self, x, y, img_ancho, img_alto, tolerancia=15):
        """
        Determinar qué punto de control está cerca de las coordenadas (x,y).
        Retorna el índice del punto de control o NINGUNO.
        """
        x_min = min(self.x1, self.x2)
        x_max = max(self.x1, self.x2)
        y_min = min(self.y1, self.y2)
        y_max = max(self.y1, self.y2)
        
        # Calcular posición de los puntos de control en coordenadas de imagen
        puntos = [
            (x_min, y_min),                          # ESQUINA_SUP_IZQ
            (x_max, y_min),                          # ESQUINA_SUP_DER
            (x_min, y_max),                          # ESQUINA_INF_IZQ
            (x_max, y_max),                          # ESQUINA_INF_DER
            ((x_min + x_max) / 2, y_min),            # CENTRO_SUP
            ((x_min + x_max) / 2, y_max),            # CENTRO_INF
            (x_min, (y_min + y_max) / 2),            # CENTRO_IZQ
            (x_max, (y_min + y_max) / 2)             # CENTRO_DER
        ]
        
        # Verificar distancia a cada punto
        for i, (px, py) in enumerate(puntos):
            distancia = np.sqrt((x - px) ** 2 + (y - py) ** 2)
            if distancia <= tolerancia:
                return i
        
        return self.NINGUNO
    
    def redimensionar(self, dx1, dy1, dx2, dy2, punto_control):
        """
        Redimensionar el bounding box según el punto de control activo.
        
        Args:
            dx1, dy1: Cambio para la esquina superior izquierda
            dx2, dy2: Cambio para la esquina inferior derecha
            punto_control: Índice del punto de control activo
        """
        # Asegurar que x1 <= x2 y y1 <= y2
        x_min = min(self.x1, self.x2)
        x_max = max(self.x1, self.x2)
        y_min = min(self.y1, self.y2)
        y_max = max(self.y1, self.y2)
        
        # Redimensionar según el punto de control
        if punto_control == self.ESQUINA_SUP_IZQ:  # Esquina superior izquierda
            x_min += dx1
            y_min += dy1
        elif punto_control == self.ESQUINA_SUP_DER:  # Esquina superior derecha
            x_max += dx2
            y_min += dy1
        elif punto_control == self.ESQUINA_INF_IZQ:  # Esquina inferior izquierda
            x_min += dx1
            y_max += dy2
        elif punto_control == self.ESQUINA_INF_DER:  # Esquina inferior derecha
            x_max += dx2
            y_max += dy2
        elif punto_control == self.CENTRO_SUP:  # Centro superior
            y_min += dy1
        elif punto_control == self.CENTRO_INF:  # Centro inferior
            y_max += dy2
        elif punto_control == self.CENTRO_IZQ:  # Centro izquierdo
            x_min += dx1
        elif punto_control == self.CENTRO_DER:  # Centro derecho
            x_max += dx2
        
        # Asegurar dimensiones mínimas
        if x_max - x_min < 5:
            if punto_control in [self.ESQUINA_SUP_IZQ, self.CENTRO_IZQ]:
                x_min = x_max - 5
            elif punto_control in [self.ESQUINA_SUP_DER, self.CENTRO_DER]:
                x_max = x_min + 5
        
        if y_max - y_min < 5:
            if punto_control in [self.ESQUINA_SUP_IZQ, self.CENTRO_SUP]:
                y_min = y_max - 5
            elif punto_control in [self.ESQUINA_INF_IZQ, self.CENTRO_INF]:
                y_max = y_min + 5
        
        # Actualizar coordenadas manteniendo la orientación original
        if self.x1 <= self.x2:
            self.x1 = x_min
            self.x2 = x_max
        else:
            self.x1 = x_max
            self.x2 = x_min
        
        if self.y1 <= self.y2:
            self.y1 = y_min
            self.y2 = y_max
        else:
            self.y1 = y_max
            self.y2 = y_min
    
    def mover(self, dx, dy):
        """Mover el bounding box completo."""
        self.x1 += dx
        self.y1 += dy
        self.x2 += dx
        self.y2 += dy
    
    def a_formato_yolo(self, img_ancho, img_alto):
        """Convertir a formato YOLO (normalizado)."""
        x_centro = ((self.x1 + self.x2) / 2) / img_ancho
        y_centro = ((self.y1 + self.y2) / 2) / img_alto
        ancho_norm = abs(self.x2 - self.x1) / img_ancho
        alto_norm = abs(self.y2 - self.y1) / img_alto
        
        return x_centro, y_centro, ancho_norm, alto_norm
    
    @classmethod
    def desde_formato_yolo(cls, clase_id, x_centro, y_centro, ancho_norm, alto_norm, 
                           img_ancho, img_alto, color=None):
        """Crear desde formato YOLO (normalizado)."""
        ancho = ancho_norm * img_ancho
        alto = alto_norm * img_alto
        x1 = int((x_centro * img_ancho) - ancho / 2)
        y1 = int((y_centro * img_alto) - alto / 2)
        x2 = int((x_centro * img_ancho) + ancho / 2)
        y2 = int((y_centro * img_alto) + alto / 2)
        
        return cls(x1, y1, x2, y2, str(clase_id), color)


class AnnotationCanvas(QWidget):
    """Canvas personalizado para dibujar anotaciones."""
    
    # Señales
    bbox_creado = pyqtSignal(BoundingBoxItem)
    bbox_seleccionado = pyqtSignal(BoundingBoxItem)
    bbox_modificado = pyqtSignal(BoundingBoxItem)
    bbox_eliminado = pyqtSignal(BoundingBoxItem)
    punto_clickeado = pyqtSignal(int, int)  # x, y en coordenadas imagen
    
    # Modos de operación
    MODO_SELECCION = 0
    MODO_DIBUJO = 1
    MODO_ZOOM = 2
    MODO_PAN = 3
    
    def __init__(self, parent=None):
        super().__init__(parent)
        
        self.setMinimumSize(400, 300)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        
        # Imagen
        self.pixmap_original = None
        self.pixmap_escalado = None
        self.imagen_path = None
        self.imagen_dimensiones = (0, 0)
        
        # Anotaciones
        self.anotaciones = []
        self.anotacion_seleccionada = None
        self.indice_redimension = BoundingBoxItem.NINGUNO
        
        # Estado
        self.modo = self.MODO_SELECCION
        self.dibujando = False
        self.dibujo_inicio = None
        self.dibujo_fin = None
        self.arrastrando = False
        self.arrastre_inicio = None
        self.zoom_factor = 1.0
        self.offset = QPointF(0, 0)
        
        # Colores
        self.color_seleccion = QColor(0, 120, 215)  # Azul
        self.color_resaltado = QColor(255, 165, 0)  # Naranja
        
        # Opciones de visualización
        self.mostrar_etiquetas = True
        self.mostrar_coordenadas = True
        
        self._actualizar_estilo()
    
    def _actualizar_estilo(self):
        """Actualizar estilo del canvas."""
        self.setStyleSheet("""
            AnnotationCanvas {
                border: 2px solid #3498db;
                background-color: #2c3e50;
                border-radius: 4px;
            }
        """)
    
    def set_imagen(self, imagen_path, pixmap):
        """Establecer la imagen a anotar."""
        self.imagen_path = imagen_path
        self.pixmap_original = pixmap
        
        if pixmap:
            self.imagen_dimensiones = (pixmap.width(), pixmap.height())
            self._escalar_imagen()
            self.anotaciones.clear()
            self.anotacion_seleccionada = None
        
        self.update()
    
    def _escalar_imagen(self):
        """Escalar imagen para que quepa en el canvas."""
        if not self.pixmap_original:
            return
        
        # Escalar manteniendo aspecto
        self.pixmap_escalado = self.pixmap_original.scaled(
            self.size(),
            Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
    
    def cargar_anotaciones_yolo(self, archivo_txt, mapa_clases):
        """Cargar anotaciones desde archivo YOLO."""
        if not self.imagen_dimensiones or not (self.imagen_dimensiones[0] and self.imagen_dimensiones[1]):
            return []
        
        img_ancho, img_alto = self.imagen_dimensiones
        nuevas_anotaciones = []
        
        try:
            if archivo_txt.exists():
                with open(archivo_txt, 'r') as f:
                    for linea in f:
                        partes = linea.strip().split()
                        if len(partes) >= 5:
                            clase_id = int(partes[0])
                            x_centro = float(partes[1])
                            y_centro = float(partes[2])
                            ancho = float(partes[3])
                            alto = float(partes[4])
                            
                            nombre_clase = mapa_clases.get(clase_id, f"clase_{clase_id}")
                            color = self._color_para_clase(nombre_clase)
                            
                            bbox = BoundingBoxItem.desde_formato_yolo(
                                clase_id, x_centro, y_centro, ancho, alto,
                                img_ancho, img_alto, color
                            )
                            bbox.clase = nombre_clase
                            nuevas_anotaciones.append(bbox)
        except Exception as e:
            print(f"Error cargando anotaciones: {e}")
        
        self.anotaciones = nuevas_anotaciones
        self.update()
        return nuevas_anotaciones
    
    def guardar_anotaciones_yolo(self, archivo_txt, mapa_clases_inverso):
        """Guardar anotaciones en formato YOLO."""
        if not self.imagen_dimensiones or not (self.imagen_dimensiones[0] and self.imagen_dimensiones[1]):
            return False
        
        img_ancho, img_alto = self.imagen_dimensiones
        
        try:
            with open(archivo_txt, 'w') as f:
                for bbox in self.anotaciones:
                    clase_id = mapa_clases_inverso.get(bbox.clase, 0)
                    x_centro, y_centro, ancho_norm, alto_norm = bbox.a_formato_yolo(img_ancho, img_alto)
                    
                    # Asegurar que estén en rango [0, 1]
                    x_centro = max(0, min(1, x_centro))
                    y_centro = max(0, min(1, y_centro))
                    ancho_norm = max(0, min(1, ancho_norm))
                    alto_norm = max(0, min(1, alto_norm))
                    
                    f.write(f"{clase_id} {x_centro:.6f} {y_centro:.6f} {ancho_norm:.6f} {alto_norm:.6f}\n")
            return True
        except Exception as e:
            print(f"Error guardando anotaciones: {e}")
            return False
    
    def _color_para_clase(self, clase):
        """Generar color consistente para una clase."""
        import hashlib
        hash_obj = hashlib.md5(clase.encode())
        hash_int = int(hash_obj.hexdigest(), 16)
        
        r = (hash_int & 0xFF) % 200 + 55
        g = ((hash_int >> 8) & 0xFF) % 200 + 55
        b = ((hash_int >> 16) & 0xFF) % 200 + 55
        
        return (r, g, b)
    
    def coordenadas_imagen(self, x, y):
        """Convertir coordenadas del widget a coordenadas de imagen."""
        if not self.pixmap_escalado:
            return (0, 0)
        
        # Calcular área donde se dibuja la imagen (centrada)
        w_widget = self.width()
        h_widget = self.height()
        w_img = self.pixmap_escalado.width()
        h_img = self.pixmap_escalado.height()
        
        x_offset = (w_widget - w_img) // 2
        y_offset = (h_widget - h_img) // 2
        
        # Verificar si el clic está dentro de la imagen
        if x < x_offset or x > x_offset + w_img or y < y_offset or y > y_offset + h_img:
            return None
        
        # Coordenadas en la imagen escalada
        x_img_norm = (x - x_offset) / w_img
        y_img_norm = (y - y_offset) / h_img
        
        # Coordenadas en la imagen original
        x_orig = int(x_img_norm * self.imagen_dimensiones[0])
        y_orig = int(y_img_norm * self.imagen_dimensiones[1])
        
        # Asegurar límites
        x_orig = max(0, min(x_orig, self.imagen_dimensiones[0] - 1))
        y_orig = max(0, min(y_orig, self.imagen_dimensiones[1] - 1))
        
        return (x_orig, y_orig)
    
    def coordenadas_widget(self, x_img, y_img):
        """Convertir coordenadas de imagen a coordenadas del widget."""
        if not self.pixmap_escalado:
            return (0, 0)
        
        w_widget = self.width()
        h_widget = self.height()
        w_img = self.pixmap_escalado.width()
        h_img = self.pixmap_escalado.height()
        
        x_offset = (w_widget - w_img) // 2
        y_offset = (h_widget - h_img) // 2
        
        x_img_norm = x_img / self.imagen_dimensiones[0]
        y_img_norm = y_img / self.imagen_dimensiones[1]
        
        x_widget = x_offset + x_img_norm * w_img
        y_widget = y_offset + y_img_norm * h_img
        
        return (int(x_widget), int(y_widget))
    
    def paintEvent(self, event):
        """Dibujar el canvas."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # Fondo
        painter.fillRect(self.rect(), QColor(44, 62, 80))
        
        if self.pixmap_escalado:
            # Dibujar imagen centrada
            w_widget = self.width()
            h_widget = self.height()
            w_img = self.pixmap_escalado.width()
            h_img = self.pixmap_escalado.height()
            
            x_offset = (w_widget - w_img) // 2
            y_offset = (h_widget - h_img) // 2
            
            painter.drawPixmap(x_offset, y_offset, self.pixmap_escalado)
            
            # Dibujar anotaciones
            for bbox in self.anotaciones:
                self._dibujar_bbox(painter, bbox, x_offset, y_offset, w_img, h_img)
            
            # Dibujar rectángulo en progreso
            if self.dibujando and self.dibujo_inicio and self.dibujo_fin:
                x1, y1 = self.dibujo_inicio
                x2, y2 = self.dibujo_fin
                
                # Asegurar coordenadas positivas
                x = min(x1, x2)
                y = min(y1, y2)
                w = abs(x2 - x1)
                h = abs(y2 - y1)
                
                painter.setPen(QPen(QColor(255, 255, 255), 2, Qt.PenStyle.DashLine))
                painter.setBrush(QBrush(QColor(255, 255, 255, 30)))
                painter.drawRect(x, y, w, h)
            
            # Dibujar información
            painter.setPen(QPen(QColor(255, 255, 255), 1))
            painter.setFont(QFont("Arial", 10))
            painter.drawText(10, 30, f"📏 {self.imagen_dimensiones[0]}x{self.imagen_dimensiones[1]}")
            painter.drawText(10, 50, f"📌 {len(self.anotaciones)} anotaciones")
    
    def _dibujar_bbox(self, painter, bbox, x_offset, y_offset, w_img, h_img):
        """Dibujar un bounding box en el canvas."""
        # Obtener coordenadas ordenadas (mínimo y máximo)
        x1_img = min(bbox.x1, bbox.x2)
        x2_img = max(bbox.x1, bbox.x2)
        y1_img = min(bbox.y1, bbox.y2)
        y2_img = max(bbox.y1, bbox.y2)
        
        # Convertir coordenadas de imagen a widget
        x1_w = x_offset + (x1_img / self.imagen_dimensiones[0]) * w_img
        y1_w = y_offset + (y1_img / self.imagen_dimensiones[1]) * h_img
        x2_w = x_offset + (x2_img / self.imagen_dimensiones[0]) * w_img
        y2_w = y_offset + (y2_img / self.imagen_dimensiones[1]) * h_img
        
        color = QColor(*bbox.color)
        
        # Seleccionado/resaltado
        if bbox == self.anotacion_seleccionada:
            painter.setPen(QPen(self.color_resaltado, 3))
            painter.setBrush(QBrush(color.lighter(150), Qt.BrushStyle.NoBrush))
        else:
            painter.setPen(QPen(color, 2))
            painter.setBrush(QBrush(color.lighter(180), Qt.BrushStyle.NoBrush))
        
        # Dibujar rectángulo
        painter.drawRect(int(x1_w), int(y1_w), int(x2_w - x1_w), int(y2_w - y1_w))
        
        # Dibujar etiqueta
        if self.mostrar_etiquetas:
            texto = bbox.clase
            if self.mostrar_coordenadas:
                texto += f" ({bbox.confianza:.2f})"
            
            painter.setPen(QPen(Qt.GlobalColor.white, 1))
            painter.setBrush(QBrush(color.darker(150)))
            
            metrics = painter.fontMetrics()
            ancho_texto = metrics.horizontalAdvance(texto) + 10
            alto_texto = metrics.height() + 4
            
            # Fondo del texto
            painter.drawRect(int(x1_w), int(y1_w - alto_texto), ancho_texto, alto_texto)
            
            # Texto
            painter.setPen(QPen(Qt.GlobalColor.white))
            painter.drawText(int(x1_w + 5), int(y1_w - 5), texto)
        
        # Dibujar puntos de control si está seleccionado
        if bbox == self.anotacion_seleccionada:
            painter.setPen(QPen(Qt.GlobalColor.white, 2))
            painter.setBrush(QBrush(Qt.GlobalColor.white))
            
            puntos = [
                (x1_w, y1_w), (x2_w, y1_w), (x1_w, y2_w), (x2_w, y2_w),  # Esquinas
                ((x1_w + x2_w) / 2, y1_w), ((x1_w + x2_w) / 2, y2_w),    # Centros superior/inferior
                (x1_w, (y1_w + y2_w) / 2), (x2_w, (y1_w + y2_w) / 2)     # Centros izquierdo/derecho
            ]
            
            for px, py in puntos:
                painter.drawEllipse(QPointF(px, py), 4, 4)
    
    def mousePressEvent(self, event):
        """Manejar presión del mouse."""
        if event.button() == Qt.MouseButton.LeftButton:
            coord = self.coordenadas_imagen(event.pos().x(), event.pos().y())
            if coord:
                x_img, y_img = coord
                
                if self.modo == self.MODO_SELECCION:
                    # Verificar si hay un punto de control cerca
                    if self.anotacion_seleccionada:
                        punto_control = self.anotacion_seleccionada.obtener_punto_control(
                            x_img, y_img, self.imagen_dimensiones[0], self.imagen_dimensiones[1]
                        )
                        if punto_control != BoundingBoxItem.NINGUNO:
                            self.indice_redimension = punto_control
                            self.arrastre_inicio = (x_img, y_img)
                            self.arrastrando = True
                            self.anotacion_seleccionada.punto_redimension_activo = punto_control
                            return
                    
                    # Buscar anotación en esta posición
                    seleccionado = None
                    for bbox in reversed(self.anotaciones):
                        if bbox.contiene_punto(x_img, y_img):
                            seleccionado = bbox
                            break
                    
                    if seleccionado:
                        self.anotacion_seleccionada = seleccionado
                        self.arrastrando = True
                        self.arrastre_inicio = (x_img, y_img)
                        self.indice_redimension = BoundingBoxItem.NINGUNO
                        self.bbox_seleccionado.emit(seleccionado)
                    else:
                        self.anotacion_seleccionada = None
                        self.dibujando = True
                        self.dibujo_inicio = (event.pos().x(), event.pos().y())
                        self.indice_redimension = BoundingBoxItem.NINGUNO
                
                elif self.modo == self.MODO_DIBUJO:
                    self.dibujando = True
                    self.dibujo_inicio = (event.pos().x(), event.pos().y())
                
                self.punto_clickeado.emit(x_img, y_img)
            
            self.update()
    
    def mouseMoveEvent(self, event):
        """Manejar movimiento del mouse."""
        if self.dibujando and self.dibujo_inicio:
            self.dibujo_fin = (event.pos().x(), event.pos().y())
            self.update()
        
        elif self.arrastrando and self.anotacion_seleccionada and self.arrastre_inicio:
            coord = self.coordenadas_imagen(event.pos().x(), event.pos().y())
            if coord:
                x_img, y_img = coord
                x_ant, y_ant = self.arrastre_inicio
                
                if self.indice_redimension != BoundingBoxItem.NINGUNO:
                    # Redimensionar
                    dx1 = x_img - x_ant if self.indice_redimension in [0, 2, 6] else 0
                    dy1 = y_img - y_ant if self.indice_redimension in [0, 1, 4] else 0
                    dx2 = x_img - x_ant if self.indice_redimension in [1, 3, 7] else 0
                    dy2 = y_img - y_ant if self.indice_redimension in [2, 3, 5] else 0
                    
                    self.anotacion_seleccionada.redimensionar(
                        dx1, dy1, dx2, dy2, self.indice_redimension
                    )
                else:
                    # Mover
                    dx = x_img - x_ant
                    dy = y_img - y_ant
                    self.anotacion_seleccionada.mover(dx, dy)
                
                self.arrastre_inicio = (x_img, y_img)
                self.bbox_modificado.emit(self.anotacion_seleccionada)
                self.update()
    
    def mouseReleaseEvent(self, event):
        """Manejar liberación del mouse."""
        if event.button() == Qt.MouseButton.LeftButton:
            if self.dibujando and self.dibujo_inicio and self.dibujo_fin:
                coord_inicio = self.coordenadas_imagen(self.dibujo_inicio[0], self.dibujo_inicio[1])
                coord_fin = self.coordenadas_imagen(self.dibujo_fin[0], self.dibujo_fin[1])
                
                if coord_inicio and coord_fin:
                    x1, y1 = coord_inicio
                    x2, y2 = coord_fin
                    
                    # Crear nuevo bbox (temporal, sin clase)
                    nuevo_bbox = BoundingBoxItem(x1, y1, x2, y2, "nueva", (255, 255, 0))
                    self.anotaciones.append(nuevo_bbox)
                    self.anotacion_seleccionada = nuevo_bbox
                    self.bbox_creado.emit(nuevo_bbox)
            
            self.dibujando = False
            self.arrastrando = False
            self.dibujo_inicio = None
            self.dibujo_fin = None
            self.indice_redimension = BoundingBoxItem.NINGUNO
            if self.anotacion_seleccionada:
                self.anotacion_seleccionada.punto_redimension_activo = BoundingBoxItem.NINGUNO
            self.update()
    
    def resizeEvent(self, event):
        """Manejar redimensionamiento."""
        self._escalar_imagen()
        self.update()
    
    def keyPressEvent(self, event):
        """Manejar teclas."""
        if event.key() == Qt.Key.Key_Delete:
            if self.anotacion_seleccionada:
                self.eliminar_anotacion_seleccionada()
        
        elif event.key() == Qt.Key.Key_Escape:
            self.anotacion_seleccionada = None
            self.update()
    
    def eliminar_anotacion_seleccionada(self):
        """Eliminar la anotación seleccionada."""
        if self.anotacion_seleccionada:
            bbox_eliminado = self.anotacion_seleccionada
            self.anotaciones.remove(self.anotacion_seleccionada)
            self.anotacion_seleccionada = None
            self.bbox_eliminado.emit(bbox_eliminado)
            self.update()
    
    def set_modo(self, modo):
        """Cambiar modo de operación."""
        self.modo = modo
        if modo != self.MODO_SELECCION:
            self.anotacion_seleccionada = None
        self.update()
    
    def limpiar_anotaciones(self):
        """Limpiar todas las anotaciones."""
        self.anotaciones.clear()
        self.anotacion_seleccionada = None
        self.update()