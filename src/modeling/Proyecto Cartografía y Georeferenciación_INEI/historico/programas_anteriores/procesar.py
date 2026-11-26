"""Pipeline reproducible para VS Code. Fuentes: alquileres, polígonos INEI 2020, DATACRIM 2024, Geofabrik opcional."""
from pathlib import Path
import zipfile, io, re, unicodedata, json, sys
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import STRtree, distance as geom_distance
from shapely.geometry import Point

ROOT=Path(__file__).resolve().parent
DATOS=ROOT/'datos'; OUT=ROOT/'salidas'; OUT.mkdir(exist_ok=True)
RADIUS_MAX=500

def norm(v):
    if pd.isna(v): return ''
    v=''.join(c for c in unicodedata.normalize('NFD',str(v).upper()) if unicodedata.category(c)!='Mn')
    v=re.sub(r'[^A-Z0-9 ]',' ',v)
    return re.sub(r'\s+',' ',v).strip()

def clean_district(v):
    t=norm(v)
    return {'CERCADO DE LIMA':'LIMA','LIMA CERCADO':'LIMA', 'CALLAO CERCADO':'CALLAO'}.get(t,t)

def read_crimes(p):
    with zipfile.ZipFile(p) as z:
        files=[n for n in z.namelist() if n.lower().endswith('.csv')]
        if len(files)!=1:raise RuntimeError(f'DATACRIM debe tener un CSV; encontrados: {files}')
        with z.open(files[0]) as f:
            return pd.read_csv(f,low_memory=False,usecols=lambda c:c in ('x','y','GENERICO','ESPECIFICO','ID_DENUNCIA'),encoding='utf-8-sig')

def geofabrik_files():
    # Extraer la carpeta SHP del ZIP de Geofabrik en datos/geofabrik/ antes de ejecutar.
    base=DATOS/'geofabrik'
    if not base.exists():return {}
    found={}
    for key,pattern in [('roads','gis_osm_roads_free_1.shp'),('poi','gis_osm_pois_free_1.shp'),('poi_a','gis_osm_pois_a_free_1.shp'),('landuse','gis_osm_landuse_a_free_1.shp')]:
        matches=list(base.rglob(pattern));
        if matches: found[key]=matches[0]
    return found

# Fórmula explícita, sin mezclar estrato ni delitos con accesibilidad.
# Puntuación de 0 a 10: 10 * SUMA[peso_i / (1 + distancia_i / radio)].
# Se exige que los cuatro indicadores existan: no se rellenan datos faltantes.
PESOS = {'parque': 0.35, 'hospital': 0.25, 'comisaria': 0.25, 'via': 0.15}
RADIOS_PUNTAJE = (300, 500, 800)
DIST_COLS = {'parque': 'geo_dist_parque_m', 'hospital': 'geo_dist_hospital_m',
             'comisaria': 'geo_dist_comisaria_m', 'via': 'geo_dist_via_m'}

def geofabrik_por_manzana(manzanas, anuncios):
    """Calcula distancias a capas OSM desde puntos interiores de manzanas.

    También conserva distancias propias de cada anuncio para comparación.
    Requiere CRS proyectado en metros; sin capa, indicadores NaN.
    """
    files = geofabrik_files()
    m = gpd.GeoDataFrame(manzanas[['IDMANZANA','UBIGEO']].copy(),
                         geometry=manzanas.geometry.representative_point(), crs=manzanas.crs)
    p = anuncios[['registro_fuente_id','geometry']].copy()
    for c in DIST_COLS.values():
        m[c] = np.nan
        p[c] = np.nan
    if not files:
        return m, p, 'SIN_GEOFABRIK', []

    # Recortar los archivos nacionales a una extensión local, con margen amplio.
    bounds = m.to_crs(4326).total_bounds
    bb = (float(bounds[0]-.08), float(bounds[1]-.08),
          float(bounds[2]+.08), float(bounds[3]+.08))
    specs = [
        ('via', 'roads', None),
        ('parque', 'landuse', {'park','recreation_ground'}),
        ('hospital', 'poi', {'hospital'}),
        ('hospital', 'poi_a', {'hospital'}),
        ('comisaria', 'poi', {'police'}),
        ('comisaria', 'poi_a', {'police'}),
    ]
    # Una misma clase puede aparecer en puntos y polígonos: se conserva la
    # distancia mínima real entre todas las capas compatibles disponibles.
    reportes = []
    for categoria, clave, clases in specs:
        if clave not in files:
            reportes.append(f'{categoria}:{clave}:ARCHIVO_AUSENTE')
            continue
        path = files[clave]
        try:
            capa = gpd.read_file(path, bbox=bb)
            if clases is not None:
                if 'fclass' not in capa.columns:
                    reportes.append(f'{categoria}:{clave}:SIN_FCLASS')
                    continue
                capa = capa[capa['fclass'].astype(str).str.lower().isin(clases)]
            capa = capa[capa.geometry.notna() & ~capa.geometry.is_empty]
            if capa.empty:
                reportes.append(f'{categoria}:{clave}:SIN_ELEMENTOS')
                continue
            capa = capa.to_crs(m.crs)
            geoms = capa.geometry.to_numpy()
            tree = STRtree(geoms)
            print(f'GEOFABRIK {categoria}/{clave}: {len(geoms)} objetos; procesando manzanas...', flush=True)
            for tabla in (m,p):
                originales = tabla.geometry.to_numpy()
                col = DIST_COLS[categoria]
                valores = tabla[col].to_numpy(dtype=float, copy=True)
                for ini in range(0, len(originales), 4000):
                    actual = originales[ini:ini+4000]
                    inds = tree.nearest(actual)
                    distancias = geom_distance(actual, geoms[inds])
                    old = valores[ini:ini+len(actual)]
                    valores[ini:ini+len(actual)] = np.where(np.isnan(old), distancias,
                                                            np.minimum(old,distancias))
                tabla[col] = valores
            reportes.append(f'{categoria}:{clave}:OK:{len(capa)}')
        except Exception as exc:
            # No convertir errores de lectura en 'cero' ni ocultarlos.
            reportes.append(f'{categoria}:{clave}:ERROR:{type(exc).__name__}')
            print('ERROR al procesar Geofabrik', path, repr(exc), flush=True)
    disponibles = [k for k,c in DIST_COLS.items() if m[c].notna().any()]
    estado = ('GEOFABRIK_COMPLETO' if len(disponibles)==4 else
              'GEOFABRIK_PARCIAL' if disponibles else 'GEOFABRIK_SIN_INDICADORES')
    return m, p, estado, reportes

def puntuar_manzanas(m):
    """Puntajes comparables por manzana, con fórmula, pesos y radios declarados."""
    suficientes = m[list(DIST_COLS.values())].notna().all(axis=1)
    m['geo_indicadores_completos_manzana'] = suficientes
    for r in RADIOS_PUNTAJE:
        score = sum(peso / (1 + m[DIST_COLS[k]].clip(lower=0) / r)
                    for k,peso in PESOS.items()) * 10
        m[f'geo_puntaje_manzana_{r}m'] = score.where(suficientes).round(3)
    return m

def main():
    a=pd.read_csv(DATOS/'BASE_ALQUILERES.csv',low_memory=False,dtype={'id_anuncio':str})
    n=len(a);a.insert(0,'registro_fuente_id',np.arange(1,n+1))
    a['geo_distrito_declarado_normalizado']=a['distrito'].map(clean_district)
    lat=pd.to_numeric(a.latitud,errors='coerce');lon=pd.to_numeric(a.longitud,errors='coerce')
    valid=lat.between(-19,-0.5)&lon.between(-82,-68)
    print('ALQUILERES',n,'COORDENADAS_VALIDAS',valid.sum())
    pts=gpd.GeoDataFrame(a.loc[valid,['registro_fuente_id','geo_distrito_declarado_normalizado']].copy(),geometry=gpd.points_from_xy(lon[valid],lat[valid]),crs=4326).to_crs(32718)
    poly=gpd.read_file(DATOS/'estratificacion'/'Manzanas_estratos_2020.shp')
    if 'IDMANZANA' not in poly.columns or 'ESTRATO' not in poly.columns:raise ValueError('Campos manzana esperados ausentes')
    poly['geo_distrito_poligono']=poly['DISTRITO'].map(clean_district)
    poly=poly[['IDMANZANA','UBIGEO','ESTRATO','rango_infe','rango_supe','geo_distrito_poligono','geometry']]
    poly=poly[poly.geometry.notna() & ~poly.geometry.is_empty].copy().to_crs(32718)
    print('POLIGONOS ORIGINALES',len(poly))
    # PRIMERO: auditoría GEOMÉTRICA, sin descartar intersecciones por el distrito declarado.
    # Se conserva por separado la geometría observada y la coherencia administrativa.
    inter = gpd.sjoin(pts, poly, how='inner', predicate='intersects')
    inter['coincide_distrito'] = inter.geo_distrito_declarado_normalizado.eq(inter.geo_distrito_poligono)
    inter['prioridad_distrito'] = (~inter.coincide_distrito).astype(int)
    n_inter = inter.groupby('registro_fuente_id').size()
    # Preferir polígono coherente; si ninguno coincide, preservar polígono real y MARCAR DISCREPANCIA.
    inter = inter.sort_values(['registro_fuente_id','prioridad_distrito','IDMANZANA'])
    exact = inter.drop_duplicates('registro_fuente_id').copy()
    result=pd.DataFrame({'registro_fuente_id':a.registro_fuente_id})
    for c in ['geo_id_manzana_inei','geo_ubigeo_inei','estrato_socioeconomico_2020','estrato_rango_inferior','estrato_rango_superior','geo_dist_manzana_m','geo_metodo_manzana']:
        result[c]=np.nan if c in ('geo_dist_manzana_m','estrato_socioeconomico_2020','estrato_rango_inferior','estrato_rango_superior') else ''
    result['geo_distrito_poligono'] = ''
    result['geo_coincide_distrito'] = pd.NA
    result['geo_intersecciones_poligonos'] = result.registro_fuente_id.map(n_inter).fillna(0).astype(int)
    result['geo_requiere_revision'] = False
    def assign(rows, method):
        if rows.empty:return
        ix=rows.registro_fuente_id.to_numpy(dtype=int)-1
        result.loc[ix,'geo_id_manzana_inei']=rows.IDMANZANA.to_numpy()
        result.loc[ix,'geo_ubigeo_inei']=rows.UBIGEO.to_numpy()
        result.loc[ix,'estrato_socioeconomico_2020']=rows.ESTRATO.to_numpy()
        result.loc[ix,'estrato_rango_inferior']=rows.rango_infe.to_numpy()
        result.loc[ix,'estrato_rango_superior']=rows.rango_supe.to_numpy()
        result.loc[ix,'geo_dist_manzana_m']=rows.distancia_m.to_numpy() if 'distancia_m' in rows else 0.
        result.loc[ix,'geo_metodo_manzana']=method
        result.loc[ix,'geo_distrito_poligono']=rows.geo_distrito_poligono.to_numpy()
        result.loc[ix,'geo_coincide_distrito']=rows.geo_distrito_declarado_normalizado.to_numpy()==rows.geo_distrito_poligono.to_numpy()
    exact_ok=exact[exact.coincide_distrito]
    exact_diff=exact[~exact.coincide_distrito]
    assign(exact_ok,'DENTRO_POLIGONO')
    assign(exact_diff,'DENTRO_POLIGONO_DISTRITO_DISCREPANTE')
    # Solo buscar proximidad cuando NO cae dentro de ningún polígono.
    missing=pts[~pts.registro_fuente_id.isin(exact.registro_fuente_id)]
    candidates=[]
    for district,group in missing.groupby('geo_distrito_declarado_normalizado'):
        polys=poly[poly.geo_distrito_poligono==district]
        if polys.empty:continue
        near=gpd.sjoin_nearest(group,polys,how='inner',max_distance=RADIUS_MAX,distance_col='distancia_m')
        if len(near):candidates.append(near.sort_values(['registro_fuente_id','distancia_m','IDMANZANA']).drop_duplicates('registro_fuente_id'))
    if candidates:assign(pd.concat(candidates,ignore_index=True),'PROXY_POLIGONO_HASTA_500M')
    result['geo_estado_manzana']=np.where(~valid,'SIN_COORDENADAS',np.where(result.geo_metodo_manzana.eq(''),'SIN_REFERENCIA_500M',result.geo_metodo_manzana))
    result['geo_requiere_revision'] = (result['geo_intersecciones_poligonos'].gt(1) | result['geo_metodo_manzana'].eq('DENTRO_POLIGONO_DISTRITO_DISCREPANTE') | result['geo_estado_manzana'].isin(['SIN_COORDENADAS','SIN_REFERENCIA_500M']))
    print('AUDITORIA GEOMETRICA: dentro coherente',len(exact_ok),'dentro distrito discrepante',len(exact_diff),
          'multiples poligonos',int(n_inter.gt(1).sum()),'sin interseccion',len(missing), flush=True)
    # DATACRIM: medir distancia euclídea métrica y no confundir cero con valor faltante.
    crimes=read_crimes(DATOS/'DATACRIM_2024.zip')
    x=pd.to_numeric(crimes.x,errors='coerce');y=pd.to_numeric(crimes.y,errors='coerce')
    cv=x.between(-82,-68)&y.between(-19,-0.5)
    crimes=crimes.loc[cv].copy()
    cg=gpd.GeoSeries(gpd.points_from_xy(x[cv],y[cv]),crs=4326).to_crs(32718)
    print('DATACRIM COORDENADAS VALIDAS',len(cg))
    geo_crimes=cg.to_numpy();crime_tree=STRtree(geo_crimes)
    ctype=crimes.GENERICO.fillna('').map(norm).to_numpy()
    counts={col:np.full(n,np.nan) for col in ('datacrim_denuncias_500m','datacrim_denuncias_1000m','datacrim_patrimonio_500m')}
    # Búsquedas vectorizadas por lotes, preservando distancias exactas entre puntos.
    pgeoms=pts.geometry.to_numpy();pidx=pts.registro_fuente_id.to_numpy()-1
    for start in range(0,len(pgeoms),160):
        batch=pgeoms[start:start+160]
        pairs=crime_tree.query(batch,predicate='dwithin',distance=1000)
        ri,ci=pairs[0],pairs[1]
        ds=geom_distance(batch[ri],geo_crimes[ci]) if len(ri) else np.array([])
        local500=np.bincount(ri[ds<=500],minlength=len(batch))
        local1000=np.bincount(ri[ds<=1000],minlength=len(batch))
        patrimonio=np.array(['PATRIMONIO' in s for s in ctype[ci]],dtype=bool)
        localpat=np.bincount(ri[(ds<=500)&patrimonio],minlength=len(batch))
        ix=pidx[start:start+len(batch)]
        counts['datacrim_denuncias_500m'][ix]=local500
        counts['datacrim_denuncias_1000m'][ix]=local1000
        counts['datacrim_patrimonio_500m'][ix]=localpat
        if (start//160+1)%10==0: print('DATACRIM procesados',start+len(batch),'/',len(pgeoms),flush=True)
    for c,v in counts.items():result[c]=v
    # PROXIMIDAD PRIMERO POR MANZANA, y luego asignación al anuncio.
    manz, geo_anuncios, status, detalle_capas = geofabrik_por_manzana(poly, pts)
    manz = puntuar_manzanas(manz)
    for c in DIST_COLS.values():
        result[c] = np.nan
        result.loc[geo_anuncios.registro_fuente_id.values-1, c] = geo_anuncios[c].values
    # Evitar asociar manzanas de otro distrito por un ID repetido.
    columnas_manzana = ['IDMANZANA','UBIGEO'] + [f'geo_puntaje_manzana_{r}m' for r in RADIOS_PUNTAJE] + list(DIST_COLS.values()) + ['geo_indicadores_completos_manzana']
    tabla_manz = manz[columnas_manzana].drop_duplicates(['IDMANZANA','UBIGEO']).copy()
    tabla_manz = tabla_manz.rename(columns={
        'IDMANZANA':'geo_id_manzana_inei', 'UBIGEO':'geo_ubigeo_inei',
        **{v:f'geo_manzana_dist_{k}_m' for k,v in DIST_COLS.items()}
    })
    # Homogeneización de claves sin cambiar la base original.
    for clave in ['geo_id_manzana_inei','geo_ubigeo_inei']:
        result[clave] = result[clave].astype(str).str.strip().replace({'nan':'','None':''})
        tabla_manz[clave] = tabla_manz[clave].astype(str).str.strip().replace({'nan':'','None':''})
    result = result.merge(tabla_manz, on=['geo_id_manzana_inei','geo_ubigeo_inei'],
                          how='left', validate='many_to_one')
    result['geo_estado_geofabrik'] = status
    result['geo_formula_puntaje'] = '10*SUMA(peso_i/(1+distancia_i/radio)); pesos parque=.35 hospital=.25 comisaria=.25 via=.15; radios=300,500,800; exige 4 distancias'
    result.loc[result['geo_id_manzana_inei'].eq(''),'geo_indicadores_completos_manzana']=False
    final=a.merge(result,on='registro_fuente_id',how='left',validate='one_to_one')
    assert len(final)==n
    final.to_csv(OUT/'01_BASE_FINAL_INTEGRADA.csv',index=False,encoding='utf-8-sig')
    control=final[['registro_fuente_id','id_anuncio','distrito','latitud','longitud','geo_estado_manzana','geo_id_manzana_inei','geo_dist_manzana_m','geo_distrito_poligono','geo_coincide_distrito','geo_intersecciones_poligonos','geo_requiere_revision','geo_estado_geofabrik','geo_puntaje_manzana_500m','geo_indicadores_completos_manzana','datacrim_denuncias_500m']]
    control.to_csv(OUT/'02_CONTROL_CALIDAD.csv',index=False,encoding='utf-8-sig')
    summary=[('filas_base_original',n),('filas_base_final',len(final)),('columnas_base_original',len(a.columns)-2),('poligonos_inei',len(poly)),('coordenadas_validas',int(valid.sum())),('manzana_dentro_poligono',int((result.geo_metodo_manzana=='DENTRO_POLIGONO').sum())),('manzana_proxy_hasta_500m',int((result.geo_metodo_manzana=='PROXY_POLIGONO_HASTA_500M').sum())),('sin_referencia_500m',int((result.geo_estado_manzana=='SIN_REFERENCIA_500M').sum())),('sin_coordenadas',int((result.geo_estado_manzana=='SIN_COORDENADAS').sum())),('denuncias_conteo_disponible',int(result.datacrim_denuncias_500m.notna().sum())),('estado_geofabrik',status),('manzanas_con_4_indicadores',int(manz.geo_indicadores_completos_manzana.sum())),('anuncios_con_puntaje_manzana_500m',int(final.geo_puntaje_manzana_500m.notna().sum())),('dentro_poligono_distrito_discrepante',int((result.geo_metodo_manzana=='DENTRO_POLIGONO_DISTRITO_DISCREPANTE').sum())),('multiples_poligonos',int((result.geo_intersecciones_poligonos>1).sum())),('requieren_revision',int(result.geo_requiere_revision.sum())),('escala_puntaje','0 a 10'),('formula_puntaje','10*SUMA[peso_i/(1+distancia_i/radio)]; parque 0.35, hospital 0.25, comisaria 0.25, via 0.15'),('capas_geofabrik','; '.join(detalle_capas))]
    pd.DataFrame(summary,columns=['indicador','valor']).to_csv(OUT/'03_RESUMEN_INDICADORES.csv',index=False,encoding='utf-8-sig')
    print('LISTO: 3 CSV en',OUT)
    for k,v in summary:print(k,':',v)

if __name__=='__main__':main()
