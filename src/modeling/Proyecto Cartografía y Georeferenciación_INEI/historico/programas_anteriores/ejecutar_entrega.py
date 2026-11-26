"""Ejecuta el flujo reproducible alquileres -> auditoria distrital -> entrega.
Uso: py ejecutar_entrega.py
     py ejecutar_entrega.py --solo-consolidar  # reutiliza archivos existentes (para pruebas)
Los CSV de salidas/ y auditoria/ son generados por los programas del proyecto.
"""
from pathlib import Path
import argparse
import subprocess
import sys
import pandas as pd

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'entrega_final_alquileres'
BASE = ROOT / 'salidas' / '01_BASE_FINAL_INTEGRADA.csv'
REV = ROOT / 'auditoria' / 'VALIDACION_DISTRITAL_INEI_TODOS.csv'
CATEGORIAS = {
    'COINCIDEN_TRES_FUENTES': 'Coincidencia administrativa de los tres distritos',
    'COINCIDE_MANZANA_NO_DECLARADO': 'Diferencia con el distrito declarado',
    'COINCIDE_DECLARADO_NO_MANZANA': 'Diferencia con el distrito de manzana',
    'NINGUNO_COINCIDE_REVISAR': 'Ninguna concordancia administrativa',
    'FUERA_COBERTURA_INEI': 'Sin límite distrital INEI aplicable',
    'SIN_COORDENADAS': 'Sin coordenadas',
    'LIMITE_MULTIPLE': 'Intersección múltiple de límites',
    'VERIFICAR_NOMBRE_DISTRITO_EN_CAPA': 'Revisar atributos del distrito',
}

def run(script):
    p = ROOT / script
    if not p.is_file():
        raise FileNotFoundError(f'No existe {p}. Coloca ejecutar_entrega.py junto a {script}.')
    print(f'\n=== Ejecutando {script} ===', flush=True)
    subprocess.run([sys.executable, str(p)], cwd=ROOT, check=True)

def load():
    if not BASE.exists() or not REV.exists():
        raise FileNotFoundError('Faltan insumos generados: salidas/01_BASE_FINAL_INTEGRADA.csv y/o auditoria/VALIDACION_DISTRITAL_INEI_TODOS.csv')
    a = pd.read_csv(BASE, low_memory=False, dtype={'registro_fuente_id': 'string', 'id_anuncio':'string'})
    v = pd.read_csv(REV, low_memory=False, dtype={'registro_fuente_id': 'string', 'id_anuncio':'string'})
    for name, t in [('base',a),('auditoria',v)]:
        if t['registro_fuente_id'].isna().any() or t['registro_fuente_id'].duplicated().any():
            raise ValueError(f'ID faltante o duplicado en {name}: no se exporta.')
    if len(a) != len(v) or set(a.registro_fuente_id) != set(v.registro_fuente_id):
        raise ValueError('La auditoría no corresponde a la base actual. Reejecuta el flujo completo.')
    if 'inei_resultado_auditoria' not in v:
        raise ValueError('El validador no generó inei_resultado_auditoria.')
    shared=[c for c in ('id_anuncio','distrito','latitud','longitud','geo_estado_manzana','geo_distrito_poligono','geo_ubigeo_inei') if c in a and c in v]
    for c in shared:
        aa=a.set_index('registro_fuente_id')[c].sort_index().astype('string').fillna('<VACIO>')
        bb=v.set_index('registro_fuente_id')[c].sort_index().astype('string').fillna('<VACIO>')
        # Comparar coordenadas numéricas con tolerancia de representación en CSV
        if c in ('latitud','longitud'):
            xa=pd.to_numeric(aa.replace('<VACIO>', pd.NA), errors='coerce')
            xb=pd.to_numeric(bb.replace('<VACIO>', pd.NA), errors='coerce')
            mismatch=(xa.sub(xb).abs().gt(1e-7)& xa.notna() & xb.notna()) | (xa.isna() != xb.isna())
        else:
            mismatch=aa.ne(bb)
        if mismatch.any():
            raise ValueError(f'Inconsistencia base vs auditoría en {c} ({int(mismatch.sum())} filas). No mezclar corridas.')
    return a,v

def consolidate(a, v):
    auditcols=['registro_fuente_id','inei_distrito','inei_ubigeo','n_limites_inei','inei_coincide_declarado','inei_coincide_manzana','inei_estado_cobertura','inei_resultado_auditoria']
    auditcols=[c for c in auditcols if c in v.columns]
    if len(auditcols)<8:
        raise ValueError('La auditoría carece de columnas INEI necesarias; revisa la versión del validador.')
    repeated=[c for c in auditcols if c!='registro_fuente_id' and c in a]
    if repeated:
        raise ValueError(f'La base ya contiene columnas de auditoría: {repeated}; usa la salida limpia del procesamiento.')
    f=a.merge(v[auditcols],on='registro_fuente_id',how='left',validate='one_to_one',sort=False)
    status=f['inei_resultado_auditoria'].fillna('SIN_RESULTADO_INEI').astype(str)
    good=status.eq('COINCIDEN_TRES_FUENTES')
    f['auditoria_requiere_revision_ampliada']=~good
    m=f['geo_metodo_manzana'].fillna('').astype(str)
    f['auditoria_estado_asignacion']=m.map({
        'DENTRO_POLIGONO':'DENTRO_POLIGONO_DECLARADO_CONSISTENTE',
        'DENTRO_POLIGONO_DISTRITO_DISCREPANTE':'DENTRO_POLIGONO_DISTRITO_DISCREPANTE',
        'PROXY_POLIGONO_HASTA_500M':'PROXIMIDAD_HASTA_500M',
    }).fillna('SIN_MANZANA_HASTA_500M')
    f.loc[f['geo_estado_manzana'].eq('SIN_COORDENADAS'),'auditoria_estado_asignacion']='SIN_COORDENADAS'
    decisions={
        'COINCIDE_MANZANA_NO_DECLARADO':'REVISAR_DISTRITO_DECLARADO_SIN_CORREGIR',
        'NINGUNO_COINCIDE_REVISAR':'REVISAR_DISCREPANCIA_DISTRITAL',
        'COINCIDE_DECLARADO_NO_MANZANA':'REVISAR_MANZANA_SIN_CORREGIR',
        'FUERA_COBERTURA_INEI':'REVISAR_COBERTURA',
        'SIN_COORDENADAS':'RECUPERAR_COORDENADAS',
        'LIMITE_MULTIPLE':'REVISAR_LIMITES_MULTIPLES',
        'VERIFICAR_NOMBRE_DISTRITO_EN_CAPA':'REVISAR_NOMBRE_CAPA',
    }
    f['auditoria_decision']=status.map(decisions).fillna('REVISAR_INEI_INDETERMINADO')
    f.loc[good,'auditoria_decision']='CONSISTENTE_ADMIN_PERO_ASIGNACION_PROXY'
    f.loc[good & m.eq('DENTRO_POLIGONO'),'auditoria_decision']='CONSISTENTE_ADMIN_Y_DENTRO_POLIGONO'
    if f['registro_fuente_id'].duplicated().any() or len(f)!=len(a):
        raise AssertionError('Se alteró el número de registros')
    controlcols=['registro_fuente_id','id_anuncio','distrito','latitud','longitud',
        'geo_id_manzana_inei','geo_metodo_manzana','geo_dist_manzana_m','geo_distrito_poligono',
        'geo_estado_manzana','geo_requiere_revision','estrato_socioeconomico_2020',
        'geo_puntaje_manzana_300m','geo_puntaje_manzana_500m','geo_puntaje_manzana_800m',
        'datacrim_denuncias_500m','datacrim_denuncias_1000m',
        'inei_distrito','inei_ubigeo','inei_estado_cobertura','inei_resultado_auditoria',
        'auditoria_requiere_revision_ampliada','auditoria_estado_asignacion','auditoria_decision']
    control=f[[c for c in controlcols if c in f.columns]].copy()
    records=[]
    for cat,n in status.value_counts(dropna=False).items(): records.append(('validacion_distrital',cat,int(n)))
    for cat,n in f.auditoria_decision.value_counts().items():records.append(('decision_auditoria',cat,int(n)))
    for cat,n in f.geo_metodo_manzana.fillna('SIN_ASIGNACION').value_counts().items():records.append(('asignacion_espacial',cat,int(n)))
    initial=f['geo_requiere_revision'].astype('string').str.lower().isin(['true','verdadero','1']) if 'geo_requiere_revision' in f else pd.Series(False,index=f.index)
    metrics={
        'registros_total':len(f),
        'columnas_finales':len(f.columns),
        'revision_previa':int(initial.sum()),
        'revision_ampliada':int((~good).sum()),
        'nuevos_casos_revision':int((~good & ~initial).sum()),
        'puntaje_500m_disponible':int(f['geo_puntaje_manzana_500m'].notna().sum()),
        'datacrim_500m_disponible':int(f['datacrim_denuncias_500m'].notna().sum()),
    }
    records.extend(('metricas',k,int(val)) for k,val in metrics.items())
    return f,control,pd.DataFrame(records,columns=['seccion','indicador','registros']),metrics

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--solo-consolidar',action='store_true',help='Reutilizar resultados ya generados (no recalcula fuentes)')
    args=ap.parse_args()
    if not args.solo_consolidar:
        run('procesar.py')
        run('validar_distritos_inei.py')
    a,v=load()
    f,c,s,metrics=consolidate(a,v)
    OUT.mkdir(exist_ok=True)
    f.to_csv(OUT/'01_BASE_ALQUILERES_AUDITORIA_INEI.csv',index=False,encoding='utf-8-sig')
    c.to_csv(OUT/'02_CONTROL_CALIDAD_DISTRITAL_FINAL.csv',index=False,encoding='utf-8-sig')
    s.to_csv(OUT/'03_RESUMEN_CIERRE_AUDITORIA.csv',index=False,encoding='utf-8-sig')
    (OUT/'LEEME_CIERRE.md').write_text('''# Base de alquileres — cartografía, accesibilidad y DATACRIM\n\nGenerada automáticamente por `ejecutar_entrega.py`.\n\nFuentes: BASE_ALQUILERES.csv, manzanas de estratificación INEI 2020, Geofabrik/OSM, DATACRIM 2024 y límites distritales INEI.\n\n- No se modificaron los 49 campos originales de la base de anuncios.\n- Estrato asociado a manzana: pertenencia geométrica o proximidad hasta 500 m; distinguir ambos métodos.\n- Puntajes de accesibilidad por manzana en escala 0–10 para radios 300/500/800 m. Fórmula 10 × suma ponderada 1/(1+distancia/radio); pesos parque 0.35, hospital 0.25, comisaría 0.25, vía 0.15. Pesos propuestos, no validados externamente.\n- DATACRIM 2024: conteos de denuncias cercanas a coordenadas del anuncio; no implica tasas de criminalidad ni localización exacta.\n- Auditoría INEI: compara distrito declarado, distrito de manzana y distrito geográfico censal. Una concordancia territorial no garantiza ubicación real.\n- Casos inconsistentes o con ubicación aproximada se conservan etiquetados; no se imputan correcciones ni se eliminan registros.\n- Estos son insumos para análisis: revisar sensibilidad por calidad espacial antes de inferencia econométrica.\n\nEjecutar desde la carpeta de proyecto: `py ejecutar_entrega.py`. Con `--solo-consolidar` solo consolida archivos existentes, no los recalcula.\n''',encoding='utf-8')
    print('\n=== ENTREGA GENERADA AUTOMATICAMENTE ===')
    for k,val in metrics.items(): print(f'{k}: {val}')
    print('Carpeta:', OUT)

if __name__=='__main__':main()
