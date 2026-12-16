"""
Pantalla de inicio (splash screen) para MicroAlgas Detector.
Versión simple que garantiza visibilidad.
"""

import logging
import time
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QPixmap, QPainter, QColor, QFont, QPen, QBrush, QLinearGradient
from PyQt6.QtWidgets import QSplashScreen, QApplication

logger = logging.getLogger(__name__)


class SplashScreen(QSplashScreen):
    """
    Pantalla de inicio simple pero efectiva.
    """
    
    # Señales
    progreso_actualizado = pyqtSignal(int)
    mensaje_actualizado = pyqtSignal(str)
    
    def __init__(self):
        # Crear un pixmap con fondo azul degradado
        pixmap = QPixmap(600, 400)
        
        # Llenar con color
        painter = QPainter(pixmap)
        
        # Degradado
        gradient = QLinearGradient(0, 0, 0, 400)
        gradient.setColorAt(0.0, QColor(25, 25, 112))    # Azul medianoche
        gradient.setColorAt(0.5, QColor(30, 144, 255))   # Azul dodger
        gradient.setColorAt(1.0, QColor(135, 206, 250))  # Azul cielo
        
        painter.fillRect(0, 0, 600, 400, gradient)
        
        # Círculo dorado
        painter.setBrush(QBrush(QColor(255, 215, 0)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(200, 100, 200, 200)
        
        # Sombra del texto principal
        painter.setPen(QColor(0, 0, 0, 100))
        font = QFont("Arial", 36, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(152, 182, 300, 50, Qt.AlignmentFlag.AlignCenter, "S.A.R.C.M.")
        
        # Texto principal
        painter.setPen(QColor(25, 25, 112))
        painter.drawText(150, 180, 300, 50, Qt.AlignmentFlag.AlignCenter, "S.A.R.C.M.")
        
        # Subtítulo
        painter.setPen(QColor(255, 255, 255))
        font_sub = QFont("Arial", 12, QFont.Weight.Bold)
        painter.setFont(font_sub)
        painter.drawText(0, 240, 600, 30, Qt.AlignmentFlag.AlignCenter, 
                        "Sistema Automatizado de Reconocimiento")
        painter.drawText(0, 265, 600, 30, Qt.AlignmentFlag.AlignCenter, 
                        "y Cuantificación de Microalgas")
        painter.drawText(0, 290, 600, 30, Qt.AlignmentFlag.AlignCenter, 
                        "para su Monitoreo en Cultivos")
        
        painter.end()
        
        super().__init__(pixmap)
        
        # Configurar ventana
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | 
                           Qt.WindowType.WindowStaysOnTopHint)
        
        # Variables
        self.progreso = 0
        self.mensaje = "Iniciando S.A.R.C.M..."
        self.tiempo_inicio = time.time()
        self.tiempo_minimo = 3.0
        
        # Timer para animación
        self.timer = QTimer()
        self.timer.timeout.connect(self.animar)
        self.timer.start(50)
        
        # Conectar señales
        self.progreso_actualizado.connect(self.actualizar_progreso)
        self.mensaje_actualizado.connect(self.actualizar_mensaje)
        
        logger.info("Pantalla de inicio creada")
    
    def drawContents(self, painter):
        """Dibuja la barra de progreso y mensajes."""
        super().drawContents(painter)
        
        width = self.width()
        height = self.height()
        
        # Barra de progreso
        bar_x = 100
        bar_y = 320
        bar_width = width - 200
        bar_height = 20
        
        # Fondo de la barra
        painter.setBrush(QBrush(QColor(0, 0, 0, 100)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(bar_x-2, bar_y-2, bar_width+4, bar_height+4, 12, 12)
        
        # Fondo de la barra (blanco)
        painter.setBrush(QBrush(QColor(255, 255, 255, 50)))
        painter.drawRoundedRect(bar_x, bar_y, bar_width, bar_height, 10, 10)
        
        # Progreso
        if self.progreso > 0:
            progress_width = int(bar_width * self.progreso / 100)
            painter.setBrush(QBrush(QColor(255, 215, 0)))
            painter.drawRoundedRect(bar_x, bar_y, progress_width, bar_height, 10, 10)
        
        # Texto de progreso
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Arial", 9, QFont.Weight.Bold))
        painter.drawText(bar_x, bar_y-10, f"{self.progreso}%")
        
        # Mensaje
        painter.setPen(QColor(255, 255, 255))
        painter.setFont(QFont("Arial", 8))
        painter.drawText(bar_x, bar_y + bar_height + 20, self.mensaje)
        
        # Puntos animados
        puntos = "." * (int(time.time() * 4) % 4)
        metrics = painter.fontMetrics()
        painter.drawText(bar_x + metrics.horizontalAdvance(self.mensaje) + 10, 
                        bar_y + bar_height + 20, puntos)
    
    def animar(self):
        """Actualiza la animación."""
        self.repaint()
    
    def actualizar_progreso(self, valor):
        """Actualiza el progreso."""
        self.progreso = min(100, max(0, valor))
        self.repaint()
    
    def actualizar_mensaje(self, mensaje):
        """Actualiza el mensaje."""
        self.mensaje = mensaje
        self.repaint()
    
    def mousePressEvent(self, event):
        """Ignorar clicks."""
        pass
    
    def cerrar_cuando_listo(self, ventana):
        """Cierra después del tiempo mínimo."""
        tiempo_transcurrido = time.time() - self.tiempo_inicio
        if tiempo_transcurrido < self.tiempo_minimo:
            QTimer.singleShot(int((self.tiempo_minimo - tiempo_transcurrido) * 1000), 
                             lambda: self.finish(ventana))
        else:
            self.finish(ventana)