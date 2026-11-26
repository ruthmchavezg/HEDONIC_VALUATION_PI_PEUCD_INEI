"""Auditoría distrital independiente de las manzanas mediante OSM Geofabrik.
No corrige ni reemplaza los datos originales. Ejecutar desde la carpeta del proyecto:
  py validar_distritos_osm.py
Requiere: datos/geofabrik/*adminareas*.shp y salidas/01_BASE_FINAL_INTEGRADA.csv
"""
from pathlib import Path
import re, unicodedata
import pandas as pd
import geopandas as gpd

ROOT = Path(__file__).resolve().parent
SOURCE = ROOT / 'salidas' / '01_BASE_FINAL_INTEGRADA.csv'
DEST = ROOT / 'auditoria'
DEST.mkdir(exist_ok=True)

def normalizar(x):
    if pd.isna(x): return ''
    s=''.join(ch for ch in unicodedata.normalize('NFD',str(x).upper()) if unicodedata.category(ch)!='Mn')
    s=re.sub(r'[^A-Z0-9 ]+', ' ', s)
    s=re.sub(r'\s+', ' ', s).strip()
    return {'CERCADO DE LIMA':'LIMA','LIMA CERCADO':'LIMA','CALLAO CERCADO':'CALLAO',
            'SANTIAGO DE SURCO':'SANTIAGO DE SURCO'}.get(s,s)

if not SOURCE.exists():
    raise SystemExit(f'Falta archivo: {SOURCE}')
a = pd.read_csv(SOURCE, low_memory=False, dtype={'geo_ubigeo_inei':str,'geo_id_manzana_inei':str})
if 'geo_requiere_revision' not in a.columns:
    raise SystemExit('La base no contiene geo_requiere_revision. Usa la última versión corregida.')
flag = a.geo_requiere_revision.astype(str).str.lower().isin(['true','verdadero','1'])
review = a.loc[flag].copy()
print('Casos pendientes:',len(review))
if len(review)!=458:
    print('AVISO: el número de casos no es 458; revisar versión de base.')
review['distrito_osm'] = pd.NA
review['coincide_osm_declarado'] = pd.NA
review['coincide_osm_manzana'] = pd.NA
review['cantidad_poligonos_osm'] = 0
review['estado_auditoria_osm'] = 'SIN_EVALUAR'
review['accion_sugerida'] = 'CONSERVAR_SIN_CORRECCION_AUTOMATICA'

paths = sorted((ROOT/'datos'/'geofabrik').rglob('gis_osm_adminareas_a_free_1.shp'))
if not paths:
    print('NO se encontró gis_osm_adminareas_a_free_1.shp; no se asignarán distritos OSM.')
    review['estado_auditoria_osm'] = 'SIN_CAPA_ADMINISTRATIVA_OSM'
else:
    shp=paths[0]
    print('Capa administrativa encontrada:',shp)
    lat=pd.to_numeric(review['latitud'],errors='coerce')
    lon=pd.to_numeric(review['longitud'],errors='coerce')
    valid=lat.between(-19,-0.5)&lon.between(-82,-68)
    geoms=gpd.points_from_xy(lon[valid],lat[valid],crs='EPSG:4326')
    pts=gpd.GeoDataFrame(review.loc[valid,['registro_fuente_id']].copy(),geometry=geoms,crs='EPSG:4326')
    bounds=pts.total_bounds
    bbox=(bounds[0]-.04,bounds[1]-.04,bounds[2]+.04,bounds[3]+.04)
    admins=gpd.read_file(shp,bbox=bbox)
    print('Polígonos administrativos OSM leídos:',len(admins))
    if 'admin_level' not in admins or 'name' not in admins:
        review['estado_auditoria_osm']='OSM_SIN_NAME_O_ADMIN_LEVEL'
    else:
        # En Perú el distrito se representa usualmente con admin_level=8.
        admins=admins[pd.to_numeric(admins.admin_level,errors='coerce').eq(8)].copy()
        admins=admins[admins.geometry.notna() & ~admins.geometry.is_empty & admins['name'].notna()].copy()
        admins['nombre_norm']=admins['name'].map(normalizar)
        admins=admins[['name','nombre_norm','geometry']]
        print('Polígonos OSM de nivel distrital (8):',len(admins))
        if admins.empty:
            review['estado_auditoria_osm']='OSM_SIN_POLIGONOS_DISTRITALES'
        else:
            if admins.crs is None:
                raise SystemExit('La capa OSM no declara CRS; no es seguro asignar distritos.')
            admins=admins.to_crs(4326)
            hits=gpd.sjoin(pts,admins,how='left',predicate='intersects')
            grouped=hits.groupby('registro_fuente_id',sort=False)
            osm_names={int(k):sorted(set(g.nombre_norm.dropna().astype(str))) for k,g in grouped}
            for i,row in review.iterrows():
                if not valid.loc[i]:
                    review.at[i,'estado_auditoria_osm']='SIN_COORDENADAS'
                    continue
                names=osm_names.get(int(row.registro_fuente_id),[])
                review.at[i,'cantidad_poligonos_osm']=len(names)
                if not names:
                    review.at[i,'estado_auditoria_osm']='FUERA_COBERTURA_OSM'
                    continue
                review.at[i,'distrito_osm']=' | '.join(names)
                if len(names)>1:
                    review.at[i,'estado_auditoria_osm']='MULTIPLES_DISTRITOS_OSM'
                    continue
                osm=names[0]
                dec=normalizar(row.get('geo_distrito_declarado_normalizado', row.get('distrito','')))
                man=normalizar(row.get('geo_distrito_poligono',''))
                review.at[i,'coincide_osm_declarado']=(osm==dec)
                review.at[i,'coincide_osm_manzana']=(osm==man) if man else pd.NA
                if osm==man and osm!=dec:
                    review.at[i,'estado_auditoria_osm']='OSM_COINCIDE_MANZANA_NO_ANUNCIO'
                    review.at[i,'accion_sugerida']='REVISAR_DISTRITO_DECLARADO_CON_FUENTE_ORIGINAL'
                elif osm==dec and man and osm!=man:
                    review.at[i,'estado_auditoria_osm']='OSM_COINCIDE_ANUNCIO_NO_MANZANA'
                    review.at[i,'accion_sugerida']='REVISAR_LIMITE_Y_ATRIBUTO_DE_MANZANA'
                elif osm==dec and (osm==man or not man):
                    review.at[i,'estado_auditoria_osm']='OSM_COINCIDE_ANUNCIO'
                else:
                    review.at[i,'estado_auditoria_osm']='OSM_NO_COINCIDE_NINGUNO'

cols=['registro_fuente_id','id_anuncio','distrito','geo_distrito_poligono',
      'geo_id_manzana_inei','latitud','longitud','geo_estado_manzana',
      'distrito_osm','cantidad_poligonos_osm','coincide_osm_declarado',
      'coincide_osm_manzana','estado_auditoria_osm','accion_sugerida']
cols=[c for c in cols if c in review.columns]
out=DEST/'REVISION_DISTRITAL_OSM.csv'
review[cols].to_csv(out,index=False,encoding='utf-8-sig')
print('Archivo generado:',out)
print(review.estado_auditoria_osm.value_counts(dropna=False).to_string())
print('IMPORTANTE: OSM no es un límite oficial ni prueba la ubicación exacta del inmueble.')
