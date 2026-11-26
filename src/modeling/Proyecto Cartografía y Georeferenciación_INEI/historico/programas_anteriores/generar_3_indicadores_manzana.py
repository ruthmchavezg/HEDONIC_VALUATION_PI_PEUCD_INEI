"""Entrega de alquileres con UN indicador por dimensión, todos definidos a nivel de manzana.
No corrige ubicaciones de anuncios ni sustituye las fuentes originales.
Requiere: pandas, numpy, geopandas, shapely, pyogrio (requirements.txt previo).
"""
from pathlib import Path
import zipfile
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import STRtree, distance as geom_distance

ROOT = Path(__file__).resolve().parent
DATOS = ROOT / 'datos'
ENTRADA = ROOT / 'entrega_final_alquileres' / '01_BASE_ALQUILERES_AUDITORIA_INEI.csv'
if not ENTRADA.exists():
    ENTRADA = ROOT / 'salidas' / '01_BASE_FINAL_INTEGRADA.csv'
OUT = ROOT / 'entrega_final_3_indicadores'
OUT.mkdir(parents=True, exist_ok=True)
RADIO_M = 500
CRS_METRICO = 32718  # WGS84 / UTM zona 18S para Lima Metropolitana


def clave(v):
    """ID de manzana como TEXTO; evita pérdida de precisión y notación científica."""
    if pd.isna(v) or str(v).strip() == '':
        return ''
    s = str(v).strip()
    return s[:-2] if s.endswith('.0') and s[:-2].isdigit() else s


def ubigeo(v):
    s = clave(v)
    return s.zfill(6) if s.isdigit() else s


def leer_manzanas():
    shape = DATOS / 'estratificacion' / 'Manzanas_estratos_2020.shp'
    if not shape.exists():
        raise FileNotFoundError(f'Falta la fuente original de manzanas: {shape}')
    pol = gpd.read_file(shape)
    for c in ('IDMANZANA', 'UBIGEO', 'geometry'):
        if c not in pol.columns:
            raise ValueError(f'Falta {c} en manzanas INEI')
    pol['id'] = pol['IDMANZANA'].map(clave)
    pol['ubi'] = pol['UBIGEO'].map(ubigeo)
    pol = pol[pol.geometry.notna() & (~pol.geometry.is_empty)].copy()
    pol = pol.to_crs(epsg=CRS_METRICO)
    return pol


def leer_delitos():
    archivo = DATOS / 'DATACRIM_2024.zip'
    if not archivo.exists():
        raise FileNotFoundError(f'Falta la fuente DATACRIM: {archivo}')
    with zipfile.ZipFile(archivo) as z:
        csvs = [n for n in z.namelist() if n.lower().endswith('.csv')]
        if len(csvs) != 1:
            raise ValueError(f'DATACRIM requiere un único CSV dentro del ZIP: {csvs}')
        with z.open(csvs[0]) as f:
            d = pd.read_csv(f, usecols=['ID_DENUNCIA', 'x', 'y'], low_memory=False)
    antes = len(d)
    d = d.drop_duplicates(subset=['ID_DENUNCIA'])
    x = pd.to_numeric(d['x'], errors='coerce')
    y = pd.to_numeric(d['y'], errors='coerce')
    ok = x.between(-82, -68) & y.between(-19, -0.5)
    puntos = gpd.GeoSeries(gpd.points_from_xy(x[ok], y[ok]), crs='EPSG:4326').to_crs(epsg=CRS_METRICO)
    print(f'DATACRIM: {antes} filas; {len(d)} denuncias únicas; {len(puntos)} coordenadas válidas')
    return puntos.to_numpy()


def main():
    if not ENTRADA.exists():
        raise FileNotFoundError('No se encuentra la base integrada de alquileres. Ejecuta primero: py ejecutar_entrega.py')
    base = pd.read_csv(ENTRADA, low_memory=False, dtype={
        'geo_id_manzana_inei': 'string', 'geo_ubigeo_inei': 'string', 'id_anuncio': 'string'
    })
    columnas = ['registro_fuente_id','geo_id_manzana_inei','geo_ubigeo_inei',
                'estrato_socioeconomico_2020','geo_puntaje_manzana_500m']
    faltan = [c for c in columnas if c not in base.columns]
    if faltan: raise ValueError(f'La base no tiene estas columnas requeridas: {faltan}')
    if len(base) != 6812: print(f'AVISO: la base contiene {len(base)} anuncios (no necesariamente error).')
    if base['registro_fuente_id'].isna().any() or base['registro_fuente_id'].duplicated().any():
        raise ValueError('Los identificadores de registro son nulos o están duplicados')

    base['__id'] = base.geo_id_manzana_inei.map(clave)
    base['__ubi'] = base.geo_ubigeo_inei.map(ubigeo)
    validas = base[(base.__id != '') & (base.__ubi != '')].copy()
    pares = validas[['__id','__ubi']].drop_duplicates()
    print('Anuncios:',len(base),'Manzanas vinculadas distintas:',len(pares))

    # Si una misma manzana recibe estratos o accesibilidades diferentes, NO emitir una base engañosa.
    for col in ['estrato_socioeconomico_2020','geo_puntaje_manzana_500m']:
        distintos = validas.groupby(['__id','__ubi'],dropna=False)[col].nunique(dropna=False)
        if (distintos > 1).any():
            raise ValueError(f'Inconsistencia: la misma manzana tiene distintos valores de {col}')
    pol = leer_manzanas()
    subset = pol.merge(pares, left_on=['id','ubi'], right_on=['__id','__ubi'], how='inner')
    faltantes = pares.merge(subset[['__id','__ubi']].drop_duplicates(),on=['__id','__ubi'],how='left',indicator=True)
    missing = faltantes[faltantes['_merge'] == 'left_only']
    if len(missing):
        print('AVISO: faltan',len(missing),'identificadores de manzana en polígonos originales; quedarán sin conteo')
    if subset.duplicated(['__id','__ubi']).any():
        # Dissolve para asegurar UN punto representativo por manzana si hay varias partes.
        subset = subset.dissolve(by=['__id','__ubi'], as_index=False)
    subset = subset[['__id','__ubi','geometry']].copy()
    puntos_manzana = subset.geometry.representative_point()  # punto INTERIOR, no centroide fuera de polígono

    delitos = leer_delitos()
    arbol = STRtree(delitos)
    conteos = np.zeros(len(subset),dtype=np.int64)
    for start in range(0,len(subset),100):
        lote = puntos_manzana.iloc[start:start+100].to_numpy()
        idx_p, idx_d = arbol.query(lote, predicate='dwithin', distance=RADIO_M)
        if len(idx_p):
            distancias = geom_distance(lote[idx_p],delitos[idx_d])
            conteos[start:start+len(lote)] = np.bincount(idx_p[distancias <= RADIO_M],minlength=len(lote))
        if start and start%1000==0: print('Manzanas DATACRIM procesadas:',start,'/',len(subset),flush=True)
    subset['IND_DELINCUENCIA'] = conteos
    subset['METODO_DELINCUENCIA'] = 'DENUNCIAS_DATACRIM_2024_EN_500M_DESDE_PUNTO_INTERIOR_MANZANA'

    base = base.merge(subset[['__id','__ubi','IND_DELINCUENCIA','METODO_DELINCUENCIA']],
                      on=['__id','__ubi'],how='left',validate='many_to_one')
    # Una sola variable por dimensión: estrato INEI categórico, accesibilidad 0-10, denuncias contabilizadas.
    base['IND_ESTRATO'] = base['estrato_socioeconomico_2020']
    base['IND_ACCESIBILIDAD'] = pd.to_numeric(base['geo_puntaje_manzana_500m'],errors='coerce')
    base['IND_DELINCUENCIA'] = pd.to_numeric(base['IND_DELINCUENCIA'],errors='coerce').astype('Int64')
    base['UNIDAD_INDICADORES'] = 'MANZANA_REFERENCIA'
    base['RADIO_DELINCUENCIA_M'] = RADIO_M
    base['FUENTE_DELINCUENCIA'] = 'DATACRIM_2024'
    base['IND_ESTRATO_CODIGO_0_SIN_INTERPRETAR'] = base['IND_ESTRATO'].astype(str).str.strip().isin(['0','0.0'])
    base['ADVERTENCIA_UNIDAD'] = np.where(base['__id']!='',
        'PUNTAJES_POR_MANZANA; ASIGNACION_APROXIMADA_SI_PROXY', 'SIN_MANZANA_REFERENCIA')

    if len(base)!=len(pd.read_csv(ENTRADA,usecols=['registro_fuente_id'])):
        raise AssertionError('La integración alteró el número de filas')
    if base['IND_ACCESIBILIDAD'].dropna().between(0,10).all() is False:
        raise ValueError('Puntajes fuera de 0 a 10')
    assert base.loc[base['__id']=='','IND_DELINCUENCIA'].isna().all()
    grupo=base[base.__id!=''].groupby(['__id','__ubi'],dropna=False)
    for c in ['IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA']:
        if (grupo[c].nunique(dropna=False)>1).any():
            raise AssertionError(f'La columna {c} varía dentro de una misma manzana')
    print('Control: cada manzana tiene UN valor por dimensión: CORRECTO')
    base=base.drop(columns=['__id','__ubi'])

    # Conservar todas las variables originales; las 3 nuevas son los INDICADORES PRINCIPALES.
    base.to_csv(OUT/'01_BASE_INTEGRADA.csv',index=False,encoding='utf-8-sig')
    control_cols=[c for c in ['registro_fuente_id','id_anuncio','distrito','geo_id_manzana_inei',
             'geo_ubigeo_inei','geo_metodo_manzana','geo_dist_manzana_m',
             'inei_resultado_auditoria','auditoria_requiere_revision_ampliada',
             'IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA','METODO_DELINCUENCIA'] if c in base.columns]
    base[control_cols].to_csv(OUT/'02_CONTROL_CALIDAD.csv',index=False,encoding='utf-8-sig')
    resumen=[
       ('registros_base',len(base)),('manzanas_vinculadas',len(pares)),
       ('registros_con_estrato',int(base.IND_ESTRATO.notna().sum())),
       ('registros_con_accesibilidad',int(base.IND_ACCESIBILIDAD.notna().sum())),
       ('registros_con_delincuencia',int(base.IND_DELINCUENCIA.notna().sum())),
       ('radio_delincuencia_m',RADIO_M),('fuente_delincuencia','DATACRIM 2024'),
       ('medida_delincuencia','conteo de denuncias registradas en 500m desde punto interior de manzana'),
       ('medida_accesibilidad','puntaje compuesto de referencia 500m en escala 0-10'),
       ('medida_estrato','codigo original INEI 2020: valor 0 sin etiqueta verificada')]
    pd.DataFrame(resumen,columns=['indicador','valor']).to_csv(OUT/'03_RESUMEN_INDICADORES.csv',index=False,encoding='utf-8-sig')
    print('LISTO: 3 CSV generados en',OUT)
    for k,v in resumen:print(k,':',v)

if __name__ == '__main__':main()
