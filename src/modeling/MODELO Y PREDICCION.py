from pathlib import Path
import os
os.environ["TF_ENABLE_ONEDNN_OPTS"] = "0"

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.linear_model import LinearRegression, LassoCV
from sklearn.preprocessing import StandardScaler
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score

import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Dense, Dropout, Input
from tensorflow.keras.optimizers import Adam
from tensorflow.keras.callbacks import ModelCheckpoint, EarlyStopping, ReduceLROnPlateau

####################################################################
## 0. RUTAS DE ENTRADA/SALIDA, CARGA DE DATOS Y FILTRO DE OUTLIERS
####################################################################

RANDOM_STATE = 42
np.random.seed(RANDOM_STATE)
tf.keras.utils.set_random_seed(RANDOM_STATE)

# <--- 1. MODIFICA AQUÍ TUS RUTAS DE ENTRADA Y SALIDA --->
CARPETA_ENTRADA = Path(r"D:/PEU INEI CD/PROYECTO INTEGRADOR/MODELO/3.SESGO")
CARPETA_SALIDA  = Path(r"D:/PEU INEI CD/PROYECTO INTEGRADOR/MODELO/4. MODELO")

df_scraping          = pd.read_csv(CARPETA_ENTRADA / "01_BASE_MODELO_POSTESTRAT_SCRAPING.csv")
df_scraping_enaho    = pd.read_csv(CARPETA_ENTRADA / "01_BASE_MODELO_POSTESTRAT_SCRAPING_ENAHO.csv")
df_enaho_no_alquiler = pd.read_csv(CARPETA_ENTRADA / "01_BASE_MODELO_ENAHO_NO_ALQUILER.csv")

# Depuración de outliers en memoria (±3 desviaciones estándar en escala logarítmica, Embaye et al., 2021)
def filtrar_outliers_log(df, nombre, n_std=3.0):
    log_y = np.log(df["alquiler_constante"].to_numpy(dtype=float))
    media, desv = log_y.mean(), log_y.std()
    lim_inf, lim_sup = media - n_std * desv, media + n_std * desv
    mask = (log_y >= lim_inf) & (log_y <= lim_sup)
    df_limpio = df.loc[mask].reset_index(drop=True)
    eliminados = len(df) - len(df_limpio)
    print(f"[Outliers ±{n_std} SD en ln(Y) | {nombre}] Eliminados: {eliminados} | Filas finales: {len(df_limpio):,}")
    return df_limpio

df_scraping       = filtrar_outliers_log(df_scraping, "Solo_Scraping", n_std=3.0)
df_scraping_enaho = filtrar_outliers_log(df_scraping_enaho, "Scraping_ENAHO", n_std=3.0)

resultados = []  # Acumula las métricas de los 8 modelos para las tablas/gráficos finales

####################################################################
## 1. FUNCIONES COMUNES (PARTICIÓN 70/15/15 Y EVALUACIÓN PONDERADA)
####################################################################

def particionar(df, cols_excluir, cols_estrato):
    X = df.drop(columns=cols_excluir)
    y_soles = df["alquiler_constante"].to_numpy(dtype=float)
    y_log = np.log(y_soles)
    w = df["factor_postestrat"].to_numpy(dtype=float)
    estrato = df[cols_estrato].astype(str).agg("_".join, axis=1)

    idx = np.arange(len(df))
    idx_tr, idx_tmp = train_test_split(idx, test_size=0.30, random_state=RANDOM_STATE, stratify=estrato)
    idx_va, idx_te  = train_test_split(idx_tmp, test_size=0.50, random_state=RANDOM_STATE, stratify=estrato.iloc[idx_tmp])

    return {
        "X_train": X.iloc[idx_tr], "X_val": X.iloc[idx_va], "X_test": X.iloc[idx_te],
        "y_train": y_log[idx_tr],  "y_val": y_log[idx_va],  "y_test": y_log[idx_te],
        "y_soles_train": y_soles[idx_tr], "y_soles_val": y_soles[idx_va], "y_soles_test": y_soles[idx_te],
        "w_train": w[idx_tr],      "w_val": w[idx_va],      "w_test": w[idx_te],
    }

def evaluar(bbdd, modelo, d, p_tr, p_va, p_te, mse_base=None):
    # Retransformación de Duan calculada únicamente en Train
    smearing = float(np.average(np.exp(d["y_train"] - p_tr), weights=d["w_train"]))
    mse_dict = {}

    print(f"\n--- {modelo} ({bbdd}) | Smearing Duan: {smearing:.4f} ---")
    for split, y_r, y_p, y_s, w in [
        ("Train",      d["y_train"], p_tr, d["y_soles_train"], d["w_train"]),
        ("Validation", d["y_val"],   p_va, d["y_soles_val"],   d["w_val"]),
        ("Test",       d["y_test"],  p_te, d["y_soles_test"],  d["w_test"]),
    ]:
        mse = float(mean_squared_error(y_r, y_p, sample_weight=w))
        r2  = float(r2_score(y_r, y_p, sample_weight=w))
        mae = float(mean_absolute_error(y_s, np.exp(y_p) * smearing, sample_weight=w))
        mse_rel = mse / mse_base[split] if mse_base else 1.0
        mse_dict[split] = mse

        resultados.append({
            "BBDD": bbdd, "Modelo": modelo, "Split": split,
            "MSE_log_w": mse, "MSE_rel": mse_rel, "R2_w": r2, "MAE_soles_w": mae
        })
        print(f"{split:<10} -> MSE: {mse:.4f} (rel: {mse_rel:.3f}) | R2: {r2:.4f} | MAE: S/ {mae:,.2f}")

    return mse_dict, smearing

def get_model(hidden_layers, input_dim, dropout=0.25):
    model = Sequential(name="MLP_Alquiler")
    model.add(Input(shape=(input_dim,)))
    for units in hidden_layers:
        model.add(Dense(units, activation="relu"))
        if dropout > 0:
            model.add(Dropout(dropout))
    model.add(Dense(1))
    return model

####################################################################
## 2. PARTICIÓN BBDD 1 (SOLO SCRAPING)
####################################################################

d_scrap = particionar(
    df_scraping,
    cols_excluir=["alquiler_corriente", "alquiler_constante", "factor_postestrat", "IND_ESTRATO_PREDOMINANTE_DISTRITO"],
    cols_estrato=["casa_departamento"]
)

####################################################################
## 3. MODELO 1: REGRESIÓN HEDÓNICA (WLS) — SOLO SCRAPING
####################################################################

hed_scrap = LinearRegression()
hed_scrap.fit(d_scrap["X_train"], d_scrap["y_train"], sample_weight=d_scrap["w_train"])

pred_hed_scrap_tr = hed_scrap.predict(d_scrap["X_train"])
pred_hed_scrap_va = hed_scrap.predict(d_scrap["X_val"])
pred_hed_scrap_te = hed_scrap.predict(d_scrap["X_test"])

mse_base_scrap, smearing_hed_scrap = evaluar(
    "Solo_Scraping", "01_Hedonico_WLS", d_scrap,
    pred_hed_scrap_tr, pred_hed_scrap_va, pred_hed_scrap_te
)

####################################################################
## 4. MODELO 2: LASSO (10-FOLD CV) — SOLO SCRAPING
####################################################################

scaler_scrap = StandardScaler()
X_scrap_tr_s = scaler_scrap.fit_transform(d_scrap["X_train"])
X_scrap_va_s = scaler_scrap.transform(d_scrap["X_val"])
X_scrap_te_s = scaler_scrap.transform(d_scrap["X_test"])

lasso_scrap = LassoCV(cv=10, random_state=RANDOM_STATE, max_iter=10000)
lasso_scrap.fit(X_scrap_tr_s, d_scrap["y_train"], sample_weight=d_scrap["w_train"])

n_activas = int(np.sum(lasso_scrap.coef_ != 0))
print(f"\n[LASSO Scraping] alpha óptimo: {lasso_scrap.alpha_:.6f} | Variables retenidas: {n_activas}/{X_scrap_tr_s.shape[1]}")

pred_lasso_scrap_tr = lasso_scrap.predict(X_scrap_tr_s)
pred_lasso_scrap_va = lasso_scrap.predict(X_scrap_va_s)
pred_lasso_scrap_te = lasso_scrap.predict(X_scrap_te_s)

_, smearing_lasso_scrap = evaluar(
    "Solo_Scraping", "02_LASSO_CV", d_scrap,
    pred_lasso_scrap_tr, pred_lasso_scrap_va, pred_lasso_scrap_te,
    mse_base=mse_base_scrap
)

####################################################################
## 5. MODELO 3: RANDOM FOREST — SOLO SCRAPING
####################################################################

grid_rf = [
    {"max_depth": 10, "min_samples_leaf": 8,  "max_features": "sqrt"},
    {"max_depth": 12, "min_samples_leaf": 6,  "max_features": "sqrt"},
    {"max_depth": 14, "min_samples_leaf": 8,  "max_features": "sqrt"},
    {"max_depth": 14, "min_samples_leaf": 12, "max_features": 0.33},
    {"max_depth": 16, "min_samples_leaf": 10, "max_features": "sqrt"},
]

mejor_mse_va = np.inf
rf_scrap, mejores_params_rf_scrap = None, None

for params in grid_rf:
    rf_tmp = RandomForestRegressor(
        n_estimators=500, random_state=RANDOM_STATE, n_jobs=-1, **params
    )
    rf_tmp.fit(d_scrap["X_train"], d_scrap["y_train"], sample_weight=d_scrap["w_train"])
    mse_va = mean_squared_error(
        d_scrap["y_val"], rf_tmp.predict(d_scrap["X_val"]), sample_weight=d_scrap["w_val"]
    )
    if mse_va < mejor_mse_va:
        mejor_mse_va = mse_va
        rf_scrap = rf_tmp
        mejores_params_rf_scrap = params

print(f"\n[RF Scraping] Mejores hiperparámetros (Val): {mejores_params_rf_scrap}")

pred_rf_scrap_tr = rf_scrap.predict(d_scrap["X_train"])
pred_rf_scrap_va = rf_scrap.predict(d_scrap["X_val"])
pred_rf_scrap_te = rf_scrap.predict(d_scrap["X_test"])

_, smearing_rf_scrap = evaluar(
    "Solo_Scraping", "03_Random_Forest", d_scrap,
    pred_rf_scrap_tr, pred_rf_scrap_va, pred_rf_scrap_te,
    mse_base=mse_base_scrap
)

####################################################################
## 6. MODELO 4: RED NEURONAL (MLP - KERAS) — SOLO SCRAPING
####################################################################

tf.keras.utils.set_random_seed(RANDOM_STATE)

w_scrap_tr_norm = d_scrap["w_train"] / d_scrap["w_train"].mean()
w_scrap_va_norm = d_scrap["w_val"]   / d_scrap["w_val"].mean()

mlp_scrap = get_model(hidden_layers=[128, 64, 32], input_dim=X_scrap_tr_s.shape[1], dropout=0.25)
mlp_scrap.compile(optimizer=Adam(learning_rate=0.001), loss="mean_squared_error")

# <--- 2. SALIDA DE PESOS MLP SCRAPING EN CARPETA_SALIDA --->
ruta_pesos_mlp_scrap = str(CARPETA_SALIDA / "mlp_scraping.weights.h5")
callbacks_scrap = [
    ModelCheckpoint(
        filepath=ruta_pesos_mlp_scrap,
        mode="min",
        save_best_only=True,
        save_weights_only=True,
        monitor="val_loss",
        verbose=0
    ),
    ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=8,
        min_lr=1e-5,
        verbose=0
    ),
    EarlyStopping(
        patience=20,
        mode="min",
        restore_best_weights=True,
        monitor="val_loss",
        verbose=0
    )
]

history_mlp_scrap = mlp_scrap.fit(
    X_scrap_tr_s, d_scrap["y_train"],
    sample_weight=w_scrap_tr_norm,
    validation_data=(X_scrap_va_s, d_scrap["y_val"], w_scrap_va_norm),
    epochs=200,
    batch_size=64,
    callbacks=callbacks_scrap,
    verbose=0
)

print(f"\n[MLP Scraping] Épocas ejecutadas: {len(history_mlp_scrap.history['loss'])} | Mejor val_loss: {min(history_mlp_scrap.history['val_loss']):.4f}")

pred_mlp_scrap_tr = mlp_scrap.predict(X_scrap_tr_s, verbose=0).ravel()
pred_mlp_scrap_va = mlp_scrap.predict(X_scrap_va_s, verbose=0).ravel()
pred_mlp_scrap_te = mlp_scrap.predict(X_scrap_te_s, verbose=0).ravel()

_, smearing_mlp_scrap = evaluar(
    "Solo_Scraping", "04_Red_Neuronal_MLP", d_scrap,
    pred_mlp_scrap_tr, pred_mlp_scrap_va, pred_mlp_scrap_te,
    mse_base=mse_base_scrap
)

####################################################################
## 7. PARTICIÓN BBDD 2 (SCRAPING + ENAHO ALQUILER)
####################################################################

d_se = particionar(
    df_scraping_enaho,
    cols_excluir=["alquiler_corriente", "alquiler_constante", "factor_postestrat", "fuente", "IND_ESTRATO_PREDOMINANTE_DISTRITO"],
    cols_estrato=["casa_departamento", "fuente"]
)

####################################################################
## 8. MODELO 5: REGRESIÓN HEDÓNICA (WLS) — SCRAPING + ENAHO
####################################################################

hed_se = LinearRegression()
hed_se.fit(d_se["X_train"], d_se["y_train"], sample_weight=d_se["w_train"])

pred_hed_se_tr = hed_se.predict(d_se["X_train"])
pred_hed_se_va = hed_se.predict(d_se["X_val"])
pred_hed_se_te = hed_se.predict(d_se["X_test"])

mse_base_se, smearing_hed_se = evaluar(
    "Scraping_ENAHO", "05_Hedonico_WLS", d_se,
    pred_hed_se_tr, pred_hed_se_va, pred_hed_se_te
)

####################################################################
## 9. MODELO 6: LASSO (10-FOLD CV) — SCRAPING + ENAHO
####################################################################

scaler_se = StandardScaler()
X_se_tr_s = scaler_se.fit_transform(d_se["X_train"])
X_se_va_s = scaler_se.transform(d_se["X_val"])
X_se_te_s = scaler_se.transform(d_se["X_test"])

lasso_se = LassoCV(cv=10, random_state=RANDOM_STATE, max_iter=10000)
lasso_se.fit(X_se_tr_s, d_se["y_train"], sample_weight=d_se["w_train"])

n_activas_se = int(np.sum(lasso_se.coef_ != 0))
print(f"\n[LASSO Scraping+ENAHO] alpha óptimo: {lasso_se.alpha_:.6f} | Variables retenidas: {n_activas_se}/{X_se_tr_s.shape[1]}")

pred_lasso_se_tr = lasso_se.predict(X_se_tr_s)
pred_lasso_se_va = lasso_se.predict(X_se_va_s)
pred_lasso_se_te = lasso_se.predict(X_se_te_s)

_, smearing_lasso_se = evaluar(
    "Scraping_ENAHO", "06_LASSO_CV", d_se,
    pred_lasso_se_tr, pred_lasso_se_va, pred_lasso_se_te,
    mse_base=mse_base_se
)

####################################################################
## 10. MODELO 7: RANDOM FOREST — SCRAPING + ENAHO
####################################################################

mejor_mse_va_se = np.inf
rf_se, mejores_params_rf_se = None, None

for params in grid_rf:
    rf_tmp = RandomForestRegressor(
        n_estimators=500, random_state=RANDOM_STATE, n_jobs=-1, **params
    )
    rf_tmp.fit(d_se["X_train"], d_se["y_train"], sample_weight=d_se["w_train"])
    mse_va = mean_squared_error(
        d_se["y_val"], rf_tmp.predict(d_se["X_val"]), sample_weight=d_se["w_val"]
    )
    if mse_va < mejor_mse_va_se:
        mejor_mse_va_se = mse_va
        rf_se = rf_tmp
        mejores_params_rf_se = params

print(f"\n[RF Scraping+ENAHO] Mejores hiperparámetros (Val): {mejores_params_rf_se}")

pred_rf_se_tr = rf_se.predict(d_se["X_train"])
pred_rf_se_va = rf_se.predict(d_se["X_val"])
pred_rf_se_te = rf_se.predict(d_se["X_test"])

_, smearing_rf_se = evaluar(
    "Scraping_ENAHO", "07_Random_Forest", d_se,
    pred_rf_se_tr, pred_rf_se_va, pred_rf_se_te,
    mse_base=mse_base_se
)

####################################################################
## 11. MODELO 8: RED NEURONAL (MLP - KERAS) — SCRAPING + ENAHO
####################################################################

tf.keras.utils.set_random_seed(RANDOM_STATE)

w_se_tr_norm = d_se["w_train"] / d_se["w_train"].mean()
w_se_va_norm = d_se["w_val"]   / d_se["w_val"].mean()

mlp_se = get_model(hidden_layers=[64, 32], input_dim=X_se_tr_s.shape[1], dropout=0.20)
mlp_se.compile(optimizer=Adam(learning_rate=0.001), loss="mean_squared_error")

# <--- 3. SALIDA DE PESOS MLP SCRAPING+ENAHO EN CARPETA_SALIDA --->
ruta_pesos_mlp_se = str(CARPETA_SALIDA / "mlp_scraping_enaho.weights.h5")
callbacks_se = [
    ModelCheckpoint(
        filepath=ruta_pesos_mlp_se,
        mode="min",
        save_best_only=True,
        save_weights_only=True,
        monitor="val_loss",
        verbose=0
    ),
    ReduceLROnPlateau(
        monitor="val_loss",
        factor=0.5,
        patience=8,
        min_lr=1e-5,
        verbose=0
    ),
    EarlyStopping(
        patience=20,
        mode="min",
        restore_best_weights=True,
        monitor="val_loss",
        verbose=0
    )
]

history_mlp_se = mlp_se.fit(
    X_se_tr_s, d_se["y_train"],
    sample_weight=w_se_tr_norm,
    validation_data=(X_se_va_s, d_se["y_val"], w_se_va_norm),
    epochs=200,
    batch_size=64,
    callbacks=callbacks_se,
    verbose=0
)

print(f"\n[MLP Scraping+ENAHO] Épocas ejecutadas: {len(history_mlp_se.history['loss'])} | Mejor val_loss: {min(history_mlp_se.history['val_loss']):.4f}")

pred_mlp_se_tr = mlp_se.predict(X_se_tr_s, verbose=0).ravel()
pred_mlp_se_va = mlp_se.predict(X_se_va_s, verbose=0).ravel()
pred_mlp_se_te = mlp_se.predict(X_se_te_s, verbose=0).ravel()

_, smearing_mlp_se = evaluar(
    "Scraping_ENAHO", "08_Red_Neuronal_MLP", d_se,
    pred_mlp_se_tr, pred_mlp_se_va, pred_mlp_se_te,
    mse_base=mse_base_se
)

####################################################################
## 12. TABLA COMPARATIVA OFICIAL DE LOS 8 MODELOS (TRAIN / VAL / TEST)
####################################################################

import matplotlib.pyplot as plt

df_resultados = pd.DataFrame(resultados)

df_resultados_red = df_resultados.copy()
df_resultados_red["MSE_log_w"]   = df_resultados_red["MSE_log_w"].round(4)
df_resultados_red["MSE_rel"]     = df_resultados_red["MSE_rel"].round(3)
df_resultados_red["R2_w"]        = df_resultados_red["R2_w"].round(4)
df_resultados_red["MAE_soles_w"] = df_resultados_red["MAE_soles_w"].round(2)

print("\n=== TABLA COMPARATIVA COMPLETA (8 MODELOS — TRAIN / VALIDATION / TEST) ===")
print(df_resultados_red.to_string(index=False))

df_test_resumen = (
    df_resultados_red[df_resultados_red["Split"] == "Test"]
    .sort_values(["BBDD", "MSE_log_w"])
    .reset_index(drop=True)
)

print("\n=== TABLA COMPARATIVA OFICIAL OUT-OF-SAMPLE (TEST) ===")
print(df_test_resumen.to_string(index=False))

# <--- 4. EXPORTACIÓN DIRECTA DE TABLAS A CARPETA_SALIDA (SIN CREAR SUBCARPETAS) --->
df_resultados_red.to_csv(CARPETA_SALIDA / "tabla_comparativa_8_modelos_completa.csv", index=False, encoding="utf-8-sig")
df_test_resumen.to_csv(CARPETA_SALIDA / "tabla_comparativa_8_modelos_test.csv", index=False, encoding="utf-8-sig")

with pd.ExcelWriter(CARPETA_SALIDA / "tabla_comparativa_8_modelos.xlsx") as writer:
    df_test_resumen.to_excel(writer, sheet_name="Resumen_Test", index=False)
    df_resultados_red.to_excel(writer, sheet_name="Completa_Train_Val_Test", index=False)

####################################################################
## 13. GRÁFICOS FINALES DE DIAGNÓSTICO Y COMPARACIÓN (8 MODELOS)
####################################################################

orden_modelos = [
    "01_Hedonico_WLS", "02_LASSO_CV", "03_Random_Forest", "04_Red_Neuronal_MLP",
    "05_Hedonico_WLS", "06_LASSO_CV", "07_Random_Forest", "08_Red_Neuronal_MLP"
]
etiquetas = [
    "Hedónico\n(Scrap)", "LASSO\n(Scrap)", "RF\n(Scrap)", "MLP\n(Scrap)",
    "Hedónico\n(Scrap+ENAHO)", "LASSO\n(Scrap+ENAHO)", "RF\n(Scrap+ENAHO)", "MLP\n(Scrap+ENAHO)"
]
colores = ["#1f77b4"] * 4 + ["#ff7f0e"] * 4

df_plot = (
    df_resultados[df_resultados["Split"] == "Test"]
    .set_index("Modelo")
    .loc[orden_modelos]
    .reset_index()
)

# <--- 5. EXPORTACIÓN DIRECTA DE LOS 4 GRÁFICOS A CARPETA_SALIDA --->
# GRÁFICO 1: Comparación en Test de MSE Relativo, R2 Ponderado y MAE en Soles
fig, axes = plt.subplots(1, 3, figsize=(18, 5), dpi=130)

bars1 = axes[0].bar(etiquetas, df_plot["MSE_rel"], color=colores, alpha=0.88)
axes[0].axhline(1.0, color="red", linestyle="--", linewidth=1.2, label="Base Hedónico (1.00)")
axes[0].set_title("MSE Relativo al Hedónico en Test\n(menor es mejor)")
axes[0].set_ylabel("MSE_modelo / MSE_Hedónico")
axes[0].set_ylim(0, df_plot["MSE_rel"].max() * 1.15)
axes[0].tick_params(axis="x", rotation=35, labelsize=8)
axes[0].grid(axis="y", alpha=0.3)
axes[0].legend()
for b in bars1:
    axes[0].text(b.get_x() + b.get_width() / 2, b.get_height() + 0.02, f"{b.get_height():.3f}", ha="center", va="bottom", fontsize=8)

bars2 = axes[1].bar(etiquetas, df_plot["R2_w"], color=colores, alpha=0.88)
axes[1].set_title("R² Ponderado en Test\n(mayor es mejor)")
axes[1].set_ylabel("R² ponderado (escala log)")
axes[1].set_ylim(0, 1.0)
axes[1].tick_params(axis="x", rotation=35, labelsize=8)
axes[1].grid(axis="y", alpha=0.3)
for b in bars2:
    axes[1].text(b.get_x() + b.get_width() / 2, b.get_height() + 0.02, f"{b.get_height():.3f}", ha="center", va="bottom", fontsize=8)

bars3 = axes[2].bar(etiquetas, df_plot["MAE_soles_w"], color=colores, alpha=0.88)
axes[2].set_title("MAE Ponderado en Test (S/ Const. 2021)\n(menor es mejor)")
axes[2].set_ylabel("MAE (Soles constantes)")
axes[2].set_ylim(0, df_plot["MAE_soles_w"].max() * 1.15)
axes[2].tick_params(axis="x", rotation=35, labelsize=8)
axes[2].grid(axis="y", alpha=0.3)
for b in bars3:
    axes[2].text(b.get_x() + b.get_width() / 2, b.get_height() + 25, f"S/ {b.get_height():,.0f}", ha="center", va="bottom", fontsize=7.5)

plt.tight_layout()
plt.savefig(CARPETA_SALIDA / "01_comparacion_mse_r2_mae_test.png", dpi=150)
plt.show()

# GRÁFICO 2: Curvas de pérdida (Train vs Validation) de ambos MLP
fig, axes = plt.subplots(1, 2, figsize=(13, 4.5), dpi=130)
for ax, hist, titulo in [
    (axes[0], history_mlp_scrap, "MLP Solo Scraping (28 variables)"),
    (axes[1], history_mlp_se,    "MLP Scraping + ENAHO (7 variables)"),
]:
    ax.plot(hist.history["loss"], label="Entrenamiento (Train)")
    ax.plot(hist.history["val_loss"], label="Validación (Val)")
    ax.set_title(f"Evolución de la Pérdida (MSE ponderado)\n{titulo}")
    ax.set_xlabel("# Época")
    ax.set_ylabel("Loss (MSE)")
    ax.legend()
    ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(CARPETA_SALIDA / "02_curvas_perdida_mlp.png", dpi=150)
plt.show()

# GRÁFICO 3: Importancia relativa de variables en Random Forest (ambas BBDD)
imp_scrap = (
    pd.Series(rf_scrap.feature_importances_, index=d_scrap["X_train"].columns)
    .sort_values(ascending=True)
    .tail(15)
)
imp_se = (
    pd.Series(rf_se.feature_importances_, index=d_se["X_train"].columns)
    .sort_values(ascending=True)
)

fig, axes = plt.subplots(1, 2, figsize=(14, 5.5), dpi=130)
imp_scrap.plot(kind="barh", ax=axes[0], color="#1f77b4", alpha=0.88)
axes[0].set_title("Random Forest — Top 15 Variables (Solo Scraping)")
axes[0].set_xlabel("Importancia relativa")
axes[0].grid(axis="x", alpha=0.3)

imp_se.plot(kind="barh", ax=axes[1], color="#ff7f0e", alpha=0.88)
axes[1].set_title("Random Forest — Importancia de Variables (Scraping + ENAHO)")
axes[1].set_xlabel("Importancia relativa")
axes[1].grid(axis="x", alpha=0.3)

plt.tight_layout()
plt.savefig(CARPETA_SALIDA / "03_importancia_variables_rf.png", dpi=150)
plt.show()

# GRÁFICO 4: Valores Reales vs Predichos en Test (escala logarítmica) para los 8 modelos
preds_grid = [
    ("01_Hedonico_WLS (Scrap)",           d_scrap["y_test"], pred_hed_scrap_te,   "#1f77b4"),
    ("02_LASSO_CV (Scrap)",               d_scrap["y_test"], pred_lasso_scrap_te, "#1f77b4"),
    ("03_Random_Forest (Scrap)",          d_scrap["y_test"], pred_rf_scrap_te,    "#1f77b4"),
    ("04_Red_Neuronal_MLP (Scrap)",       d_scrap["y_test"], pred_mlp_scrap_te,   "#1f77b4"),
    ("05_Hedonico_WLS (Scrap+ENAHO)",     d_se["y_test"],    pred_hed_se_te,      "#ff7f0e"),
    ("06_LASSO_CV (Scrap+ENAHO)",         d_se["y_test"],    pred_lasso_se_te,    "#ff7f0e"),
    ("07_Random_Forest (Scrap+ENAHO)",    d_se["y_test"],    pred_rf_se_te,       "#ff7f0e"),
    ("08_Red_Neuronal_MLP (Scrap+ENAHO)", d_se["y_test"],    pred_mlp_se_te,      "#ff7f0e"),
]

fig, axes = plt.subplots(2, 4, figsize=(17, 8), dpi=130)
for ax, (titulo, y_real, y_pred, color) in zip(axes.ravel(), preds_grid):
    ax.scatter(y_real, y_pred, alpha=0.35, s=14, color=color)
    lim_min = min(y_real.min(), y_pred.min())
    lim_max = max(y_real.max(), y_pred.max())
    ax.plot([lim_min, lim_max], [lim_min, lim_max], color="red", linestyle="--", linewidth=1.2)
    ax.set_title(titulo, fontsize=9.5)
    ax.set_xlabel("ln(alquiler) Real", fontsize=8)
    ax.set_ylabel("ln(alquiler) Predicho", fontsize=8)
    ax.grid(True, alpha=0.3)

plt.tight_layout()
plt.savefig(CARPETA_SALIDA / "04_real_vs_predicho_8_modelos.png", dpi=150)
plt.show()

print(f"\nTablas y gráficos guardados correctamente en:\n{CARPETA_SALIDA}")

####################################################################
## 14. IMPUTACIÓN EN ENAHO NO ALQUILER (MEJOR MODELO: RF SCRAP+ENAHO)
####################################################################

from scipy.stats import spearmanr, pearsonr

# 1. Predecir en escala logarítmica usando las mismas 7 variables de entrenamiento y retransformar con Duan
features_se = list(d_se["X_train"].columns)
pred_log_no_alq = rf_se.predict(df_enaho_no_alquiler[features_se])
df_enaho_no_alquiler["alquiler_imputado"] = np.round(np.exp(pred_log_no_alq) * smearing_rf_se, 2)

# Exportar BBDD de no alquileres con la nueva columna alquiler_imputado en CARPETA_SALIDA
ruta_no_alq_imputada = CARPETA_SALIDA / "01_BASE_MODELO_ENAHO_NO_ALQUILER_IMPUTADA.csv"
df_enaho_no_alquiler.to_csv(ruta_no_alq_imputada, index=False, encoding="utf-8-sig")

####################################################################
## 15. TABLAS Y GRÁFICOS DE EVALUACIÓN: IMPUTADO VS AUTOREPORTADO
####################################################################

y_auto = df_enaho_no_alquiler["alquiler_constante"].to_numpy(dtype=float)
y_imp  = df_enaho_no_alquiler["alquiler_imputado"].to_numpy(dtype=float)

log_auto = np.log(y_auto)
log_imp  = np.log(y_imp)

diff_soles = y_auto - y_imp                  # Positivo = autoreportado mayor al imputado
abs_err    = np.abs(diff_soles)
pct_diff   = (y_auto - y_imp) / y_imp * 100  # Sesgo porcentual relativo al valor imputado
ape        = np.abs(diff_soles) / y_auto * 100
ratio_ai   = y_auto / y_imp                  # > 1 indica sobrevaloración respecto al modelo

# 1. Tabla resumen global de divergencia y ajuste
tabla_eval_global = pd.DataFrame([
    {
        "Métrica": "Observaciones válidas (N)",
        "Valor": f"{len(df_enaho_no_alquiler):,}"
    },
    {
        "Métrica": "Media Autoreportado (alquiler_constante)",
        "Valor": f"S/ {y_auto.mean():,.2f}"
    },
    {
        "Métrica": "Media Imputado (alquiler_imputado)",
        "Valor": f"S/ {y_imp.mean():,.2f}"
    },
    {
        "Métrica": "Mediana Autoreportado (P50)",
        "Valor": f"S/ {np.median(y_auto):,.2f}"
    },
    {
        "Métrica": "Mediana Imputado (P50)",
        "Valor": f"S/ {np.median(y_imp):,.2f}"
    },
    {
        "Métrica": "Sesgo Medio (Autoreportado - Imputado)",
        "Valor": f"S/ {diff_soles.mean():+,.2f}"
    },
    {
        "Métrica": "Sesgo Mediano (Autoreportado - Imputado)",
        "Valor": f"S/ {np.median(diff_soles):+,.2f}"
    },
    {
        "Métrica": "Error Absoluto Medio (MAE en S/)",
        "Valor": f"S/ {abs_err.mean():,.2f}"
    },
    {
        "Métrica": "Error Absoluto Mediano (MdAE en S/)",
        "Valor": f"S/ {np.median(abs_err):,.2f}"
    },
    {
        "Métrica": "Raíz del Error Cuadrático Medio (RMSE en S/)",
        "Valor": f"S/ {np.sqrt(np.mean(diff_soles ** 2)):,.2f}"
    },
    {
        "Métrica": "MAPE (% respecto a Autoreportado)",
        "Valor": f"{ape.mean():.2f}%"
    },
    {
        "Métrica": "MdAPE (Mediana error porcentual absoluto)",
        "Valor": f"{np.median(ape):.2f}%"
    },
    {
        "Métrica": "Ratio Mediano (Autoreportado / Imputado)",
        "Valor": f"{np.median(ratio_ai):.3f}x"
    },
    {
        "Métrica": "% Hogares con Autoreportado > Imputado",
        "Valor": f"{(y_auto > y_imp).mean() * 100:.2f}%"
    },
    {
        "Métrica": "Correlación Pearson / Spearman en ln(Alquiler)",
        "Valor": f"r = {pearsonr(log_auto, log_imp)[0]:.4f} | rho = {spearmanr(log_auto, log_imp)[0]:.4f}"
    },
])

print("\n=== EVALUACIÓN GLOBAL: ALQUILER IMPUTADO VS AUTOREPORTADO (ENAHO NO ALQUILER) ===")
print(tabla_eval_global.to_string(index=False))

# 2. Tabla desagregada por Tipo de Vivienda y Estrato Predominante del Distrito
df_comp = df_enaho_no_alquiler.copy()
df_comp["tipo_vivienda"] = df_comp["casa_departamento"].map({0: "Casa", 1: "Departamento"})
df_comp["diferencia_soles"] = diff_soles
df_comp["error_abs_soles"]  = abs_err
df_comp["ratio_auto_imp"]   = ratio_ai
df_comp["ape_pct"]          = ape

tabla_eval_segmentos = (
    df_comp
    .groupby(["IND_ESTRATO_PREDOMINANTE_DISTRITO", "tipo_vivienda"], as_index=False)
    .agg(
        N=("alquiler_constante", "size"),
        Mediana_Autorep=("alquiler_constante", "median"),
        Mediana_Imputado=("alquiler_imputado", "median"),
        Media_Autorep=("alquiler_constante", "mean"),
        Media_Imputado=("alquiler_imputado", "mean"),
        Mediana_Dif_Soles=("diferencia_soles", "median"),
        Ratio_Mediano=("ratio_auto_imp", "median"),
        MAE_Soles=("error_abs_soles", "mean"),
        MdAE_Soles=("error_abs_soles", "median"),
        MdAPE_Pct=("ape_pct", "median"),
    )
)

print("\n=== EVALUACIÓN POR ESTRATO DISTRITAL Y TIPO DE VIVIENDA ===")
print(tabla_eval_segmentos.round(2).to_string(index=False))

# Exportar tablas a CSV y Excel directamente en CARPETA_SALIDA
tabla_eval_global.to_csv(CARPETA_SALIDA / "evaluacion_imputacion_global.csv", index=False, encoding="utf-8-sig")
tabla_eval_segmentos.to_csv(CARPETA_SALIDA / "evaluacion_imputacion_segmentos.csv", index=False, encoding="utf-8-sig")

with pd.ExcelWriter(CARPETA_SALIDA / "evaluacion_imputacion_enaho_no_alquiler.xlsx") as writer:
    tabla_eval_global.to_excel(writer, sheet_name="Resumen_Global", index=False)
    tabla_eval_segmentos.to_excel(writer, sheet_name="Por_Estrato_y_Tipo", index=False)

# 3. GRÁFICO 5: Distribución y dispersión (Autoreportado vs Imputado)
fig, axes = plt.subplots(1, 3, figsize=(18, 5.2), dpi=130)

# Panel A: Densidad / Histograma en escala logarítmica
axes[0].hist(log_auto, bins=35, density=True, alpha=0.50, color="#2ca02c", label="Autoreportado (p106 const.)")
axes[0].hist(log_imp,  bins=35, density=True, alpha=0.50, color="#1f77b4", label="Imputado (RF Scrap+ENAHO)")
axes[0].axvline(np.median(log_auto), color="#1b6b1b", linestyle="--", linewidth=1.3, label=f"Mediana Auto: S/ {np.median(y_auto):,.0f}")
axes[0].axvline(np.median(log_imp),  color="#104e8b", linestyle=":",  linewidth=1.5, label=f"Mediana Imp: S/ {np.median(y_imp):,.0f}")
axes[0].set_title("Distribución en ln(Alquiler Constante)")
axes[0].set_xlabel("ln(Alquiler S/ Const. 2021)")
axes[0].set_ylabel("Densidad")
axes[0].legend(fontsize=8)
axes[0].grid(True, alpha=0.3)

# Panel B: Dispersión en escala logarítmica (Identidad 45°) por tipo de vivienda
for cod, nombre_tv, col in [(0, "Casa", "#ff7f0e"), (1, "Departamento", "#1f77b4")]:
    mask_tv = df_comp["casa_departamento"] == cod
    axes[1].scatter(log_auto[mask_tv], log_imp[mask_tv], alpha=0.35, s=15, color=col, label=nombre_tv)

lim_min = min(log_auto.min(), log_imp.min())
lim_max = max(log_auto.max(), log_imp.max())
axes[1].plot([lim_min, lim_max], [lim_min, lim_max], color="red", linestyle="--", linewidth=1.3, label="Igualdad (y = x)")
axes[1].set_title("ln(Autoreportado) vs ln(Imputado)")
axes[1].set_xlabel("ln(Alquiler Autoreportado)")
axes[1].set_ylabel("ln(Alquiler Imputado)")
axes[1].legend(fontsize=8.5)
axes[1].grid(True, alpha=0.3)

# Panel C: Boxplot comparativo en Soles Constantes (recortado visualmente al P98 para legibilidad)
p98 = max(np.percentile(y_auto, 98), np.percentile(y_imp, 98))
bp = axes[2].boxplot(
    [y_auto, y_imp],
    tick_labels=["Autoreportado\n(p106 const.)", "Imputado\n(RF Scrap+ENAHO)"],
    patch_artist=True,
    showfliers=False
)
for patch, color in zip(bp["boxes"], ["#2ca02c", "#1f77b4"]):
    patch.set_facecolor(color)
    patch.set_alpha(0.6)
axes[2].set_title("Distribución en Soles Constantes (sin extremos)")
axes[2].set_ylabel("Alquiler Mensual (S/ Const. 2021)")
axes[2].grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig(CARPETA_SALIDA / "05_distribucion_imputado_vs_autoreportado.png", dpi=150)
plt.show()

# 4. GRÁFICO 6: Brecha por Estrato Socioeconómico y Tipo de Vivienda
fig, axes = plt.subplots(1, 2, figsize=(15, 5.2), dpi=130)

# Panel A: Mediana Autoreportada vs Imputada por Estrato (1 a 5)
res_estrato = (
    df_comp
    .groupby("IND_ESTRATO_PREDOMINANTE_DISTRITO", as_index=False)
    .agg(
        Mediana_Auto=("alquiler_constante", "median"),
        Mediana_Imp=("alquiler_imputado", "median")
    )
)
x = np.arange(len(res_estrato))
ancho = 0.36
b1 = axes[0].bar(x - ancho/2, res_estrato["Mediana_Auto"], width=ancho, color="#2ca02c", alpha=0.85, label="Autoreportado (p106)")
b2 = axes[0].bar(x + ancho/2, res_estrato["Mediana_Imp"],  width=ancho, color="#1f77b4", alpha=0.85, label="Imputado (RF)")
axes[0].set_xticks(x)
axes[0].set_xticklabels([f"Estrato {e}" for e in res_estrato["IND_ESTRATO_PREDOMINANTE_DISTRITO"]])
axes[0].set_title("Mediana de Alquiler por Estrato Distrital")
axes[0].set_ylabel("Mediana (S/ Const. 2021)")
axes[0].legend()
axes[0].grid(axis="y", alpha=0.3)
for b in list(b1) + list(b2):
    axes[0].text(b.get_x() + b.get_width()/2, b.get_height() + 25, f"{b.get_height():,.0f}", ha="center", va="bottom", fontsize=7.5)

# Panel B: Ratio Mediano (Autoreportado / Imputado) por Estrato y Tipo de Vivienda
piv_ratio = tabla_eval_segmentos.pivot(
    index="IND_ESTRATO_PREDOMINANTE_DISTRITO",
    columns="tipo_vivienda",
    values="Ratio_Mediano"
)
piv_ratio.plot(kind="bar", ax=axes[1], color=["#ff7f0e", "#1f77b4"], alpha=0.85, rot=0)
axes[1].axhline(1.0, color="red", linestyle="--", linewidth=1.2, label="Paridad exacta (Ratio = 1.0)")
axes[1].set_title("Ratio Mediano (Autoreportado / Imputado)\npor Estrato y Tipo de Vivienda")
axes[1].set_xlabel("Estrato Predominante del Distrito")
axes[1].set_ylabel("Ratio Autoreportado / Imputado")
axes[1].legend()
axes[1].grid(axis="y", alpha=0.3)

plt.tight_layout()
plt.savefig(CARPETA_SALIDA / "06_brecha_imputado_por_estrato_tipo.png", dpi=150)
plt.show()

print(f"\nBase imputada guardada en:\n{ruta_no_alq_imputada}")
print(f"Tablas y gráficos de evaluación guardados en:\n{CARPETA_SALIDA}")