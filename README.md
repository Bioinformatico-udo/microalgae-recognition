# Microalgae Recognition

> **Sistema de reconocimiento y conteo automatizado de microalgas en imágenes microscópicas mediante visión por computador e inteligencia artificial.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![YOLO](https://img.shields.io/badge/Model-YOLO%20(Ultralytics)-green.svg)](https://github.com/ultralytics/ultralytics)
[![License](https://img.shields.io/badge/License-Ver%20LICENSE-yellow.svg)](#licencia)

---

## Tabla de contenidos

- [Descripción general](#descripción-general)
- [Características principales](#características-principales)
- [Arquitectura del proyecto](#arquitectura-del-proyecto)
- [Requisitos del sistema](#requisitos-del-sistema)
- [Instalación](#instalación)
- [Uso](#uso)
- [Modelo YOLO](#modelo-yolo)
- [Scripts auxiliares](#scripts-auxiliares)
- [Compilación como ejecutable (Windows)](#compilación-como-ejecutable-windows)
- [Solución de problemas](#solución-de-problemas)
- [Contribuciones](#contribuciones)
- [Licencia](#licencia)
- [Contacto](#contacto)
- [Agradecimientos](#agradecimientos)

---

## Descripción general

**Microalgae Recognition** es una aplicación de escritorio desarrollada en Python que automatiza la detección, clasificación y conteo de microalgas a partir de imágenes capturadas en microscopio. El sistema emplea un modelo de detección de objetos basado en YOLO (Ultralytics) para localizar individuos dentro del campo microscópico, asignarles una clase biológica y generar resultados cuantitativos estructurados.

La herramienta está diseñada para reducir la brecha entre la observación microscópica y el dato cuantificable, facilitando tareas de laboratorio en áreas como ecotoxicología, monitoreo ambiental y estudios de calidad de agua.

---

## Características principales

- **Detección automática** de microalgas en imágenes microscópicas mediante modelo YOLO preentrenado.
- **Clasificación por especie** (o categoría biológica) de cada individuo detectado.
- **Conteo automático** por clase, con generación de reportes estructurados.
- **Interfaz gráfica** (Tkinter) que guía el flujo de trabajo: carga de imagen → inferencia → visualización → exportación.
- **Recorte automático** del campo útil de la imagen microscópica para optimizar la inferencia.
- **Exportación de resultados** en archivos estructurados (conteos por especie, evidencias visuales).
- **Empaquetado como ejecutable** para Windows mediante PyInstaller (`build_exe.bat`, `microalgas.spec`).

---

## Arquitectura del proyecto
microalgae-recognition/
├── app/ # Código fuente de la aplicación (interfaz y lógica)
├── build/microalgas/ # Artefactos de compilación (PyInstaller)
├── datos/configuraciones/ # Archivos de configuración de datos
├── modelos/configuraciones/ # Configuraciones del modelo YOLO
├── resultados/lotes/ # Resultados de procesamiento por lotes
├── scripts/ # Scripts auxiliares
├── pycache/ # Caché de Python
├── build_exe.bat # Script de compilación para Windows
├── crear_archivos.py # Utilidad de creación de archivos
├── crear_datos_prueba.py # Generador de datos de prueba
├── diagnostico_rapido.py # Diagnóstico rápido del entorno
├── estructura_directorios.md # Documentación de la estructura
├── lanzar_app.py # Punto de entrada principal
├── microalgas.spec # Especificación de PyInstaller
├── prueba_aplicacion_completa.py # Prueba integral de la aplicación
├── requirements.txt # Dependencias Python
├── sarcmico.ico # Icono de la aplicación
├── test_estructura.py # Pruebas de estructura
├── tests_basicos.py # Pruebas básicas
└── verificar.py # Script de verificación


> **Nota:** Los directorios `datos/`, `modelos/` y `resultados/` están configurados para **no incluir archivos pesados** en el repositorio (según el `.gitignore`). Los modelos entrenados y datasets deben obtenerse o generarse por separado.

---

## Requisitos del sistema

### Software

| Componente | Versión recomendada | Notas |
|---|---|---|
| **Python** | 3.10 o superior | Probado con Python 3.11 |
| **Sistema operativo** | Windows 10/11 (64 bits) | Desarrollo original en Windows 11 |
| **Entorno** | Anaconda (recomendado) | Facilita la gestión de dependencias |

### Dependencias principales

Las dependencias están listadas en `requirements.txt`. Las librerías clave incluyen:

- **Ultralytics** — Inferencia YOLO
- **OpenCV** (`opencv-python`) — Procesamiento de imágenes
- **Pillow** (`PIL`) — Manipulación de imágenes
- **Tkinter** — Interfaz gráfica (incluida en Python estándar en Windows)
- **NumPy** — Operaciones numéricas
- **pathlib** — Gestión de rutas
- **collections** — Estructuras de datos para conteo

> Para instalar todas las dependencias:
> ```bash
> pip install -r requirements.txt
> ```

---

## Instalación

### 1. Clonar el repositorio

```bash
git clone https://github.com/Bioinformatico-udo/microalgae-recognition.git
cd microalgae-recognition
```
### 2. Crear un entorno virtual (recomendado)

```bash
# Con Anaconda
conda create -n microalgas python=3.11
conda activate microalgas

# O con venv
python -m venv venv
venv\Scripts\activate  # Windows
```
### 3. Instalar dependencias
```bash
pip install -r requirements.txt
```
### 4. Verificar la instalación
```bash
python verificar.py
```
---
# Uso
## Inicio rápido
```bash
python lanzar_app.py
```

---

## Flujo de trabajo típico
**Cargar imagen** — Seleccionar una imagen microscópica (formatos soportados: JPG, PNG, TIFF, etc.).

**Recorte automático** — El sistema identifica y recorta el campo útil de la imagen.

**Ejecutar inferencia** — El modelo YOLO detecta y clasifica las microalgas presentes.

**Revisar resultados** — Visualizar las detecciones sobre la imagen original con etiquetas de clase.

**Exportar** — Guardar los conteos por especie y las evidencias visuales en resultados/lotes/.

**Procesamiento por lotes**
El directorio resultados/lotes/ está destinado al almacenamiento de resultados de procesamiento por lotes. Consulte los scripts en scripts/ para automatizar el procesamiento de múltiples imágenes.
---

## Modelo YOLO
El sistema utiliza un modelo YOLO preentrenado para la detección de microalgas. El archivo del modelo (típicamente best.pt) debe ubicarse en el directorio modelos/ o en la ruta configurada por la aplicación.

Consideraciones sobre el modelo
El modelo es reemplazable: si dispone de un modelo entrenado con un conjunto de clases diferente o mejor precisión, puede sustituirlo conservando el nombre y la ubicación esperados.

Las clases reconocidas dependen del entrenamiento del modelo. Consulte la documentación del modelo o el archivo de configuración en modelos/configuraciones/ para conocer las especies soportadas.

Si el modelo no está presente, la aplicación no podrá ejecutar la inferencia. Asegúrese de obtener o entrenar un modelo antes de usar la herramienta.

### Scripts auxiliares

|Script	|Propósito|
|---|---|
lanzar_app.py	|Punto de entrada principal de la aplicación|
verificar.py	|Verifica la integridad del entorno y las dependencias|
diagnostico_rapido.py	|Diagnóstico rápido de problemas comunes|
crear_datos_prueba.py	|Genera datos sintéticos para pruebas|
crear_archivos.py	|Utilidad para creación de archivos de configuración|
prueba_aplicacion_completa.py	|Prueba integral del flujo completo|
test_estructura.py	|Verifica la estructura de directorios|
tests_basicos.py	|Pruebas unitarias básicas|
build_exe.bat	|Compila la aplicación como ejecutable Windows|
microalgas.spec	|Especificación de PyInstaller para el empaquetado
Compilación como ejecutable (Windows)|


Para generar un ejecutable independiente que no requiera Python instalado:

```bash
build_exe.bat
```
O manualmente con PyInstaller:

```bash
pyinstaller microalgas.spec
```
El ejecutable resultante se ubicará en build/microalgas/ o dist/ (según la configuración de PyInstaller).

---

## Solución de problemas
**La aplicación no inicia**
Verifique que Python 3.10+ está instalado: python --version

Ejecute python verificar.py para diagnosticar dependencias faltantes.

Ejecute python diagnostico_rapido.py para una revisión rápida.

**El modelo no carga**
Confirme que el archivo del modelo (p. ej. best.pt) existe en la ruta esperada.

Revise la configuración en modelos/configuraciones/.

Verifique que Ultralytics está instalado correctamente: pip show ultralytics

**Tkinter no disponible**
En Windows, Tkinter viene incluido con Python. Si usa Linux, instálelo con:

```bash
sudo apt-get install python3-tk
```
Errores de memoria o rendimiento
Procese imágenes en lotes más pequeños.
Verifique que el modelo YOLO tenga un tamaño adecuado para su hardware (los modelos más grandes requieren más VRAM/RAM).
Considere usar un modelo YOLO más ligero (p. ej. YOLOv8n) si el rendimiento es crítico.

---

## Contribuciones
Las contribuciones son bienvenidas. 

**Para contribuir:**
Haga un fork del repositorio.
Cree una rama para su funcionalidad o corrección: git checkout -b feature/nueva-funcionalidad
Realice sus cambios y commit: git commit -am 'Añade nueva funcionalidad'
Push a la rama: git push origin feature/nueva-funcionalidad
Abra un Pull Request describiendo los cambios.

**Reportar problemas**
Al reportar un issue, incluya:
Versión de Python y sistema operativo.
Mensaje de error completo (stack trace).
Pasos para reproducir el problema.
Captura de pantalla si es relevante.

---

## Licencia
Consulte el archivo LICENSE en el repositorio (si existe) o contacte al mantenedor para información sobre la licencia.

---
## Contacto
Repositorio: github.com/Bioinformatico-udo/microalgae-recognition

Para consultas, sugerencias o reportes, utilice la sección de Issues del repositorio.

---

## Agradecimientos
Este proyecto forma parte de las iniciativas de bioinformática y visión por computador aplicada al análisis de microorganismos. Si utiliza esta herramienta en publicaciones académicas, considere citar el repositorio y/o contactar al equipo desarrollador para coordinar la citación adecuada.

---