"""Auditoría independiente de ubicación distrital con una capa del INEI.
No modifica los CSV originales ni corrige distritos automáticamente.
Colocar la capa INEI en datos/limites_distritales/ (SHP completo, GPKG o GeoJSON).
"""
from pathlib import Path
import re, unicodedata, zipfile
import pandas as pd
import geopandas as gpd
import numpy as np

ROOT=Path(__file__).resolve().parent
BASE=ROOT/'salidas'/'01_BASE_FINAL_INTEGRADA.csv'
DIR=ROOT/'datos'/'limites_distritales'
OUT=ROOT/'auditoria'; OUT.mkdir(exist_ok=True)

def norm(s):
    if pd.isna(s): return ''
    t=''.join(x for x in unicodedata.normalize('NFD',str(s).upper()) if unicodedata.category(x)!='Mn')
    t=re.sub(r'[^A-Z0-9 ]',' ',t)
    t=re.sub(r'\s+',' ',t).strip()
    return {'CERCADO DE LIMA':'LIMA','LIMA CERCADO':'LIMA'}.get(t,t)

def find_layer():
    DIR.mkdir(parents=True,exist_ok=True)
    for z in DIR.rglob('*.zip'):
        target=z.parent/(z.stem+'_extraido')
        if not target.exists():
            with zipfile.ZipFile(z) as f: f.extractall(target)
    choices=list(DIR.rglob('*.gpkg'))+list(DIR.rglob('*.shp'))+list(DIR.rglob('*.geojson'))
    if not choices: raise FileNotFoundError('No hay SHP, GPKG ni GeoJSON en datos/limites_distritales. Descarga la capa de INEI, extrae el RAR o coloca el ZIP de SHP aquí.')
    return choices[0]

def main():
    d=pd.read_csv(BASE,low_memory=False,dtype={'registro_fuente_id':str})
    d['registro_fuente_id']=d['registro_fuente_id'].astype(str)
    layer=find_layer()
    lim=gpd.read_file(layer)
    if lim.crs is None: raise ValueError('La capa INEI no tiene CRS definido. Verifícalo en QGIS antes de procesarla.')
    fields={c.upper():c for c in lim.columns}
    ub=next((fields[x] for x in ('UBIGEO','ID_DIST','COD_UBIGEO') if x in fields),None)
    nombre=next((fields[x] for x in ('NOMDIST','NOMB_DIST','NOMBDIST','DISTRITO','NOM_DISTR','NOM_DISTRITO') if x in fields),None)
    if ub is None and nombre is None:
        raise ValueError('No se identificaron UBIGEO o nombre distrital. Campos disponibles: '+', '.join(lim.columns))
    print('Límites:',layer.name,'polígonos:',len(lim),'campos:',list(lim.columns))
    lim=lim[lim.geometry.notna() & ~lim.geometry.is_empty].copy()
    lim['inei_ubigeo']=lim[ub].astype('string').str.replace(r'\.0$','',regex=True).str.zfill(6) if ub else ''
    lim['inei_distrito']=lim[nombre].map(norm) if nombre else ''
    lim=lim[['inei_ubigeo','inei_distrito','geometry']].to_crs(4326)
    lat=pd.to_numeric(d['latitud'],errors='coerce')
    lon=pd.to_numeric(d['longitud'],errors='coerce')
    valid=lat.between(-19,-0.5) & lon.between(-82,-68)
    pts=gpd.GeoDataFrame(d.loc[valid,['registro_fuente_id']].copy(),geometry=gpd.points_from_xy(lon[valid],lat[valid]),crs=4326)
    # 'intersects' incluye bordes; multicoindicencias se dejan pendientes.
    hits=gpd.sjoin(pts,lim,how='left',predicate='intersects')
    count=hits.groupby('registro_fuente_id')['index_right'].count().rename('n_limites_inei')
    first=hits.sort_values(['registro_fuente_id','inei_ubigeo'],kind='stable').drop_duplicates('registro_fuente_id')
    attributes=first.set_index('registro_fuente_id')[['inei_ubigeo','inei_distrito']].join(count)
    res=d.merge(attributes,left_on='registro_fuente_id',right_index=True,how='left',validate='one_to_one')
    res['n_limites_inei']=res['n_limites_inei'].fillna(0).astype(int)
    res['inei_coincide_declarado']=pd.NA
    res['inei_coincide_manzana']=pd.NA
    single=res.n_limites_inei.eq(1)
    declared=res['geo_distrito_declarado_normalizado'].map(norm) if 'geo_distrito_declarado_normalizado' in res else res['distrito'].map(norm)
    poly=res['geo_distrito_poligono'].map(norm) if 'geo_distrito_poligono' in res else pd.Series('',index=res.index)
    if nombre:
        res.loc[single,'inei_coincide_declarado']=(res.loc[single,'inei_distrito'].to_numpy()==declared[single].to_numpy())
        res.loc[single & poly.ne(''),'inei_coincide_manzana']=(res.loc[single & poly.ne(''),'inei_distrito'].to_numpy()==poly[single & poly.ne('')].to_numpy())
    elif ub and 'geo_ubigeo_inei' in res:
        u=res['geo_ubigeo_inei'].astype('string').str.replace(r'\.0$','',regex=True).str.zfill(6)
        res.loc[single & u.notna(),'inei_coincide_manzana']=(res.loc[single & u.notna(),'inei_ubigeo'].to_numpy()==u[single & u.notna()].to_numpy())
    status=np.where(~valid,'SIN_COORDENADAS',np.where(res.n_limites_inei.gt(1),'LIMITE_MULTIPLE',np.where(res.n_limites_inei.eq(0),'FUERA_COBERTURA_INEI','CON_LIMITE_INEI')))
    res['inei_estado_cobertura']=status
    
    def classify(row):
        if row['inei_estado_cobertura'] != 'CON_LIMITE_INEI':
            return row['inei_estado_cobertura']

        a = row['inei_coincide_declarado']
        b = row['inei_coincide_manzana']

        if pd.isna(a):
            return 'VERIFICAR_NOMBRE_DISTRITO_EN_CAPA'

        a = bool(a)
        b = bool(b) if pd.notna(b) else False

        if a and b:
            return 'COINCIDEN_TRES_FUENTES'
        if a:
            return 'COINCIDE_DECLARADO_NO_MANZANA'
        if b:
            return 'COINCIDE_MANZANA_NO_DECLARADO'

        return 'NINGUNO_COINCIDE_REVISAR'

    res['inei_resultado_auditoria']=res.apply(classify,axis=1)
    cols=[c for c in ['registro_fuente_id','id_anuncio','distrito','latitud','longitud','geo_distrito_declarado_normalizado','geo_distrito_poligono','geo_ubigeo_inei','geo_estado_manzana','geo_requiere_revision','inei_distrito','inei_ubigeo','n_limites_inei','inei_coincide_declarado','inei_coincide_manzana','inei_estado_cobertura','inei_resultado_auditoria'] if c in res]
    res[cols].to_csv(OUT/'VALIDACION_DISTRITAL_INEI_TODOS.csv',index=False,encoding='utf-8-sig')
    rev=res['geo_requiere_revision'].astype(str).str.lower().isin(['true','verdadero','1']) if 'geo_requiere_revision' in res else pd.Series(False,index=res.index)
    res.loc[rev,cols].to_csv(OUT/'VALIDACION_DISTRITAL_INEI_PENDIENTES.csv',index=False,encoding='utf-8-sig')
    res.inei_resultado_auditoria.value_counts().rename_axis('categoria').reset_index(name='registros').to_csv(OUT/'RESUMEN_VALIDACION_DISTRITAL_INEI.csv',index=False,encoding='utf-8-sig')
    print('LISTO. Total:',len(res),'Pendientes previos:',int(rev.sum()))
    print(res.inei_resultado_auditoria.value_counts().to_string())
    print('Archivos en:',OUT)
    print('IMPORTANTE: la capa distrital es referencial y no verifica la ubicación real de un anuncio; no se alteró la base.')

if __name__=='__main__':main()
