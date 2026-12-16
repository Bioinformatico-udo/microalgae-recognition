"""
Módulo para temas y estilos de la interfaz gráfica.
"""
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtCore import Qt

class TemasApp:
    """Clase para gestionar temas de la aplicación."""
    
    @staticmethod
    def obtener_tema_moderno():
        """Obtener tema moderno para la aplicación."""
        return {
            "colores": {
                "primario": "#3498db",
                "primario_oscuro": "#2980b9",
                "secundario": "#2ecc71",
                "secundario_oscuro": "#27ae60",
                "peligro": "#e74c3c",
                "peligro_oscuro": "#c0392b",
                "advertencia": "#f39c12",
                "advertencia_oscuro": "#d35400",
                "exito": "#1abc9c",
                "exito_oscuro": "#16a085",
                "fondo": "#f8f9fa",
                "fondo_oscuro": "#343a40",
                "texto": "#212529",
                "texto_claro": "#6c757d",
                "borde": "#dee2e6",
                "hover": "#e9ecef",
                "seleccion": "#3498db",
            },
            "fuentes": {
                "titulo": "Arial, 16pt, bold",
                "subtitulo": "Arial, 14pt, bold",
                "normal": "Arial, 10pt",
                "monospace": "Consolas, Courier New, 10pt",
                "boton": "Arial, 11pt, bold",
                "etiqueta": "Arial, 10pt",
            },
            "esquinas": {
                "radio_pequeno": "4px",
                "radio_mediano": "6px",
                "radio_grande": "8px",
                "radio_extragrande": "10px",
            },
            "espaciados": {
                "pequeno": "2px",
                "mediano": "5px",
                "grande": "10px",
                "extra_grande": "15px",
            }
        }
    
    @staticmethod
    def obtener_estilos_comunes(tema="moderno"):
        """Obtener estilos CSS comunes para la aplicación."""
        tema_data = TemasApp.obtener_tema_moderno()
        
        colores = tema_data["colores"]
        fuentes = tema_data["fuentes"]
        esquinas = tema_data["esquinas"]
        espaciados = tema_data["espaciados"]
        
        return f"""
        /* Estilos generales */
        QWidget {{
            background-color: {colores['fondo']};
            color: {colores['texto']};
            font: {fuentes['normal']};
        }}
        
        /* Títulos */
        QLabel {{
            font: {fuentes['normal']};
        }}
        
        QLabel[title="true"] {{
            font: {fuentes['titulo']};
            color: {colores['primario']};
            padding: {espaciados['grande']};
        }}
        
        QLabel[subtitle="true"] {{
            font: {fuentes['subtitulo']};
            color: {colores['texto_claro']};
            padding: {espaciados['mediano']};
        }}
        
        /* Botones */
        QPushButton {{
            background-color: {colores['primario']};
            color: white;
            font: {fuentes['boton']};
            border: none;
            border-radius: {esquinas['radio_mediano']};
            padding: {espaciados['mediano']} {espaciados['grande']};
            margin: {espaciados['pequeno']};
        }}
        
        QPushButton:hover {{
            background-color: {colores['primario_oscuro']};
            border: 2px solid {colores['primario_oscuro']};
        }}
        
        QPushButton:pressed {{
            background-color: {colores['primario_oscuro']};
            padding-top: {espaciados['mediano']};
            padding-bottom: {espaciados['mediano']};
        }}
        
        QPushButton:disabled {{
            background-color: {colores['borde']};
            color: {colores['texto_claro']};
        }}
        
        /* Botones especiales */
        QPushButton[style="success"] {{
            background-color: {colores['exito']};
        }}
        
        QPushButton[style="success"]:hover {{
            background-color: {colores['exito_oscuro']};
        }}
        
        QPushButton[style="warning"] {{
            background-color: {colores['advertencia']};
        }}
        
        QPushButton[style="warning"]:hover {{
            background-color: {colores['advertencia_oscuro']};
        }}
        
        QPushButton[style="danger"] {{
            background-color: {colores['peligro']};
        }}
        
        QPushButton[style="danger"]:hover {{
            background-color: {colores['peligro_oscuro']};
        }}
        
        /* Grupos */
        QGroupBox {{
            font: {fuentes['subtitulo']};
            border: 2px solid {colores['borde']};
            border-radius: {esquinas['radio_grande']};
            margin-top: {espaciados['extra_grande']};
            padding-top: {espaciados['grande']};
            background-color: white;
        }}
        
        QGroupBox::title {{
            subcontrol-origin: margin;
            left: {espaciados['grande']};
            padding: 0 {espaciados['mediano']} 0 {espaciados['mediano']};
            color: {colores['primario']};
        }}
        
        /* Tablas */
        QTableWidget {{
            gridline-color: {colores['borde']};
            border: 1px solid {colores['borde']};
            border-radius: {esquinas['radio_pequeno']};
            selection-background-color: {colores['seleccion']};
            selection-color: white;
        }}
        
        QTableWidget::item {{
            padding: {espaciados['pequeno']} {espaciados['mediano']};
        }}
        
        QTableWidget::item:selected {{
            background-color: {colores['seleccion']};
            color: white;
        }}
        
        QHeaderView::section {{
            background-color: {colores['primario']};
            color: white;
            padding: {espaciados['pequeno']} {espaciados['mediano']};
            border: none;
            font: {fuentes['boton']};
        }}
        
        /* Combos y entradas */
        QComboBox, QLineEdit, QSpinBox, QDoubleSpinBox {{
            border: 1px solid {colores['borde']};
            border-radius: {esquinas['radio_pequeno']};
            padding: {espaciados['pequeno']} {espaciados['mediano']};
            background-color: white;
            min-height: 1.5em;
        }}
        
        QComboBox:hover, QLineEdit:hover, QSpinBox:hover, QDoubleSpinBox:hover {{
            border-color: {colores['primario']};
        }}
        
        QComboBox:focus, QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus {{
            border: 2px solid {colores['primario']};
        }}
        
        /* Sliders */
        QSlider::groove:horizontal {{
            height: 6px;
            background: {colores['borde']};
            border-radius: {esquinas['radio_pequeno']};
        }}
        
        QSlider::handle:horizontal {{
            background: {colores['primario']};
            width: 16px;
            margin: -5px 0;
            border-radius: {esquinas['radio_pequeno']};
        }}
        
        QSlider::handle:horizontal:hover {{
            background: {colores['primario_oscuro']};
            width: 18px;
        }}
        
        /* Checkboxes y radio buttons */
        QCheckBox, QRadioButton {{
            spacing: {espaciados['mediano']};
            padding: {espaciados['pequeno']};
        }}
        
        QCheckBox::indicator, QRadioButton::indicator {{
            width: 16px;
            height: 16px;
        }}
        
        QCheckBox::indicator:checked, QRadioButton::indicator:checked {{
            background-color: {colores['primario']};
            border: 2px solid {colores['primario_oscuro']};
        }}
        
        /* Mensajes y alertas */
        QMessageBox {{
            background-color: white;
            border: 2px solid {colores['borde']};
            border-radius: {esquinas['radio_grande']};
        }}
        
        QMessageBox QLabel {{
            color: {colores['texto']};
            font: {fuentes['normal']};
            padding: {espaciados['mediano']};
        }}
        
        /* Splitter */
        QSplitter::handle {{
            background-color: {colores['borde']};
            width: 3px;
            height: 3px;
        }}
        
        QSplitter::handle:hover {{
            background-color: {colores['primario']};
        }}
        
        /* Progress Bar */
        QProgressBar {{
            border: 1px solid {colores['borde']};
            border-radius: {esquinas['radio_pequeno']};
            text-align: center;
            background-color: white;
        }}
        
        QProgressBar::chunk {{
            background-color: {colores['primario']};
            border-radius: {esquinas['radio_pequeno']};
        }}
        
        /* Tooltips */
        QToolTip {{
            background-color: {colores['fondo_oscuro']};
            color: {colores['texto_claro']};
            border: 1px solid {colores['borde']};
            border-radius: {esquinas['radio_pequeno']};
            padding: {espaciados['pequeno']};
            font: {fuentes['normal']};
        }}
        """
    
    @staticmethod
    def aplicar_tema_aplicacion(app, tema="moderno"):
        """Aplicar tema a toda la aplicación."""
        try:
            estilos = TemasApp.obtener_estilos_comunes(tema)
            app.setStyleSheet(estilos)
            
            # Configurar paleta de colores según el tema
            paleta = QPalette()
            tema_data = TemasApp.obtener_tema_moderno()
            
            colores = tema_data["colores"]
            
            paleta.setColor(QPalette.ColorRole.Window, QColor(colores['fondo']))
            paleta.setColor(QPalette.ColorRole.WindowText, QColor(colores['texto']))
            paleta.setColor(QPalette.ColorRole.Base, QColor(colores['fondo']))
            paleta.setColor(QPalette.ColorRole.AlternateBase, QColor(colores['fondo_oscuro']))
            paleta.setColor(QPalette.ColorRole.ToolTipBase, QColor(colores['fondo_oscuro']))
            paleta.setColor(QPalette.ColorRole.ToolTipText, QColor(colores['texto_claro']))
            paleta.setColor(QPalette.ColorRole.Text, QColor(colores['texto']))
            paleta.setColor(QPalette.ColorRole.Button, QColor(colores['primario']))
            paleta.setColor(QPalette.ColorRole.ButtonText, QColor("white"))
            paleta.setColor(QPalette.ColorRole.BrightText, QColor("white"))
            paleta.setColor(QPalette.ColorRole.Link, QColor(colores['primario']))
            paleta.setColor(QPalette.ColorRole.Highlight, QColor(colores['seleccion']))
            paleta.setColor(QPalette.ColorRole.HighlightedText, QColor("white"))
            
            app.setPalette(paleta)
        except Exception as e:
            print(f"[ADVERTENCIA] Error aplicando tema: {e}")
            # Continuar sin tema si hay error