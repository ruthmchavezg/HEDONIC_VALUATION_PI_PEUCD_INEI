# Flujo de procesamiento de datos

## Alcance

Este documento describe, a nivel funcional, el flujo de preparación de la información que alimenta el análisis de valoración hedónica. La lista y el orden exacto de los ejecutables deben verificarse en el directorio `pipelines/`, que es la referencia operativa del proyecto.

## Ubicación de los ejecutables

Los scripts ejecutables y la secuencia de procesamiento se encuentran en:

```text
pipelines/
```

Los módulos reutilizables se encuentran en `src/`. En particular, el procesamiento NLP se organiza dentro de `src/pi_nlp/`.

## Etapas funcionales

El flujo puede involucrar las siguientes etapas, de acuerdo con los ejecutables disponibles:

1. **Obtención de datos:** captura o ingestión de información de las fuentes configuradas.
2. **Preparación de entradas:** organización de archivos y adecuación de campos requeridos para su procesamiento.
3. **Procesamiento y limpieza:** normalización, tratamiento de inconsistencias y preparación de los registros.
4. **Procesamiento de texto (NLP):** limpieza de texto, extracción o clasificación de atributos y controles de calidad, según los componentes implementados.
5. **Integración:** consolidación de fuentes y preparación de registros para el análisis.
6. **Control de calidad y deduplicación:** revisión de registros y aplicación de reglas definidas en el proyecto.
7. **Construcción de la base analítica:** selección, transformación y organización de variables para las etapas posteriores.
8. **Modelamiento y análisis espacial:** tareas que se encuentran en `src/modeling/` y que utilizan las bases preparadas.

Este listado representa las etapas funcionales y no sustituye el orden literal de ejecución de los scripts.

## Ejecución

Consultar los nombres y el orden de los ejecutables directamente en `pipelines/`. Ejecutar cada script desde la raíz del repositorio, salvo que el propio script o las instrucciones específicas indiquen otra cosa.

## Interrupciones y recuperación

No debe asumirse que todos los procesos guardan automáticamente su progreso ante una interrupción. La existencia de archivos intermedios, checkpoints o mecanismos de reanudación depende de la implementación de cada script.

Antes de ejecutar procesos extensos:

- revisar las rutas de salida y los archivos que se sobrescribirán;
- verificar si el script guarda resultados parciales;
- verificar si puede reanudarse desde un checkpoint;
- conservar los datos originales y evitar sobrescribirlos accidentalmente.

## Resultados

Los archivos generados, sus nombres y formatos deben identificarse revisando las rutas de salida configuradas y el código de cada ejecutable. No se establece aquí un nombre de archivo como resultado garantizado.
