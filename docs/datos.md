# Fuentes y estructura de datos

## Alcance

Este documento describe criterios generales para entender y documentar las fuentes de información utilizadas por el proyecto. Las fuentes exactas, sus archivos, los campos y las fechas de captura deben verificarse en el repositorio y en los datos disponibles.

## Fuentes

El proyecto integra información inmobiliaria proveniente de las fuentes definidas por sus procesos de captura e ingestión. Los detalles de cada fuente deben consignarse en una tabla que incluya:

| Campo | Descripción |
|---|---|
| Fuente | Nombre de la fuente o portal. |
| Tipo | Archivo, captura, API u otro mecanismo de ingestión. |
| Fecha de captura | Fecha o periodo al que corresponde la información. |
| Archivo de entrada | Nombre y ubicación relativa del archivo, si aplica. |
| Campos relevantes | Variables proporcionadas por la fuente. |
| Restricciones | Condiciones de acceso, uso, cobertura o calidad. |

## Diccionario de datos

El diccionario debe elaborarse a partir de la base analítica real y de los scripts de transformación. Para cada variable, registrar:

| Campo | Descripción |
|---|---|
| Nombre de variable | Nombre exacto en la base. |
| Definición | Interpretación de la variable. |
| Tipo de dato | Numérico, texto, fecha, booleano, categoría u otro. |
| Unidad | Unidad de medida, cuando corresponda. |
| Procedencia | Fuente original o proceso que la genera. |
| Transformación | Regla aplicada, si existe. |
| Valores válidos | Rango, categorías o condiciones, cuando estén definidos. |

## Calidad de datos

Las comprobaciones de calidad, filtros, reglas de deduplicación y tratamiento de inconsistencias deben documentarse a partir de las configuraciones y módulos que las implementan.

No se deben interpretar automáticamente los valores faltantes, registros descartados o controles de calidad como evidencia de error sin revisar las reglas aplicadas.

## Uso y limitaciones

La información de anuncios inmobiliarios refleja la oferta disponible y las condiciones de las fuentes en el momento de su captura. Puede contener duplicados, inconsistencias, datos incompletos, cambios de precio, anuncios desactualizados o atributos no verificables.

La cobertura y calidad de la base condicionan el análisis y las predicciones. El uso de los datos debe respetar las condiciones de las fuentes y las reglas aplicables de privacidad y tratamiento de información.
