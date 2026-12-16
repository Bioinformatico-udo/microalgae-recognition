# app/interfaz_grafica/dialogo_clase.py

from PyQt6.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QComboBox, QLineEdit, QListWidget,
                             QListWidgetItem, QMessageBox, QColorDialog,
                             QGroupBox, QGridLayout, QDialogButtonBox, QWidget)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor, QPalette


class DialogoSeleccionClase(QDialog):
    """Diálogo para seleccionar o crear una clase para anotación."""
    
    clase_seleccionada = pyqtSignal(str, tuple)  # nombre_clase, color_rgb
    
    def __init__(self, clases_existentes=None, modo_edicion=False, clase_editar=None, color_editar=None, parent=None):
        super().__init__(parent)
        self.clases_existentes = clases_existentes or []
        self.modo_edicion = modo_edicion
        self.clase_editar = clase_editar
        self.color_editar = color_editar
        
        self.setWindowTitle("🎯 Seleccionar Clase" if not modo_edicion else "✏️ Editar Clase")
        self.setMinimumWidth(400)
        self.setModal(True)
        
        self.inicializar_ui()
    
    def inicializar_ui(self):
        layout = QVBoxLayout()
        
        # Título
        titulo = QLabel("🖍️ Asignar clase a la anotación")
        titulo.setStyleSheet("""
            font-weight: bold;
            font-size: 14px;
            padding: 8px;
            background-color: #f0f0f0;
            border-radius: 4px;
        """)
        layout.addWidget(titulo)
        
        # Si no hay clases existentes, mostrar opción de crear
        if not self.clases_existentes and not self.modo_edicion:
            layout.addWidget(QLabel("📝 No hay clases definidas. Cree una nueva:"))
            self._crear_interfaz_nueva_clase(layout)
        else:
            # Opciones: Seleccionar existente o crear nueva
            self.radio_existente = QPushButton("📋 Usar clase existente")
            self.radio_existente.setCheckable(True)
            self.radio_existente.setChecked(True)
            self.radio_existente.clicked.connect(self._cambiar_modo)
            
            self.radio_nueva = QPushButton("✨ Crear nueva clase")
            self.radio_nueva.setCheckable(True)
            self.radio_nueva.clicked.connect(self._cambiar_modo)
            
            layout.addWidget(self.radio_existente)
            layout.addWidget(self.radio_nueva)
            
            # Stack de widgets
            self.stack = QVBoxLayout()
            
            # Widget para seleccionar existente
            self.widget_existente = self._crear_widget_existente()
            
            # Widget para crear nueva
            self.widget_nueva = self._crear_widget_nueva()
            
            self.stack.addWidget(self.widget_existente)
            self.stack.addWidget(self.widget_nueva)
            self.widget_nueva.setVisible(False)
            
            layout.addLayout(self.stack)
        
        # Botones
        button_box = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        button_box.accepted.connect(self.aceptar)
        button_box.rejected.connect(self.reject)
        layout.addWidget(button_box)
        
        self.setLayout(layout)
        
        # Si estamos en modo edición, precargar datos
        if self.modo_edicion and self.clase_editar:
            self.radio_nueva.setChecked(True)
            self.radio_existente.setChecked(False)
            self._cambiar_modo()
            self.edit_nombre_nueva.setText(self.clase_editar)
            if self.color_editar:
                self.color_nueva = self.color_editar
                self._actualizar_preview_color_nueva()
    
    def _crear_interfaz_nueva_clase(self, layout):
        """Crear interfaz directa para nueva clase (sin opciones)."""
        grid = QGridLayout()
        
        grid.addWidget(QLabel("Nombre:"), 0, 0)
        self.edit_nombre = QLineEdit()
        self.edit_nombre.setPlaceholderText("Ej: chlorella, spirulina, diatomea...")
        grid.addWidget(self.edit_nombre, 0, 1)
        
        grid.addWidget(QLabel("Color:"), 1, 0)
        self.btn_color = QPushButton("🎨 Seleccionar color")
        self.btn_color.clicked.connect(self.seleccionar_color)
        self.btn_color.setStyleSheet("background-color: lightgray;")
        self.color_seleccionado = (0, 255, 0)  # Verde por defecto
        grid.addWidget(self.btn_color, 1, 1)
        
        self.preview_color = QLabel()
        self.preview_color.setFixedSize(30, 20)
        self.preview_color.setStyleSheet(f"background-color: rgb{self.color_seleccionado}; border: 1px solid black;")
        grid.addWidget(self.preview_color, 1, 2)
        
        layout.addLayout(grid)
    
    def _crear_widget_existente(self):
        """Crear widget para seleccionar clase existente."""
        widget = QWidget()
        layout = QVBoxLayout()
        layout.setContentsMargins(0, 0, 0, 0)
        
        self.combo_clases = QComboBox()
        for clase in self.clases_existentes:
            if isinstance(clase, tuple) and len(clase) == 2:
                nombre, color = clase
                # Mostrar preview de color en el combo
                self.combo_clases.addItem(f"● {nombre}", (nombre, color))
                # Podríamos establecer el color del texto, pero es más simple así
            else:
                self.combo_clases.addItem(f"📌 {clase}", clase)
        
        layout.addWidget(self.combo_clases)
        widget.setLayout(layout)
        return widget
    
    def _crear_widget_nueva(self):
        """Crear widget para crear nueva clase."""
        widget = QWidget()
        layout = QGridLayout()
        layout.setContentsMargins(10, 10, 10, 10)
        
        layout.addWidget(QLabel("Nombre:"), 0, 0)
        self.edit_nombre_nueva = QLineEdit()
        self.edit_nombre_nueva.setPlaceholderText("Ej: chlorella, spirulina...")
        layout.addWidget(self.edit_nombre_nueva, 0, 1, 1, 2)
        
        layout.addWidget(QLabel("Color:"), 1, 0)
        self.btn_color_nueva = QPushButton("🎨")
        self.btn_color_nueva.setFixedWidth(30)
        self.btn_color_nueva.clicked.connect(self.seleccionar_color_nueva)
        
        self.color_nueva = (0, 255, 0)  # Verde por defecto
        self.preview_color_nueva = QLabel()
        self.preview_color_nueva.setFixedSize(30, 20)
        self.preview_color_nueva.setStyleSheet(f"background-color: rgb{self.color_nueva}; border: 1px solid black;")
        
        color_layout = QHBoxLayout()
        color_layout.addWidget(self.btn_color_nueva)
        color_layout.addWidget(self.preview_color_nueva)
        color_layout.addStretch()
        
        layout.addLayout(color_layout, 1, 1, 1, 2)
        
        widget.setLayout(layout)
        return widget
    
    def _cambiar_modo(self):
        """Cambiar entre modo existente y nueva clase."""
        if hasattr(self, 'radio_existente') and self.radio_existente.isChecked():
            self.widget_existente.setVisible(True)
            self.widget_nueva.setVisible(False)
        elif hasattr(self, 'radio_nueva') and self.radio_nueva.isChecked():
            self.widget_existente.setVisible(False)
            self.widget_nueva.setVisible(True)
    
    def seleccionar_color(self):
        """Seleccionar color para la clase (modo sin opciones)."""
        color = QColorDialog.getColor(
            QColor(*self.color_seleccionado),
            self,
            "Seleccionar color para la clase"
        )
        if color.isValid():
            self.color_seleccionado = (color.red(), color.green(), color.blue())
            self._actualizar_preview_color()
    
    def _actualizar_preview_color(self):
        """Actualizar preview del color (modo sin opciones)."""
        if hasattr(self, 'preview_color'):
            self.preview_color.setStyleSheet(
                f"background-color: rgb{self.color_seleccionado}; border: 1px solid black;"
            )
    
    def seleccionar_color_nueva(self):
        """Seleccionar color para nueva clase."""
        color = QColorDialog.getColor(
            QColor(*self.color_nueva),
            self,
            "Seleccionar color para la clase"
        )
        if color.isValid():
            self.color_nueva = (color.red(), color.green(), color.blue())
            self._actualizar_preview_color_nueva()
    
    def _actualizar_preview_color_nueva(self):
        """Actualizar preview del color para nueva clase."""
        if hasattr(self, 'preview_color_nueva'):
            self.preview_color_nueva.setStyleSheet(
                f"background-color: rgb{self.color_nueva}; border: 1px solid black;"
            )
    
    def aceptar(self):
        """Procesar selección."""
        try:
            # Modo sin opciones (no hay radio buttons)
            if not hasattr(self, 'radio_existente'):
                nombre = self.edit_nombre.text().strip()
                if not nombre:
                    QMessageBox.warning(self, "Nombre requerido", "Ingrese un nombre para la clase")
                    return
                self.clase_seleccionada.emit(nombre, self.color_seleccionado)
                self.accept()
                return
            
            # Modo con opciones
            if self.radio_existente.isChecked():
                # Usar clase existente
                datos = self.combo_clases.currentData()
                if isinstance(datos, tuple) and len(datos) == 2:
                    nombre, color = datos
                    self.clase_seleccionada.emit(nombre, color)
                else:
                    self.clase_seleccionada.emit(datos, None)
            else:
                # Crear nueva clase
                nombre = self.edit_nombre_nueva.text().strip()
                if not nombre:
                    QMessageBox.warning(self, "Nombre requerido", "Ingrese un nombre para la nueva clase")
                    return
                self.clase_seleccionada.emit(nombre, self.color_nueva)
            
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Error al seleccionar clase: {e}")