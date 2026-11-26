"""ENAHO 2025: recálculo reproducible de cuatro indicadores desde fuentes locales.

Colocar ESTE archivo junto a geo_utils.py en el proyecto ENAHO que ya existe.
Lee la nueva base en datos/ y la cartografía/Geofabrik/DATACRIM originales.
NO requiere referencias CSV de indicadores precalculados y NO modifica salidas antiguas.
"""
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
    entrada=DATOS/'enaho2025_lima_metropolitana_eda_actualizada.csv'
    if not entrada.exists():
        raise FileNotFoundError(f'No se encontró la nueva base ENAHO: {entrada}')
    for archivo in [DATOS/'estratificacion'/'Manzanas_estratos_2020.shp', DATOS/'DATACRIM_2024.zip']:
        if not archivo.exists():
            raise FileNotFoundError(f'Falta la fuente original requerida: {archivo}')
    print('PROCESANDO DESDE FUENTES ORIGINALES (sin CSV de indicadores previos)', flush=True)
    raw=pd.read_csv(entrada,dtype=str,low_memory=False,encoding='utf-8-sig')
    assert {'conglome','ubigeo','latitud','longitud'}.issubset(raw.columns)
    columnas_originales = raw.columns.tolist()  # Se guardan ANTES de crear columnas temporales
    if len(raw) != 2335:
        print(f'ATENCION: la base cargada tiene {len(raw)} registros (la version recibida tenia 2335). Verifica el archivo de entrada.', flush=True)
    if raw[['conglome','vivienda','hogar']].isna().any(axis=None):
        print('ATENCION: hay claves de encuesta vacias; revisar antes de compartir.', flush=True)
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
    if not manzana_ind['geo_indicadores_completos_manzana'].all():
        print('ADVERTENCIA: Geofabrik no cubre todas las manzanas. No se inventarán puntajes faltantes.',flush=True)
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
    # DATACRIM 2024: CONTEO POR MANZANA. Punto interior representativo del polígono.
    # Esto mantiene una sola cifra por manzana, aun cuando varias observaciones ENAHO
    # se vinculen a ella. No es una tasa de criminalidad.
    crimes=read_crimes(DATOS/'DATACRIM_2024.zip')
    x=numeros(crimes.x);y=numeros(crimes.y)
    ok=x.between(-82,-68)&y.between(-19,-0.5)
    cp=gpd.GeoSeries(gpd.points_from_xy(x[ok],y[ok]),crs=4326).to_crs(32718).to_numpy()
    tree=STRtree(cp)
    reps=pol.geometry.representative_point().to_numpy()
    denuncias=np.zeros(len(reps),dtype=int)
    print('DATACRIM: calculando denuncias a 500m por manzana...',flush=True)
    for ini in range(0,len(reps),250):
        parte=reps[ini:ini+250]
        parejas=tree.query(parte,predicate='dwithin',distance=500)
        denuncias[ini:ini+len(parte)]=np.bincount(parejas[0],minlength=len(parte))
    manzana_ind['IND_DELINCUENCIA']=denuncias
    join_crimes=manzana_ind[['geo_id_manzana_inei','geo_ubigeo_manzana','IND_DELINCUENCIA']].drop_duplicates(['geo_id_manzana_inei','geo_ubigeo_manzana'])
    res=res.merge(join_crimes,on=['geo_id_manzana_inei','geo_ubigeo_manzana'],how='left',validate='many_to_one')

    # Estrato predominante de distrito: moda de todas las manzanas, NO de hogares.
    # El código 0 se excluye de la moda porque no está interpretado oficialmente.
    estratos=pol[['UBIGEO','ESTRATO']].copy()
    estratos['num_estrato']=pd.to_numeric(estratos['ESTRATO'],errors='coerce')
    estratos=estratos[estratos.num_estrato.between(1,5)]
    conteos=estratos.groupby(['UBIGEO','num_estrato']).size().rename('n').reset_index()
    conteos=conteos.sort_values(['UBIGEO','n','num_estrato'],ascending=[True,False,True])
    dominante=conteos.drop_duplicates('UBIGEO').rename(columns={'num_estrato':'IND_ESTRATO_PREDOMINANTE_DISTRITO'})
    empatados=conteos.merge(dominante[['UBIGEO','n']].rename(columns={'n':'max_n'}),on='UBIGEO')
    empatados=empatados[empatados.n.eq(empatados.max_n)].groupby('UBIGEO').size().gt(1).rename('empate_moda')
    dominante=dominante.merge(empatados,on='UBIGEO',how='left')
    dominante['empate_moda']=dominante.empate_moda.fillna(False)
    res=res.merge(dominante[['UBIGEO','IND_ESTRATO_PREDOMINANTE_DISTRITO','empate_moda']].rename(columns={'UBIGEO':'ubigeo'}),on='ubigeo',how='left',validate='many_to_one')
    # Coherencia metodológica: 1 cifra por manzana, 1 moda por distrito.
    res['IND_ESTRATO']=pd.to_numeric(res['geo_estrato_socioeconomico_2020'],errors='coerce')
    res['IND_ACCESIBILIDAD']=res['geo_puntaje_manzana_500m']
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
    # Uno a muchos: los registros comparten conglomerados; no se borran hogares.
    merged=raw.merge(res,on=['ubigeo','conglome','lat_num','lon_num'],how='left',validate='many_to_one')
    merged=merged.drop(columns=['lat_num','lon_num'])
    assert len(merged)==len(raw)
    assert merged.registro_fuente_id.is_unique
    # Base de modelado: todas las variables originales + exactamente 4 indicadores.
    IND=['IND_ESTRATO','IND_ACCESIBILIDAD','IND_DELINCUENCIA','IND_ESTRATO_PREDOMINANTE_DISTRITO']
    merged['control_completo_4']=merged[IND].notna().all(axis=1)
    model=merged.loc[merged.control_completo_4,columnas_originales+IND].copy()
    assert model.columns.tolist()==columnas_originales+IND, 'Columnas finales diferentes de las esperadas'
    print(f'Columnas originales: {len(columnas_originales)} + 4 indicadores = {len(model.columns)}', flush=True)
    # El número de filas completas es un RESULTADO, no una cifra prefijada.
    ctrl=merged[['registro_fuente_id','ubigeo','conglome','vivienda','hogar','geo_id_manzana_inei','geo_metodo_manzana','geo_dist_manzana_m','geo_requiere_revision','inei_estado_distrital','empate_moda','control_completo_4']+IND].copy()
    ctrl['control_revision']=ctrl['geo_requiere_revision'].fillna(True) | ctrl.empate_moda.fillna(False)
    out=ROOT/'entrega_enaho_4_indicadores_actualizada'
    out.mkdir(exist_ok=True)
    model.to_csv(out/'01_BASE_ENAHO_MODELO_4_INDICADORES.csv',index=False,encoding='utf-8-sig')
    ctrl.to_csv(out/'02_CONTROL_CALIDAD_ENAHO.csv',index=False,encoding='utf-8-sig')
    dist=merged.groupby(['ubigeo','distrito','IND_ESTRATO_PREDOMINANTE_DISTRITO'],dropna=False).agg(N_REGISTROS=('conglome','size'),N_CONGLOMERADOS=('conglome','nunique'),N_COMPLETOS=('control_completo_4','sum')).reset_index().sort_values(['IND_ESTRATO_PREDOMINANTE_DISTRITO','distrito'])
    dist.to_csv(out/'03_DISTRIBUCION_DISTRITOS_ENAHO.csv',index=False,encoding='utf-8-sig')

    # Excel con el MISMO cuadro resumido por estrato que alquileres.
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.chart import BarChart, Reference
    import unicodedata
    def nombre(v):
        return str(v).strip().title() if pd.notna(v) else '(Sin distrito)'
    dmap=dist.dropna(subset=['IND_ESTRATO_PREDOMINANTE_DISTRITO']).copy()
    dmap=dmap.drop_duplicates(['ubigeo','distrito'])
    dmap['nombre']=dmap.distrito.map(nombre)
    grupos=dmap.groupby('IND_ESTRATO_PREDOMINANTE_DISTRITO')
    wb=Workbook(); ws=wb.active;ws.title='Resumen'
    azul='17365D'; celeste='DCEAF5'; borde=Side(style='thin',color='CBD5E1')
    ws.merge_cells('A1:C1');ws['A1']='DISTRIBUCIÓN DE DISTRITOS POR ESTRATO — ENAHO 2025'
    ws['A1'].font=Font(name='Aptos Display',size=15,bold=True,color='FFFFFF');ws['A1'].fill=PatternFill('solid',fgColor=azul)
    ws['A1'].alignment=Alignment(horizontal='center',vertical='center');ws.row_dimensions[1].height=34
    ws.merge_cells('A2:C2');ws['A2']='Estrato predominante distrital calculado a partir de manzanas INEI 2020; número de registros según la base de entrada'
    ws['A2'].font=Font(size=10,italic=True,color='64748B')
    for j,h in enumerate(['ESTRATO','N.º DISTRITOS','DISTRITOS'],1):
        c=ws.cell(4,j,h);c.font=Font(bold=True,color=azul);c.fill=PatternFill('solid',fgColor=celeste);c.alignment=Alignment(horizontal='center')
    for estrato in range(1,6):
        r=estrato+4
        dfgr=grupos.get_group(estrato) if estrato in grupos.groups else dmap.iloc[0:0]
        nombres=sorted(dfgr['nombre'].unique())
        for j,v in enumerate([estrato,len(nombres),', '.join(nombres)],1):
            c=ws.cell(r,j,v);c.alignment=Alignment(wrap_text=True,vertical='center',horizontal='center' if j<3 else 'left')
            c.border=Border(bottom=borde)
        ws.row_dimensions[r].height=50
    ws['A10']='TOTAL';ws['B10']=len(dmap);ws['A10'].font=Font(bold=True);ws['B10'].font=Font(bold=True)
    ws.merge_cells('A12:C12');ws['A12']='Nota: la unidad ENAHO georreferenciada es el conglomerado, no la vivienda. El predominante se calcula sobre todas las manzanas INEI del distrito, no sobre la muestra ENAHO.'
    ws['A12'].alignment=Alignment(wrap_text=True);ws.row_dimensions[12].height=35
    for c,w in [('A',19),('B',20),('C',95)]:ws.column_dimensions[c].width=w
    chart=BarChart();chart.type='bar';chart.title='Distritos por estrato predominante';chart.x_axis.title='Distritos';chart.y_axis.title='Estrato'
    chart.add_data(Reference(ws,min_col=2,min_row=4,max_row=9),titles_from_data=True)
    chart.set_categories(Reference(ws,min_col=1,min_row=5,max_row=9));chart.height=8;chart.width=14
    ws.add_chart(chart,'E4');ws.freeze_panes='A5'
    det=wb.create_sheet('Detalle distritos')
    det.append(['UBIGEO','DISTRITO','ESTRATO PREDOMINANTE','REGISTROS ENAHO','CONGLOMERADOS','COMPLETOS'])
    for row in dist.itertuples(index=False):
        det.append([row.ubigeo,nombre(row.distrito),row.IND_ESTRATO_PREDOMINANTE_DISTRITO,row.N_REGISTROS,row.N_CONGLOMERADOS,row.N_COMPLETOS])
    for c in det[1]:c.font=Font(bold=True,color='FFFFFF');c.fill=PatternFill('solid',fgColor=azul)
    for c,w in zip('ABCDEF',[16,32,24,20,20,17]):det.column_dimensions[c].width=w
    det.freeze_panes='A2';det.auto_filter.ref=det.dimensions
    metodo=wb.create_sheet('Metodología')
    for row in [
        ['Fuente','Manzanas INEI 2020; Geofabrik OSM; DATACRIM 2024; ENAHO 2025'],
        ['Estrato','Código del polígono INEI asociado al punto de conglomerado (aproximación espacial)'],
        ['Accesibilidad','0–10; parque .35, hospital .25, comisaría .25, vía .15; escala 500m; pesos propuestos pendientes de validación'],
        ['Delincuencia','Conteo de denuncias DATACRIM 2024 a 500m de punto representativo de manzana; no es tasa'],
        ['Estrato predominante','Moda de códigos 1–5 en todas las manzanas INEI del distrito; código 0 excluido, interpretación pendiente'],
        ['Advertencia','Conjunto ENAHO georreferenciado por conglomerado, no por vivienda individual'],
        ['Filtrado','Base para modelado conserva solo filas completas en 4 indicadores; control conserva todas'],
    ]:metodo.append(row)
    metodo.column_dimensions['A'].width=26;metodo.column_dimensions['B'].width=115
    for row in metodo:row[0].font=Font(bold=True)
    wb.save(out/'04_DISTRIBUCION_ENAHO_VISUAL.xlsx')
    print(f'ENAHO entrada: {len(raw)} registros',flush=True)
    print(f'ENAHO completos: {len(model)}; incompletos: {len(raw)-len(model)}',flush=True)
    print(f'Conglomerados distintos: {len(unicos)}',flush=True)
    print(f'Requieren revision: {int(ctrl.control_revision.sum())}',flush=True)
    print(f'Archivos generados en: {out}',flush=True)
    print('IMPORTANTE: las alertas en 02_CONTROL_CALIDAD_ENAHO.csv deben revisarse antes de presentar los resultados como plenamente validados.', flush=True)

if __name__=='__main__':main()
