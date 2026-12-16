microalgas_detector/
├── README.md
├── requirements.txt
├── pyproject.toml
├── .gitignore
├── .env.example
├── setup.py
│
├── app/
│   ├── __init__.py
│   ├── main.py
│   │
│   ├── configuracion/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── constantes.py
│   │   └── rutas.py
│   │
│   ├── interfaz_grafica/
│   │   ├── __init__.py
│   │   ├── ventana_principal.py
│   │   ├── panel_entrenamiento.py
│   │   ├── panel_datos.py
│   │   ├── panel_deteccion.py
│   │   ├── panel_estadisticas.py
│   │   ├── componentes/
│   │   │   ├── __init__.py
│   │   │   ├── selectores.py
│   │   │   ├── tablas.py
│   │   │   └── graficos.py
│   │   └── estilos/
│   │       ├── __init__.py
│   │       └── temas.py
│   │
│   ├── logica/
│   │   ├── __init__.py
│   │   ├── entrenador.py
│   │   ├── detector.py
│   │   ├── procesador_datos.py
│   │   ├── estadisticas.py
│   │   └── validaciones.py
│   │
│   ├── modelos/
│   │   ├── __init__.py
│   │   ├── gestor_modelos.py
│   │   ├── yolo11_wrapper.py
│   │   └── preprocesamiento.py
│   │
│   ├── datos/
│   │   ├── __init__.py
│   │   ├── gestor_datos.py
│   │   ├── esquemas.py
│   │   └── transformaciones.py
│   │
│   └── utilidades/
│       ├── __init__.py
│       ├── logger.py
│       ├── ayudantes.py
│       ├── excepciones.py
│       └── validadores.py
│
├── datos/
│   ├── crudos/
│   │   ├── imagenes/
│   │   └── etiquetas/
│   │
│   ├── procesados/
│   │   ├── entrenamiento/
│   │   │   ├── imagenes/
│   │   │   ├── etiquetas/
│   │   │   └── data.yaml
│   │   ├── validacion/
│   │   │   ├── imagenes/
│   │   │   ├── etiquetas/
│   │   │   └── data.yaml
│   │   └── prueba/
│   │       ├── imagenes/
│   │       └── etiquetas/
│   │
│   └── configuraciones/
│       ├── monoclonales/
│       │   └── data.yaml
│       └── policlonales/
│           └── data.yaml
│
├── modelos/
│   ├── preentrenados/
│   │   └── yolo11m.pt
│   ├── entrenados/
│   │   ├── monoclonales/
│   │   │   ├── mejor.pt
│   │   │   ├── ultimo.pt
│   │   │   └── resultados/
│   │   │       ├── curvas_aprendizaje.png
│   │   │       ├── matriz_confusion.png
│   │   │       └── metricas.json
│   │   └── policlonales/
│   │       ├── mejor.pt
│   │       ├── ultimo.pt
│   │       └── resultados/
│   │           ├── curvas_aprendizaje.png
│   │           ├── matriz_confusion.png
│   │           └── metricas.json
│   └── configuraciones/
│       └── hiperparametros.yaml
│
├── resultados/
│   ├── detecciones/
│   │   ├── imagenes/
│   │   ├── videos/
│   │   └── exportaciones/
│   │       ├── csv/
│   │       ├── excel/
│   │       └── pdf/
│   └── estadisticas/
│       ├── diarios/
│       ├── semanales/
│       └── mensuales/
│
├── pruebas/
│   ├── unitarias/
│   │   ├── __init__.py
│   │   ├── test_logica.py
│   │   ├── test_modelos.py
│   │   └── test_datos.py
│   ├── integracion/
│   │   ├── __init__.py
│   │   └── test_aplicacion.py
│   └── datos_prueba/
│       ├── imagenes/
│       └── etiquetas/
│
├── documentacion/
│   ├── guia_instalacion.md
│   ├── guia_usuario.md
│   ├── guia_entrenamiento.md
│   └── api/
│       └── referencia.md
│
└── scripts/
    ├── instalar_dependencias.py
    ├── descargar_modelos.py
    ├── preparar_datos.py
    └── ejecutar_entrenamiento.py