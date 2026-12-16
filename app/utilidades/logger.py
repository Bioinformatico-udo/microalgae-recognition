"""
Módulo de configuración de logging para la aplicación.
"""
import logging
import logging.handlers
from pathlib import Path
from datetime import datetime
import sys

def configurar_logging():
    """Configurar el sistema de logging de la aplicación."""
    # Crear directorio de logs si no existe
    logs_dir = Path(__file__).parent.parent.parent / "logs"
    logs_dir.mkdir(exist_ok=True)
    
    # Nombre del archivo de log con timestamp
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    log_file = logs_dir / f"MicroAlgasDetector_{timestamp}.log"
    
    # Configurar formato
    formatter = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    
    # Configurar logger raíz
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Handler para archivo
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setFormatter(formatter)
    file_handler.setLevel(logging.INFO)
    
    # Handler para consola
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    console_handler.setLevel(logging.INFO)
    
    # Agregar handlers
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)
    
    # Mensaje inicial
    logging.info(f"Logging configurado. Archivo: {log_file}")
    logging.info(f"Nivel de log: {logging.getLevelName(logger.getEffectiveLevel())}")
    
    return logger

# Eliminar esta línea que causa el doble logging
# configurar_logging()