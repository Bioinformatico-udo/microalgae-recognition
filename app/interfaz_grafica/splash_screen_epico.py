"""
Pantalla de inicio ÉPICA para MicroAlgas Detector.
Con imagen de fondo personalizada SIN RECORTES, partículas, luz móvil, barra de onda.
Mensajes épicos en tamaño GRANDE (18px).
"""

import logging
import time
import math
import random
from pathlib import Path
from PyQt6.QtCore import Qt, QTimer, pyqtSignal, QPointF
from PyQt6.QtGui import (
    QPixmap, QPainter, QColor, QFont, QPen, QBrush, 
    QLinearGradient, QRadialGradient
)
from PyQt6.QtWidgets import QSplashScreen, QApplication

logger = logging.getLogger(__name__)


class Particle:
    """Partícula para la animación de fondo."""
    
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = random.uniform(-0.4, 0.4)
        self.vy = random.uniform(-0.4, 0.4)
        self.size = random.uniform(1.5, 4)
        self.alpha = random.uniform(40, 120)
        self.color = QColor(
            random.randint(200, 255),
            random.randint(200, 255),
            random.randint(200, 255),
            int(self.alpha)
        )
    
    def update(self, width, height):
        self.x += self.vx
        self.y += self.vy
        
        # Rebote en bordes
        if self.x < 0 or self.x > width:
            self.vx *= -1
        if self.y < 0 or self.y > height:
            self.vy *= -1


class SplashScreenEpico(QSplashScreen):
    """
    Pantalla de inicio con:
    - Imagen de fondo personalizada SIN RECORTES
    - Partículas animadas
    - Luz móvil que recorre la pantalla
    - Barra de progreso con efecto de onda
    - Mensajes épicos en tamaño GRANDE (18px)
    """
    
    # Señales para actualizar progreso y mensaje
    progreso_actualizado = pyqtSignal(int)
    mensaje_actualizado = pyqtSignal(str)
    
    def __init__(self):
        # Cargar la imagen de fondo
        ruta_fondo = Path(__file__).parent / "recursos" / "fondo_splash.jpg"
        
        if ruta_fondo.exists():
            # Usar la imagen como fondo SIN REDIMENSIONAR
            self.fondo_original = QPixmap(str(ruta_fondo))
            
            # Tamaño fijo del splash (puedes ajustarlo al tamaño de tu imagen)
            self.splash_width = 900
            self.splash_height = 600
            
            # Redimensionar la imagen para que quepa COMPLETA sin recortar
            self.fondo = self.fondo_original.scaled(
                self.splash_width, 
                self.splash_height,
                Qt.AspectRatioMode.KeepAspectRatio,  # Mantiene proporciones
                Qt.TransformationMode.SmoothTransformation
            )
            
            # Crear un pixmap del tamaño exacto del splash
            self.pixmap_final = QPixmap(self.splash_width, self.splash_height)
            self.pixmap_final.fill(Qt.GlobalColor.transparent)
            
            # Centrar la imagen en el pixmap
            painter = QPainter(self.pixmap_final)
            x_offset = (self.splash_width - self.fondo.width()) // 2
            y_offset = (self.splash_height - self.fondo.height()) // 2
            painter.drawPixmap(x_offset, y_offset, self.fondo)
            painter.end()
            
        else:
            # Si no existe, crear un fondo por defecto
            logger.warning("No se encontró fondo_splash.jpg, usando fondo por defecto")
            self.splash_width = 900
            self.splash_height = 600
            self.pixmap_final = QPixmap(self.splash_width, self.splash_height)
            self.pixmap_final.fill(QColor(10, 10, 30))
        
        super().__init__(self.pixmap_final)
        
        # Guardar dimensiones
        self.width = self.splash_width
        self.height = self.splash_height
        
        # Configurar ventana
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | 
                           Qt.WindowType.WindowStaysOnTopHint)
        
        # Variables de animación
        self.progreso = 0
        self.mensaje = ""
        self.tiempo_inicio = time.time()
        self.tiempo_minimo = 5.0
        self.angulo = 0
        self.onda_pos = 0
        self.particulas = []
        
        # Crear partículas
        for _ in range(60):
            self.particulas.append(Particle(
                random.randint(0, self.width),
                random.randint(0, self.height)
            ))
        
        # Fuente para mensajes - TAMAÑO 18px
        self.fuente_mensaje = QFont("Arial", 18, QFont.Weight.Bold)
        
        # Timer para animación (60 FPS)
        self.timer = QTimer()
        self.timer.timeout.connect(self.animar)
        self.timer.start(16)
        
        # Conectar señales
        self.progreso_actualizado.connect(self.set_progreso)
        self.mensaje_actualizado.connect(self.set_mensaje)
        
        logger.info(f"✨ Pantalla de inicio con imagen COMPLETA creada ({self.width}x{self.height})")
    
    def drawContents(self, painter):
        """Dibuja el contenido épico sobre la imagen de fondo."""
        width = self.width
        height = self.height
        
        # ==========================================
        # 1. La imagen de fondo ya está en el pixmap
        # ==========================================
        
        # ==========================================
        # 2. Partículas animadas
        # ==========================================
        painter.setPen(Qt.PenStyle.NoPen)
        for p in self.particulas:
            painter.setBrush(QBrush(p.color))
            painter.drawEllipse(QPointF(p.x, p.y), p.size/2, p.size/2)
        
        # ==========================================
        # 3. Efecto de luz móvil
        # ==========================================
        light_x = width/2 + math.sin(self.angulo) * 250
        light_y = height/2 + math.cos(self.angulo * 0.7) * 180
        
        light_gradient = QRadialGradient(light_x, light_y, 350)
        light_gradient.setColorAt(0.0, QColor(255, 255, 255, 120))
        light_gradient.setColorAt(0.3, QColor(255, 255, 200, 60))
        light_gradient.setColorAt(0.6, QColor(200, 220, 255, 30))
        light_gradient.setColorAt(1.0, QColor(255, 255, 255, 0))
        
        painter.setBrush(QBrush(light_gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(QPointF(light_x, light_y), 350, 350)
        
        # ==========================================
        # 4. Capa en la parte inferior para resaltar mensajes
        # ==========================================
        bottom_gradient = QLinearGradient(0, height-150, 0, height)
        bottom_gradient.setColorAt(0.0, QColor(0, 0, 0, 0))
        bottom_gradient.setColorAt(0.7, QColor(0, 0, 0, 80))
        bottom_gradient.setColorAt(1.0, QColor(0, 0, 0, 150))
        
        painter.setBrush(QBrush(bottom_gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRect(0, height-150, width, 150)
        
        # ==========================================
        # 5. Barra de progreso con efecto de onda
        # ==========================================
        bar_x = width // 2 - 200
        bar_y = height - 70
        bar_w = 400
        bar_h = 18
        
        # Fondo de la barra
        painter.setBrush(QBrush(QColor(0, 0, 0, 180)))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(bar_x-2, bar_y-2, bar_w+4, bar_h+4, 10, 10)
        
        painter.setBrush(QBrush(QColor(255, 255, 255, 50)))
        painter.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 8, 8)
        
        # Barra de progreso con gradiente
        if self.progreso > 0:
            progress_w = int(bar_w * self.progreso / 100)
            
            progress_gradient = QLinearGradient(bar_x, bar_y, bar_x+progress_w, bar_y+bar_h)
            progress_gradient.setColorAt(0.0, QColor(255, 215, 0, 220))
            progress_gradient.setColorAt(0.5, QColor(255, 255, 100, 220))
            progress_gradient.setColorAt(1.0, QColor(255, 215, 0, 220))
            
            painter.setBrush(QBrush(progress_gradient))
            painter.drawRoundedRect(bar_x, bar_y, progress_w, bar_h, 8, 8)
            
            # EFECTO DE ONDA
            painter.setClipRect(bar_x, bar_y, progress_w, bar_h)
            wave_gradient = QLinearGradient(bar_x + self.onda_pos, bar_y, 
                                           bar_x + self.onda_pos + 60, bar_y+bar_h)
            wave_gradient.setColorAt(0.0, QColor(255, 255, 255, 0))
            wave_gradient.setColorAt(0.5, QColor(255, 255, 255, 180))
            wave_gradient.setColorAt(1.0, QColor(255, 255, 255, 0))
            
            painter.setBrush(QBrush(wave_gradient))
            painter.drawRect(bar_x, bar_y, progress_w, bar_h)
            painter.setClipping(False)
        
        # ==========================================
        # 6. Porcentaje
        # ==========================================
        painter.setPen(QColor(255, 255, 255, 220))
        painter.setFont(QFont("Arial", 12, QFont.Weight.Bold))
        painter.drawText(bar_x + bar_w//2 - 22, bar_y - 12, f"{self.progreso}%")
        
        # ==========================================
        # 7. Mensaje épico - TAMAÑO 18px
        # ==========================================
        if self.mensaje:
            # Sombra para el texto
            painter.setPen(QColor(0, 0, 0, 180))
            painter.setFont(self.fuente_mensaje)
            painter.drawText(bar_x+2, bar_y + bar_h + 32, self.mensaje)
            
            # Texto principal
            painter.setPen(QColor(255, 255, 255, 240))
            painter.drawText(bar_x, bar_y + bar_h + 30, self.mensaje)
        
        # ==========================================
        # 8. Versión y copyright
        # ==========================================
        painter.setPen(QColor(255, 255, 255, 50))
        painter.setFont(QFont("Arial", 7))
        painter.drawText(15, height-10, "v1.0.0")
        painter.drawText(width-110, height-10, "© 2025 LabMicroAlgas")
    
    def animar(self):
        """Actualiza la animación (60 FPS)."""
        self.angulo += 0.04
        self.onda_pos = (self.onda_pos + 3) % 120
        
        # Actualizar partículas
        for p in self.particulas:
            p.update(self.width, self.height)
        
        self.repaint()
    
    def set_progreso(self, valor):
        """Actualiza el progreso."""
        self.progreso = min(100, max(0, valor))
    
    def set_mensaje(self, texto):
        """Actualiza el mensaje."""
        self.mensaje = texto
    
    def mousePressEvent(self, event):
        """Ignorar clicks."""
        pass
    
    def cerrar_cuando_listo(self, ventana):
        """Cierra después del tiempo mínimo."""
        tiempo = time.time() - self.tiempo_inicio
        if tiempo < self.tiempo_minimo:
            QTimer.singleShot(int((self.tiempo_minimo - tiempo) * 1000), 
                             lambda: self.finish(ventana))
        else:
            self.finish(ventana)