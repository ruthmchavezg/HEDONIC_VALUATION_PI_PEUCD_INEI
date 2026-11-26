from pathlib import Path
import pandas as pd
import numpy as np

####################################################################
## 0. DEFINICIÓN DE RUTAS DE ENTRADA Y SALIDA
####################################################################

# <--- 1. MODIFICA AQUÍ TUS RUTAS DE ENTRADA Y SALIDA --->
CARPETA_ENTRADA = Path(r"D:/PEU INEI CD/PROYECTO INTEGRADOR/MODELO/3.SESGO")
CARPETA_SALIDA  = Path(r"D:/PEU INEI CD/PROYECTO INTEGRADOR/MODELO/3.SESGO")

def buscar_archivo(carpeta: Path, nombre: str) -> Path:
    ruta = carpeta / nombre
    if ruta.exists():
        return ruta
    for f in carpeta.iterdir():
        if f.is_file() and f.name.lower() == nombre.lower():
            return f
    raise FileNotFoundError(f"No se encontró '{nombre}' en:\n{carpeta}")

# <--- 2. ARCHIVOS DE ENTRADA (SE LEEN DESDE CARPETA_ENTRADA) --->
ruta_redatam = buscar_archivo(CARPETA_ENTRADA, "CRUCE_DISTRITO_VIVIENDA.xlsX")
ruta_base    = buscar_archivo(CARPETA_ENTRADA, "01_BASE_MODELO_4_INDICADORES.csv")
ruta_enaho   = buscar_archivo(CARPETA_ENTRADA, "01_BASE_ENAHO_MODELO_4_INDICADORES.csv")

# <--- 3. ARCHIVOS DE SALIDA (SE GUARDAN DIRECTAMENTE EN CARPETA_SALIDA) --->
ruta_salida_scrap  = CARPETA_SALIDA / "01_BASE_MODELO_POSTESTRAT_SCRAPING.csv"
ruta_salida_unif   = CARPETA_SALIDA / "01_BASE_MODELO_POSTESTRAT_SCRAPING_ENAHO.csv"
ruta_salida_no_alq = CARPETA_SALIDA / "01_BASE_MODELO_ENAHO_NO_ALQUILER.csv"

####################################################################
## 1. MARCO CENSAL REDATAM (VIVIENDAS ALQUILADAS - 43 DISTRITOS)
####################################################################

df_alquiladas = pd.read_excel(
    ruta_redatam,
    sheet_name="Output",
    usecols="C:K",
    skiprows=10,
    nrows=43,
    na_values=["-"]
)

df_alquiladas = df_alquiladas.rename(columns={df_alquiladas.columns[0]: "distrito"})
df_alquiladas["distrito"] = (
    df_alquiladas["distrito"]
    .astype(str)
    .str.replace("Lima Metropolitana, Lima, distrito:", "", regex=False)
    .str.strip()
    .str.upper()
)

cols_num = df_alquiladas.columns[1:]
df_alquiladas[cols_num] = df_alquiladas[cols_num].fillna(0).astype(int)

df_alquiladas = df_alquiladas.drop(columns=[
    "Choza o cabaña",
    "Vivienda improvisada",
    "Local no destinado para habitación humana",
    "Total"
])

df_alquiladas = pd.DataFrame({
    "distrito": df_alquiladas["distrito"],
    "Casa": (
        df_alquiladas["Casa Independiente"]
        + df_alquiladas["Vivienda en quinta"]
        + df_alquiladas["Vivienda en casa de vecindad (callejón, solar o corralón)"]
    ),
    "Departamento o habitación": df_alquiladas["Departamento en edificio o en block de condominio"]
})

df_alquiladas = (
    df_alquiladas.melt(
        id_vars=["distrito"],
        value_vars=["Casa", "Departamento o habitación"],
        var_name="tipo_vivienda",
        value_name="nro_viviendas"
    )
    .sort_values(["distrito", "tipo_vivienda"])
    .reset_index(drop=True)
)

####################################################################
## 2. AGRUPACIÓN EN 5 ESTRATOS ECONÓMICOS x 2 TIPOS DE VIVIENDA
####################################################################

df_alquiladas["distrito_norm"] = (
    df_alquiladas["distrito"]
    .astype(str)
    .str.strip()
    .str.upper()
    .str.normalize("NFKD")
    .str.encode("ascii", errors="ignore")
    .str.decode("utf-8")
    .replace({"CERCADO DE LIMA": "LIMA"})
)

mapa_estratos = {
    # Estrato 1 (9 distritos)
    "ATE": 1, "CARABAYLLO": 1, "INDEPENDENCIA": 1, "LURIGANCHO": 1,
    "PUCUSANA": 1, "PUENTE PIEDRA": 1, "PUNTA HERMOSA": 1,
    "SAN JUAN DE LURIGANCHO": 1, "SANTA ROSA": 1,
    # Estrato 2 (10 distritos)
    "ANCON": 2, "CHORRILLOS": 2, "CIENEGUILLA": 2, "COMAS": 2,
    "EL AGUSTINO": 2, "LURIN": 2, "PACHACAMAC": 2,
    "SAN JUAN DE MIRAFLORES": 2, "VILLA EL SALVADOR": 2,
    "VILLA MARIA DEL TRIUNFO": 2,
    # Estrato 3 (6 distritos)
    "LIMA": 3, "CHACLACAYO": 3, "LA VICTORIA": 3, "RIMAC": 3,
    "SAN MARTIN DE PORRES": 3, "SANTA ANITA": 3,
    # Estrato 4 (8 distritos)
    "BARRANCO": 4, "BRENA": 4, "LINCE": 4, "LOS OLIVOS": 4,
    "PUEBLO LIBRE": 4, "PUNTA NEGRA": 4, "SAN BARTOLO": 4, "SAN LUIS": 4,
    # Estrato 5 (10 distritos)
    "JESUS MARIA": 5, "LA MOLINA": 5, "MAGDALENA DEL MAR": 5,
    "MIRAFLORES": 5, "SAN BORJA": 5, "SAN ISIDRO": 5, "SAN MIGUEL": 5,
    "SANTA MARIA DEL MAR": 5, "SANTIAGO DE SURCO": 5, "SURQUILLO": 5,
}

df_alquiladas["estrato_economico"] = df_alquiladas["distrito_norm"].map(mapa_estratos).astype(int)

df_estratos_censo = (
    df_alquiladas
    .groupby(["estrato_economico", "tipo_vivienda"], as_index=False)["nro_viviendas"]
    .sum()
)

print(df_estratos_censo.to_string(index=False))

####################################################################
## 3. CARGA DE LA BASE SCRAPING Y TABLA DE VARIABLES
####################################################################

df_modelo = pd.read_csv(ruta_base)

tabla_scraping = pd.DataFrame({
    "variable": df_modelo.columns,
    "tipo_dato": df_modelo.dtypes.astype(str).values,
    "observaciones": df_modelo.notna().sum().values,
    "missings": df_modelo.isna().sum().values
})

print(f"\n=== SCRAPING | Filas: {len(df_modelo)} | Variables: {df_modelo.shape[1]} ===")
print(tabla_scraping.to_string(index=False))

####################################################################
## 4. CARGA DE LA BASE ENAHO Y TABLA DE VARIABLES
####################################################################

df_enaho = pd.read_csv(ruta_enaho)

tabla_enaho = pd.DataFrame({
    "variable": df_enaho.columns,
    "tipo_dato": df_enaho.dtypes.astype(str).values,
    "observaciones": df_enaho.notna().sum().values,
    "missings": df_enaho.isna().sum().values
})

print(f"\n=== ENAHO | Filas: {len(df_enaho)} | Variables: {df_enaho.shape[1]} ===")
print(tabla_enaho.to_string(index=False))

####################################################################
## 5. ELIMINACIÓN DE VARIABLES EN SCRAPING Y ENAHO
####################################################################

cols_drop_scrap = [
    "ID_REGISTRO_MODELO",
    "distrito",
    "ambito",
    "latitud",
    "longitud"
]

cols_drop_enaho = [
    "año", "mes", "conglome", "vivienda", "hogar", "ubigeo", "dominio",
    "estrato", "periodo", "tipenc", "fecent", "result", "panel", "p104",
    "p107b3", "p110", "p110a1", "p111a", "p1121", "p200i", "p600i",
    "ticuest01", "d105b", "d106", "t111a", "nbi1", "nbi2", "nbi3",
    "nbi4", "nbi5", "codccpp", "nomccpp", "nconglome", "sub_conglome",
    "longitud", "latitud", "distrito", "zona", "primer_hogar",
    "tipo_vivienda", "tenencia", "alquiler_pagado", "cuota_compra_plazos",
    "alquiler_estimado", "alquiler_mensual", "servicios_605_completos",
    "n_servicios_usados", "n_nbi", "con_nbi", "p605_3_servicio_domestico",
    "p605_4_servicio_comunitario", "p605_5_serenazgo",
    "p605_6_mantenimiento_edificio", "p605_7_recojo_basura", "p605_8_otro"
]

df_modelo = df_modelo.drop(columns=cols_drop_scrap)
df_enaho = df_enaho.drop(columns=cols_drop_enaho)

tabla_scraping = pd.DataFrame({
    "variable": df_modelo.columns,
    "tipo_dato": df_modelo.dtypes.astype(str).values,
    "observaciones": df_modelo.notna().sum().values,
    "missings": df_modelo.isna().sum().values
})

print(f"\n=== SCRAPING | Filas: {len(df_modelo)} | Variables: {df_modelo.shape[1]} ===")
print(tabla_scraping.to_string(index=False))

tabla_enaho = pd.DataFrame({
    "variable": df_enaho.columns,
    "tipo_dato": df_enaho.dtypes.astype(str).values,
    "observaciones": df_enaho.notna().sum().values,
    "missings": df_enaho.isna().sum().values
})

print(f"\n=== ENAHO | Filas: {len(df_enaho)} | Variables: {df_enaho.shape[1]} ===")
print(tabla_enaho.to_string(index=False))

####################################################################
## 6. MODIFICACIÓN DE VARIABLES EN SCRAPING Y ENAHO
####################################################################

# --- SCRAPING ---
df_modelo["casa_departamento"] = (
    df_modelo["tipo_inmueble"]
    .str.strip()
    .str.lower()
    .map({"casa": 0, "departamento": 1, "cuarto": 1})
    .astype(int)
)
df_modelo["estacionamientos"] = (df_modelo["estacionamientos"] > 0).astype(int)

# --- ENAHO ---
df_enaho["casa_departamento"] = (
    df_enaho["p101"]
    .map({1: 0, 3: 0, 4: 0, 2: 1})
    .astype(int)
)
df_enaho["p605_1_cochera"] = df_enaho["p605_1_cochera"].map({1: 1, 2: 0}).astype(int)
df_enaho["p605_2_guardiania"] = df_enaho["p605_2_guardiania"].map({1: 1, 2: 0}).astype(int)

# Verificación
print("\n=== VERIFICACIÓN SCRAPING ===")
print(pd.crosstab(df_modelo["tipo_inmueble"], df_modelo["casa_departamento"], margins=True))
print("\nestacionamientos:\n", df_modelo["estacionamientos"].value_counts().sort_index())

print("\n=== VERIFICACIÓN ENAHO ===")
print(pd.crosstab(df_enaho["p101"], df_enaho["casa_departamento"], margins=True))
print("\np605_1_cochera:\n", df_enaho["p605_1_cochera"].value_counts().sort_index())
print("\np605_2_guardiania:\n", df_enaho["p605_2_guardiania"].value_counts().sort_index())

####################################################################
## 7. PARTICIÓN DE LA BASE ENAHO (ALQUILER VS NO ALQUILER)
####################################################################

df_enaho_alquiler = (
    df_enaho[df_enaho["p105a"] == 1]
    .drop(columns=["p105a", "p106"])
    .reset_index(drop=True)
)

df_enaho_no_alquiler = (
    df_enaho[df_enaho["p105a"] != 1]
    .drop(columns=["p105a", "p105b"])
    .reset_index(drop=True)
)

print(f"\ndf_enaho_alquiler    -> Filas: {len(df_enaho_alquiler)} | Columnas: {df_enaho_alquiler.shape[1]} | Missings p105b: {df_enaho_alquiler['p105b'].isna().sum()}")
print(f"df_enaho_no_alquiler -> Filas: {len(df_enaho_no_alquiler)} | Columnas: {df_enaho_no_alquiler.shape[1]} | Missings p106: {df_enaho_no_alquiler['p106'].isna().sum()}")

####################################################################
## 8. POSTESTRATIFICACIÓN TIPO factor07 SOLO SCRAPING (REDATAM)
####################################################################

# 1. Preparar base de Scraping (eliminar tipo_inmueble y renombrar variables)
df_scraping_postestrat = (
    df_modelo
    .drop(columns=["tipo_inmueble"])
    .rename(columns={
        "precio_pen_pub": "alquiler_corriente",
        "estacionamientos": "estacionamiento",
        "attr_seguridad": "seguridad"
    })
    .copy()
)

# 2. Alinear llaves del marco censal REDATAM con las de Scraping
df_censo_10 = df_estratos_censo.copy()
df_censo_10["IND_ESTRATO_PREDOMINANTE_DISTRITO"] = df_censo_10["estrato_economico"].astype(int)
df_censo_10["casa_departamento"] = df_censo_10["tipo_vivienda"].map({
    "Casa": 0,
    "Departamento o habitación": 1
}).astype(int)

N_pob = int(df_censo_10["nro_viviendas"].sum())
n_total = len(df_scraping_postestrat)
df_censo_10["Wh"] = df_censo_10["nro_viviendas"] / N_pob

# 3. Cruzar Censo vs Scraping por IND_ESTRATO_PREDOMINANTE_DISTRITO y casa_departamento
df_muestra_10 = (
    df_scraping_postestrat
    .groupby(["IND_ESTRATO_PREDOMINANTE_DISTRITO", "casa_departamento"], as_index=False)
    .size()
    .rename(columns={"size": "n_h"})
)
df_muestra_10["wh"] = df_muestra_10["n_h"] / n_total

df_diag_scrap = pd.merge(
    df_censo_10[["IND_ESTRATO_PREDOMINANTE_DISTRITO", "casa_departamento", "nro_viviendas", "Wh"]],
    df_muestra_10,
    on=["IND_ESTRATO_PREDOMINANTE_DISTRITO", "casa_departamento"],
    how="left"
)
df_diag_scrap["peso_crudo"] = df_diag_scrap["Wh"] / df_diag_scrap["wh"]
df_diag_scrap["factor_crudo"] = df_diag_scrap["nro_viviendas"] / df_diag_scrap["n_h"]

# 4. Trimming iterativo (tope = 15.0) y escalado a nivel poblacional (tipo factor07)
def aplicar_trimming_iterativo(serie_pesos, tope=15.0, max_iter=200, tol=1e-9):
    w = serie_pesos.to_numpy(dtype=float)
    w = w / w.mean()
    if tope is None:
        return w, 0
    for i in range(max_iter):
        if w.max() <= tope + tol:
            break
        w = np.minimum(w, tope)
        w = w / w.mean()
    return w, i + 1

TOPE_TRIMMING = 15.0

df_scraping_postestrat = pd.merge(
    df_scraping_postestrat,
    df_diag_scrap[["IND_ESTRATO_PREDOMINANTE_DISTRITO", "casa_departamento", "peso_crudo"]],
    on=["IND_ESTRATO_PREDOMINANTE_DISTRITO", "casa_departamento"],
    how="left"
)

w_rel, n_iter = aplicar_trimming_iterativo(df_scraping_postestrat["peso_crudo"], tope=TOPE_TRIMMING)
df_scraping_postestrat["factor_postestrat"] = w_rel * (N_pob / n_total)
df_scraping_postestrat = df_scraping_postestrat.drop(columns=["peso_crudo"])

# 5. Verificación
f = df_scraping_postestrat["factor_postestrat"]
deff = (f ** 2).mean() / (f.mean() ** 2)
n_eff = len(f) / deff

print(f"\n=== VERIFICACIÓN SOLO SCRAPING (TOPE = {TOPE_TRIMMING}) ===")
print(f"Dimensiones: {df_scraping_postestrat.shape} | Nulos totales: {df_scraping_postestrat.isna().sum().sum()}")
print(f"Iteraciones: {n_iter} | Suma factor_postestrat: {f.sum():,.2f} (Meta REDATAM: {N_pob:,})")
print(f"Factor -> Min: {f.min():.2f} | Mediana: {f.median():.2f} | Media: {f.mean():.2f} | Max: {f.max():.2f}")
print(f"DEFF: {deff:.2f} | n_eff: {n_eff:.1f} de {n_total}")

res_celdas = (
    df_scraping_postestrat
    .groupby(["IND_ESTRATO_PREDOMINANTE_DISTRITO", "casa_departamento"], as_index=False)
    .agg(
        n_h=("factor_postestrat", "size"),
        factor_final=("factor_postestrat", "first"),
        pob_estimada=("factor_postestrat", "sum")
    )
)
res_celdas = pd.merge(
    df_diag_scrap[["IND_ESTRATO_PREDOMINANTE_DISTRITO", "casa_departamento", "nro_viviendas", "factor_crudo"]],
    res_celdas,
    on=["IND_ESTRATO_PREDOMINANTE_DISTRITO", "casa_departamento"]
)
print("\n=== FACTORES POR CELDA (ANTES VS DESPUÉS DEL TRIMMING) ===")
print(res_celdas.round(2).to_string(index=False))

####################################################################
## 9. UNIFICACIÓN SCRAPING + ENAHO ALQUILER Y AJUSTE ENAHO NO ALQUILER
####################################################################

cols_unificada = [
    "alquiler_corriente",
    "casa_departamento",
    "estacionamiento",
    "seguridad",
    "dormitorios",
    "pre_factor",
    "IND_ESTRATO",
    "IND_ACCESIBILIDAD",
    "IND_DELINCUENCIA",
    "IND_ESTRATO_PREDOMINANTE_DISTRITO"
]

# 1. Preparar Scraping y ENAHO alquiler con el mismo esquema
df_scrap_unif = (
    df_scraping_postestrat
    .rename(columns={"factor_postestrat": "pre_factor"})[cols_unificada]
    .copy()
)
df_scrap_unif["fuente"] = "SCRAPING"

df_enaho_alq_unif = (
    df_enaho_alquiler
    .rename(columns={
        "p105b": "alquiler_corriente",
        "p605_1_cochera": "estacionamiento",
        "p605_2_guardiania": "seguridad",
        "p104a": "dormitorios",
        "factor07": "pre_factor"
    })[cols_unificada]
    .copy()
)
df_enaho_alq_unif["fuente"] = "ENAHO"

# 2. Unificar ambas bases
df_scraping_enaho = pd.concat([df_scrap_unif, df_enaho_alq_unif], ignore_index=True)

# 3. Modificar df_enaho_no_alquiler (renombrar variables, eliminar p106, factor07 y p101)
cols_no_alquiler = [
    "alquiler_corriente",
    "casa_departamento",
    "estacionamiento",
    "seguridad",
    "dormitorios",
    "IND_ESTRATO",
    "IND_ACCESIBILIDAD",
    "IND_DELINCUENCIA",
    "IND_ESTRATO_PREDOMINANTE_DISTRITO"
]

df_enaho_no_alquiler = (
    df_enaho_no_alquiler
    .drop(columns=["factor07", "p101"])
    .rename(columns={
        "p106": "alquiler_corriente",
        "p605_1_cochera": "estacionamiento",
        "p605_2_guardiania": "seguridad",
        "p104a": "dormitorios"
    })[cols_no_alquiler]
    .copy()
)

# 4. Tablas resumen de variables, tipo de dato, observaciones y missings
tabla_unificada = pd.DataFrame({
    "variable": df_scraping_enaho.columns,
    "tipo_dato": df_scraping_enaho.dtypes.astype(str).values,
    "observaciones": df_scraping_enaho.notna().sum().values,
    "missings": df_scraping_enaho.isna().sum().values
})

tabla_no_alquiler = pd.DataFrame({
    "variable": df_enaho_no_alquiler.columns,
    "tipo_dato": df_enaho_no_alquiler.dtypes.astype(str).values,
    "observaciones": df_enaho_no_alquiler.notna().sum().values,
    "missings": df_enaho_no_alquiler.isna().sum().values
})

print(f"\n=== BASE UNIFICADA (ANTES DE FILTRAR MISSINGS) | Filas: {len(df_scraping_enaho)} | Variables: {df_scraping_enaho.shape[1]} ===")
print(tabla_unificada.to_string(index=False))

print(f"\n=== ENAHO NO ALQUILER (ANTES DE FILTRAR MISSINGS) | Filas: {len(df_enaho_no_alquiler)} | Variables: {df_enaho_no_alquiler.shape[1]} ===")
print(tabla_no_alquiler.to_string(index=False))

####################################################################
## 10. AJUSTE DUAL-FRAME COMPUESTO (SCRAPING + ENAHO ALQUILER)
####################################################################

# 1. Eliminar los 14 missings de alquiler_corriente (p105b) antes de calcular n_h
df_scraping_enaho = (
    df_scraping_enaho
    .dropna(subset=["alquiler_corriente"])
    .reset_index(drop=True)
)

llaves = ["IND_ESTRATO_PREDOMINANTE_DISTRITO", "casa_departamento"]

# 2. Calcular tamaños muestrales (n_h) y suma de pre_factor por celda y fuente
stats_hf = (
    df_scraping_enaho
    .groupby(llaves + ["fuente"], as_index=False)
    .agg(
        n_hf=("pre_factor", "size"),
        sum_pre_hf=("pre_factor", "sum")
    )
)

# Pivot para obtener theta_h = n_enaho / (n_enaho + n_scrap) explícitamente por celda
tabla_theta = (
    stats_hf.pivot(index=llaves, columns="fuente", values="n_hf")
    .fillna(0)
    .reset_index()
    .rename(columns={"ENAHO": "n_enaho", "SCRAPING": "n_scrap"})
)
tabla_theta["n_enaho"] = tabla_theta["n_enaho"].astype(int)
tabla_theta["n_scrap"] = tabla_theta["n_scrap"].astype(int)
tabla_theta["theta_h"] = tabla_theta["n_enaho"] / (tabla_theta["n_enaho"] + tabla_theta["n_scrap"])

# Unir con el marco censal REDATAM (N_h)
tabla_theta = pd.merge(
    df_censo_10[llaves + ["nro_viviendas"]].rename(columns={"nro_viviendas": "N_h"}),
    tabla_theta,
    on=llaves,
    how="left"
)

# 3. Calibrar cada fuente a N_h dentro de cada celda y aplicar el peso compuesto dual-frame
df_scraping_enaho = df_scraping_enaho.merge(stats_hf, on=llaves + ["fuente"], how="left")
df_scraping_enaho = df_scraping_enaho.merge(tabla_theta[llaves + ["N_h", "theta_h"]], on=llaves, how="left")

df_scraping_enaho["factor_cal_fuente"] = (
    df_scraping_enaho["pre_factor"] * (df_scraping_enaho["N_h"] / df_scraping_enaho["sum_pre_hf"])
)

df_scraping_enaho["factor_postestrat"] = np.where(
    df_scraping_enaho["fuente"] == "ENAHO",
    df_scraping_enaho["theta_h"] * df_scraping_enaho["factor_cal_fuente"],
    (1.0 - df_scraping_enaho["theta_h"]) * df_scraping_enaho["factor_cal_fuente"]
)

# 4. Verificación por celda y métricas globales
f = df_scraping_enaho["factor_postestrat"]
w_rel = f / f.mean()
deff = (f ** 2).mean() / (f.mean() ** 2)
n_eff = len(f) / deff

print("\n=== VERIFICACIÓN DUAL-FRAME COMPUESTO (SCRAPING + ENAHO) ===")
print(f"Filas válidas: {len(df_scraping_enaho):,} (Scraping: {(df_scraping_enaho['fuente']=='SCRAPING').sum():,} | ENAHO: {(df_scraping_enaho['fuente']=='ENAHO').sum():,})")
print(f"Suma factor_postestrat: {f.sum():,.2f} (Meta REDATAM: {N_pob:,})")
print(f"Factor -> Min: {f.min():.2f} | Mediana: {f.median():.2f} | Media: {f.mean():.2f} | Max: {f.max():.2f}")
print(f"Peso relativo (media=1) -> Min: {w_rel.min():.3f} | Max: {w_rel.max():.3f}")
print(f"DEFF (Kish): {deff:.2f} | n_eff: {n_eff:.1f} de {len(df_scraping_enaho):,}")
print(f"Participación poblacional -> ENAHO: {df_scraping_enaho.loc[df_scraping_enaho['fuente']=='ENAHO', 'factor_postestrat'].sum()/N_pob*100:.2f}% | SCRAPING: {df_scraping_enaho.loc[df_scraping_enaho['fuente']=='SCRAPING', 'factor_postestrat'].sum()/N_pob*100:.2f}%")

res_celdas_df = (
    df_scraping_enaho
    .groupby(llaves, as_index=False)
    .agg(
        N_h=("N_h", "first"),
        n_enaho=("fuente", lambda s: (s == "ENAHO").sum()),
        n_scrap=("fuente", lambda s: (s == "SCRAPING").sum()),
        theta_h=("theta_h", "first"),
        f_enaho_med=("factor_postestrat", lambda s: s[df_scraping_enaho.loc[s.index, "fuente"] == "ENAHO"].median()),
        f_scrap=("factor_postestrat", lambda s: s[df_scraping_enaho.loc[s.index, "fuente"] == "SCRAPING"].iloc[0]),
        pob_total=("factor_postestrat", "sum")
    )
)
print("\n=== FACTORES COMPUESTOS POR CELDA ===")
print(res_celdas_df.round(3).to_string(index=False))

# 5. Limpiar columnas auxiliares (se conserva factor_postestrat y se elimina pre_factor)
cols_salida = [
    "alquiler_corriente",
    "casa_departamento",
    "estacionamiento",
    "seguridad",
    "dormitorios",
    "IND_ESTRATO",
    "IND_ACCESIBILIDAD",
    "IND_DELINCUENCIA",
    "IND_ESTRATO_PREDOMINANTE_DISTRITO",
    "fuente",
    "factor_postestrat"
]
df_scraping_enaho = df_scraping_enaho[cols_salida].copy()

####################################################################
## 11. ELIMINACIÓN DE MISSINGS EN ENAHO NO ALQUILER
####################################################################

n_antes = len(df_enaho_no_alquiler)
df_enaho_no_alquiler = df_enaho_no_alquiler.dropna().reset_index(drop=True)
n_despues = len(df_enaho_no_alquiler)

print("\n=== VERIFICACIÓN ENAHO NO ALQUILER (SIN MISSINGS) ===")
print(f"Filas antes: {n_antes:,} | Eliminadas: {n_antes - n_despues:,} | Filas finales: {n_despues:,}")
print(f"Dimensiones finales: {df_enaho_no_alquiler.shape} | Missings totales: {df_enaho_no_alquiler.isna().sum().sum()}")

####################################################################
## 12. DEFLACTACIÓN A PRECIOS CONSTANTES (BASE DIC. 2021 = 100)
##     Y EXPORTACIÓN ÚNICA DE LAS 3 BASES FINALES
####################################################################

# IPC oficial INEI - Lima Metropolitana, clase 04.1.1 Alquileres de vivienda (Base Dic. 2021 = 100)
IPC_ALQ_2025 = 102.71  # Promedio 2025 (aplicado a ENAHO)
IPC_ALQ_2026 = 103.03  # 2026 (aplicado a SCRAPING)

# (A) Solo Scraping -> IPC 2026
df_scraping_postestrat["alquiler_constante"] = (
    df_scraping_postestrat["alquiler_corriente"] / (IPC_ALQ_2026 / 100.0)
).round(2)

# (B) Unificada Scraping + ENAHO Alquiler -> según fuente
ipc_fila = np.where(df_scraping_enaho["fuente"] == "SCRAPING", IPC_ALQ_2026, IPC_ALQ_2025)
df_scraping_enaho["alquiler_constante"] = (
    df_scraping_enaho["alquiler_corriente"] / (ipc_fila / 100.0)
).round(2)

# (C) ENAHO No Alquiler -> IPC 2025
df_enaho_no_alquiler["alquiler_constante"] = (
    df_enaho_no_alquiler["alquiler_corriente"] / (IPC_ALQ_2025 / 100.0)
).round(2)

# Exportar los 3 archivos definitivos (ya con alquiler_constante incluida)
df_scraping_postestrat.to_csv(ruta_salida_scrap, index=False, encoding="utf-8-sig")
df_scraping_enaho.to_csv(ruta_salida_unif, index=False, encoding="utf-8-sig")
df_enaho_no_alquiler.to_csv(ruta_salida_no_alq, index=False, encoding="utf-8-sig")

# Verificación final de los 3 archivos guardados
resumen_deflactacion = pd.DataFrame([
    {
        "base": ruta_salida_scrap.name,
        "filas": len(df_scraping_postestrat),
        "columnas": df_scraping_postestrat.shape[1],
        "missings_totales": int(df_scraping_postestrat.isna().sum().sum()),
        "media_corriente": round(df_scraping_postestrat["alquiler_corriente"].mean(), 2),
        "media_constante": round(df_scraping_postestrat["alquiler_constante"].mean(), 2),
        "mediana_corriente": round(df_scraping_postestrat["alquiler_corriente"].median(), 2),
        "mediana_constante": round(df_scraping_postestrat["alquiler_constante"].median(), 2),
    },
    {
        "base": ruta_salida_unif.name,
        "filas": len(df_scraping_enaho),
        "columnas": df_scraping_enaho.shape[1],
        "missings_totales": int(df_scraping_enaho.isna().sum().sum()),
        "media_corriente": round(df_scraping_enaho["alquiler_corriente"].mean(), 2),
        "media_constante": round(df_scraping_enaho["alquiler_constante"].mean(), 2),
        "mediana_corriente": round(df_scraping_enaho["alquiler_corriente"].median(), 2),
        "mediana_constante": round(df_scraping_enaho["alquiler_constante"].median(), 2),
    },
    {
        "base": ruta_salida_no_alq.name,
        "filas": len(df_enaho_no_alquiler),
        "columnas": df_enaho_no_alquiler.shape[1],
        "missings_totales": int(df_enaho_no_alquiler.isna().sum().sum()),
        "media_corriente": round(df_enaho_no_alquiler["alquiler_corriente"].mean(), 2),
        "media_constante": round(df_enaho_no_alquiler["alquiler_constante"].mean(), 2),
        "mediana_corriente": round(df_enaho_no_alquiler["alquiler_corriente"].median(), 2),
        "mediana_constante": round(df_enaho_no_alquiler["alquiler_constante"].median(), 2),
    }
])

print("\n=== VERIFICACIÓN FINAL: ALQUILER CORRIENTE VS CONSTANTE (BASE DIC. 2021 = 100) ===")
print(resumen_deflactacion.to_string(index=False))
# <--- 4. CONFIRMACIÓN DE CARPETA_SALIDA --->
print(f"\nArchivos guardados correctamente en:\n{CARPETA_SALIDA}")