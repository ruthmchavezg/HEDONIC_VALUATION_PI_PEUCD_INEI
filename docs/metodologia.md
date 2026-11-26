# Metodología del proyecto

## Objetivo analítico

El proyecto aborda la valoración hedónica de inmuebles destinados al alquiler en Lima Metropolitana, utilizando información inmobiliaria procesada y variables que describen las características observables de los inmuebles y, cuando corresponda, su entorno.

La valoración hedónica parte de la idea de que el precio observado de un bien puede analizarse en función de un conjunto de atributos que lo caracterizan. En el contexto inmobiliario, dichos atributos pueden incluir características físicas, condiciones de oferta y elementos espaciales, siempre que estén disponibles y formen parte de la especificación analítica.

## Preparación de la información

La información de entrada puede requerir tareas de:

- normalización y estandarización de campos;
- tratamiento de valores faltantes o inconsistentes;
- depuración de registros;
- identificación y tratamiento de duplicados;
- transformación de atributos;
- extracción y estructuración de información textual;
- integración de fuentes.

Las reglas concretas aplicadas se encuentran en los scripts y configuraciones del repositorio. Este documento no presupone reglas, umbrales ni transformaciones que no hayan sido verificadas en código.

## Variables

La base analítica puede reunir variables relativas a:

- características del inmueble;
- características de la oferta y del anuncio;
- atributos derivados del texto;
- atributos espaciales o geográficos.

La definición, codificación y disponibilidad de cada variable deben documentarse en el diccionario de datos y contrastarse con la base final efectivamente utilizada.

## Enfoque hedónico

La etapa de modelamiento busca analizar la relación entre el precio o alquiler observado y los atributos que describen cada inmueble. La especificación final del modelo, las transformaciones, la selección de variables, los criterios de validación y las métricas de evaluación deben consignarse a partir del código ejecutado y del informe de resultados.

## Reproducibilidad

Para reproducir el análisis es necesario:

1. utilizar el entorno y las dependencias declaradas en el repositorio;
2. revisar la configuración vigente;
3. ejecutar los scripts en el orden correspondiente;
4. registrar las bases de entrada y las salidas generadas;
5. conservar, cuando sea posible, los parámetros y artefactos del modelo.

## Alcances y limitaciones

Los resultados dependen de la cobertura, calidad, representatividad y fecha de captura de las fuentes. Los precios publicados pueden diferir de los precios finales de transacción o contratación. Las predicciones son estimaciones condicionadas a los datos y a la especificación del modelo.

Los resultados específicos, métricas y conclusiones empíricas deben incorporarse desde el informe y los artefactos de ejecución, no inferirse a partir de esta descripción general.
