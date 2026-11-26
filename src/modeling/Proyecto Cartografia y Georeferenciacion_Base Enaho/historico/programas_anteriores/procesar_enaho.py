"""ENAHO 2025: conglomerados -> manzanas INEI -> accesibilidad Geofabrik -> DATACRIM.
Sin RENAMU, sin asignar direcciones exactas a hogares. No utiliza resultados de alquileres.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import STRtree, distance as geom_distance
from geo_utils import read_crimes, geofabrik_por_manzana, puntuar_manzanas, DIST_COLS, RADIOS_PUNTAJE

ROOT=Path(__file__).resolve().parent
DATOS=ROOT/'datos'
SALIDAS=ROOT/'salidas'
SALIDAS.mkdir(exist_ok=True)
RADIO_MANZANA=500

def numeros(s):
    return pd.to_numeric(s.astype(str).str.strip().str.replace(',','.',regex=False),errors='coerce')

def main():
    raw=pd.read_csv(DATOS/'ENAHO_2025.csv',dtype=str,low_memory=False,encoding='utf-8-sig')
    assert {'conglome','ubigeo','latitud','longitud'}.issubset(raw.columns)
    raw.insert(0,'registro_fuente_id',np.arange(1,len(raw)+1))
    raw['ubigeo']=raw['ubigeo'].astype(str).str.zfill(6)
    raw['lat_num']=numeros(raw.latitud);raw['lon_num']=numeros(raw.longitud)
    # Unidad espacial con coordenadas únicas: conglomerado, nunca hogar georreferenciado.
    unicos=raw[['ubigeo','conglome','lat_num','lon_num']].drop_duplicates().reset_index(drop=True)
    unicos.insert(0,'id_punto_conglomerado',np.arange(1,len(unicos)+1))
    valid=unicos.lat_num.between(-19,-0.5)&unicos.lon_num.between(-82,-68)
    pts=gpd.GeoDataFrame(unicos.loc[valid].copy(),geometry=gpd.points_from_xy(unicos.loc[valid,'lon_num'],unicos.loc[valid,'lat_num']),crs=4326).to_crs(32718)
    pts['registro_fuente_id']=pts['id_punto_conglomerado']
    print('ENAHO registros',len(raw),'conglomerados',len(unicos),'puntos validos',len(pts),flush=True)
    pol=gpd.read_file(DATOS/'estratificacion'/'Manzanas_estratos_2020.shp')
    req={'IDMANZANA','UBIGEO','ESTRATO'}
    if not req.issubset(pol.columns):raise ValueError('Faltan campos poligonos '+str(req-set(pol.columns)))
    pol['UBIGEO']=pol['UBIGEO'].astype(str).str.replace(r'\.0$','',regex=True).str.zfill(6)
    keep=[c for c in ['IDMANZANA','UBIGEO','ESTRATO','rango_infe','rango_supe','DISTRITO','geometry'] if c in pol]
    pol=pol.loc[pol.geometry.notna() & ~pol.geometry.is_empty,keep].copy().to_crs(32718)
    print('Manzanas',len(pol),flush=True)
    # Guardamos coincidencia geometrica sin filtro para auditar diferencia distrital por UBIGEO.
    intersections=gpd.sjoin(pts,pol,how='inner',predicate='intersects',lsuffix='punto',rsuffix='manzana')
    count_inter=intersections.groupby('id_punto_conglomerado').size()
    exact=intersections[intersections['ubigeo'].eq(intersections['UBIGEO'])].sort_values(['id_punto_conglomerado','IDMANZANA']).drop_duplicates('id_punto_conglomerado').copy()
    res=unicos.copy()
    res['geo_n_poligonos_intersectados']=res.id_punto_conglomerado.map(count_inter).fillna(0).astype(int)
    res['geo_n_distritos_intersectados']=res.id_punto_conglomerado.map(intersections.groupby('id_punto_conglomerado')['UBIGEO'].nunique()).fillna(0).astype(int)
    res['geo_existe_poligono_otro_ubigeo']=res.id_punto_conglomerado.isin(intersections.loc[intersections.ubigeo.ne(intersections.UBIGEO),'id_punto_conglomerado'])
    for c in ['geo_id_manzana_inei','geo_ubigeo_manzana','geo_estrato_socioeconomico_2020','geo_rango_inferior','geo_rango_superior','geo_dist_manzana_m','geo_metodo_manzana']:
        res[c]=np.nan if c in ['geo_dist_manzana_m','geo_rango_inferior','geo_rango_superior'] else pd.NA
    def assign(df,method):
        if df.empty:return
        ids=df.id_punto_conglomerado.to_numpy()-1
        src={'geo_id_manzana_inei':'IDMANZANA','geo_ubigeo_manzana':'UBIGEO','geo_estrato_socioeconomico_2020':'ESTRATO','geo_rango_inferior':'rango_infe','geo_rango_superior':'rango_supe'}
        for target,source in src.items():
            if source in df:res.loc[ids,target]=df[source].to_numpy()
        res.loc[ids,'geo_dist_manzana_m']=df['distancia_m'].to_numpy() if 'distancia_m' in df else 0.0
        res.loc[ids,'geo_metodo_manzana']=method
    assign(exact,'PUNTO_CONGLOMERADO_EN_POLIGONO_UBIGEO')
    pending=pts[~pts.id_punto_conglomerado.isin(exact.id_punto_conglomerado)]
    near=[]
    for ub,grp in pending.groupby('ubigeo'):
        local=pol[pol.UBIGEO.eq(ub)]
        if local.empty:continue
        hit=gpd.sjoin_nearest(grp,local,how='inner',max_distance=RADIO_MANZANA,distance_col='distancia_m')
        if not hit.empty:near.append(hit.sort_values(['id_punto_conglomerado','distancia_m','IDMANZANA']).drop_duplicates('id_punto_conglomerado'))
    if near:assign(pd.concat(near,ignore_index=True),'PROXY_POLIGONO_MISMO_UBIGEO_HASTA_500M')
    res['geo_estado_asignacion']=np.where(~valid,'SIN_COORDENADAS_VALIDAS',np.where(res.geo_metodo_manzana.isna(),'SIN_MANZANA_500M',res.geo_metodo_manzana))
    res['geo_requiere_revision']=res.geo_existe_poligono_otro_ubigeo | res.geo_n_poligonos_intersectados.gt(1) | res.geo_metodo_manzana.isna()
    # GeoFabrik se calcula para TODAS las manzanas; cada hogar hereda el dato de la manzana de referencia.
    manzana_ind, puntos_ind, geofabrik_estado, capas=geofabrik_por_manzana(pol,pts)
    manzana_ind=puntuar_manzanas(manzana_ind)
    manzana_ind['geo_id_manzana_inei']=manzana_ind.IDMANZANA.astype('string')
    manzana_ind['geo_ubigeo_manzana']=manzana_ind.UBIGEO.astype('string')
    geo_cols=list(DIST_COLS.values())+['geo_indicadores_completos_manzana']+[f'geo_puntaje_manzana_{r}m' for r in RADIOS_PUNTAJE]
    for c in geo_cols:
        manzana_ind[c]=manzana_ind[c].values
    join=manzana_ind[['geo_id_manzana_inei','geo_ubigeo_manzana']+geo_cols].drop_duplicates(['geo_id_manzana_inei','geo_ubigeo_manzana'])
    res['geo_id_manzana_inei']=res.geo_id_manzana_inei.astype('string')
    res['geo_ubigeo_manzana']=res.geo_ubigeo_manzana.astype('string')
    res=res.merge(join,on=['geo_id_manzana_inei','geo_ubigeo_manzana'],how='left',validate='many_to_one')
    res['geo_estado_geofabrik']=geofabrik_estado
    # DATACRIM: conteos alrededor del punto del conglomerado, no coordenada real del hogar.
    crimes=read_crimes(DATOS/'DATACRIM_2024.zip')
    x=numeros(crimes.x);y=numeros(crimes.y)
    ok=x.between(-82,-68)&y.between(-19,-0.5)
    crimes=crimes.loc[ok]
    cp=gpd.GeoSeries(gpd.points_from_xy(x[ok],y[ok]),crs=4326).to_crs(32718).to_numpy()
    tree=STRtree(cp)
    categorias=crimes.GENERICO.fillna('').astype(str).str.upper().to_numpy()
    for c in ['datacrim_denuncias_500m','datacrim_denuncias_1000m','datacrim_patrimonio_500m']:res[c]=np.nan
    geom=pts.geometry.to_numpy()
    count500=np.zeros(len(pts),dtype=int);count1000=np.zeros(len(pts),dtype=int);pat500=np.zeros(len(pts),dtype=int)
    for start in range(0,len(geom),150):
        sub=geom[start:start+150]
        pairs=tree.query(sub,predicate='dwithin',distance=1000)
        ri,ci=pairs
        d=geom_distance(sub[ri],cp[ci]) if len(ri) else np.empty(0)
        count500[start:start+len(sub)]=np.bincount(ri[d<=500],minlength=len(sub))
        count1000[start:start+len(sub)]=np.bincount(ri[d<=1000],minlength=len(sub))
        ispat=np.fromiter(('PATRIMONIO' in categorias[i] for i in ci),bool,count=len(ci))
        pat500[start:start+len(sub)]=np.bincount(ri[(d<=500)&ispat],minlength=len(sub))
    ids=pts.id_punto_conglomerado.to_numpy()-1
    for c,data in [('datacrim_denuncias_500m',count500),('datacrim_denuncias_1000m',count1000),('datacrim_patrimonio_500m',pat500)]:res.loc[ids,c]=data
    # Verificación distrital INEI: opcional, no sustituye la geolocalización verdadera.
    limdir=DATOS/'limites_distritales'
    ls=list(limdir.rglob('*.gpkg'))+list(limdir.rglob('*.shp')) if limdir.exists() else []
    res['inei_estado_distrital']='SIN_CAPA_DISTRITAL'
    res['inei_ubigeo_punto']=pd.NA
    if ls:
        lim=gpd.read_file(ls[0])
        cols={c.lower():c for c in lim.columns}
        ubcol=cols.get('ubigeo')
        if ubcol:
            lim=lim.loc[lim.geometry.notna() & ~lim.geometry.is_empty,[ubcol,'geometry']].to_crs(32718)
            lim['inei_ubigeo_punto']=lim[ubcol].astype(str).str.replace(r'\.0$','',regex=True).str.zfill(6)
            match=gpd.sjoin(pts,lim[['inei_ubigeo_punto','geometry']],how='left',predicate='intersects')
            cnt=match.groupby('id_punto_conglomerado')['index_right'].count()
            match=match.drop_duplicates('id_punto_conglomerado').set_index('id_punto_conglomerado')
            for i in res.index:
                id=int(res.at[i,'id_punto_conglomerado'])
                c=int(cnt.get(id,0))
                if c==0:res.at[i,'inei_estado_distrital']='FUERA_COBERTURA'
                elif c>1:res.at[i,'inei_estado_distrital']='MULTIPLE_POLIGONO'
                else:
                    u=str(match.at[id,'inei_ubigeo_punto']);res.at[i,'inei_ubigeo_punto']=u
                    res.at[i,'inei_estado_distrital']='UBIGEO_COINCIDE' if u==res.at[i,'ubigeo'] else 'UBIGEO_DISCREPANTE'
    res['geo_requiere_revision']=res.geo_requiere_revision | res.inei_estado_distrital.isin(['UBIGEO_DISCREPANTE','MULTIPLE_POLIGONO','FUERA_COBERTURA'])
    # Uno a muchos: 439 conglomerados -> 1091 hogares. No se borran hogares.
    merged=raw.merge(res,on=['ubigeo','conglome','lat_num','lon_num'],how='left',validate='many_to_one')
    merged=merged.drop(columns=['lat_num','lon_num'])
    assert len(merged)==len(raw)
    assert merged.registro_fuente_id.is_unique
    ctrl=merged[[c for c in ['registro_fuente_id','conglome','ubigeo','latitud','longitud','id_punto_conglomerado','geo_estado_asignacion','geo_metodo_manzana','geo_dist_manzana_m','geo_existe_poligono_otro_ubigeo','geo_n_poligonos_intersectados','inei_estado_distrital','geo_requiere_revision','geo_puntaje_manzana_500m','datacrim_denuncias_500m'] if c in merged]]
    summ=[('filas_enaho_original',len(raw)),('filas_enaho_final',len(merged)),('conglomerados_unicos',len(unicos)),('conglomerados_coords_validas',int(valid.sum())),('poligonos_inei',len(pol)),('manzanas_con_4_indicadores',int(manzana_ind.geo_indicadores_completos_manzana.sum())),('hogares_con_puntaje_500m',int(merged.geo_puntaje_manzana_500m.notna().sum())),('hogares_datacrim_500m',int(merged.datacrim_denuncias_500m.notna().sum())),('conglomerados_dentro_poligono',int((res.geo_metodo_manzana=='PUNTO_CONGLOMERADO_EN_POLIGONO_UBIGEO').sum())),('conglomerados_proxy_hasta_500m',int((res.geo_metodo_manzana=='PROXY_POLIGONO_MISMO_UBIGEO_HASTA_500M').sum())),('conglomerados_sin_manzana',int(res.geo_metodo_manzana.isna().sum())),('geofabrik_estado',geofabrik_estado),('geofabrik_capas','; '.join(capas)),('escala_puntaje','0 a 10'),('formula','10*SUMA(peso_i/(1+distancia_i/radio)); parque .35; hospital .25; comisaria .25; via .15'),('advertencia','Puntos ENAHO representan conglomerados, no direccion exacta de hogar')]
    merged.to_csv(SALIDAS/'01_BASE_ENAHO_FINAL_INTEGRADA.csv',index=False,encoding='utf-8-sig')
    ctrl.to_csv(SALIDAS/'02_CONTROL_CALIDAD_ENAHO.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame(summ,columns=['indicador','valor']).to_csv(SALIDAS/'03_RESUMEN_INDICADORES_ENAHO.csv',index=False,encoding='utf-8-sig')
    print('=== LISTO: 3 CSV ===',flush=True)
    for k,v in summ:
        if k!='geofabrik_capas':print(k,v,flush=True)

if __name__=='__main__':main()
