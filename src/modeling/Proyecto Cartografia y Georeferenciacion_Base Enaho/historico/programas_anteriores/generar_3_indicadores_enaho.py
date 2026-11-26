"""Genera tres indicadores territoriales POR MANZANA DE REFERENCIA para ENAHO 2025.

No altera ENAHO original ni sustituye la ubicación del conglomerado por una vivienda.
Requiere: pandas, numpy, geopandas, shapely. Ejecutar en la raíz del proyecto ENAHO.
"""
from pathlib import Path
import zipfile
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import STRtree, distance as geom_distance

ROOT = Path(__file__).resolve().parent
DATOS = ROOT / 'datos'
OUT = ROOT / 'entrega_final_3_indicadores'
RADIO_M = 500
CRS_METRICO = 32718  # WGS 84 / UTM 18S; distancias en metros para Lima


def clave(valor):
    if pd.isna(valor) or not str(valor).strip():
        return ''
    s = str(valor).strip()
    return s[:-2] if s.endswith('.0') and s[:-2].isdigit() else s


def ubigeo(valor):
    s = clave(valor)
    return s.zfill(6) if s.isdigit() else s


def encontrar_base():
    candidatos = [
        ROOT / 'entrega_final_enaho' / '01_BASE_ENAHO_INTEGRADA_AUDITADA.csv',
        ROOT / 'salidas' / '01_BASE_ENAHO_INTEGRADA_AUDITADA.csv',
        ROOT / 'salidas' / '01_BASE_ENAHO_FINAL_INTEGRADA.csv',
    ]
    for p in candidatos:
        if p.exists():
            return p
    raise FileNotFoundError('No encontré la base ENAHO procesada. Revisar carpeta entrega_final_enaho o salidas. No utilizar la ENAHO original sin indicadores.')


def leer_manzanas(pares):
    shp = DATOS / 'estratificacion' / 'Manzanas_estratos_2020.shp'
    if not shp.exists():
        raise FileNotFoundError(f'Falta cartografía original: {shp}')
    capas = gpd.read_file(shp)
    for c in ['IDMANZANA', 'UBIGEO', 'geometry']:
        if c not in capas:
            raise ValueError(f'No existe {c} en los polígonos')
    capas['__id'] = capas.IDMANZANA.map(clave)
    capas['__ubi'] = capas.UBIGEO.map(ubigeo)
    capas = capas.merge(pares, on=['__id', '__ubi'], how='inner')
    capas = capas.loc[capas.geometry.notna() & ~capas.geometry.is_empty, ['__id', '__ubi', 'geometry']].copy()
    if capas.empty:
        raise RuntimeError('Ninguna manzana ENAHO coincidió con los polígonos originales. Revisar identificadores.')
    capas = capas.to_crs(CRS_METRICO)
    # Dos geometrías con la misma clave corresponden a una sola unidad para el cálculo.
    if capas.duplicated(['__id', '__ubi']).any():
        capas = capas.dissolve(by=['__id', '__ubi'], as_index=False)
    return capas


def leer_datacrim():
    ruta = DATOS / 'DATACRIM_2024.zip'
    if not ruta.exists():
        raise FileNotFoundError(f'Falta DATACRIM: {ruta}')
    with zipfile.ZipFile(ruta) as z:
        csvs = [x for x in z.namelist() if x.lower().endswith('.csv')]
        if len(csvs) != 1:
            raise RuntimeError(f'Se requiere un CSV DATACRIM dentro del ZIP: {csvs}')
        with z.open(csvs[0]) as f:
            d = pd.read_csv(f, usecols=['ID_DENUNCIA', 'x', 'y'], low_memory=False)
    total = len(d)
    d = d.drop_duplicates(subset='ID_DENUNCIA')
    lon = pd.to_numeric(d.x, errors='coerce')
    lat = pd.to_numeric(d.y, errors='coerce')
    ok = lon.between(-82, -68) & lat.between(-19, -0.5)
    puntos = gpd.GeoSeries(gpd.points_from_xy(lon[ok], lat[ok]), crs=4326).to_crs(CRS_METRICO)
    print(f'DATACRIM: {total} filas, {len(d)} denuncias únicas, {len(puntos)} coordenadas válidas')
    return puntos.to_numpy()


def main():
    entrada = encontrar_base()
    print('Base de entrada:', entrada)
    base = pd.read_csv(entrada, low_memory=False,
                       dtype={'geo_id_manzana_inei': 'string', 'geo_ubigeo_manzana': 'string', 'ubigeo': 'string'})
    requeridas = ['registro_fuente_id', 'geo_id_manzana_inei', 'geo_ubigeo_manzana',
                  'geo_estrato_socioeconomico_2020', 'geo_puntaje_manzana_500m', 'conglome']
    faltan = [c for c in requeridas if c not in base.columns]
    if faltan:
        raise ValueError(f'Columnas necesarias ausentes: {faltan}')
    if base.registro_fuente_id.isna().any() or base.registro_fuente_id.duplicated().any():
        raise ValueError('registro_fuente_id faltante o duplicado')
    n = len(base)
    base['__id'] = base.geo_id_manzana_inei.map(clave)
    base['__ubi'] = base.geo_ubigeo_manzana.map(ubigeo)
    asociados = base[(base.__id != '') & (base.__ubi != '')].copy()
    pares = asociados[['__id', '__ubi']].drop_duplicates()
    print('Registros ENAHO:', n, '| Manzanas de referencia distintas:', len(pares))
    for c in ['geo_estrato_socioeconomico_2020', 'geo_puntaje_manzana_500m']:
        n_distintos = asociados.groupby(['__id','__ubi'])[c].nunique(dropna=False)
        if n_distintos.gt(1).any():
            raise ValueError(f'Una manzana tiene valores contradictorios en {c}')
    pol = leer_manzanas(pares)
    sin_pol = pares.merge(pol[['__id','__ubi']], on=['__id','__ubi'], how='left', indicator=True)
    ausentes = sin_pol.loc[sin_pol._merge.eq('left_only')]
    if not ausentes.empty:
        raise RuntimeError(f'Faltan {len(ausentes)} manzanas en la cartografía original; no se generará una salida incompleta')
    if len(pol) != len(pares):
        raise RuntimeError('La cardinalidad de manzanas no cuadra')
    # Un punto INTERIOR representativo por manzana (no coordenada de vivienda).
    puntos = pol.geometry.representative_point().to_numpy()
    delitos = leer_datacrim()
    tree = STRtree(delitos)
    conteos = np.zeros(len(pol), dtype=np.int64)
    for i in range(0, len(puntos), 100):
        lote = puntos[i:i+100]
        idx_p, idx_d = tree.query(lote, predicate='dwithin', distance=RADIO_M)
        if len(idx_p):
            ds = geom_distance(lote[idx_p], delitos[idx_d])
            conteos[i:i+len(lote)] = np.bincount(idx_p[ds <= RADIO_M], minlength=len(lote))
        if i and i % 1000 == 0:
            print('Manzanas procesadas:', i, '/', len(puntos), flush=True)
    pol['IND_DELINCUENCIA'] = conteos
    # Registrar el método para que el conteo no se confunda con una tasa o un puntaje 0-10.
    pol['METODO_DELINCUENCIA'] = 'DATACRIM_2024_DENUNCIAS_500M_PUNTO_INTERIOR_MANZANA'
    base = base.merge(pol[['__id','__ubi','IND_DELINCUENCIA','METODO_DELINCUENCIA']],
                      on=['__id','__ubi'], how='left', validate='many_to_one')
    base['IND_ESTRATO'] = base['geo_estrato_socioeconomico_2020']
    base['IND_ACCESIBILIDAD'] = pd.to_numeric(base['geo_puntaje_manzana_500m'], errors='coerce')
    base['IND_DELINCUENCIA'] = base['IND_DELINCUENCIA'].astype('Int64')
    base['UNIDAD_INDICADORES'] = 'MANZANA_REFERENCIA_CONGLOMERADO'
    base['RADIO_DELINCUENCIA_M'] = RADIO_M
    base['FUENTE_DELINCUENCIA'] = 'DATACRIM_2024'
    base['IND_ESTRATO_CODIGO_0_SIN_INTERPRETAR'] = base.IND_ESTRATO.astype('string').isin(['0','0.0']).fillna(False)
    base['ADVERTENCIA_UNIDAD'] = 'PUNTO_CONGLOMERADO_NO_VIVIENDA; MANZANA_REFERENCIA_APROXIMADA'
    if len(base) != n:
        raise AssertionError('Se alteró el total de registros')
    if not base.IND_ACCESIBILIDAD.dropna().between(0, 10).all():
        raise ValueError('Puntajes de accesibilidad fuera de escala 0-10')
    if len(asociados) != int(base.IND_DELINCUENCIA.notna().sum()):
        raise RuntimeError('No se calcularon los conteos de todas las manzanas asociadas')
    grupos = base.loc[base.__id != ''].groupby(['__id','__ubi'], dropna=False)
    for c in ['IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA']:
        if grupos[c].nunique(dropna=False).gt(1).any():
            raise AssertionError(f'{c}: hay valores diferentes para una misma manzana')
    # Los hogares de un conglomerado comparten los indicadores territoriales si la manzana de referencia es única.
    for c in ['IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA']:
        if base.groupby('conglome')[c].nunique(dropna=False).gt(1).any():
            raise AssertionError(f'{c} no es constante dentro de conglomerado')
    print('CONTROL OK: UN valor por dimensión y manzana, y coherencia por conglomerado')
    base = base.drop(columns=['__id','__ubi'])
    OUT.mkdir(exist_ok=True)
    base.to_csv(OUT / '01_BASE_INTEGRADA.csv', index=False, encoding='utf-8-sig')
    cols = [c for c in ['registro_fuente_id','conglome','ubigeo','geo_ubigeo_manzana',
             'geo_id_manzana_inei','geo_metodo_manzana','geo_dist_manzana_m',
             'auditoria_revision_obligatoria','auditoria_ubigeo_coincide_punto',
             'IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA',
             'METODO_DELINCUENCIA','ADVERTENCIA_UNIDAD'] if c in base.columns]
    base[cols].to_csv(OUT / '02_CONTROL_CALIDAD.csv', index=False, encoding='utf-8-sig')
    resumen = [
        ('registros_enaho', len(base)),
        ('conglomerados', base.conglome.nunique()),
        ('manzanas_referencia', len(pares)),
        ('registros_con_estrato', int(base.IND_ESTRATO.notna().sum())),
        ('registros_con_accesibilidad', int(base.IND_ACCESIBILIDAD.notna().sum())),
        ('registros_con_delincuencia', int(base.IND_DELINCUENCIA.notna().sum())),
        ('radio_delincuencia_m', RADIO_M),
        ('fuente_delincuencia', 'DATACRIM 2024'),
        ('medida_delincuencia', 'conteo denuncias registradas a 500 m del punto interior de manzana'),
        ('medida_accesibilidad', 'indice compuesto escala 0-10, referencia 500 m'),
        ('medida_estrato', 'codigo original INEI 2020; codigo 0 sin etiqueta verificada'),
        ('limitacion', 'coordenadas ENAHO corresponden a conglomerados, no domicilios')]
    pd.DataFrame(resumen, columns=['indicador','valor']).to_csv(OUT / '03_RESUMEN_INDICADORES.csv', index=False, encoding='utf-8-sig')
    print('LISTO: tres CSV en', OUT)
    for k, v in resumen:
        print(k, ':', v)

if __name__ == '__main__':
    main()
