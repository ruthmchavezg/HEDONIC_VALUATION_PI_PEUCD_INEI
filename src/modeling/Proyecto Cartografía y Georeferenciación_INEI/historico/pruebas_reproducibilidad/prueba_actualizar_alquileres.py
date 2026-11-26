"""Actualiza los cuatro indicadores de la BASE DE ALQUILERES DEL MODELO.

No une archivos por posiciÃ³n ni por nÃºmero de fila. Reutiliza indicadores previos
solo cuando coinciden exactamente las 30 columnas del nuevo archivo. Los registros
modificados se georreferencian de nuevo contra los polÃ­gonos INEI y las capas locales.
"""
from pathlib import Path
from collections import Counter
import re, unicodedata, zipfile
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import STRtree
from shapely.geometry import Point

ROOT = Path(__file__).resolve().parent
DATOS = ROOT / 'datos'
OUT = ROOT / 'auxiliares' / 'prueba_4_indicadores'
CRS = 32718
RADIO = 500


def archivo(*paths):
    for p in paths:
        if Path(p).is_file(): return Path(p)
    raise FileNotFoundError('No se encuentra ninguno de estos archivos:\n' + '\n'.join(map(str, paths)))


def norm(x):
    if pd.isna(x): return ''
    s = ''.join(c for c in unicodedata.normalize('NFD', str(x).upper()) if unicodedata.category(c) != 'Mn')
    return re.sub(r'\s+', ' ', re.sub(r'[^A-Z0-9 ]', ' ', s)).strip()


def distrito(x):
    s = norm(x)
    return {'CERCADO DE LIMA': 'LIMA', 'LIMA CERCADO':'LIMA',
            'BREA A':'BRENA'}.get(s, s)  # BREÃ‘A figura con mojibake en DBF de origen


def cod(x):
    if pd.isna(x): return ''
    s = str(x).strip()
    return s[:-2] if s.endswith('.0') and s[:-2].isdigit() else s


def ubigeo(x):
    x = cod(x)
    return x.zfill(6) if x.isdigit() else x


def clean_indic(x):
    if pd.isna(x) or str(x).strip() == '': return np.nan
    try: return float(x)
    except (TypeError, ValueError): return np.nan


def leer_geofabrik(pts_lima):
    carpeta = DATOS / 'geofabrik'
    patrones = {
        'roads': 'gis_osm_roads_free_1.shp',
        'poi': 'gis_osm_pois_free_1.shp',
        'poi_a': 'gis_osm_pois_a_free_1.shp',
        'landuse': 'gis_osm_landuse_a_free_1.shp',
    }
    bb = pts_lima.to_crs(4326).total_bounds
    # Margen para captar hospitales y comisarÃ­as fuera del distrito del inmueble.
    bbox = (bb[0]-.20, bb[1]-.20, bb[2]+.20, bb[3]+.20)
    capas = {}
    for k, nombre in patrones.items():
        archivos = list(carpeta.rglob(nombre)) if carpeta.exists() else []
        if not archivos: continue
        g = gpd.read_file(archivos[0], bbox=bbox)
        if g.empty: continue
        g = g[g.geometry.notna() & ~g.geometry.is_empty].copy().to_crs(CRS)
        capas[k] = g
    if not capas: raise FileNotFoundError('Faltan capas Geofabrik en datos/geofabrik.')
    def geoms(k, allowed=None):
        g = capas.get(k)
        if g is None: return []
        if allowed is not None:
            if 'fclass' not in g: return []
            g = g[g.fclass.astype(str).str.lower().isin(allowed)]
        return list(g.geometry)
    return {
      'via': geoms('roads'),
      'hospital': geoms('poi',{'hospital'}) + geoms('poi_a',{'hospital'}),
      'comisaria': geoms('poi',{'police'}) + geoms('poi_a',{'police'}),
      'parque': geoms('landuse',{'park','recreation_ground','grass','village_green'}),
    }


def leer_delitos():
    p = archivo(DATOS/'DATACRIM_2024.zip', DATOS/'Delitos_2024.zip')
    with zipfile.ZipFile(p) as z:
        members = [n for n in z.namelist() if n.lower().endswith('.csv')]
        if len(members) != 1: raise ValueError('El ZIP DATACRIM debe contener un CSV.')
        with z.open(members[0]) as stream:
            d = pd.read_csv(stream, usecols=['ID_DENUNCIA','x','y'], low_memory=False)
    d = d.drop_duplicates(subset=['ID_DENUNCIA'])
    x = pd.to_numeric(d.x,errors='coerce'); y = pd.to_numeric(d.y,errors='coerce')
    valid = x.between(-82,-68)&y.between(-19,-0.5)
    return gpd.GeoSeries(gpd.points_from_xy(x[valid],y[valid]),crs=4326).to_crs(CRS).to_numpy()


def main():
    nueva_path = archivo(DATOS/'base_alquileres_modelo.csv',ROOT/'base_alquileres_modelo.csv')
    anterior_path = archivo(
    ROOT / 'auxiliares' / 'entrega_final_3_indicadores' / '01_BASE_INTEGRADA.csv'
    )
    shp = archivo(DATOS/'estratificacion'/'Manzanas_estratos_2020.shp')
    nueva = pd.read_csv(nueva_path, dtype=str, keep_default_na=False, encoding='utf-8-sig')
    anterior = pd.read_csv(anterior_path, dtype=str, keep_default_na=False, encoding='utf-8-sig')
    cols_nueva = nueva.columns.tolist()
    if len(set(cols_nueva)) != len(cols_nueva): raise ValueError('Columnas duplicadas en base nueva')
    for c in ['distrito','latitud','longitud','precio_pen_pub']:
        if c not in cols_nueva: raise ValueError(f'Falta columna obligatoria {c}')
    if any(c not in anterior for c in cols_nueva):
        raise ValueError('La base integrada anterior no contiene todas las columnas nuevas: revisar cambios de esquema')
    for c in ['geo_id_manzana_inei','geo_ubigeo_inei','IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA']:
        if c not in anterior: raise ValueError(f'Falta {c} en base integrada anterior')
    print('Registros nueva base:',len(nueva),'columnas:',len(cols_nueva),flush=True)
    # Fingerprint con TODAS las columnas originales que siguen en la nueva base.
    def firma(r): return tuple(r[c] for c in cols_nueva)
    cache = {}
    for _,r in anterior.iterrows():
        k = firma(r)
        vals = tuple(r.get(c,'') for c in ['geo_id_manzana_inei','geo_ubigeo_inei','IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA'])
        if k in cache and cache[k][0] != vals:
            raise ValueError('Dos filas anteriores idÃ©nticas tienen indicadores distintos. No se realizarÃ¡ un cruce ambiguo.')
        cache[k] = (vals,r)
    nueva.insert(0,'ID_REGISTRO_MODELO', ['MOD%06d'%(i+1) for i in range(len(nueva))])
    campos = ['geo_id_manzana_inei','geo_ubigeo_inei','geo_metodo_manzana','geo_dist_manzana_m',
              'IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA','VALIDACION_DISTRITAL_ANTERIOR']
    for c in campos: nueva[c] = ''
    nueva['ESTADO_INTEGRACION'] = 'PENDIENTE'
    sin_coincidencia = []
    for idx,r in nueva.iterrows():
        z = cache.get(tuple(r[c] for c in cols_nueva))
        if z is None:
            sin_coincidencia.append(idx)
            continue
        old = z[1]
        for c in campos:
            k = 'inei_resultado_auditoria' if c == 'VALIDACION_DISTRITAL_ANTERIOR' else c
            nueva.at[idx,c] = old.get(k,'')
        nueva.at[idx,'ESTADO_INTEGRACION'] = 'COINCIDENCIA_EXACTA_30_COLUMNAS'
    print('Emparejados exactos:',len(nueva)-len(sin_coincidencia),'casos nuevos o modificados:',len(sin_coincidencia),flush=True)

    pol = gpd.read_file(shp, columns=['IDMANZANA','UBIGEO','DISTRITO','ESTRATO','geometry'])
    pol = pol[pol.geometry.notna() & ~pol.geometry.is_empty].copy()
    pol['__id'] = pol.IDMANZANA.map(cod)
    pol['__ubi'] = pol.UBIGEO.map(ubigeo)
    pol['__dist'] = pol.DISTRITO.map(distrito)
    # Cuarto indicador: moda de estrato de manzanas Ãºnicas, por distrito. Excluir cÃ³digo 0 sin interpretar.
    unicas = pol.drop_duplicates(['__id','__ubi'])
    pred = {}
    for (ubi,dist),grupo in unicas.groupby(['__ubi','__dist']):
        c = Counter(int(float(x)) for x in grupo.ESTRATO.astype(str) if x and str(x) not in ('nan','None') and str(x) in ('1','2','3','4','5'))
        if not c: pred[dist] = (ubi,'','SIN_ESTRATOS_1_A_5')
        else:
            maximo = max(c.values())
            modos = sorted(k for k,v in c.items() if v==maximo)
            pred[dist] = (ubi, str(modos[0]) if len(modos)==1 else '', 'EMPATE' if len(modos)>1 else 'MODA_UNICA')
    nueva['IND_ESTRATO_PREDOMINANTE_DISTRITO'] = ''
    nueva['UBIGEO_DISTRITO_INEI'] = ''
    nueva['ESTADO_ESTRATO_PREDOMINANTE'] = ''
    for i, r in nueva.iterrows():
        key = distrito(r.distrito)
        u,est,estado = pred.get(key,('','','DISTRITO_NO_ENCONTRADO'))
        nueva.at[i,'IND_ESTRATO_PREDOMINANTE_DISTRITO'] = est
        nueva.at[i,'UBIGEO_DISTRITO_INEI'] = u
        nueva.at[i,'ESTADO_ESTRATO_PREDOMINANTE'] = estado

    # Recalcular georreferenciaciÃ³n para las filas que NO coinciden exactamente.
    if sin_coincidencia:
        pol_m = pol.to_crs(CRS)
        subset = nueva.loc[sin_coincidencia].copy()
        x = pd.to_numeric(subset.longitud,errors='coerce')
        y = pd.to_numeric(subset.latitud,errors='coerce')
        ok = x.between(-82,-68)&y.between(-19,-0.5)
        ids = subset.index[ok]
        if len(ids):
            puntos = gpd.GeoDataFrame(subset.loc[ids,['distrito']].copy(),geometry=gpd.points_from_xy(x[ok],y[ok]),crs=4326).to_crs(CRS)
            dentro = gpd.sjoin(puntos,pol_m,how='inner',predicate='intersects')
            dentro['misma'] = dentro.apply(lambda r:distrito(r.distrito)==r['__dist'],axis=1)
            dentro = dentro.sort_values('misma',ascending=False).loc[lambda d:~d.index.duplicated(keep='first')]
            asignados = {}
            for i,r in dentro.iterrows():
                asignados[i] = (r['__id'],r['__ubi'],0.0,'DENTRO_POLIGONO' if r['misma'] else 'DENTRO_POLIGONO_DISTRITO_DISCREPANTE',r.geometry)
            pendientes = puntos.loc[~puntos.index.isin(asignados)]
            for dist, grupo in pendientes.groupby(pendientes.distrito.map(distrito)):
                pp = pol_m[pol_m['__dist']==dist]
                if pp.empty: continue
                cerca = gpd.sjoin_nearest(grupo,pp,how='inner',max_distance=RADIO,distance_col='distancia_m')
                if cerca.empty: continue
                cerca = cerca.sort_values('distancia_m').loc[lambda d:~d.index.duplicated(keep='first')]
                for i,r in cerca.iterrows():
                    asignados[i] = (r['__id'],r['__ubi'],float(r.distancia_m),'PROXY_POLIGONO_HASTA_500M',r.geometry)
            # Un mismo id de manzana puede aparecer en anuncios antiguos; reutilizar exactamente sus indicadores.
            manz_cache = {}
            for _,r in anterior.iterrows():
                k=(cod(r.geo_id_manzana_inei),ubigeo(r.geo_ubigeo_inei))
                if k[0] and k not in manz_cache:
                    manz_cache[k] = (r.IND_ESTRATO,r.IND_ACCESIBILIDAD,r.IND_DELINCUENCIA)
            por_calcular = {}
            for i,(mid,ubi,distm,method,_) in asignados.items():
                nueva.at[i,'geo_id_manzana_inei'] = mid
                nueva.at[i,'geo_ubigeo_inei'] = ubi
                nueva.at[i,'geo_metodo_manzana'] = method
                nueva.at[i,'geo_dist_manzana_m'] = str(round(distm,3))
                k=(mid,ubi)
                registro = pol_m[(pol_m.__id==mid)&(pol_m.__ubi==ubi)]
                estr = str(registro.ESTRATO.iloc[0]) if not registro.empty else ''
                nueva.at[i,'IND_ESTRATO'] = manz_cache.get(k,('','',''))[0] or estr
                if k in manz_cache and all(str(v).strip()!='' for v in manz_cache[k][1:]):
                    nueva.at[i,'IND_ACCESIBILIDAD']=manz_cache[k][1]
                    nueva.at[i,'IND_DELINCUENCIA']=manz_cache[k][2]
                else:
                    por_calcular[k] = registro.geometry.union_all().representative_point()
                nueva.at[i,'ESTADO_INTEGRACION'] = 'RECALCULADO_GEOMETRIA_'+method
            if por_calcular:
                nuevos_pts = gpd.GeoSeries(list(por_calcular.values()),crs=CRS)
                try:
                    capas = leer_geofabrik(nuevos_pts)
                except FileNotFoundError as e:
                    print('AVISO:',e,'| accesibilidad de manzanas nuevas quedarÃ¡ pendiente')
                    capas = {}
                trees={k:STRtree(capas[k]) if capas.get(k) else None for k in ['via','hospital','comisaria','parque']}
                if any(t is None for t in trees.values()):
                    print('AVISO: categorÃ­a Geofabrik vacÃ­a; algunos indicadores quedarÃ¡n pendientes')
                crimenes = leer_delitos()
                crime_tree=STRtree(crimenes)
                for k,p in por_calcular.items():
                    dists={name:float(p.distance(capas[name][int(tree.nearest(p))])) if tree is not None else np.nan for name,tree in trees.items()}
                    if all(np.isfinite(v) for v in dists.values()):
                        puntaje=10*(.35/(1+dists['parque']/500)+.25/(1+dists['hospital']/500)+.25/(1+dists['comisaria']/500)+.15/(1+dists['via']/500))
                        puntaje=str(round(puntaje,3))
                    else: puntaje=''
                    conteo=str(len(crime_tree.query(p,predicate='dwithin',distance=500)))
                    mask=(nueva.geo_id_manzana_inei.map(cod)==k[0])&(nueva.geo_ubigeo_inei.map(ubigeo)==k[1])
                    mask &= nueva.ESTADO_INTEGRACION.str.startswith('RECALCULADO_')
                    nueva.loc[mask,'IND_ACCESIBILIDAD']=puntaje
                    nueva.loc[mask,'IND_DELINCUENCIA']=conteo
        for i in sin_coincidencia:
            if nueva.at[i,'ESTADO_INTEGRACION']=='PENDIENTE':
                nueva.at[i,'ESTADO_INTEGRACION']='SIN_MANZANA_VERIFICABLE_O_COORDENADAS'

    # No ocultar datos faltantes, ni convertirlos en cero.
    nueva['INDICADORES_COMPLETOS'] = (nueva[['IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA','IND_ESTRATO_PREDOMINANTE_DISTRITO']].apply(lambda c:c.astype(str).str.strip().ne('')).all(axis=1))
    con_manz=nueva[nueva.geo_id_manzana_inei.map(cod).ne('')].copy()
    for col in ['IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA']:
        n_unique=con_manz.assign(__id=con_manz.geo_id_manzana_inei.map(cod),__ubi=con_manz.geo_ubigeo_inei.map(ubigeo)).groupby(['__id','__ubi'])[col].nunique(dropna=False)
        if (n_unique>1).any(): raise AssertionError(f'Valores contradictorios de {col} en una manzana')
    if len(nueva)!=len(pd.read_csv(nueva_path,encoding='utf-8-sig')): raise AssertionError('Se alterÃ³ cantidad de filas')
    puntos=pd.to_numeric(nueva.IND_ACCESIBILIDAD,errors='coerce').dropna()
    if not puntos.between(0,10).all(): raise AssertionError('Puntaje accesibilidad fuera de escala')
    OUT.mkdir(exist_ok=True,parents=True)
    nueva.to_csv(OUT/'01_BASE_INTEGRADA.csv',index=False,encoding='utf-8-sig')
    cols_control=['ID_REGISTRO_MODELO','distrito','latitud','longitud','geo_id_manzana_inei','geo_ubigeo_inei','geo_metodo_manzana','geo_dist_manzana_m','ESTADO_INTEGRACION','VALIDACION_DISTRITAL_ANTERIOR','IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA','IND_ESTRATO_PREDOMINANTE_DISTRITO','ESTADO_ESTRATO_PREDOMINANTE','INDICADORES_COMPLETOS']
    nueva[cols_control].to_csv(OUT/'02_CONTROL_CALIDAD.csv',index=False,encoding='utf-8-sig')
    resumen=[('filas_nueva_base',len(nueva)),('columnas_originales',len(cols_nueva)),('coincidencias_exactas',len(nueva)-len(sin_coincidencia)),('registros_nuevos_modificados',len(sin_coincidencia)),('registros_con_4_indicadores',int(nueva.INDICADORES_COMPLETOS.sum())),('sin_4_indicadores',int((~nueva.INDICADORES_COMPLETOS).sum())),('distritos',nueva.distrito.nunique()),('criterio_predominante','moda de manzanas Ãºnicas INEI por distrito, cÃ³digos 1-5; cÃ³digo 0 excluido por interpretaciÃ³n no confirmada'),('indicador_delincuencia','conteo denuncias DATACRIM 2024 a 500 m del punto interior de cada manzana'),('indicador_accesibilidad','puntaje compuesto manzana 500 m, escala 0-10')]
    pd.DataFrame(resumen,columns=['indicador','valor']).to_csv(OUT/'03_RESUMEN_INDICADORES.csv',index=False,encoding='utf-8-sig')
    print('LISTO: entregables:',OUT,' | completos',int(nueva.INDICADORES_COMPLETOS.sum()),'de',len(nueva),flush=True)

if __name__=='__main__': main()

