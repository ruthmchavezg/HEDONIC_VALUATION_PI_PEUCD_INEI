# Arquitectura del proyecto

## Propósito

Este documento describe la organización lógica del repositorio **HEDONIC_VALUATION_PI_PEUCD_INEI**, orientado al procesamiento de información inmobiliaria y a la valoración hedónica de alquileres en Lima Metropolitana, en el marco del proyecto PEU-CD / INEI.

## Organización general

- `config/`: configuración centralizada del proyecto, incluyendo parámetros de ejecución.
- `pipelines/`: scripts ejecutables que organizan las etapas del procesamiento y la preparación de datos.
- `src/`: código fuente modular reutilizable.
- `src/pi_nlp/`: componentes del procesamiento de texto y del flujo NLP, incluyendo funciones de procesamiento, calidad y preparación de salidas analíticas.
- `src/modeling/`: scripts y componentes asociados al modelamiento, predicción y georreferenciación.
- `data/`: organización de datos por etapas, cuando corresponda; los datos no necesariamente se distribuyen junto con el repositorio.
- `docs/`: documentación técnica y metodológica del proyecto.

> La estructura exacta de subdirectorios y nombres de scripts puede evolucionar. Para identificar los ejecutables vigentes, consultar directamente `pipelines/` y para los componentes de modelamiento y georreferenciación consultar `src/modeling/`.

## Separación de responsabilidades

La organización distingue entre:

1. **Orquestación:** los scripts de `pipelines/` coordinan las tareas y el orden de ejecución.
2. **Lógica reutilizable:** los módulos de `src/` contienen componentes que pueden ser utilizados por distintos ejecutables.
3. **Configuración:** `config/` centraliza parámetros que deben evitar estar dispersos en los scripts.
4. **Modelamiento y componente espacial:** `src/modeling/` reúne la implementación relacionada con el análisis/modelos y la georreferenciación.
5. **Documentación:** `docs/` describe los componentes y procedimientos.

## Principio de diseño

Se procura separar la lógica de procesamiento de los ejecutables que la invocan, centralizar parámetros de configuración y mantener una secuencia de procesamiento identificable y reproducible.
