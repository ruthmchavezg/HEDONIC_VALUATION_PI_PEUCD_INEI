# **DICCIONARIO DESCRIPTIVO
DE VARIABLES**

Base final de alquileres · Urbania y Adondevivir

Versión elaborada a partir de los 92 encabezados del Excel y la lista de variables del documento grupo.docx.

## 1. Objetivo y alcance

Este documento describe brevemente los encabezados de la hoja principal de la base base_final_alquileres_completa.xlsx. Se tomó como referencia la lista de variables de grupo.docx y se verificó que sus 92 encabezados coinciden con los 92 encabezados del Excel, en el mismo orden.

Las descripciones explican el significado funcional que se desprende del nombre de cada variable y de los valores observados en la base. Cuando el nombre no permite determinar por completo la regla de cálculo, se indica que debe confirmarse en el código o en la documentación técnica.

## 2. Convenciones de lectura

Las variables terminadas en _fuente indican, en general, el origen o campo del que se obtuvo un dato.

Las variables terminadas en _conflicto identifican discrepancias entre evidencias o valores detectados.

Las variables con prefijo attr_ representan atributos o servicios identificados en el anuncio; suelen codificarse como indicadores.

Las variables con prefijo flag_ son banderas de control que señalan posibles inconsistencias.

Los campos anon contienen texto sometido a anonimización; no deben interpretarse como el texto original íntegro.

## A. Identificación, trazabilidad y procedencia

<table>
<thead>
<tr>
<th>Encabezado / variable</th>
<th>Descripción</th>
</tr>
</thead>
<tbody>
<tr>
<td>grupo_inmueble</td>
<td>Identificador del grupo de anuncios que fueron agrupados como posibles publicaciones del mismo inmueble.</td>
</tr>
<tr>
<td>n_anuncios_grupo</td>
<td>Cantidad de anuncios que integran el grupo de inmueble.</td>
</tr>
<tr>
<td>id_anuncio</td>
<td>Identificador único del anuncio en la base, normalmente compuesto por el portal y el identificador de origen.</td>
</tr>
<tr>
<td>portal</td>
<td>Portal inmobiliario del que procede el anuncio, por ejemplo Urbania o Adondevivir.</td>
</tr>
<tr>
<td>canal</td>
<td>Canal o medio por el que se obtuvo el registro; permite distinguir anuncios de portales u otros canales.</td>
</tr>
<tr>
<td>origen_dato</td>
<td>Procedencia del dato o fuente utilizada para construir el registro.</td>
</tr>
<tr>
<td>fecha_captura</td>
<td>Fecha en que el anuncio fue recopilado o incorporado a la base.</td>
</tr>
<tr>
<td>id_contenido</td>
<td>Identificador del contenido o publicación original, cuando existe y se conserva por separado del identificador analítico.</td>
</tr>
<tr>
<td>fecha_publicacion</td>
<td>Fecha en que el anuncio fue publicado en el portal, si la fuente la proporciona.</td>
</tr>
<tr>
<td>ids_anuncios_grupo</td>
<td>Lista de identificadores de los anuncios que forman parte del mismo grupo de inmueble.</td>
</tr>
</tbody>
</table>

## B. Ubicación y coordenadas

<table>
<thead>
<tr>
<th>Encabezado / variable</th>
<th>Descripción</th>
</tr>
</thead>
<tbody>
<tr>
<td>distrito</td>
<td>Distrito normalizado en el que se ubica el inmueble.</td>
</tr>
<tr>
<td>ambito</td>
<td>Ámbito geográfico asignado al registro según la delimitación territorial del estudio.</td>
</tr>
<tr>
<td>latitud</td>
<td>Coordenada geográfica de latitud del inmueble.</td>
</tr>
<tr>
<td>longitud</td>
<td>Coordenada geográfica de longitud del inmueble.</td>
</tr>
<tr>
<td>precision_coord</td>
<td>Indicador o categoría que describe la precisión o procedencia de las coordenadas geográficas.</td>
</tr>
<tr>
<td>ubicacion_texto</td>
<td>Texto de ubicación o dirección extraído del anuncio, conservado como referencia textual.</td>
</tr>
</tbody>
</table>

## C. Clasificación del inmueble y elegibilidad

<table>
<thead>
<tr>
<th>Encabezado / variable</th>
<th>Descripción</th>
</tr>
</thead>
<tbody>
<tr>
<td>tipo_inmueble</td>
<td>Categoría general del inmueble identificada para el análisis, por ejemplo departamento o cuarto.</td>
</tr>
<tr>
<td>tipo_alquiler</td>
<td>Periodicidad o modalidad temporal del alquiler, por ejemplo mensual.</td>
</tr>
<tr>
<td>modalidad</td>
<td>Modalidad comercial detectada en el anuncio, por ejemplo alquiler o venta.</td>
</tr>
<tr>
<td>tipo_inmueble_fuente</td>
<td>Tipo de inmueble tal como aparece en la fuente original, antes de homologarlo.</td>
</tr>
<tr>
<td>tipo_inmueble_homologado</td>
<td>Categoría de inmueble estandarizada para que los anuncios de distintos portales sean comparables.</td>
</tr>
<tr>
<td>apto_modelo</td>
<td>Indicador que señala si el registro cumple los criterios definidos para ser utilizado en el modelo.</td>
</tr>
<tr>
<td>motivo_no_apto</td>
<td>Explicación del motivo por el que un registro fue clasificado como no apto para el modelo.</td>
</tr>
<tr>
<td>es_habitacion</td>
<td>Indicador de si el inmueble anunciado corresponde a una habitación y no a una unidad habitacional completa.</td>
</tr>
</tbody>
</table>

## D. Precios y mantenimiento

<table>
<thead>
<tr>
<th>Encabezado / variable</th>
<th>Descripción</th>
</tr>
</thead>
<tbody>
<tr>
<td>precio_pen_pub</td>
<td>Precio de alquiler publicado originalmente en soles (PEN), cuando está disponible.</td>
</tr>
<tr>
<td>precio_usd_pub</td>
<td>Precio de alquiler publicado originalmente en dólares estadounidenses (USD), cuando está disponible.</td>
</tr>
<tr>
<td>precio_convertido_usd</td>
<td>Indicador o resultado asociado a la conversión del precio a dólares. En la muestra aparece como True/False; confirmar en el código si representa estado de conversión o valor calculado.</td>
</tr>
<tr>
<td>moneda_pub</td>
<td>Moneda o combinación de monedas en que el precio fue publicado.</td>
</tr>
<tr>
<td>mantenimiento_pen</td>
<td>Costo de mantenimiento publicado en soles (PEN), si está disponible.</td>
</tr>
<tr>
<td>mantenimiento_usd</td>
<td>Costo de mantenimiento publicado en dólares estadounidenses (USD), si está disponible.</td>
</tr>
<tr>
<td>mantenimiento_fuente</td>
<td>Origen o evidencia de la que se obtuvo el dato de mantenimiento.</td>
</tr>
<tr>
<td>mantenimiento_incluido</td>
<td>Indicador de si el costo de mantenimiento está incluido en el precio de alquiler.</td>
</tr>
</tbody>
</table>

## E. Características y superficies

<table>
<thead>
<tr>
<th>Encabezado / variable</th>
<th>Descripción</th>
</tr>
</thead>
<tbody>
<tr>
<td>dormitorios</td>
<td>Cantidad de dormitorios homologada para el análisis.</td>
</tr>
<tr>
<td>banos</td>
<td>Cantidad total de baños considerada en la base analítica.</td>
</tr>
<tr>
<td>estacionamientos</td>
<td>Cantidad de estacionamientos asociados al inmueble.</td>
</tr>
<tr>
<td>area_total_m2</td>
<td>Área total del inmueble en metros cuadrados, según el criterio de homologación del proyecto.</td>
</tr>
<tr>
<td>area_titulo_m2</td>
<td>Área en metros cuadrados extraída específicamente del título del anuncio.</td>
</tr>
<tr>
<td>area_terreno_m2</td>
<td>Área del terreno en metros cuadrados, cuando se identifica por separado.</td>
</tr>
<tr>
<td>area_construida_m2</td>
<td>Área construida del inmueble en metros cuadrados.</td>
</tr>
<tr>
<td>area_techada_m2</td>
<td>Área techada del inmueble en metros cuadrados.</td>
</tr>
<tr>
<td>dormitorios_fuente</td>
<td>Cantidad de dormitorios obtenida directamente de un campo estructurado de la fuente o del origen identificado.</td>
</tr>
<tr>
<td>dormitorios_conflicto</td>
<td>Indicador de conflicto entre distintas evidencias o valores detectados para dormitorios.</td>
</tr>
<tr>
<td>banos_fuente</td>
<td>Cantidad de baños obtenida de la fuente o del campo de origen identificado.</td>
</tr>
<tr>
<td>banos_conflicto</td>
<td>Indicador de conflicto entre distintas evidencias o valores detectados para baños.</td>
</tr>
<tr>
<td>estacionamientos_fuente</td>
<td>Cantidad de estacionamientos obtenida de la fuente o del campo de origen identificado.</td>
</tr>
<tr>
<td>estacionamientos_conflicto</td>
<td>Indicador de conflicto entre distintas evidencias o valores detectados para estacionamientos.</td>
</tr>
<tr>
<td>banos_propios</td>
<td>Cantidad o indicador de baños de uso propio/exclusivo del inmueble o habitación.</td>
</tr>
<tr>
<td>banos_compartidos</td>
<td>Cantidad o indicador de baños compartidos con otros ocupantes.</td>
</tr>
<tr>
<td>banos_visita</td>
<td>Cantidad o indicador de baños de visita.</td>
</tr>
<tr>
<td>banos_tipo</td>
<td>Clasificación del tipo de baño identificado, por ejemplo propio o compartido.</td>
</tr>
<tr>
<td>banos_evidencia</td>
<td>Texto o evidencia que respalda la clasificación asignada al tipo de baño.</td>
</tr>
</tbody>
</table>

## F. Piso, construcción y antigüedad

<table>
<thead>
<tr>
<th>Encabezado / variable</th>
<th>Descripción</th>
</tr>
</thead>
<tbody>
<tr>
<td>piso_departamento</td>
<td>Número del piso en el que se encuentra el departamento.</td>
</tr>
<tr>
<td>cant_pisos</td>
<td>Cantidad total de pisos del edificio o inmueble, cuando se conoce.</td>
</tr>
<tr>
<td>piso_fuente</td>
<td>Procedencia o campo del que se obtuvo el número de piso.</td>
</tr>
<tr>
<td>cant_pisos_fuente</td>
<td>Procedencia o campo del que se obtuvo la cantidad total de pisos.</td>
</tr>
<tr>
<td>anio_construccion_texto</td>
<td>Referencia textual del anuncio relacionada con el año de construcción o antigüedad.</td>
</tr>
<tr>
<td>antiguedad_anios</td>
<td>Antigüedad estimada o declarada del inmueble, expresada en años.</td>
</tr>
<tr>
<td>anio_construccion</td>
<td>Año de construcción del inmueble, cuando puede determinarse.</td>
</tr>
<tr>
<td>anio_construccion_fuente</td>
<td>Procedencia o evidencia utilizada para determinar el año de construcción.</td>
</tr>
</tbody>
</table>

## G. Texto, anonimización y temporalidad

<table>
<thead>
<tr>
<th>Encabezado / variable</th>
<th>Descripción</th>
</tr>
</thead>
<tbody>
<tr>
<td>titulo_anon</td>
<td>Título del anuncio después del proceso de anonimización.</td>
</tr>
<tr>
<td>descripcion_anon</td>
<td>Descripción del anuncio después de anonimizar datos sensibles y montos que puedan producir fuga de la variable objetivo.</td>
</tr>
<tr>
<td>motivo_temporalidad</td>
<td>Regla o evidencia que explica cómo se determinó la periodicidad del alquiler.</td>
</tr>
<tr>
<td>ofrece_temporal</td>
<td>Indicador de si el anuncio ofrece alquiler temporal o de corta duración.</td>
</tr>
</tbody>
</table>

## H. Atributos y servicios

<table>
<thead>
<tr>
<th>Encabezado / variable</th>
<th>Descripción</th>
</tr>
</thead>
<tbody>
<tr>
<td>attr_amoblado</td>
<td>Indicador de si el inmueble se ofrece amoblado.</td>
</tr>
<tr>
<td>attr_piscina</td>
<td>Indicador de si el anuncio menciona piscina.</td>
</tr>
<tr>
<td>attr_jardin</td>
<td>Indicador de si el inmueble cuenta con jardín.</td>
</tr>
<tr>
<td>attr_terraza</td>
<td>Indicador de si el inmueble cuenta con terraza.</td>
</tr>
<tr>
<td>attr_seguridad</td>
<td>Indicador de si se menciona seguridad, vigilancia u otro servicio equivalente.</td>
</tr>
<tr>
<td>attr_ascensor</td>
<td>Indicador de si el inmueble o edificio cuenta con ascensor.</td>
</tr>
<tr>
<td>attr_mascotas</td>
<td>Indicador de si se permiten mascotas o se menciona una condición relacionada con ellas.</td>
</tr>
<tr>
<td>attr_vista_mar</td>
<td>Indicador de si el anuncio menciona vista al mar.</td>
</tr>
<tr>
<td>attr_lavanderia</td>
<td>Indicador de si el inmueble cuenta con lavandería o área de lavado.</td>
</tr>
<tr>
<td>attr_cuarto_servicio</td>
<td>Indicador de si cuenta con cuarto de servicio.</td>
</tr>
<tr>
<td>attr_aire_acondicionado</td>
<td>Indicador de si cuenta con aire acondicionado.</td>
</tr>
<tr>
<td>attr_gimnasio</td>
<td>Indicador de si el edificio o inmueble ofrece gimnasio.</td>
</tr>
<tr>
<td>attr_cerca_transporte</td>
<td>Indicador de cercanía a transporte público u opciones de movilidad.</td>
</tr>
<tr>
<td>attr_cerca_comercio</td>
<td>Indicador de cercanía a comercios o establecimientos comerciales.</td>
</tr>
<tr>
<td>attr_cerca_colegios</td>
<td>Indicador de cercanía a colegios o centros educativos.</td>
</tr>
<tr>
<td>attr_cerca_parques</td>
<td>Indicador de cercanía a parques o áreas verdes.</td>
</tr>
<tr>
<td>attr_a_estrenar</td>
<td>Indicador de si el inmueble se anuncia como nuevo o para estrenar.</td>
</tr>
<tr>
<td>attr_remodelado</td>
<td>Indicador de si el inmueble se anuncia como remodelado.</td>
</tr>
<tr>
<td>attr_semi_amoblado</td>
<td>Indicador de si se ofrece parcialmente amoblado.</td>
</tr>
<tr>
<td>attr_linea_blanca</td>
<td>Indicador de si se incluyen electrodomésticos de línea blanca.</td>
</tr>
<tr>
<td>attr_agua_caliente</td>
<td>Indicador de si se menciona disponibilidad de agua caliente.</td>
</tr>
<tr>
<td>attr_walk_in_closet</td>
<td>Indicador de si cuenta con vestidor tipo walk-in closet.</td>
</tr>
<tr>
<td>attr_coworking</td>
<td>Indicador de si el edificio ofrece espacio de coworking.</td>
</tr>
<tr>
<td>attr_zona_parrilla</td>
<td>Indicador de si cuenta con zona de parrilla o BBQ.</td>
</tr>
<tr>
<td>attr_servicios_basicos</td>
<td>Indicador de presencia o inclusión de servicios básicos en la oferta.</td>
</tr>
<tr>
<td>attr_servicios_basicos_disponibles</td>
<td>Indicador de disponibilidad explícita de servicios básicos; revisar en el código la diferencia exacta frente a attr_servicios_basicos.</td>
</tr>
<tr>
<td>attr_vista_ciudad</td>
<td>Indicador de si el anuncio menciona vista a la ciudad.</td>
</tr>
<tr>
<td>attr_internet</td>
<td>Indicador de si se menciona disponibilidad o inclusión de internet.</td>
</tr>
</tbody>
</table>

## I. Banderas de calidad

<table>
<thead>
<tr>
<th>Encabezado / variable</th>
<th>Descripción</th>
</tr>
</thead>
<tbody>
<tr>
<td>flag_area_total_menor_construida</td>
<td>Bandera de control que señala casos en los que el área total es menor que el área construida, una posible inconsistencia que requiere revisión.</td>
</tr>
</tbody>
</table>

## 10. Observaciones para validar antes de cerrar el diccionario

precio_convertido_usd: en los registros observados aparece como un valor lógico (True/False), pese a que el nombre podría sugerir un importe convertido. Confirmar su significado exacto en el código y, si corresponde, considerar un nombre más explícito.

precision_coord: documentar el catálogo de valores posibles (por ejemplo, EXACT) y el método con el que se asigna la precisión.

attr_servicios_basicos y attr_servicios_basicos_disponibles: precisar la diferencia entre ambos indicadores para evitar duplicidad semántica.

apto_modelo y motivo_no_apto: documentar las reglas y umbrales que determinan la elegibilidad del anuncio.

Los campos de fuente y conflicto deben conservarse para permitir trazabilidad y auditoría de la homologación.

Fin del documento
