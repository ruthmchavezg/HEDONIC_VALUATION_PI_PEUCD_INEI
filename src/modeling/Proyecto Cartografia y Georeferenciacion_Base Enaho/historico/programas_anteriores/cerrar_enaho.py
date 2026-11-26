"""Cierre de calidad ENAHO. No modifica indicadores originales; agrega trazabilidad.
Uso: colocar junto a los 3 CSV de ENAHO y ejecutar `py cerrar_enaho.py`.
"""
from pathlib import Path
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parent
OUT=ROOT/'entrega_final_enaho';OUT.mkdir(exist_ok=True)
BASE=ROOT/'salidas'/'01_BASE_ENAHO_FINAL_INTEGRADA.csv'
QC=ROOT/'salidas'/'02_CONTROL_CALIDAD_ENAHO.csv'
SUMMARY=ROOT/'salidas'/'03_RESUMEN_INDICADORES_ENAHO.csv'
for p in [BASE,QC,SUMMARY]:
    if not p.is_file(): raise FileNotFoundError(f'Falta {p.name} en {ROOT}')
b=pd.read_csv(BASE,low_memory=False,dtype={'ubigeo':'string','geo_ubigeo_manzana':'string','inei_ubigeo_punto':'string','geo_id_manzana_inei':'string'})
q=pd.read_csv(QC,low_memory=False,dtype={'ubigeo':'string'})
summary=pd.read_csv(SUMMARY,low_memory=False)
for field in ['ubigeo','geo_ubigeo_manzana','inei_ubigeo_punto']:
    b[field]=b[field].str.replace(r'\.0$','',regex=True).str.zfill(6)
q['ubigeo']=q['ubigeo'].str.replace(r'\.0$','',regex=True).str.zfill(6)
assert len(b)==1091 and len(q)==1091,'Cantidad de registros inesperada'
assert b.registro_fuente_id.is_unique and q.registro_fuente_id.is_unique,'Duplicados en identificador'
cols=list(set(b.columns)&set(q.columns));comp=b.merge(q,on='registro_fuente_id',validate='one_to_one',suffixes=('_base','_control'))
for c in cols:
    if c=='registro_fuente_id':continue
    x=comp[c+'_base'];y=comp[c+'_control']
    if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
        if not np.allclose(x.to_numpy(dtype=float,na_value=np.nan),y.to_numpy(dtype=float,na_value=np.nan),equal_nan=True,atol=1e-6):raise AssertionError(f'Discrepancia de archivos: {c}')
    elif not x.fillna('<NULL>').astype(str).equals(y.fillna('<NULL>').astype(str)):
        # El control guarda coordenadas como texto; no comparar representaciones diferentes.
        if c not in ['latitud','longitud']:
            raise AssertionError(f'Discrepancia de archivos: {c}')
for r in [300,500,800]:
    c=f'geo_puntaje_manzana_{r}m'
    vals=pd.to_numeric(b[c],errors='coerce')
    assert vals.between(0,10).all(),c
    diffs=[]
    for key,w in [('parque',.35),('hospital',.25),('comisaria',.25),('via',.15)]:
        d=pd.to_numeric(b[f'geo_dist_{key}_m'],errors='coerce')
        diffs.append(w/(1+d/r))
    assert (vals-10*sum(diffs)).abs().max()<0.0015,f'Fórmula del puntaje no coincide {r}'
assert (b.datacrim_denuncias_500m<=b.datacrim_denuncias_1000m).all()
assert (b.datacrim_patrimonio_500m<=b.datacrim_denuncias_500m).all()
# No confundir la asociación espacial del conglomerado con una localización precisa del hogar.
b['auditoria_tipo_ubicacion']='PUNTO_REPRESENTATIVO_CONGLOMERADO_NO_VIVIENDA'
b['auditoria_metodo_asociacion']=b['geo_metodo_manzana']
b['auditoria_ubigeo_coincide_punto']=b['ubigeo'].eq(b['inei_ubigeo_punto'])
b['auditoria_ubigeo_coincide_manzana']=b['ubigeo'].eq(b['geo_ubigeo_manzana'])
b['auditoria_estrato_cero_sin_definicion']=pd.to_numeric(b['geo_estrato_socioeconomico_2020'],errors='coerce').eq(0)
b['auditoria_revision_obligatoria']=~b['auditoria_ubigeo_coincide_punto'] | ~b['auditoria_ubigeo_coincide_manzana']
b['auditoria_precision']='REFERENCIA_TERRITORIAL_APROXIMADA'
b['auditoria_observacion']=np.select([b['auditoria_revision_obligatoria'],b['auditoria_estrato_cero_sin_definicion']],['DISCREPANCIA_UBIGEO_REVISAR','CODIGO_ESTRATO_0_INTERPRETACION_PENDIENTE'],default='REFERENCIA_CONGLOMERADO_NO_DIRECCION_HOGAR')
# Si ambas condiciones, informar las dos.
b.loc[b['auditoria_revision_obligatoria']&b['auditoria_estrato_cero_sin_definicion'],'auditoria_observacion']='DISCREPANCIA_UBIGEO_Y_ESTRATO_0_SIN_DEFINICION'
qc_cols=['registro_fuente_id','conglome','ubigeo','inei_ubigeo_punto','geo_ubigeo_manzana','geo_id_manzana_inei','geo_metodo_manzana','geo_dist_manzana_m','geo_estrato_socioeconomico_2020','geo_puntaje_manzana_500m','datacrim_denuncias_500m','datacrim_denuncias_1000m','auditoria_ubigeo_coincide_punto','auditoria_ubigeo_coincide_manzana','auditoria_estrato_cero_sin_definicion','auditoria_revision_obligatoria','auditoria_observacion']
b.to_csv(OUT/'01_BASE_ENAHO_INTEGRADA_AUDITADA.csv',index=False,encoding='utf-8-sig')
b[qc_cols].to_csv(OUT/'02_CONTROL_CALIDAD_ENAHO_FINAL.csv',index=False,encoding='utf-8-sig')
metrics=[('registros_enaho',len(b)),('conglomerados',b.id_punto_conglomerado.nunique()),('puntos_dentro_poligono',b.loc[b.geo_metodo_manzana.astype(str).str.contains('EN_POLIGONO'), 'id_punto_conglomerado'].nunique()),('puntos_proxy_hasta_500m',b.loc[b.geo_metodo_manzana.astype(str).str.contains('PROXY'), 'id_punto_conglomerado'].nunique()),('registros_puntaje_500m',b.geo_puntaje_manzana_500m.notna().sum()),('registros_datacrim_500m',b.datacrim_denuncias_500m.notna().sum()),('registros_ubigeo_discrepante',b.auditoria_revision_obligatoria.sum()),('conglomerados_ubigeo_discrepante',b.loc[b.auditoria_revision_obligatoria,'id_punto_conglomerado'].nunique()),('registros_codigo_estrato_0',b.auditoria_estrato_cero_sin_definicion.sum()),('codigo_estrato_0_definido','NO; fuente Stata sin etiquetas de valor'),('escala_puntaje','0 a 10'),('precision_enaho','PUNTO DE CONGLOMERADO, NO VIVIENDA'),('fuentes','ENAHO 2025; Manzanas INEI 2020; Geofabrik OSM; DATACRIM 2024; límites distritales INEI')]
pd.DataFrame(metrics,columns=['indicador','valor']).to_csv(OUT/'03_RESUMEN_ENAHO_FINAL.csv',index=False,encoding='utf-8-sig')
print('ENTREGA ENAHO GENERADA:',OUT)
for k,v in metrics:print(f'{k}: {v}')
