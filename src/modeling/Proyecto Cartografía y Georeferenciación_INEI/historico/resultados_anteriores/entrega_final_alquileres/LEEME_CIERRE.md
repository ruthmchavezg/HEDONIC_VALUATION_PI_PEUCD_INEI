# Base de alquileres — cartografía, accesibilidad y DATACRIM

Generada automáticamente por `ejecutar_entrega.py`.

Fuentes: BASE_ALQUILERES.csv, manzanas de estratificación INEI 2020, Geofabrik/OSM, DATACRIM 2024 y límites distritales INEI.

- No se modificaron los 49 campos originales de la base de anuncios.
- Estrato asociado a manzana: pertenencia geométrica o proximidad hasta 500 m; distinguir ambos métodos.
- Puntajes de accesibilidad por manzana en escala 0–10 para radios 300/500/800 m. Fórmula 10 × suma ponderada 1/(1+distancia/radio); pesos parque 0.35, hospital 0.25, comisaría 0.25, vía 0.15. Pesos propuestos, no validados externamente.
- DATACRIM 2024: conteos de denuncias cercanas a coordenadas del anuncio; no implica tasas de criminalidad ni localización exacta.
- Auditoría INEI: compara distrito declarado, distrito de manzana y distrito geográfico censal. Una concordancia territorial no garantiza ubicación real.
- Casos inconsistentes o con ubicación aproximada se conservan etiquetados; no se imputan correcciones ni se eliminan registros.
- Estos son insumos para análisis: revisar sensibilidad por calidad espacial antes de inferencia econométrica.

Ejecutar desde la carpeta de proyecto: `py ejecutar_entrega.py`. Con `--solo-consolidar` solo consolida archivos existentes, no los recalcula.
