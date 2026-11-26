"""ENAHO 2025: agregaciÃ³n territorial por centroides de manzanas a 250 m.

Colocar junto a geo_utils.py en el proyecto ENAHO existente. No reutiliza CSV de
indicadores ya generados; lee capas originales INEI, Geofabrik y DATACRIM.

Reglas:
- Solo manzanas cuyo CENTROIDE estÃ¡ a <=250 m del punto del conglomerado,
  y con el mismo UBIGEO que el conglomerado.
- Estrato: moda de cÃ³digos vÃ¡lidos 1-5 (0 excluido por interpretaciÃ³n pendiente).
  Si hay empate real, se usa el estrato de la manzana empatada cuyo centroide
  estÃ© mÃ¡s cercano al punto ENAHO. El desempate es un supuesto metodologico que debe documentarse y validarse. Sin estratos vÃ¡lidos => faltante.
- Accesibilidad y delincuencia: media aritmÃ©tica de indicadores de las
  manzanas seleccionadas. Las denuncias de cada manzana se contaron a 500 m:
  su promedio NO representa delitos Ãºnicos en un radio de 250 m.
- Estrato predominante distrital: moda de cÃ³digos 1-5 de TODAS las manzanas
  del distrito (empate = faltante).
- Si no hay manzanas dentro de 250 m, NO se inventan valores.

Se conserva un archivo de control de TODAS las observaciones y uno de modelado
solo para registros con los 4 indicadores completos. La cartografÃ­a no
georreferencia viviendas individuales.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import geopandas as gpd
from shapely import STRtree
from geo_utils import read_crimes, geofabrik_por_manzana, puntuar_manzanas

ROOT = Path(__file__).resolve().parent
DATA = ROOT / 'datos'
OUT = ROOT / 'salidas' / 'prueba_reproducibilidad'
INPUT_NAME = 'enaho2025_lima_metropolitana_eda_actualizada.csv'
RADIUS_AGREGACION_M = 250
RADIUS_DATACRIM_M = 500
EPSG_LOCAL = 32718
IND = ['IND_ESTRATO', 'IND_ACCESIBILIDAD', 'IND_DELINCUENCIA', 'IND_ESTRATO_PREDOMINANTE_DISTRITO']


def numeric(s):
    return pd.to_numeric(s.astype(str).str.strip().str.replace(',', '.', regex=False), errors='coerce')


def modal_1_5(values):
    values = pd.to_numeric(pd.Series(values), errors='coerce')
    values = values[values.between(1, 5)].astype(int)
    if values.empty:
        return np.nan, False, 0
    freq = values.value_counts()
    modes = freq[freq.eq(freq.max())].index.to_list()
    return (int(modes[0]) if len(modes) == 1 else np.nan), len(modes) > 1, len(values)


def main():
    entrada = DATA / INPUT_NAME
    shp = DATA / 'estratificacion' / 'Manzanas_estratos_2020.shp'
    delitos_zip = DATA / 'DATACRIM_2024.zip'
    for p in (entrada, shp, delitos_zip):
        if not p.exists():
            raise FileNotFoundError(f'Falta fuente de entrada: {p}')
    print('ENAHO: AGRUPACIÃ“N POR CENTROIDES A 250 M (MISMO UBIGEO)', flush=True)
    raw = pd.read_csv(entrada, dtype=str, encoding='utf-8-sig', low_memory=False)
    original_columns = raw.columns.tolist()
    required = {'conglome', 'ubigeo', 'latitud', 'longitud', 'distrito'}
    if not required.issubset(raw.columns):
        raise ValueError(f'Faltan columnas: {sorted(required-set(raw.columns))}')
    if any(c in raw.columns for c in IND):
        raise ValueError('La base de entrada ya contiene indicadores; se requiere la base original sin indicadores.')
    if len(raw) != 2335:
        print(f'AVISO: esta versiÃ³n tiene {len(raw)} filas; se esperaba 2335. Se procesarÃ¡ el archivo real.', flush=True)
    raw['ubigeo'] = raw['ubigeo'].astype(str).str.replace(r'\.0$', '', regex=True).str.zfill(6)
    raw.insert(0, 'id_registro_control', np.arange(1, len(raw) + 1))
    raw['lat_num'] = numeric(raw['latitud']); raw['lon_num'] = numeric(raw['longitud'])
    unique = raw[['ubigeo','conglome','lat_num','lon_num']].drop_duplicates().reset_index(drop=True)
    unique['id_conglomerado_punto'] = np.arange(1, len(unique) + 1)
    valid = unique.lat_num.between(-19, -.5) & unique.lon_num.between(-82, -68)
    pts = gpd.GeoDataFrame(unique.loc[valid].copy(), geometry=gpd.points_from_xy(unique.loc[valid,'lon_num'], unique.loc[valid,'lat_num']), crs=4326).to_crs(EPSG_LOCAL)
    pts['registro_fuente_id'] = pts['id_conglomerado_punto']
    print(f'Registros: {len(raw)}; conglomerados/puntos distintos: {len(unique)}; coordenadas vÃ¡lidas: {len(pts)}', flush=True)

    manz = gpd.read_file(shp)
    needed = {'IDMANZANA', 'UBIGEO', 'ESTRATO'}
    if not needed.issubset(manz.columns):
        raise ValueError('Columnas faltantes en SHP: ' + str(needed - set(manz.columns)))
    manz = manz.loc[manz.geometry.notna() & ~manz.geometry.is_empty, ['IDMANZANA','UBIGEO','ESTRATO','geometry']].copy().to_crs(EPSG_LOCAL)
    manz['UBIGEO'] = manz['UBIGEO'].astype(str).str.replace(r'\.0$', '', regex=True).str.zfill(6)
    manz['ESTRATO_NUM'] = numeric(manz.ESTRATO)
    manz = manz.reset_index(drop=True)
    print('Manzanas INEI:',len(manz),flush=True)

    # Distancias y puntajes desde puntos representativos de manzanas, como en
    # nuestro proceso previo: el criterio de selecciÃ³n A usa, en cambio,
    # centroides GEOMÃ‰TRICOS de los polÃ­gonos.
    manz_scores, _, osm_state, osm_layers = geofabrik_por_manzana(manz, pts)
    manz_scores = puntuar_manzanas(manz_scores)
    score = numeric(manz_scores['geo_puntaje_manzana_500m'])
    print('Estado Geofabrik:', osm_state,flush=True)

    crimes = read_crimes(delitos_zip)
    x = numeric(crimes.x); y = numeric(crimes.y)
    valid_crime = x.between(-82,-68) & y.between(-19,-.5)
    crimepoints = gpd.GeoSeries(gpd.points_from_xy(x.loc[valid_crime],y.loc[valid_crime]),crs=4326).to_crs(EPSG_LOCAL).to_numpy()
    if len(crimepoints) == 0:
        raise ValueError('DATACRIM no devolviÃ³ coordenadas vÃ¡lidas; no se completarÃ¡n delitos con cero.')
    tree_crimes = STRtree(crimepoints)
    representative = manz.geometry.representative_point().to_numpy()
    crime_counts = np.zeros(len(manz), dtype=float)
    print('Calculando denuncias DATACRIM 2024 a 500m por manzana...',flush=True)
    for start in range(0,len(manz),250):
        chunk=representative[start:start+250]
        idx=tree_crimes.query(chunk,predicate='dwithin',distance=RADIUS_DATACRIM_M)
        crime_counts[start:start+len(chunk)] = np.bincount(idx[0],minlength=len(chunk))

    # El cuarto indicador utiliza todas las manzanas del UBIGEO, no las
    # manzanas seleccionadas por los buffers ENAHO.
    district_modes = {}
    for u, group in manz.groupby('UBIGEO'):
        district_modes[u] = modal_1_5(group.ESTRATO_NUM)

    # OpciÃ³n A: centroide geomÃ©trico dentro del buffer de 250m, restringido
    # al UBIGEO del conglomerado (evita adjudicar manzanas de otro distrito).
    centroids = manz.geometry.centroid.to_numpy()
    tree_centroids = STRtree(centroids)
    records=[]
    print('Seleccionando centroides de manzanas a <=250m por conglomerado...',flush=True)
    for pt in unique.itertuples(index=False):
        pid=pt.id_conglomerado_punto
        u=str(pt.ubigeo)
        valid_pos = bool(np.isfinite(pt.lat_num) and np.isfinite(pt.lon_num) and -19 <= pt.lat_num <= -.5 and -82 <= pt.lon_num <= -68)
        ix=np.array([],dtype=int)
        n_other=0
        if valid_pos:
            point_geom=pts.loc[pts.id_conglomerado_punto.eq(pid),'geometry'].iloc[0]
            candidates=tree_centroids.query(point_geom,predicate='dwithin',distance=RADIUS_AGREGACION_M)
            n_other=int(np.count_nonzero(manz.UBIGEO.iloc[candidates].to_numpy()!=u))
            ix=candidates[manz.UBIGEO.iloc[candidates].to_numpy()==u]
        n=len(ix)
        metodo_estrato='MODA_UNICA'
        desempate_aplicado=False
        if n:
            estrato, empate, n_valid_stratum = modal_1_5(manz.ESTRATO_NUM.iloc[ix])
            if n_valid_stratum == 0:
                metodo_estrato='SIN_ESTRATO_VALIDO'
            elif empate:
                # Desempatar Ãºnicamente entre las clases que comparten la frecuencia modal.
                # Priorizar la manzana con centroide mÃ¡s cercano al punto ENAHO
                # (siempre dentro del mismo UBIGEO y 250 m).
                codigos = pd.to_numeric(manz.ESTRATO_NUM.iloc[ix], errors='coerce').to_numpy()
                valid_codes = np.isfinite(codigos) & (codigos >= 1) & (codigos <= 5)
                valid_ix = ix[valid_codes]
                valid_classes = codigos[valid_codes].astype(int)
                counts = pd.Series(valid_classes).value_counts()
                tied_classes = counts[counts.eq(counts.max())].index.to_numpy()
                tied_ix = valid_ix[np.isin(valid_classes, tied_classes)]
                distances = np.array([point_geom.distance(centroids[int(j)]) for j in tied_ix])
                closest = tied_ix[np.argmin(distances)]
                estrato = int(manz.ESTRATO_NUM.iloc[int(closest)])
                metodo_estrato='DESEMPATE_CENTROIDE_MAS_CERCANO'
                desempate_aplicado=True
            acc_vals=score.iloc[ix].dropna()
            # Crime counts were computed for all manzanas, incl zero.
            acc=float(acc_vals.mean()) if len(acc_vals) else np.nan
            crime=float(crime_counts[ix].mean())
        else:
            estrato, empate, n_valid_stratum=np.nan,False,0
            metodo_estrato='SIN_MANZANAS_250M'
            acc=crime=np.nan
        district_val, district_tie, _ = district_modes.get(u,(np.nan,False,0))
        alerts=[]
        if not valid_pos: alerts.append('SIN_COORDENADAS_VALIDAS')
        if n==0: alerts.append('SIN_CENTROIDES_250M_MISMO_UBIGEO')
        if n_other: alerts.append('CENTROIDES_OTRO_UBIGEO_EN_250M')
        if desempate_aplicado: alerts.append('DESEMPATE_ESTRATO_CENTROIDE_CERCANO')
        if n and n_valid_stratum == 0: alerts.append('SIN_ESTRATO_VALIDO_BUFFER')
        if district_tie: alerts.append('EMPATE_ESTRATO_DISTRITO')
        if n and n_valid_stratum < n: alerts.append('MANZANAS_ESTRATO_INVALIDO_O_0')
        if n and len(acc_vals) < n: alerts.append('MANZANAS_ACCESIBILIDAD_FALTANTE')
        records.append({
            'id_conglomerado_punto':pid,'ubigeo':u,'conglome':pt.conglome,
            'lat_num':pt.lat_num,'lon_num':pt.lon_num,
            'n_manzanas_250m':n,'n_manzanas_estrato_valido':n_valid_stratum,
            'n_manzanas_accesibilidad_valida':len(acc_vals) if n else 0,
            'n_manzanas_otro_ubigeo_250m':n_other,
            'metodo':'CENTROIDES_MANZANA_250M_MISMO_UBIGEO',
            'metodo_estrato':metodo_estrato, 'desempate_aplicado':desempate_aplicado,
            'IND_ESTRATO':estrato,'IND_ACCESIBILIDAD':acc,
            'IND_DELINCUENCIA':crime,'IND_ESTRATO_PREDOMINANTE_DISTRITO':district_val,
            'alertas':' | '.join(alerts),'requiere_revision':bool(alerts),
        })
    linked=pd.DataFrame(records)
    merged=raw.merge(linked.drop(columns=['id_conglomerado_punto']), on=['ubigeo','conglome','lat_num','lon_num'],how='left',validate='many_to_one')
    if len(merged)!=len(raw): raise AssertionError('La combinaciÃ³n cambiÃ³ el nÃºmero de registros ENAHO.')
    # Para la entrega, estrato 0 equivale a 'sin estratificacion': NO es categoria 1-5.
    # Se elimina SOLO de la base final; el control mantiene TODAS las filas.
    merged['completo_4_indicadores'] = (
        merged[IND].notna().all(axis=1)
        & pd.to_numeric(merged['IND_ESTRATO'], errors='coerce').between(1, 5)
    )
    merged['estado_validacion'] = np.select(
      [~merged['completo_4_indicadores'], merged['desempate_aplicado'].fillna(False), merged['requiere_revision'].fillna(False)],
      ['INCOMPLETO_REVISAR','COMPLETO_DESEMPATE_PROPUESTO','COMPLETO_CON_ADVERTENCIAS'],
      default='COMPLETO_SIN_ADVERTENCIAS'
    )
    base_final=merged.loc[merged.completo_4_indicadores,original_columns+IND].copy()
    excluidos=merged.loc[~merged.completo_4_indicadores].copy()
    assert base_final[IND].notna().all().all(), 'Existen indicadores faltantes en la base final.'
    assert pd.to_numeric(base_final['IND_ESTRATO'],errors='coerce').between(1,5).all(), 'Hay estratos 0 o no validos en la base final.'
    control_columns=['id_registro_control','ubigeo','conglome'] + [c for c in ['vivienda','hogar','distrito'] if c in merged.columns] + ['n_manzanas_250m','n_manzanas_estrato_valido','n_manzanas_accesibilidad_valida','n_manzanas_otro_ubigeo_250m','metodo','metodo_estrato','desempate_aplicado','alertas','requiere_revision','completo_4_indicadores','estado_validacion'] + IND
    ctrl=merged[control_columns].copy()
    OUT.mkdir(parents=True, exist_ok=True)
    base_final.to_csv(OUT/'01_BASE_ENAHO_MODELO_4_INDICADORES.csv',index=False,encoding='utf-8-sig')
    ctrl.to_csv(OUT/'02_CONTROL_CALIDAD_ENAHO.csv',index=False,encoding='utf-8-sig')
    excluidos[control_columns].to_csv(OUT/'06_REGISTROS_EXCLUIDOS.csv',index=False,encoding='utf-8-sig')
    pd.DataFrame([
       {'ESTADO':state,'REGISTROS':int((merged.estado_validacion==state).sum())}
       for state in ['COMPLETO_SIN_ADVERTENCIAS','COMPLETO_CON_ADVERTENCIAS','COMPLETO_DESEMPATE_PROPUESTO','INCOMPLETO_REVISAR']
    ]).to_csv(OUT/'05_RESUMEN_ESTADOS_CALIDAD.csv',index=False,encoding='utf-8-sig')
    # La distribucion visual debe reflejar SOLO la base que se entrega (sin los excluidos).
    dist=merged.loc[merged.completo_4_indicadores].groupby(['ubigeo','distrito','IND_ESTRATO_PREDOMINANTE_DISTRITO'],dropna=False).agg(REGISTROS=('conglome','size'),CONGLOMERADOS=('conglome','nunique'),REGISTROS_COMPLETOS=('completo_4_indicadores','sum')).reset_index().sort_values(['IND_ESTRATO_PREDOMINANTE_DISTRITO','distrito'])
    dist.to_csv(OUT/'03_DISTRIBUCION_DISTRITOS_ENAHO.csv',index=False,encoding='utf-8-sig')

    # El Excel se genera SIEMPRE desde la base cargada; nunca se copia.
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.chart import BarChart, Reference
    wb=Workbook(); sheet=wb.active;sheet.title='Resumen'
    title_fill=PatternFill('solid',fgColor='17365D'); header=PatternFill('solid',fgColor='DFEDF7')
    sheet.merge_cells('A1:C1');sheet['A1']='DISTRIBUCIÃ“N DE DISTRITOS POR ESTRATO â€” ENAHO 2025'
    sheet['A1'].fill=title_fill;sheet['A1'].font=Font(size=15,bold=True,color='FFFFFF')
    sheet['A1'].alignment=Alignment(horizontal='center',vertical='center');sheet.row_dimensions[1].height=34
    sheet.merge_cells('A2:C2');sheet['A2']='Estrato predominante distrital (cartografÃ­a INEI), para los distritos presentes en la ENAHO actual'
    sheet['A2'].font=Font(italic=True,color='64748B',size=10)
    for c,label in enumerate(['ESTRATO','N.Âº DISTRITOS','DISTRITOS'],1):
        cell=sheet.cell(4,c,label);cell.fill=header;cell.font=Font(bold=True,color='17365D')
    district_unique=dist.dropna(subset=['IND_ESTRATO_PREDOMINANTE_DISTRITO']).drop_duplicates('ubigeo')
    for estrato in range(1,6):
        names=sorted(set(district_unique.loc[district_unique.IND_ESTRATO_PREDOMINANTE_DISTRITO.eq(estrato),'distrito'].dropna().str.title()))
        row=4+estrato
        for c,v in enumerate([estrato,len(names),', '.join(names)],1):
            sheet.cell(row,c,v).alignment=Alignment(vertical='center',wrap_text=True,horizontal='center' if c<3 else 'left')
        sheet.row_dimensions[row].height=45
    sheet['A10']='TOTAL';sheet['B10']=len(district_unique)
    sheet['A10'].font=Font(bold=True);sheet['B10'].font=Font(bold=True)
    sheet.merge_cells('A12:C12');sheet['A12']='MÃ©todo ENAHO: promedio de accesibilidad/delincuencia y moda de estrato de manzanas cuyos centroides estÃ¡n a 250m del punto del conglomerado (mismo UBIGEO); cuarto indicador = moda distrital.'
    sheet['A12'].alignment=Alignment(wrap_text=True);sheet.row_dimensions[12].height=45
    for col,width in [('A',20),('B',21),('C',95)]:sheet.column_dimensions[col].width=width
    chart=BarChart();chart.type='bar';chart.title='Distritos por estrato';chart.add_data(Reference(sheet,min_col=2,min_row=4,max_row=9),titles_from_data=True);chart.set_categories(Reference(sheet,min_col=1,min_row=5,max_row=9));chart.width=13;chart.height=8;sheet.add_chart(chart,'E4')
    detail=wb.create_sheet('Detalle distritos');detail.append(['UBIGEO','DISTRITO','ESTRATO PREDOMINANTE','REGISTROS','CONGLOMERADOS','REGISTROS COMPLETOS'])
    for row in dist.itertuples(index=False):
        detail.append([row.ubigeo, str(row.distrito).title(), row.IND_ESTRATO_PREDOMINANTE_DISTRITO,row.REGISTROS,row.CONGLOMERADOS,row.REGISTROS_COMPLETOS])
    for cell in detail[1]:cell.fill=title_fill;cell.font=Font(bold=True,color='FFFFFF')
    for col,width in zip('ABCDEF',[18,33,25,18,21,24]):detail.column_dimensions[col].width=width
    detail.auto_filter.ref=detail.dimensions;detail.freeze_panes='A2'
    method=wb.create_sheet('MetodologÃ­a')
    for row in [
      ['Ãmbito','Puntos de conglomerado ENAHO 2025; NO viviendas individuales.'],
      ['SelecciÃ³n','Centroide geomÃ©trico de cada manzana INEI a <= 250 m del punto del conglomerado y mismo UBIGEO.'],
      ['IND_ESTRATO','Moda de estratos vÃ¡lidos 1-5; en empate real, desempate por centroide de manzana empatada mÃ¡s cercano. CRITERIO DE DESEMPATE A DOCUMENTAR. Si ningÃºn estrato vÃ¡lido, faltante. CÃ³digo 0 no interpretado.'],
      ['IND_ACCESIBILIDAD','Media aritmÃ©tica de puntajes por manzana 0â€“10; pesos Geofabrik parque .35 hospital .25 comisarÃ­a .25 vÃ­a .15 (propuestos, no oficiales).'],
      ['IND_DELINCUENCIA','Media de conteos DATACRIM 2024 a 500 m por manzana; no equivale a delitos Ãºnicos dentro de 250 m ni tasa delictiva.'],
      ['IND_ESTRATO_PREDOMINANTE_DISTRITO','Moda de estratos vÃ¡lidos 1â€“5 de todas las manzanas del distrito.'],
      ['AuditorÃ­a','La base de modelado incluye observaciones completas, incluidas las desempatadas (criterio de desempate documentado); el control conserva todas, con estado, advertencias y nÃºmero de manzanas.'],
      ['Advertencia','La ubicaciÃ³n del conglomerado es referencia aproximada; no presupone coordenadas exactas de hogares.']
    ]:method.append(row)
    method.column_dimensions['A'].width=34;method.column_dimensions['B'].width=115
    for row in method:row[0].font=Font(bold=True)
    wb.save(OUT/'04_DISTRIBUCION_ENAHO_VISUAL.xlsx')

    print('--- RESUMEN ---',flush=True)
    print('Filas originales:',len(raw),'completas:',len(base_final),'incompletas:',len(raw)-len(base_final),flush=True)
    print('Puntos/conglomerados:',len(unique),'sin manzanas en buffer:',int(linked.n_manzanas_250m.eq(0).sum()),flush=True)
    print('Registros con advertencias:',int(ctrl.requiere_revision.fillna(True).sum()),flush=True)
    print('Registros con desempate propuesto:',int(ctrl.desempate_aplicado.fillna(False).sum()),flush=True)
    print('Registros excluidos de la base final:',len(excluidos),flush=True)
    print('Estratos 0 en la base final:',int((pd.to_numeric(base_final.IND_ESTRATO,errors='coerce')==0).sum()),flush=True)
    print('Variables originales:',len(original_columns),'indicadores aÃ±adidos: 4',flush=True)
    print('Archivos generados en:',OUT,flush=True)
    print('ANTES DE ENTREGAR: revisar 02_CONTROL_CALIDAD_ENAHO.csv, y advertir los supuestos del puntaje y cÃ³digo de estrato 0.',flush=True)

if __name__=='__main__':main()

