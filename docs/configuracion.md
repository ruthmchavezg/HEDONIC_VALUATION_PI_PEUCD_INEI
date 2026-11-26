# Configuración y reproducibilidad

## Configuración central

La configuración del proyecto se encuentra en el directorio:

```text
config/
```

Entre los archivos de configuración conocidos se encuentra `settings.yaml`. Los parámetros deben consultarse en su versión vigente antes de ejecutar los procesos.

## Entorno de Python

El proyecto declara Python 3.11 o superior en su configuración de empaquetado. Las dependencias declaradas en `pyproject.toml` y, si corresponde, en `requirements.txt` deben mantenerse alineadas.

Ejemplo de preparación de un entorno en Windows (PowerShell):

```powershell
python -m venv venv
venv\Scripts\activate
python -m pip install --upgrade pip
pip install -e
```

Si el proyecto utiliza un archivo `requirements.txt` como mecanismo de instalación en lugar de instalación editable, seguir las instrucciones vigentes de ese archivo.

## Playwright

Cuando los ejecutables utilizan Playwright, puede ser necesario instalar los navegadores requeridos por la versión instalada:

```powershell
playwright install
```

Verificar el código y las instrucciones del ejecutable para confirmar qué navegador y dependencias adicionales son necesarios.

## Ejecución

- Ejecutar los scripts desde la raíz del repositorio, salvo instrucción explícita diferente.
- Revisar las rutas de datos y salidas en la configuración.
- No asumir que las rutas, parámetros o archivos de salida son idénticos entre ejecuciones.
- Registrar las versiones y configuraciones utilizadas en procesos que generen resultados analíticos.

## Reproducibilidad y seguridad

- No incluir credenciales, tokens ni información personal sensible en archivos versionados.
- Evitar modificar datos originales de forma irreversible.
- Conservar los parámetros relevantes para reproducir los resultados.
- Verificar la existencia de mecanismos de checkpoint antes de depender de ellos.
