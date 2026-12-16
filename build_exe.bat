@echo off
echo ========================================
echo   Construyendo MicroAlgas Detector
echo ========================================
echo.

:: Activar entorno virtual
call .venv\Scripts\activate

:: Limpiar builds anteriores
echo Limpiando builds anteriores...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del /f /q *.spec 2>nul

:: Crear directorio para recursos si no existe
if not exist "app\interfaz_grafica\recursos" mkdir "app\interfaz_grafica\recursos"

:: Construir con PyInstaller
echo.
echo Construyendo ejecutable...
echo ========================================
pyinstaller microalgas.spec

:: Verificar resultado
echo.
if exist "dist\MicroAlgasDetector.exe" (
    echo ========================================
    echo ✅ EJECUTABLE CREADO EXITOSAMENTE
    echo ========================================
    echo.
    echo 📁 Ubicación: dist\MicroAlgasDetector.exe
    echo 📦 Tamaño: 
    dir "dist\MicroAlgasDetector.exe"
    
    :: Crear archivo README para distribución
    echo.
    echo Creando archivos adicionales...
    (
        echo MicroAlgas Detector v1.0.0
        echo ===========================
        echo.
        echo Instrucciones de uso:
        echo 1. Ejecute MicroAlgasDetector.exe
        echo 2. La primera vez puede tardar en iniciar
        echo 3. Asegúrese de tener suficiente espacio en disco
        echo.
        echo Requisitos del sistema:
        echo - Windows 10/11 (64 bits)
        echo - 8 GB RAM recomendado
        echo - 5 GB espacio libre
        echo - GPU compatible con CUDA (opcional)
    ) > "dist\LEEME.txt"
    
    echo ✅ Archivos adicionales creados
    echo.
    echo 📦 Todo listo en la carpeta 'dist'
) else (
    echo ========================================
    echo ❌ ERROR: No se pudo crear el ejecutable
    echo ========================================
)

pause