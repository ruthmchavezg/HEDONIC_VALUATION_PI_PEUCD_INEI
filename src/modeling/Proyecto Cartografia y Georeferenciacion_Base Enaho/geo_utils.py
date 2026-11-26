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

