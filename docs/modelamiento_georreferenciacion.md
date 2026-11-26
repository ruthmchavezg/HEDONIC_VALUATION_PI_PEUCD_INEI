# Modelamiento y georreferenciación

## Ubicación del código

Los componentes y scripts relacionados con el modelamiento, la predicción y la georreferenciación se encuentran en:

```text
src/modeling/
```

Esta ubicación es la referencia para consultar las implementaciones vigentes, sus entradas, sus parámetros y sus salidas.

## Componente de modelamiento

El modelamiento utiliza la base preparada por las etapas de procesamiento para analizar la relación entre los atributos de los inmuebles y el valor de alquiler. La especificación concreta (algoritmo, variables, transformaciones, criterios de entrenamiento y evaluación) debe documentarse a partir de los scripts y resultados vigentes.

## Componente espacial

La georreferenciación permite incorporar información de ubicación al flujo analítico, siempre que la fuente y los procedimientos implementados proporcionen los elementos necesarios. Los métodos de geocodificación, validación de coordenadas, asignación geográfica y derivación de atributos espaciales deben verificarse en los scripts de `src/modeling/`.

## Predicción

Los procedimientos de predicción, formatos de entrada, columnas requeridas, artefactos de modelo y formatos de salida deben consultarse en los ejecutables y módulos específicos. Este documento no afirma que un modelo o artefacto particular se genere automáticamente.

## Validación y uso de resultados

Antes de utilizar predicciones:

- comprobar que las variables de entrada corresponden a la especificación del modelo;
- verificar la cobertura y consistencia de la información geográfica;
- revisar las métricas y criterios de evaluación reportados;
- considerar las limitaciones de los datos y del método;
- evitar interpretar una predicción como precio de transacción garantizado.

## Documentación específica pendiente de completar desde el código

Para describir completamente la implementación, registrar:

- nombre y especificación del modelo;
- variables utilizadas y sus transformaciones;
- partición de datos y procedimiento de validación;
- métricas de desempeño;
- método de georreferenciación y fuentes geográficas;
- manejo de coordenadas faltantes o inválidas;
- artefactos generados y formato de las predicciones.
