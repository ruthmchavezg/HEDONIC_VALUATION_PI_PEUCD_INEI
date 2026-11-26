#!/usr/bin/env python3
"""Pipeline reproducible de alquileres — conversión íntegra de alquilres(2).ipynb.

Python 3.10+; instalar: pip install pandas numpy matplotlib upsetplot
Versiones verificadas: pandas 2.2.3, numpy 2.3.5, matplotlib 3.10.8, upsetplot 0.9.0.

USO:
  python alquileres_pipeline.py --entrada base_final_alquileres_completa.csv --salida salida_actual --modo historico
  python alquileres_pipeline.py --entrada nueva_extraccion.csv --salida salida_nueva --modo nuevo
  python alquileres_pipeline.py --entrada base_alquileres_eda_final.csv --salida salida_modelo --modo desde-eda

historico: reproduce las decisiones documentadas del notebook. Solo admite el
archivo original comprobado mediante SHA256. Nunca se aplican estas decisiones
por semejanza a nuevos anuncios.
nuevo: reglas generales, diagnósticos y alertas; acepta --decisiones revision.csv
con id_anuncio,accion,variable,valor_esperado,valor_nuevo,evidencia. Los valores
sospechosos sin revisión NO se invalidan automáticamente. La salida se denomina
candidata y requiere revisión; tener casos completos no equivale a validación.
desde-eda: parte de un EDA ya revisado, selecciona las 30 columnas y elimina filas
con faltantes solo en ellas; no rellena nuevos ceros.

Cada ejecución guarda tablas, auditorías, gráficos y manifiesto. No entrena modelos.
Los ceros de estacionamientos se aplican únicamente en el tratamiento inicial,
según la regla del proyecto. Las decisiones humanas necesitan evidencia real.
Las salidas se mantienen separadas del CSV de entrada. Una carpeta no vacía
requiere --sobrescribir. UpSet es opcional; si falta se informa su omisión.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import logging
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.figure import Figure

LOGGER = logging.getLogger("alquileres")
ETAPA_ACTUAL = "inicio"
TABLA_CONTADOR = 0
FIGURA_CONTADOR = 0
GENERAR_GRAFICOS = True
RAIZ_PROYECTO = Path(__file__).resolve().parent.parent
RUTA_ENTRADA_DEFAULT = RAIZ_PROYECTO / "data" / "interim" / "silver_alquileres_scraping_nlp.csv"
RUTA_SALIDA_MODELO_DEFAULT = RAIZ_PROYECTO / "data" / "interim" / "silver_alquileres_eda.csv"
RUTA_REPORTES_DEFAULT = RAIZ_PROYECTO / "reports" / "eda"
RUTA_LOGS_DEFAULT = RAIZ_PROYECTO / "logs" / "eda"

CARPETA_PROYECTO = RUTA_REPORTES_DEFAULT
ARCHIVO_DATOS = RUTA_ENTRADA_DEFAULT
ARCHIVO_MODELO_SALIDA = RUTA_SALIDA_MODELO_DEFAULT
CARPETA_LOGS = RUTA_LOGS_DEFAULT

def display(*objetos):
    """Sustituye display de Jupyter: exporta tablas completas y muestra una vista."""
    global TABLA_CONTADOR
    for objeto in objetos:
        if hasattr(objeto, "data") and isinstance(objeto.data, pd.DataFrame):
            objeto = objeto.data
        if isinstance(objeto, pd.Series):
            objeto = objeto.to_frame()
        if isinstance(objeto, pd.DataFrame):
            TABLA_CONTADOR += 1
            destino = CARPETA_PROYECTO / "tablas_etapas"
            destino.mkdir(exist_ok=True)
            objeto.to_csv(destino / f"{ETAPA_ACTUAL}_{TABLA_CONTADOR:03d}.csv",
                          index=True, encoding="utf-8-sig")
            print(objeto.head(8).to_string())
        else:
            print(objeto)


def mostrar_y_guardar(*args, **kwargs):
    """Guarda figuras del notebook que antes solo se mostraban en pantalla."""
    global FIGURA_CONTADOR
    for numero in plt.get_fignums():
        fig = plt.figure(numero)
        if GENERAR_GRAFICOS:
            FIGURA_CONTADOR += 1
            destino = CARPETA_PROYECTO / "graficos_etapas"
            destino.mkdir(exist_ok=True)
            fig.savefig(destino / f"{ETAPA_ACTUAL}_{FIGURA_CONTADOR:03d}.png",
                        dpi=180, bbox_inches="tight")
        plt.close(fig)

plt.show = mostrar_y_guardar


def ejecutar_etapa(numero):
    global ETAPA_ACTUAL
    ETAPA_ACTUAL = f"celda_{numero:03d}"
    LOGGER.info("Ejecutando %s", ETAPA_ACTUAL)
    ETAPAS[numero]()
    if plt.get_fignums():
        mostrar_y_guardar()




def etapa_001():
    """Celda de código 1 del notebook original."""
    global columnas_vista, df, df_original
    # ============================================================
    # 2. CARGA DE LA BASE
    # ============================================================

    if not ARCHIVO_DATOS.is_file():
        raise FileNotFoundError(
            f"No se encontró el archivo en: {ARCHIVO_DATOS}"
        )

    df_original = pd.read_csv(
        ARCHIVO_DATOS,
        encoding="utf-8-sig",
        low_memory=False,
        sep=ARGUMENTOS.separador,
    )

    # Copia de trabajo: conservamos intacta la base original
    df = df_original.copy()

    print(f"Registros: {df.shape[0]:,}")
    print(f"Variables: {df.shape[1]:,}")

    columnas_vista = [
        "id_anuncio",
        "tipo_inmueble",
        "distrito",
        "precio_pen_pub",
        "area_total_m2",
    ]

    display(df[columnas_vista].head())



def etapa_002():
    """Celda de código 2 del notebook original."""
    global COLUMNAS_ELIMINAR, df, eliminar_columnas
    # ============================================================
    # 3. ELIMINACIÓN DE COLUMNAS AUXILIARES
    # ============================================================

    COLUMNAS_ELIMINAR = [
        "grupo_inmueble",
        "n_anuncios_grupo",
        "canal",
        "origen_dato",
        "precio_usd_pub",
        "precio_convertido_usd",
        "precision_coord",
        "apto_modelo",
        "motivo_no_apto",
        "id_contenido",
        "fecha_publicacion",
        "modalidad",
        "titulo_anon",
        "ubicacion_texto",
        "motivo_temporalidad",
        "ofrece_temporal",
        "moneda_pub",
        "dormitorios_fuente",
        "dormitorios_conflicto",
        "banos_fuente",
        "banos_conflicto",
        "estacionamientos_fuente",
        "estacionamientos_conflicto",
        "area_titulo_m2",
        "banos_evidencia",
        "es_habitacion",
        "piso_fuente",
        "cant_pisos_fuente",
        "anio_construccion_texto",
        "antiguedad_anios",
        "mantenimiento_usd",
        "mantenimiento_fuente",
        "mantenimiento_incluido",
        "anio_construccion",
        "anio_construccion_fuente",
        "tipo_inmueble_homologado",
        "flag_area_total_menor_construida",
        "ids_anuncios_grupo",
        "descripcion_anon",
        "banos_tipo",
        "mantenimiento_pen",
        "attr_semi_amoblado",
        "attr_servicios_basicos_disponibles",
        "area_terreno_m2",
        "area_construida_m2",
        "area_techada_m2",
        "banos_visita",

    ]


    def eliminar_columnas(
        datos: pd.DataFrame,
        columnas: list[str],
    ) -> pd.DataFrame:
        """Retira las columnas indicadas sin modificar la base original."""
        no_encontradas = sorted(set(columnas) - set(datos.columns))

        if no_encontradas:
            raise ValueError(
                f"Estas columnas no existen en la base: {no_encontradas}"
            )

        return datos.drop(columns=columnas).copy()


    # Crear la base de trabajo desde la base original
    df = eliminar_columnas(df_original, COLUMNAS_ELIMINAR)

    # Verificar el resultado
    print(f"Columnas originales : {df_original.shape[1]}")
    print(f"Columnas eliminadas : {len(COLUMNAS_ELIMINAR)}")
    print(f"Columnas restantes  : {df.shape[1]}")
    print(f"Registros conservados: {df.shape[0]:,}")

    display(df.head())



def etapa_004():
    """Celda de código 4 del notebook original."""
    global fig_panorama, graficar_panorama
    # ============================================================
    # 4. PANORAMA INICIAL DE LA BASE
    # ============================================================

    def graficar_panorama(datos: pd.DataFrame):
        """Visualiza composición y faltantes sin modificar los datos."""

        colores = {
            "azul": "#256D85",
            "verde": "#42958C",
            "gris": "#64748B",
            "naranja": "#D99A36",
        }

        def barras_conteo(ax, serie, titulo, color, limite=None):
            """Representa frecuencias con cantidades y porcentajes."""

            conteos = serie.fillna("Sin información").value_counts()

            if limite is not None:
                conteos = conteos.head(limite)

            conteos = conteos.sort_values()

            barras = ax.barh(
                conteos.index.astype(str),
                conteos.values,
                color=color,
            )

            etiquetas = [
                f"{cantidad:,} ({cantidad / len(datos):.1%})"
                for cantidad in conteos.values
            ]

            ax.bar_label(barras, labels=etiquetas, padding=5, fontsize=9)
            ax.set_xlim(0, conteos.max() * 1.40)
            ax.set_title(titulo, loc="left", fontweight="bold", pad=12)
            ax.set_xlabel("Número de registros")
            ax.set_axisbelow(True)
            ax.grid(axis="x", alpha=0.15)

        with plt.rc_context({
            "font.size": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
        }):
            fig, axes = plt.subplots(
                2,
                2,
                figsize=(16, 12),
                layout="constrained",
            )

            # 1. Tipo de inmueble
            # Solo cambia las etiquetas del gráfico.
            tipos = datos["tipo_inmueble"].replace({
                "departamento": "Departamento",
                "casa": "Casa",
                "cuarto": "Habitación",
            })

            barras_conteo(
                axes[0, 0],
                tipos,
                "1. ¿Qué tipos de inmuebles tenemos?",
                colores["azul"],
            )

            # 2. Fuente de los anuncios
            fuentes = datos["portal"].replace({
                "adondevivir": "Adondevivir",
                "urbania": "Urbania",
                "babilonia": "Babilonia",
                "facebook_marketplace": "Facebook Marketplace",
                "tiktok": "TikTok",
            })

            barras_conteo(
                axes[0, 1],
                fuentes,
                "2. ¿De dónde provienen los anuncios?",
                colores["verde"],
            )

            # 3. Distritos con más registros
            distritos = datos["distrito"].astype("string").str.title()

            barras_conteo(
                axes[1, 0],
                distritos,
                "3. Los 12 distritos con más registros",
                colores["gris"],
                limite=12,
            )

            # 4. Variables con mayor porcentaje de nulos
            faltantes = (
                datos.isna()
                .mean()
                .mul(100)
                .loc[lambda serie: serie > 0]
                .sort_values(ascending=False)
                .head(12)
                .sort_values()
            )

            ax = axes[1, 1]

            if faltantes.empty:
                ax.text(
                    0.5, 0.5,
                    "No se detectaron valores nulos",
                    ha="center",
                    va="center",
                    transform=ax.transAxes,
                )
                ax.set_axis_off()
            else:
                barras = ax.barh(
                    faltantes.index,
                    faltantes.values,
                    color=colores["naranja"],
                )

                ax.bar_label(
                    barras,
                    labels=[f"{valor:.1f}%" for valor in faltantes.values],
                    padding=5,
                    fontsize=9,
                )

                ax.set_xlim(0, 110)
                ax.set_xticks([0, 20, 40, 60, 80, 100])
                ax.set_xlabel("Registros con valores nulos (%)")
                ax.set_axisbelow(True)
                ax.grid(axis="x", alpha=0.15)

            ax.set_title(
                "4. Las 12 variables con más información faltante",
                loc="left",
                fontweight="bold",
                pad=12,
            )

            fig.suptitle(
                "Alquileres de Lima Metropolitana — Panorama inicial\n"
                f"{len(datos):,} registros | {datos.shape[1]} variables "
                "| Sin exclusiones de registros",
                fontsize=17,
                fontweight="bold",
            )

        return fig


    fig_panorama = graficar_panorama(df)
    plt.show()



def etapa_006():
    """Celda de código 6 del notebook original."""
    global diagnosticar_variables, diagnostico_variables
    # ============================================================
    # 5. DIAGNÓSTICO DE ESTRUCTURA Y CALIDAD
    # ============================================================

    def diagnosticar_variables(datos: pd.DataFrame) -> pd.DataFrame:
        """Resume la estructura y cobertura de cada variable."""

        diagnostico = pd.DataFrame({
            "variable": datos.columns,
            "tipo_dato": datos.dtypes.astype(str).to_numpy(),
            "no_nulos": datos.notna().sum().to_numpy(),
            "nulos": datos.isna().sum().to_numpy(),
            "nulos_pct": (
                datos.isna().mean().mul(100).round(2).to_numpy()
            ),
            "valores_unicos": datos.nunique(dropna=True).to_numpy(),
        })

        return diagnostico.sort_values(
            by="nulos_pct",
            ascending=False,
            kind="stable",
        ).reset_index(drop=True)


    diagnostico_variables = diagnosticar_variables(df)

    print(f"Base de trabajo: {df.shape[0]:,} registros y {df.shape[1]} variables")

    # Mostrar las 54 variables sin cambiar la configuración global
    with pd.option_context("display.max_rows", None):
        display(diagnostico_variables)



def etapa_007():
    """Celda de código 7 del notebook original."""
    global resumen_duplicados
    # ============================================================
    # 6. REVISIÓN INICIAL DE DUPLICADOS
    # ============================================================

    resumen_duplicados = pd.DataFrame({
        "indicador": [
            "Filas completamente iguales: repeticiones adicionales",
            "ID de anuncio: repeticiones adicionales no nulas",
            "Registros sin ID de anuncio",
        ],
        "cantidad": [
            int(df.duplicated().sum()),
            int(df["id_anuncio"].dropna().duplicated().sum()),
            int(df["id_anuncio"].isna().sum()),
        ],
    })

    display(resumen_duplicados)



def etapa_009():
    """Celda de código 9 del notebook original."""
    global VARIABLES_REVISAR, calcular_faltantes_por_grupo, faltantes_por_fuente, faltantes_por_tipo
    # ============================================================
    # 7. FALTANTES POR TIPO DE INMUEBLE Y FUENTE
    # ============================================================

    VARIABLES_REVISAR = [
        "area_total_m2",
        "dormitorios",
        "banos",
        "banos_propios",
        "banos_compartidos",
        "estacionamientos",
        "piso_departamento",
        "cant_pisos",
    
    ]


    def calcular_faltantes_por_grupo(
        datos: pd.DataFrame,
        grupo: str,
        variables: list[str],
    ) -> pd.DataFrame:
        """Calcula el porcentaje de nulos dentro de cada grupo."""

        return (
            datos[variables]
            .isna()
            .groupby(datos[grupo], dropna=False)
            .mean()
            .mul(100)
            .round(2)
            .T
        )


    faltantes_por_tipo = calcular_faltantes_por_grupo(
        df, "tipo_inmueble", VARIABLES_REVISAR
    )

    faltantes_por_fuente = calcular_faltantes_por_grupo(
        df, "portal", VARIABLES_REVISAR
    )

    print("PORCENTAJE DE NULOS DENTRO DE CADA TIPO DE INMUEBLE")
    display(faltantes_por_tipo)

    print("PORCENTAJE DE NULOS DENTRO DE CADA FUENTE")
    display(faltantes_por_fuente)



def etapa_010():
    """Celda de código 10 del notebook original."""
    global fig_faltantes, graficar_faltantes_por_grupo
    # ============================================================
    # 7.1. VISUALIZACIÓN DE LOS PATRONES DE FALTANTES
    # ============================================================

    def graficar_faltantes_por_grupo(
        tabla_tipo: pd.DataFrame,
        tabla_fuente: pd.DataFrame,
    ):
        """Compara porcentajes de nulos con una escala común de 0 a 100."""

        etiquetas = {
            "cuarto": "Habitación",
            "casa": "Casa",
            "departamento": "Departamento",
            "adondevivir": "Adondevivir",
            "urbania": "Urbania",
            "babilonia": "Babilonia",
            "facebook_marketplace": "Facebook Marketplace",
            "tiktok": "TikTok",
        }

        fig, axes = plt.subplots(
            1,
            2,
            figsize=(16, 10),
            sharey=True,
            layout="constrained",
            gridspec_kw={"width_ratios": [3, 5]},
        )

        for ax, tabla, titulo in zip(
            axes,
            [tabla_tipo, tabla_fuente],
            ["Por tipo de inmueble", "Por fuente"],
        ):
            imagen = ax.imshow(
                tabla.to_numpy(dtype=float),
                cmap="YlOrRd",
                vmin=0,
                vmax=100,
                aspect="auto",
            )

            ax.set_xticks(range(len(tabla.columns)))
            ax.set_xticklabels(
                [etiquetas.get(col, str(col)) for col in tabla.columns],
                rotation=35,
                ha="right",
            )

            ax.set_yticks(range(len(tabla.index)))
            ax.set_yticklabels(tabla.index)
            ax.set_title(titulo, fontweight="bold", pad=15)

            for fila in range(tabla.shape[0]):
                for columna in range(tabla.shape[1]):
                    valor = tabla.iloc[fila, columna]

                    ax.text(
                        columna,
                        fila,
                        f"{valor:.1f}%",
                        ha="center",
                        va="center",
                        fontsize=9,
                        color="white" if valor >= 65 else "#222222",
                    )

        fig.colorbar(
            imagen,
            ax=axes,
            label="Valores nulos dentro del grupo (%)",
            shrink=0.75,
        )

        fig.suptitle(
            "¿Dónde se concentra la información faltante?",
            fontsize=16,
            fontweight="bold",
        )

        return fig


    fig_faltantes = graficar_faltantes_por_grupo(
        faltantes_por_tipo,
        faltantes_por_fuente,
    )

    plt.show()



def etapa_013():
    """Celda de código 13 del notebook original."""
    global aplicar_tratamiento_inicial, balance_tratamiento, cambios_estacionamientos, df_tratado, excluidos_dormitorios
    # ============================================================
    # 8. TRATAMIENTO INICIAL Y TRAZABILIDAD
    # ============================================================

    def aplicar_tratamiento_inicial(datos: pd.DataFrame):
        """Aplica las reglas acordadas sin modificar el DataFrame recibido."""

        columnas_requeridas = [
            "id_anuncio",
            "tipo_inmueble",
            "portal",
            "dormitorios",
            "estacionamientos",
        ]

        faltantes = sorted(set(columnas_requeridas) - set(datos.columns))

        if faltantes:
            raise ValueError(f"Faltan columnas requeridas: {faltantes}")

        # --------------------------------------------------------
        # 1. Separar registros sin dormitorios
        # --------------------------------------------------------
        sin_dormitorios = datos["dormitorios"].isna()

        excluidos = datos.loc[sin_dormitorios].copy()
        excluidos["motivo_exclusion"] = "Dormitorios sin información"

        tratados = datos.loc[~sin_dormitorios].copy()

        # --------------------------------------------------------
        # 2. Registrar y completar estacionamientos faltantes
        #    Se aplica únicamente a los registros conservados.
        # --------------------------------------------------------
        sin_estacionamientos = tratados["estacionamientos"].isna()

        cambios = tratados.loc[
            sin_estacionamientos,
            ["id_anuncio", "tipo_inmueble", "portal", "estacionamientos"],
        ].copy()

        cambios = cambios.rename(
            columns={"estacionamientos": "valor_anterior"}
        )
        cambios["valor_nuevo"] = 0
        cambios["motivo"] = (
            "Vacío significa que no tiene estacionamiento, según el equipo"
        )

        tratados["estacionamientos"] = (
            tratados["estacionamientos"].fillna(0)
        )

        # --------------------------------------------------------
        # 3. Balance y verificaciones
        # --------------------------------------------------------
        balance = pd.DataFrame({
            "concepto": [
                "Registros de entrada",
                "Registros excluidos por dormitorios faltantes",
                "Registros conservados",
                "Estacionamientos completados con cero",
            ],
            "cantidad": [
                len(datos),
                len(excluidos),
                len(tratados),
                len(cambios),
            ],
        })

        assert len(datos) == len(tratados) + len(excluidos)
        assert tratados["dormitorios"].notna().all()
        assert tratados["estacionamientos"].notna().all()
        assert tratados.columns.equals(datos.columns)

        return tratados, excluidos, cambios, balance


    # Resultado de esta etapa en un objeto separado.
    # df conserva la base utilizada en el bloque 7.
    (
        df_tratado,
        excluidos_dormitorios,
        cambios_estacionamientos,
        balance_tratamiento,
    ) = aplicar_tratamiento_inicial(df)

    display(balance_tratamiento)



def etapa_014():
    """Celda de código 14 del notebook original."""
    global resumir_impacto_exclusion
    # ============================================================
    # 8.1. IMPACTO DE LA EXCLUSIÓN POR TIPO Y FUENTE
    # ============================================================

    def resumir_impacto_exclusion(
        datos: pd.DataFrame,
        grupo: str,
    ) -> pd.DataFrame:
        """Calcula las exclusiones por dormitorios faltantes en cada grupo."""

        resumen = (
            datos.assign(
                excluir_sin_dormitorios=datos["dormitorios"].isna()
            )
            .groupby(grupo, dropna=False, observed=True)
            .agg(
                registros_antes=("excluir_sin_dormitorios", "size"),
                excluidos=("excluir_sin_dormitorios", "sum"),
            )
            .reset_index()
        )

        resumen["registros_despues"] = (
            resumen["registros_antes"] - resumen["excluidos"]
        )

        resumen["excluidos_pct"] = (
            resumen["excluidos"]
            .div(resumen["registros_antes"])
            .mul(100)
            .round(2)
        )

        return resumen


    print("IMPACTO POR TIPO DE INMUEBLE")
    display(resumir_impacto_exclusion(df, "tipo_inmueble"))

    print("IMPACTO POR FUENTE")
    display(resumir_impacto_exclusion(df, "portal"))



def etapa_016():
    """Celda de código 16 del notebook original."""
    global VARIABLES_NUMERICAS, diagnosticar_numericas, diagnostico_numerico, np
    # ============================================================
    # 9.1. VALIDACIÓN DE VARIABLES NUMÉRICAS
    # ============================================================

    import numpy as np

    VARIABLES_NUMERICAS = [
        "precio_pen_pub",
        "area_total_m2",
        "dormitorios",
        "banos",
        "banos_propios",
        "banos_compartidos",
        "estacionamientos",
        "piso_departamento",
        "cant_pisos",
    ]


    def diagnosticar_numericas(
        datos: pd.DataFrame,
        variables: list[str],
    ) -> pd.DataFrame:
        """Revisa formato y rangos sin modificar la base de entrada."""

        faltantes = sorted(set(variables) - set(datos.columns))

        if faltantes:
            raise ValueError(f"Faltan columnas requeridas: {faltantes}")

        filas = []

        for variable in variables:
            original = datos[variable]

            # Conversión temporal para el diagnóstico
            numerica = pd.to_numeric(
                original, errors="coerce"
            ).astype("float64")

            es_finito = pd.Series(
                np.isfinite(numerica.to_numpy()),
                index=datos.index,
            )

            valores = numerica.loc[es_finito]

            fraccionarios = (
                ~np.isclose(
                    valores.to_numpy(),
                    np.round(valores.to_numpy()),
                    rtol=0,
                    atol=1e-8,
                )
            ).sum()

            filas.append({
                "variable": variable,
                "nulos_originales": int(original.isna().sum()),
                "no_numericos": int(
                    (original.notna() & numerica.isna()).sum()
                ),
                "infinitos": int(
                    (numerica.notna() & ~es_finito).sum()
                ),
                "negativos": int(valores.lt(0).sum()),
                "ceros": int(valores.eq(0).sum()),
                "fraccionarios": int(fraccionarios),
                "minimo": valores.min(),
                "p01": valores.quantile(0.01),
                "mediana": valores.median(),
                "p99": valores.quantile(0.99),
                "maximo": valores.max(),
            })

        return pd.DataFrame(filas)


    diagnostico_numerico = diagnosticar_numericas(
        df_tratado,
        VARIABLES_NUMERICAS,
    )

    with pd.option_context(
        "display.max_columns", None,
        "display.max_rows", None,
    ):
        display(diagnostico_numerico.round(2))



def etapa_017():
    """Celda de código 17 del notebook original."""
    global identificar_inconsistencias, np, pd, resumen_revision_numerica, revision_numerica
    # ============================================================
    # 9.2. IDENTIFICACIÓN DE VALORES QUE REQUIEREN REVISIÓN
    # ============================================================

    import numpy as np
    import pandas as pd


    def identificar_inconsistencias(datos: pd.DataFrame) -> pd.DataFrame:
        """Identifica problemas de dominio y sospechas sin modificar datos."""

        variables = [
            "precio_pen_pub", "area_total_m2", "dormitorios",
            "banos", "banos_propios", "banos_compartidos",
            "estacionamientos", "piso_departamento", "cant_pisos",
        ]

        requeridas = {"id_anuncio", "tipo_inmueble", "portal", *variables}
        faltantes = requeridas - set(datos.columns)

        if faltantes:
            raise ValueError(f"Faltan columnas: {sorted(faltantes)}")

        base = datos.reset_index(drop=True)
        numericas = base[variables].apply(pd.to_numeric, errors="coerce")
        registros = []

        def registrar(mascara, variable, categoria, motivo):
            for indice in base.index[mascara.fillna(False)]:
                registros.append({
                    "id_anuncio": base.at[indice, "id_anuncio"],
                    "tipo_inmueble": base.at[indice, "tipo_inmueble"],
                    "portal": base.at[indice, "portal"],
                    "variable": variable,
                    "valor_original": base.at[indice, variable],
                    "categoria": categoria,
                    "motivo": motivo,
                })

        # 1. Formato y dominio de las variables.
        conteos_enteros = {
            "dormitorios", "banos_propios", "banos_compartidos",
            "estacionamientos", "piso_departamento", "cant_pisos",
        }

        for variable in variables:
            serie = numericas[variable]
            finitos = serie.notna() & np.isfinite(serie)

            registrar(
                base[variable].notna() & serie.isna(),
                variable, "Formato",
                "Valor no interpretable como número; contrastar fuente.",
            )
            registrar(
                serie.notna() & ~np.isfinite(serie),
                variable, "Dominio",
                "Valor infinito: no representa una medición válida.",
            )

            if variable != "piso_departamento":
                registrar(
                    finitos & serie.lt(0),
                    variable, "Dominio",
                    "Valor negativo incompatible con la variable.",
                )

            if variable in {"precio_pen_pub", "area_total_m2", "cant_pisos"}:
                registrar(
                    finitos & serie.eq(0),
                    variable, "Dominio",
                    "Cero no representa un valor válido para esta variable.",
                )

            if variable in conteos_enteros:
                fraccionario = ~np.isclose(
                    serie.fillna(0), serie.fillna(0).round(),
                    rtol=0, atol=1e-8,
                )
                registrar(
                    finitos & fraccionario,
                    variable, "Dominio",
                    "El conteo debe expresarse como número entero.",
                )

        # 2. Valores sospechosos: requieren evidencia antes de corregir.
        registrar(
            numericas["area_total_m2"].gt(0)
            & numericas["area_total_m2"].lt(5),
            "area_total_m2", "Sospecha",
            "Área de hasta 5 m²: verificar unidad, extracción y espacio alquilado.",
        )
        registrar(
            numericas["precio_pen_pub"].gt(0)
            & numericas["precio_pen_pub"].le(1),
            "precio_pen_pub", "Sospecha",
            "Precio posiblemente simbólico; verificar alquiler mensual.",
        )
        registrar(
            base["tipo_inmueble"].eq("cuarto")
            & numericas["dormitorios"].gt(1),
            "dormitorios", "Sospecha",
            "Podría describir toda la vivienda y no la habitación alquilada.",
        )

        for variable in ["dormitorios", "banos"]:
            registrar(
                numericas[variable].eq(0),
                variable, "Sospecha",
                "Verificar significado del cero; no asumir que es un faltante.",
            )

        registrar(
            numericas["piso_departamento"].lt(0),
            "piso_departamento", "Sospecha",
            "Verificar si corresponde a un sótano.",
        )

        # 3. Coherencia entre variables.
        piso_incompatible = numericas["piso_departamento"].gt(
            numericas["cant_pisos"]
        )
        for variable in ["piso_departamento", "cant_pisos"]:
            registrar(
                piso_incompatible, variable, "Coherencia",
                "Piso de ubicación superior al total de pisos; revisar definiciones.",
            )

        for componente in ["banos_propios", "banos_compartidos"]:
            incompatibles = numericas[componente].gt(numericas["banos"])
            for variable in [componente, "banos"]:
                registrar(
                    incompatibles, variable, "Coherencia",
                    f"{componente} supera a banos; contrastar ambos campos.",
                )

        columnas = [
            "id_anuncio", "tipo_inmueble", "portal", "variable",
            "valor_original", "categoria", "motivo",
        ]
        return pd.DataFrame(registros, columns=columnas).drop_duplicates()


    revision_numerica = identificar_inconsistencias(df_tratado)

    resumen_revision_numerica = (
        revision_numerica
        .groupby(["variable", "categoria"], as_index=False)
        .agg(anuncios=("id_anuncio", "nunique"))
    )

    display(resumen_revision_numerica)

    print(
        "Anuncios distintos para revisión:",
        revision_numerica["id_anuncio"].nunique(),
    )

    display(
        revision_numerica.loc[
            revision_numerica["variable"].eq("area_total_m2")
        ]
    )



def etapa_020():
    """Celda de código 20 del notebook original."""
    global cobertura_graficos, fig_distribuciones, graficar_precio_area
    # ============================================================
    # 10. PRECIO Y ÁREA POR TIPO DE INMUEBLE
    # ============================================================

    def graficar_precio_area(datos: pd.DataFrame):
        """Compara distribuciones sin modificar ni recortar la base."""

        tipos = ["casa", "cuarto", "departamento"]
        nombres = ["Casa", "Habitación", "Departamento"]
        colores = ["#256D85", "#D99A36", "#42958C"]

        configuracion = [
            ("precio_pen_pub", "Precio ofertado", "Soles · escala logarítmica"),
            ("area_total_m2", "Área total", "m² · escala logarítmica"),
        ]

        cobertura = []

        with plt.rc_context({
            "axes.spines.top": False,
            "axes.spines.right": False,
            "font.size": 10,
        }):
            fig, axes = plt.subplots(
                1, 2,
                figsize=(13, 6),
                layout="constrained",
            )

            for ax, (variable, titulo, unidad) in zip(
                axes, configuracion
            ):
                for posicion, (tipo, nombre, color) in enumerate(
                    zip(tipos, nombres, colores),
                    start=1,
                ):
                    original = datos.loc[
                        datos["tipo_inmueble"].eq(tipo), variable
                    ]

                    numerica = pd.to_numeric(
                        original, errors="coerce"
                    ).astype("float64")

                    representable = (
                        np.isfinite(numerica.to_numpy())
                        & numerica.gt(0).to_numpy()
                    )

                    valores = numerica.loc[representable]

                    cobertura.append({
                        "variable": variable,
                        "tipo_inmueble": tipo,
                        "registros": len(original),
                        "graficados": len(valores),
                        "nulos": int(original.isna().sum()),
                        "otros_no_representables": int(
                            len(original)
                            - len(valores)
                            - original.isna().sum()
                        ),
                    })

                    if valores.empty:
                        continue

                    caja = ax.boxplot(
                        valores.to_numpy(),
                        positions=[posicion],
                        widths=0.55,
                        patch_artist=True,
                        showfliers=True,
                        whis=1.5,
                        medianprops={
                            "color": "#111111",
                            "linewidth": 1.8,
                        },
                        flierprops={
                            "marker": "o",
                            "markersize": 3,
                            "alpha": 0.35,
                            "markeredgecolor": color,
                            "markerfacecolor": color,
                        },
                    )

                    caja["boxes"][0].set_facecolor(color)
                    caja["boxes"][0].set_alpha(0.65)

                ax.set_xticks([1, 2, 3])
                ax.set_xticklabels(nombres)
                ax.set_yscale("log")
                ax.set_ylabel(unidad)
                ax.set_title(titulo, fontweight="bold")
                ax.grid(axis="y", which="major", alpha=0.2)

            fig.suptitle(
                "Distribuciones iniciales por tipo de inmueble",
                fontsize=15,
                fontweight="bold",
            )

        return fig, pd.DataFrame(cobertura)


    fig_distribuciones, cobertura_graficos = graficar_precio_area(
        df_tratado
    )

    plt.show()
    display(cobertura_graficos)



def etapa_022():
    """Celda de código 22 del notebook original."""
    global revision_piso
    # ============================================================
    # 10.1. VERIFICACIÓN DE CEROS EN PISO POR TIPO
    # ============================================================

    revision_piso = (
        df_tratado.groupby("tipo_inmueble", observed=True)
        ["piso_departamento"]
        .agg(
            registros="size",
            ceros=lambda serie: serie.eq(0).sum(),
            nulos=lambda serie: serie.isna().sum(),
            positivos=lambda serie: serie.gt(0).sum(),
        )
        .reset_index()
    )

    display(revision_piso)



def etapa_024():
    """Celda de código 24 del notebook original."""
    global casos_revision, columnas_mostrar, identificar_casos_revision
    # ============================================================
    # 11.1. IDENTIFICACIÓN DE CASOS PARA REVISIÓN
    # ============================================================

    def identificar_casos_revision(
        datos: pd.DataFrame,
        n_extremos: int = 3,
    ) -> pd.DataFrame:
        """Selecciona casos para inspección sin modificar la base."""

        requeridas = [
            "id_anuncio",
            "tipo_inmueble",
            "precio_pen_pub",
            "area_total_m2",
        ]

        faltantes = sorted(set(requeridas) - set(datos.columns))

        if faltantes:
            raise ValueError(f"Faltan columnas requeridas: {faltantes}")

        if n_extremos < 1:
            raise ValueError("n_extremos debe ser mayor o igual a 1.")

        # Índice temporal único para identificar las filas con seguridad
        base = datos.copy().reset_index(drop=True)

        motivos = {indice: [] for indice in base.index}

        def registrar(indices, motivo):
            for indice in indices:
                motivos[indice].append(motivo)

        # Señales prioritarias de revisión
        registrar(
            base.index[base["precio_pen_pub"].le(1)],
            "Precio de S/1 o menos",
        )

        registrar(
            base.index[base["area_total_m2"].le(1)],
            "Área de 1 m² o menos",
        )

        # Extremos por tipo: selección exploratoria, no exclusión
        for tipo, grupo in base.groupby(
            "tipo_inmueble",
            dropna=False,
            observed=True,
        ):
            for variable in ["precio_pen_pub", "area_total_m2"]:
                valores = grupo[variable].dropna()

                registrar(
                    valores.nsmallest(n_extremos).index,
                    f"{variable}: entre los {n_extremos} menores de {tipo}",
                )

                registrar(
                    valores.nlargest(n_extremos).index,
                    f"{variable}: entre los {n_extremos} mayores de {tipo}",
                )

        seleccionados = [
            indice
            for indice, lista_motivos in motivos.items()
            if lista_motivos
        ]

        revision = base.loc[seleccionados].copy()

        revision["motivo_revision"] = [
            " | ".join(motivos[indice])
            for indice in seleccionados
        ]

        revision["estado_revision"] = "Pendiente"

        return (
            revision.sort_values(
                ["tipo_inmueble", "precio_pen_pub"],
                kind="stable",
            )
            .reset_index(drop=True)
        )


    casos_revision = identificar_casos_revision(
        df_tratado,
        n_extremos=3,
    )

    columnas_mostrar = [
        "id_anuncio",
        "portal",
        "tipo_inmueble",
        "distrito",
        "precio_pen_pub",
        "area_total_m2",
        "dormitorios",
        "banos",
        "motivo_revision",
    ]

    with pd.option_context(
        "display.max_rows", None,
        "display.max_columns", None,
        "display.max_colwidth", 150,
    ):
        display(casos_revision[columnas_mostrar])

    print(f"Registros seleccionados para revisión: {len(casos_revision)}")
    print(f"Registros conservados en df_tratado: {len(df_tratado)}")



def etapa_025():
    """Celda de código 25 del notebook original."""
    global resumen_revision, senalados_tipo, totales_tipo
    # ============================================================
    # 11.2. ALCANCE DE LA REVISIÓN
    # ============================================================

    totales_tipo = (
        df_tratado.groupby("tipo_inmueble", observed=True)
        .size()
        .rename("registros_base")
    )

    senalados_tipo = (
        casos_revision.groupby("tipo_inmueble", observed=True)
        .size()
        .rename("registros_senalados")
    )

    resumen_revision = (
        totales_tipo.to_frame()
        .join(senalados_tipo)
    )

    resumen_revision["registros_senalados"] = (
        resumen_revision["registros_senalados"]
        .fillna(0)
        .astype(int)
    )

    resumen_revision["senalados_pct"] = (
        resumen_revision["registros_senalados"]
        .div(resumen_revision["registros_base"])
        .mul(100)
        .round(2)
    )

    display(resumen_revision.reset_index())



def etapa_026():
    """Celda de código 26 del notebook original."""
    global casos_area, decisiones_areas
    # ============================================================
    # 11.3. DECISIONES SOBRE ÁREAS MENORES DE 5 M²
    # Contraste realizado con la base original de este proyecto.
    # ============================================================

    casos_area = (
        revision_numerica.loc[
            revision_numerica["variable"].eq("area_total_m2")
            & pd.to_numeric(
                revision_numerica["valor_original"], errors="coerce"
            ).between(0, 5, inclusive="neither")
        ]
        .drop_duplicates(["id_anuncio", "variable"])
        .copy()
    )

    decisiones_areas = casos_area[
        ["id_anuncio", "variable", "valor_original"]
    ].rename(columns={"valor_original": "valor_esperado"})

    decisiones_areas["accion"] = "no_verificado"
    decisiones_areas["valor_nuevo"] = np.nan
    decisiones_areas["evidencia"] = (
        "Área menor de 5 m² no verificada. Se contrastaron los textos "
        "y campos de superficie disponibles en la base original, "
        "sin identificar un reemplazo fiable para la unidad alquilada."
    )

    display(decisiones_areas)
    print(f"Áreas propuestas para reemplazar por NaN: {len(decisiones_areas)}")



def etapa_029():
    """Celda de código 29 del notebook original."""
    global decisiones_revision
    # ============================================================
    # 12.1. DECISIONES RESPALDADAS POR EVIDENCIA
    # ============================================================

    decisiones_revision = pd.DataFrame([
        {
            "id_anuncio": "adondevivir-146611227",
            "accion": "excluir",
            "variable": None,
            "valor_esperado": None,
            "valor_nuevo": None,
            "evidencia": (
                "La descripción indica 'Se vende'. "
                "No corresponde al alcance de alquileres."
            ),
        },
        {
            "id_anuncio": "adondevivir-150945833",
            "accion": "excluir",
            "variable": None,
            "valor_esperado": None,
            "valor_nuevo": None,
            "evidencia": (
                "La descripción especifica alquiler por semana. "
                "No corresponde a una oferta de alquiler mensual."
            ),
        },
        {
            "id_anuncio": "adondevivir-151444416",
            "accion": "corregir",
            "variable": "area_total_m2",
            "valor_esperado": 62520.0,
            "valor_nuevo": 62.52,
            "evidencia": (
                "La descripción indica explícitamente un área de 62.52 m²."
            ),
        },
        {
            "id_anuncio": "urbania-149292240",
            "accion": "corregir",
            "variable": "area_total_m2",
            "valor_esperado": 4756.0,
            "valor_nuevo": 47.56,
            "evidencia": (
                "La descripción detallada indica 47.56 m². "
                "Se prioriza frente al campo estructurado y al título, "
                "que contienen cifras inconsistentes."
            ),
        },
        {
            "id_anuncio": "adondevivir-146077408",
            "accion": "corregir",
            "variable": "tipo_inmueble",
            "valor_esperado": "cuarto",
            "valor_nuevo": "departamento",
            "evidencia": (
                "La descripción ofrece un departamento dúplex completo, "
                "con sala, cocina y tres dormitorios."
            ),
        },
        {
            "id_anuncio": "adondevivir-150915584",
            "accion": "corregir",
            "variable": "tipo_inmueble",
            "valor_esperado": "cuarto",
            "valor_nuevo": "departamento",
            "evidencia": (
                "La descripción ofrece un departamento completo "
                "de tres dormitorios."
            ),
        },
    ])

    display(decisiones_revision)



def etapa_030():
    """Celda de código 30 del notebook original."""
    global aplicar_decisiones, auditoria_revision, balance_revision, decisiones_bloque_12, df_revisado, excluidos_revision, ids_areas, np, pd, verificacion_areas
    # ============================================================
    # 12.2. APLICACIÓN CONTROLADA DE DECISIONES
    # ============================================================

    import numpy as np
    import pandas as pd


    def aplicar_decisiones(
        datos: pd.DataFrame,
        decisiones: pd.DataFrame,
    ):
        """Aplica decisiones documentadas sin modificar la base recibida."""

        # --------------------------------------------------------
        # 1. Validar estructura e identificadores
        # --------------------------------------------------------
        columnas_requeridas = {
            "id_anuncio",
            "accion",
            "variable",
            "valor_esperado",
            "valor_nuevo",
            "evidencia",
        }

        faltantes = columnas_requeridas - set(decisiones.columns)

        if faltantes:
            raise ValueError(
                f"Faltan columnas en las decisiones: {sorted(faltantes)}"
            )

        if datos["id_anuncio"].isna().any():
            raise ValueError("Hay registros sin id_anuncio.")

        if datos["id_anuncio"].duplicated().any():
            raise ValueError("Hay identificadores repetidos en la base.")

        if decisiones["id_anuncio"].isna().any():
            raise ValueError("Hay decisiones sin id_anuncio.")

        acciones_permitidas = {
            "corregir",
            "excluir",
            "invalidar_valor",
            "no_verificado",
        }

        if not decisiones["accion"].isin(acciones_permitidas).all():
            raise ValueError("Hay acciones no reconocidas en las decisiones.")

        evidencia_vacia = (
            decisiones["evidencia"].isna()
            | decisiones["evidencia"].astype(str).str.strip().eq("")
        )

        if evidencia_vacia.any():
            raise ValueError("Toda decisión debe incluir evidencia o motivo.")

        # Permitir cambios en varias variables del mismo anuncio,
        # pero no dos decisiones para el mismo campo.
        decisiones_campos = decisiones.loc[
            ~decisiones["accion"].eq("excluir")
        ]

        if decisiones_campos.duplicated(
            ["id_anuncio", "variable"]
        ).any():
            raise ValueError(
                "Hay decisiones repetidas para un mismo anuncio y variable."
            )

        decisiones_exclusion = decisiones.loc[
            decisiones["accion"].eq("excluir")
        ]

        if decisiones_exclusion["id_anuncio"].duplicated().any():
            raise ValueError("Hay exclusiones repetidas.")

        ids_excluir = set(decisiones_exclusion["id_anuncio"])

        if ids_excluir & set(decisiones_campos["id_anuncio"]):
            raise ValueError(
                "Un anuncio no puede excluirse y modificarse "
                "en la misma ronda."
            )

        base = datos.set_index("id_anuncio", drop=False)

        # --------------------------------------------------------
        # 2. Verificar todas las decisiones antes de aplicar cambios
        # --------------------------------------------------------
        for decision in decisiones.to_dict("records"):
            identificador = decision["id_anuncio"]

            if identificador not in base.index:
                raise ValueError(f"No se encontró: {identificador}")

            if decision["accion"] == "excluir":
                continue

            variable = decision["variable"]

            if variable not in base.columns or variable == "id_anuncio":
                raise ValueError(
                    f"Variable no válida para modificar: {variable}"
                )

            actual = base.at[identificador, variable]
            esperado = decision["valor_esperado"]

            coinciden = (
                (pd.isna(actual) and pd.isna(esperado))
                or (
                    pd.notna(actual)
                    and pd.notna(esperado)
                    and actual == esperado
                )
            )

            if not coinciden:
                raise ValueError(
                    f"{identificador} — {variable}: "
                    f"se esperaba {esperado!r}, "
                    f"pero se encontró {actual!r}."
                )

            if (
                decision["accion"] == "corregir"
                and pd.isna(decision["valor_nuevo"])
            ):
                raise ValueError(
                    "Para reemplazar por NaN utiliza "
                    "'invalidar_valor' o 'no_verificado'."
                )

        # --------------------------------------------------------
        # 3. Conservar los anuncios excluidos y sus motivos
        # --------------------------------------------------------
        excluidos = datos.loc[
            datos["id_anuncio"].isin(ids_excluir)
        ].copy()

        motivos_exclusion = decisiones_exclusion.set_index(
            "id_anuncio"
        )["evidencia"]

        excluidos["motivo_exclusion_revision"] = (
            excluidos["id_anuncio"].map(motivos_exclusion)
        )

        # --------------------------------------------------------
        # 4. Aplicar cambios y registrar la auditoría
        # --------------------------------------------------------
        resultado = datos.copy()
        registros_auditoria = []

        for decision in decisiones.to_dict("records"):
            identificador = decision["id_anuncio"]
            accion = decision["accion"]

            if accion == "excluir":
                variable = "pertenencia_base"
                anterior = "Incluido"
                nuevo = "Excluido"

            else:
                variable = decision["variable"]
                anterior = base.at[identificador, variable]

                nuevo = (
                    np.nan
                    if accion in {"invalidar_valor", "no_verificado"}
                    else decision["valor_nuevo"]
                )

                mascara = resultado["id_anuncio"].eq(identificador)
                resultado.loc[mascara, variable] = nuevo

            registros_auditoria.append({
                "id_anuncio": identificador,
                "accion": accion,
                "variable": variable,
                "valor_anterior": anterior,
                "valor_nuevo": nuevo,
                "evidencia": decision["evidencia"],
                "fuente_evidencia": (
                    "Cruce de textos y campos disponibles "
                    "en la base original"
                    if accion == "no_verificado"
                    else "Evidencia documentada de la base original"
                ),
            })

        resultado = resultado.loc[
            ~resultado["id_anuncio"].isin(ids_excluir)
        ].copy()

        auditoria = pd.DataFrame(
            registros_auditoria,
            columns=[
                "id_anuncio",
                "accion",
                "variable",
                "valor_anterior",
                "valor_nuevo",
                "evidencia",
                "fuente_evidencia",
            ],
        )

        # --------------------------------------------------------
        # 5. Balance de registros y campos tratados
        # --------------------------------------------------------
        balance = pd.DataFrame({
            "concepto": [
                "Registros de entrada",
                "Registros excluidos",
                "Registros conservados",
                "Anuncios corregidos o reclasificados",
                "Campos corregidos",
                "Campos invalidados por error confirmado",
                "Campos no verificados reemplazados por NaN",
            ],
            "cantidad": [
                len(datos),
                len(excluidos),
                len(resultado),
                decisiones.loc[
                    decisiones["accion"].eq("corregir"),
                    "id_anuncio",
                ].nunique(),
                int(decisiones["accion"].eq("corregir").sum()),
                int(decisiones["accion"].eq("invalidar_valor").sum()),
                int(decisiones["accion"].eq("no_verificado").sum()),
            ],
        })

        assert len(resultado) + len(excluidos) == len(datos)
        assert resultado["id_anuncio"].is_unique

        return resultado, excluidos, auditoria, balance


    # ============================================================
    # 6. COMBINAR Y APLICAR LAS DECISIONES DE ESTA RONDA
    # ============================================================

    # decisiones_revision: definida en el bloque 12.1.
    # decisiones_areas: definida en el bloque 11.3.
    decisiones_bloque_12 = pd.concat(
        [decisiones_revision, decisiones_areas],
        ignore_index=True,
    )

    (
        df_revisado,
        excluidos_revision,
        auditoria_revision,
        balance_revision,
    ) = aplicar_decisiones(
        datos=df_tratado,
        decisiones=decisiones_bloque_12,
    )

    display(balance_revision)


    # ============================================================
    # 7. COMPROBAR EL TRATAMIENTO DE LAS ÁREAS
    # ============================================================

    ids_areas = decisiones_areas["id_anuncio"]

    verificacion_areas = df_revisado.loc[
        df_revisado["id_anuncio"].isin(ids_areas),
        ["id_anuncio", "tipo_inmueble", "area_total_m2"],
    ].copy()

    assert len(verificacion_areas) == ids_areas.nunique()
    assert verificacion_areas["area_total_m2"].isna().all()

    print(f"Áreas reemplazadas por NaN: {len(verificacion_areas)}")
    print("Los anuncios correspondientes se conservaron.")

    with pd.option_context(
        "display.max_columns", None,
        "display.max_colwidth", 100,
    ):
        display(
            auditoria_revision.loc[
                auditoria_revision["accion"].eq("no_verificado")
            ]
        )



def etapa_033():
    """Celda de código 33 del notebook original."""
    global auditoria_segunda_ronda, balance_segunda_ronda, decisiones_segunda_ronda, df_revisado_2, excluidos_segunda_ronda
    # ============================================================
    # 13.1. DECISIONES ADICIONALES
    # ============================================================

    decisiones_segunda_ronda = pd.DataFrame(
        [
            (
                "urbania-148925658",
                "excluir", None, None, None,
                "La descripción ofrece una oficina flat de 163 m²; "
                "fuera del alcance residencial.",
            ),
            (
                "urbania-151024355",
                "excluir", None, None, None,
                "La descripción ofrece un departamento en venta.",
            ),
            (
                "urbania-151566481",
                "excluir", None, None, None,
                "La descripción indica venta de departamento en San Borja.",
            ),
            (
                "urbania-151566391",
                "corregir", "tipo_inmueble", "casa", "cuarto",
                "La descripción ofrece una habitación con baño compartido.",
            ),
            (
                "urbania-151090880",
                "corregir", "tipo_inmueble", "departamento", "cuarto",
                "La descripción ofrece una habitación amoblada.",
            ),
            (
                "urbania-149316037",
                "corregir", "tipo_inmueble", "casa", "departamento",
                "La descripción presenta un penthouse dúplex en el piso 7. "
                "El precio y la modalidad permanecen pendientes.",
            ),
            (
                "adondevivir-146574391",
                "corregir", "area_total_m2", 200.0, 20.0,
                "La descripción especifica habitaciones privadas de 20 m². "
                "Baños y estacionamientos pendientes de revisión.",
            ),
            (
                "adondevivir-147844512",
                "corregir", "area_total_m2", 10.0, 79.80,
                "La descripción indica explícitamente 79.80 m².",
            ),
            (
                "adondevivir-150251130",
                "corregir", "distrito", "carabayllo", "la molina",
                "Título y descripción sitúan el inmueble en Sol de La Molina. "
                "Modalidad mixta y ubicación geográfica pendientes de revisión.",
            ),
        ],
        columns=[
            "id_anuncio",
            "accion",
            "variable",
            "valor_esperado",
            "valor_nuevo",
            "evidencia",
        ],
    )


    # Reutilizar la función definida en el bloque 12
    (
        df_revisado_2,
        excluidos_segunda_ronda,
        auditoria_segunda_ronda,
        balance_segunda_ronda,
    ) = aplicar_decisiones(
        df_revisado,
        decisiones_segunda_ronda,
    )

    display(balance_segunda_ronda)

    with pd.option_context(
        "display.max_columns", None,
        "display.max_colwidth", 120,
    ):
        display(auditoria_segunda_ronda)



def etapa_034():
    """Celda de código 34 del notebook original."""
    global casos_pendientes, ids_primera_ronda
    # ============================================================
    # RECONSTRUIR LOS CASOS PENDIENTES DE LA PRIMERA RONDA
    # ============================================================

    # Incluye las decisiones originales y las áreas tratadas.
    ids_primera_ronda = decisiones_bloque_12["id_anuncio"].unique()

    casos_pendientes = casos_revision.loc[
        ~casos_revision["id_anuncio"].isin(ids_primera_ronda)
    ].copy()

    print(
        "Casos de la selección inicial que continúan en seguimiento:",
        len(casos_pendientes),
    )



def etapa_035():
    """Celda de código 35 del notebook original."""
    global auditoria_acumulada, excluidos_acumulados_revision, ids_corregidos, seguimiento_revision
    # ============================================================
    # 13.2. AUDITORÍA ACUMULADA Y SEGUIMIENTO
    # ============================================================

    auditoria_acumulada = pd.concat(
        [
            auditoria_revision.assign(ronda=1),
            auditoria_segunda_ronda.assign(ronda=2),
        ],
        ignore_index=True,
    )

    excluidos_acumulados_revision = pd.concat(
        [
            excluidos_revision,
            excluidos_segunda_ronda,
        ],
        ignore_index=True,
    )

    # Actualizar los 30 casos pendientes con sus valores actuales.
    # Los excluidos ya no forman parte de la base de trabajo.
    seguimiento_revision = df_revisado_2.loc[
        df_revisado_2["id_anuncio"].isin(
            casos_pendientes["id_anuncio"]
        )
    ].copy()

    ids_corregidos = decisiones_segunda_ronda.loc[
        decisiones_segunda_ronda["accion"].eq("corregir"),
        "id_anuncio",
    ]

    seguimiento_revision["estado_revision"] = np.where(
        seguimiento_revision["id_anuncio"].isin(ids_corregidos),
        "Corrección aplicada; verificar cierre del caso",
        "Pendiente de evidencia o validación",
    )

    print("COMPOSICIÓN ACTUAL")
    display(
        df_revisado_2["tipo_inmueble"]
        .value_counts()
        .rename_axis("tipo_inmueble")
        .reset_index(name="registros")
    )

    print(
        "Casos de esta ronda que permanecen en seguimiento:",
        len(seguimiento_revision),
    )



def etapa_038():
    """Celda de código 38 del notebook original."""
    global alertas_ampliadas, generar_alertas_ampliadas, limites_revision
    # ============================================================
    # 14.1. AUDITORÍA AMPLIADA SIN MODIFICAR LA BASE
    # ============================================================

    def generar_alertas_ampliadas(datos: pd.DataFrame):
        """Identifica señales de revisión y documenta sus criterios."""

        requeridas = [
            "id_anuncio", "portal", "tipo_inmueble",
            "precio_pen_pub", "area_total_m2", "dormitorios",
            "estacionamientos", "piso_departamento", "cant_pisos",
        ]

        faltantes = sorted(set(requeridas) - set(datos.columns))
        if faltantes:
            raise ValueError(f"Faltan columnas: {faltantes}")

        base = datos.reset_index(drop=True).copy()
        alertas = []
        limites = []

        def registrar(mascara, variable, motivo):
            seleccion = base.loc[
                mascara.fillna(False),
                ["id_anuncio", "portal", "tipo_inmueble"],
            ].copy()

            seleccion["variable"] = variable
            seleccion["valor_observado"] = base.loc[
                seleccion.index, variable
            ]
            seleccion["motivo"] = motivo

            alertas.append(seleccion)

        # 1. Señales directas de revisión
        registrar(
            base["precio_pen_pub"].le(1),
            "precio_pen_pub",
            "Precio de S/1 o menos",
        )

        registrar(
            base["area_total_m2"].le(1),
            "area_total_m2",
            "Área de 1 m² o menos",
        )

        # 2. Extremos relativos dentro de cada tipo
        for tipo, grupo in base.groupby(
            "tipo_inmueble", observed=True, dropna=False
        ):
            for variable in ["precio_pen_pub", "area_total_m2"]:
                valores = grupo[variable].dropna()

                if valores.empty:
                    continue

                p01 = valores.quantile(0.01)
                p99 = valores.quantile(0.99)

                limites.append({
                    "tipo_inmueble": tipo,
                    "variable": variable,
                    "datos_disponibles": len(valores),
                    "p01": p01,
                    "p99": p99,
                })

                pertenece = base.index.isin(grupo.index)

                registrar(
                    pertenece & base[variable].lt(p01),
                    variable,
                    "Inferior al P01 de su tipo",
                )

                registrar(
                    pertenece & base[variable].gt(p99),
                    variable,
                    "Superior al P99 de su tipo",
                )

        # 3. Posible mezcla entre habitación y vivienda completa
        registrar(
            base["tipo_inmueble"].eq("cuarto")
            & base["dormitorios"].gt(1),
            "dormitorios",
            "Habitación con más de un dormitorio",
        )

        # 4. Fracciones en variables de conteo
        # No incluimos baños: podrían existir medios baños.
        for variable in [
            "dormitorios",
            "estacionamientos",
            "piso_departamento",
            "cant_pisos",
        ]:
            valores = base[variable]

            es_entero = pd.Series(
                np.isclose(
                    valores.to_numpy(dtype=float),
                    np.round(valores.to_numpy(dtype=float)),
                    rtol=0,
                    atol=1e-8,
                    equal_nan=True,
                ),
                index=base.index,
            )

            registrar(
                valores.notna() & ~es_entero,
                variable,
                "Valor fraccionario en variable de conteo",
            )

        # 5. Revisar ceros heredados de clasificaciones anteriores
        aplica_piso = base["tipo_inmueble"].isin(
            ["departamento", "cuarto"]
        )

        registrar(
            aplica_piso & base["piso_departamento"].eq(0),
            "piso_departamento",
            "Piso cero: verificar planta baja o código heredado",
        )

        # 6. Coherencia entre piso y altura de la infraestructura
        registrar(
            aplica_piso
            & base["piso_departamento"].notna()
            & base["cant_pisos"].notna()
            & base["piso_departamento"].gt(base["cant_pisos"]),
            "piso_departamento",
            "Piso superior a cant_pisos: verificar ambas definiciones",
        )

        return (
            pd.concat(alertas, ignore_index=True),
            pd.DataFrame(limites),
        )


    alertas_ampliadas, limites_revision = generar_alertas_ampliadas(
        df_revisado_2
    )

    print("REFERENCIAS UTILIZADAS PARA LA REVISIÓN")
    display(limites_revision.round(2))



def etapa_039():
    """Celda de código 39 del notebook original."""
    global base_resumen, ids_senalados, resumen_alertas, resumen_por_tipo
    # ============================================================
    # 14.2. RESUMEN DE LA AUDITORÍA
    # ============================================================

    resumen_alertas = (
        alertas_ampliadas
        .groupby(["variable", "motivo"], dropna=False)
        .agg(anuncios=("id_anuncio", "nunique"))
        .reset_index()
        .sort_values("anuncios", ascending=False)
    )

    ids_senalados = alertas_ampliadas["id_anuncio"].unique()

    base_resumen = df_revisado_2.assign(
        tiene_alerta=df_revisado_2["id_anuncio"].isin(ids_senalados)
    )

    resumen_por_tipo = (
        base_resumen
        .groupby("tipo_inmueble", observed=True)
        .agg(
            registros=("id_anuncio", "size"),
            anuncios_con_alerta=("tiene_alerta", "sum"),
        )
        .reset_index()
    )

    resumen_por_tipo["porcentaje_con_alerta"] = (
        resumen_por_tipo["anuncios_con_alerta"]
        .div(resumen_por_tipo["registros"])
        .mul(100)
        .round(2)
    )

    display(resumen_alertas)
    display(resumen_por_tipo)

    print(f"Alertas generadas: {len(alertas_ampliadas):,}")
    print(f"Anuncios distintos señalados: {len(ids_senalados):,}")
    print(f"Registros en la base: {len(df_revisado_2):,}")



def etapa_041():
    """Celda de código 41 del notebook original."""
    global consolidar_revision, revision_consolidada
    # ============================================================
    # 15. CONSOLIDACIÓN Y PRIORIZACIÓN DE CASOS PARA REVISIÓN
    # ============================================================

    def consolidar_revision(
        datos: pd.DataFrame,
        alertas: pd.DataFrame,
        seguimiento_previo: pd.DataFrame,
    ) -> pd.DataFrame:
        """Integra alertas nuevas y seguimiento previo sin modificar datos."""

        if datos["id_anuncio"].duplicated().any():
            raise ValueError("La base contiene identificadores repetidos.")

        # Una fila de motivos por anuncio
        detalle = alertas.copy()
        detalle["detalle_alerta"] = (
            detalle["variable"] + ": " + detalle["motivo"]
        )

        resumen = (
            detalle.groupby("id_anuncio")
            .agg(
                cantidad_alertas=("motivo", "size"),
                motivos_actuales=(
                    "detalle_alerta",
                    lambda serie: " | ".join(dict.fromkeys(serie)),
                ),
            )
            .reset_index()
        )

        # Reglas que requieren revisión antes que los extremos estadísticos
        motivos_prioritarios = {
            "Precio de S/1 o menos",
            "Área de 1 m² o menos",
            "Habitación con más de un dormitorio",
            "Valor fraccionario en variable de conteo",
            "Piso cero: verificar planta baja o código heredado",
            "Piso superior a cant_pisos: verificar ambas definiciones",
        }

        ids_prioritarios = set(
            alertas.loc[
                alertas["motivo"].isin(motivos_prioritarios),
                "id_anuncio",
            ]
        )

        ids_previos = set(seguimiento_previo["id_anuncio"])
        ids_actuales = set(alertas["id_anuncio"])
        ids_revisar = ids_previos | ids_actuales

        # Trabajamos siempre con los valores de la base más reciente
        revision = datos.loc[
            datos["id_anuncio"].isin(ids_revisar)
        ].copy()

        revision = revision.merge(
            resumen,
            on="id_anuncio",
            how="left",
            validate="one_to_one",
        )

        revision["cantidad_alertas"] = (
            revision["cantidad_alertas"].fillna(0).astype(int)
        )
        revision["motivos_actuales"] = (
            revision["motivos_actuales"]
            .fillna("Sin alertas de las reglas actuales")
        )

        revision["seguimiento_previo"] = (
            revision["id_anuncio"].isin(ids_previos)
        )

        revision["prioridad_revision"] = np.select(
            [
                revision["id_anuncio"].isin(ids_prioritarios),
                revision["seguimiento_previo"],
            ],
            [
                "1. Revisar coherencia o valor",
                "2. Completar seguimiento previo",
            ],
            default="3. Revisar extremos estadísticos",
        )

        return revision.sort_values(
            [
                "prioridad_revision",
                "cantidad_alertas",
                "tipo_inmueble",
                "id_anuncio",
            ],
            ascending=[True, False, True, True],
        ).reset_index(drop=True)


    revision_consolidada = consolidar_revision(
        datos=df_revisado_2,
        alertas=alertas_ampliadas,
        seguimiento_previo=seguimiento_revision,
    )

    display(
        revision_consolidada
        .groupby("prioridad_revision")
        .size()
        .rename("anuncios")
        .reset_index()
    )

    print(f"Total de anuncios en revisión: {len(revision_consolidada):,}")
    print(f"Registros en la base: {len(df_revisado_2):,}")



def etapa_042():
    """Celda de código 42 del notebook original."""
    global columnas_revision, revision_prioritaria
    # ============================================================
    # 15.1. MOSTRAR CASOS PRIORITARIOS
    # ============================================================

    columnas_revision = [
        "id_anuncio",
        "portal",
        "tipo_inmueble",
        "distrito",
        "precio_pen_pub",
        "area_total_m2",
        "dormitorios",
        "banos",
        "piso_departamento",
        "cant_pisos",
        "motivos_actuales",
        "seguimiento_previo",
    ]

    revision_prioritaria = revision_consolidada.loc[
        revision_consolidada["prioridad_revision"].eq(
            "1. Revisar coherencia o valor"
        ),
        columnas_revision,
    ]

    print(revision_prioritaria.to_string(index=False))



def etapa_044():
    """Celda de código 44 del notebook original."""
    global auditoria_pisos, auditoria_total, balance_pisos, decisiones_pisos, df_revisado_3, excluidos_ronda_pisos
    # ============================================================
    # 16. CORRECCIONES DE PISO RESPALDADAS POR LA DESCRIPCIÓN
    # ============================================================

    decisiones_pisos = pd.DataFrame([
        {
            "id_anuncio": "urbania-149316037",
            "accion": "corregir",
            "variable": "piso_departamento",
            "valor_esperado": 0.0,
            "valor_nuevo": 7.0,
            "evidencia": (
                "La descripción sitúa explícitamente el penthouse "
                "en el piso 7."
            ),
        },
        {
            "id_anuncio": "urbania-151566391",
            "accion": "corregir",
            "variable": "piso_departamento",
            "valor_esperado": 0.0,
            "valor_nuevo": 3.0,
            "evidencia": (
                "La descripción ofrece una habitación en el tercer piso."
            ),
        },
    ])

    (
        df_revisado_3,
        excluidos_ronda_pisos,
        auditoria_pisos,
        balance_pisos,
    ) = aplicar_decisiones(
        df_revisado_2,
        decisiones_pisos,
    )

    display(balance_pisos)
    display(auditoria_pisos)

    # Auditoría acumulada de las tres rondas
    auditoria_total = pd.concat(
        [
            auditoria_revision.assign(ronda=1),
            auditoria_segunda_ronda.assign(ronda=2),
            auditoria_pisos.assign(ronda=3),
        ],
        ignore_index=True,
    )



def etapa_045():
    """Celda de código 45 del notebook original."""
    global pisos_actualizados, revision_prioritaria_actualizada, ruta_revision
    # ============================================================
    # 16.1. EXPORTAR LOS CASOS PRIORITARIOS SIN TRUNCAMIENTO
    # ============================================================

    revision_prioritaria_actualizada = revision_prioritaria.copy()

    pisos_actualizados = df_revisado_3.set_index(
        "id_anuncio"
    )["piso_departamento"]

    revision_prioritaria_actualizada["piso_departamento"] = (
        revision_prioritaria_actualizada["id_anuncio"]
        .map(pisos_actualizados)
    )

    # Los motivos corresponden a la auditoría previa a estas correcciones.
    revision_prioritaria_actualizada = (
        revision_prioritaria_actualizada.rename(
            columns={"motivos_actuales": "motivos_detectados_bloque_14"}
        )
    )

    ruta_revision = CARPETA_PROYECTO / "revision_prioritaria_completa.csv"

    revision_prioritaria_actualizada.to_csv(
        ruta_revision,
        index=False,
        encoding="utf-8-sig",
    )

    print(f"Registros exportados: {len(revision_prioritaria_actualizada)}")
    print(f"Archivo: {ruta_revision}")



def etapa_047():
    """Celda de código 47 del notebook original."""
    global ajustes_unidad, aplicar_ajustes_por_campo, auditoria_total_4, auditoria_unidad, df_revisado_4
    # ============================================================
    # 17. COHERENCIA DE LA UNIDAD ALQUILADA
    # ============================================================

    ajustes_unidad = pd.DataFrame(
        [
            (
                "adondevivir-143288288",
                "dormitorios", 3.0, 1.0,
                "La descripción ofrece una habitación unipersonal.",
            ),
            (
                "adondevivir-150544031",
                "dormitorios", 3.0, 1.0,
                "La descripción especifica renta mensual de una habitación.",
            ),
            (
                "adondevivir-151505099",
                "dormitorios", 2.0, 1.0,
                "La descripción ofrece una habitación dentro de un departamento.",
            ),
            (
                "adondevivir-150544031",
                "area_total_m2", 103.0, np.nan,
                "Los 103 m² describen el departamento completo. "
                "No se informa el área de la habitación alquilada.",
            ),
            (
                "adondevivir-151542515",
                "area_total_m2", 69.0, np.nan,
                "Los 69 m² describen el departamento completo. "
                "No se informa el área de cada habitación.",
            ),
        ],
        columns=[
            "id_anuncio",
            "variable",
            "valor_esperado",
            "valor_nuevo",
            "evidencia",
        ],
    )


    def aplicar_ajustes_por_campo(
        datos: pd.DataFrame,
        ajustes: pd.DataFrame,
    ):
        """Aplica cambios documentados por anuncio y variable."""

        if datos["id_anuncio"].isna().any():
            raise ValueError("Existen identificadores nulos.")

        if datos["id_anuncio"].duplicated().any():
            raise ValueError("Existen identificadores repetidos.")

        if ajustes.duplicated(["id_anuncio", "variable"]).any():
            raise ValueError("Hay decisiones repetidas para el mismo campo.")

        base = datos.set_index("id_anuncio", drop=False)

        # Validar todos los cambios antes de modificar la copia
        for ajuste in ajustes.to_dict("records"):
            identificador = ajuste["id_anuncio"]
            variable = ajuste["variable"]

            if identificador not in base.index:
                raise ValueError(f"No se encontró: {identificador}")

            if variable not in base.columns:
                raise ValueError(f"No existe la variable: {variable}")

            actual = base.at[identificador, variable]

            if pd.isna(actual) or actual != ajuste["valor_esperado"]:
                raise ValueError(
                    f"{identificador}, {variable}: "
                    f"valor esperado {ajuste['valor_esperado']}; "
                    f"valor encontrado {actual}."
                )

        resultado = datos.copy()
        registros = []

        for ajuste in ajustes.to_dict("records"):
            mascara = resultado["id_anuncio"].eq(ajuste["id_anuncio"])

            resultado.loc[
                mascara, ajuste["variable"]
            ] = ajuste["valor_nuevo"]

            registros.append({
                "id_anuncio": ajuste["id_anuncio"],
                "accion": (
                    "invalidar_valor"
                    if pd.isna(ajuste["valor_nuevo"])
                    else "corregir"
                ),
                "variable": ajuste["variable"],
                "valor_anterior": ajuste["valor_esperado"],
                "valor_nuevo": ajuste["valor_nuevo"],
                "evidencia": ajuste["evidencia"],
                "fuente_evidencia": "Descripción de la base original",
            })

        return resultado, pd.DataFrame(registros)


    df_revisado_4, auditoria_unidad = aplicar_ajustes_por_campo(
        df_revisado_3,
        ajustes_unidad,
    )

    auditoria_total_4 = pd.concat(
        [
            auditoria_total,
            auditoria_unidad.assign(ronda=4),
        ],
        ignore_index=True,
    )

    display(auditoria_unidad)

    print(f"Registros conservados: {len(df_revisado_4):,}")
    print(f"Campos modificados: {len(auditoria_unidad)}")
    print(
        "Anuncios afectados:",
        auditoria_unidad["id_anuncio"].nunique(),
    )
    print(
        "Áreas faltantes:",
        df_revisado_4["area_total_m2"].isna().sum(),
    )



def etapa_048():
    """Celda de código 48 del notebook original."""
    global alertas_actualizadas, limites_actualizados, resumen_actualizado
    # ============================================================
    # 17.1. ACTUALIZAR ALERTAS DESPUÉS DE LAS CORRECCIONES
    # ============================================================

    alertas_actualizadas, limites_actualizados = (
        generar_alertas_ampliadas(df_revisado_4)
    )

    resumen_actualizado = (
        alertas_actualizadas
        .groupby(["variable", "motivo"])
        .agg(anuncios=("id_anuncio", "nunique"))
        .reset_index()
        .sort_values("anuncios", ascending=False)
    )

    display(resumen_actualizado)



def etapa_049():
    """Celda de código 49 del notebook original."""
    global auditoria_dormitorios, auditoria_total_5, balance_dormitorios, decisiones_dormitorios, df_revisado_5, excluidos_ronda_dormitorios, mascara_pendientes
    # ============================================================
    # 17.2. CORRECCIÓN DOCUMENTADA DE DORMITORIOS EN HABITACIONES
    # ============================================================

    decisiones_dormitorios = pd.DataFrame(
        [
            (
                "adondevivir-151542515", 3.0,
                "La descripción ofrece habitaciones por separado: "
                "dos con baño compartido y una con baño propio."
            ),
            (
                "adondevivir-145812874", 3.0,
                "La descripción ofrece habitaciones individuales amobladas "
                "con baño incorporado dentro de una casa familiar."
            ),
            (
                "adondevivir-151560922", 3.0,
                "La descripción enumera tres habitaciones disponibles "
                "con opciones distintas; no ofrece las tres como una unidad."
            ),
            (
                "adondevivir-59438669", 4.0,
                "La descripción ofrece habitaciones amobladas para "
                "estudiantes, con espacios comunes compartidos."
            ),
            (
                "adondevivir-151467803", 3.0,
                "La descripción presenta cuarto 1, cuarto 2 y cuarto 3 "
                "como opciones separadas e indica ocupación individual."
            ),
            (
                "adondevivir-151449736", 2.0,
                "La descripción indica expresamente un alquiler "
                "por cada habitación; ambas comparten un baño."
            ),
            (
                "babilonia-162246", 3.0,
                "La descripción ofrece una habitación individual y "
                "enumera tres habitaciones disponibles con baño privado."
            ),
        ],
        columns=["id_anuncio", "valor_esperado", "evidencia"],
    )

    decisiones_dormitorios["accion"] = "corregir"
    decisiones_dormitorios["variable"] = "dormitorios"
    decisiones_dormitorios["valor_nuevo"] = 1.0

    # Reutilizar la función del bloque 12.2.
    (
        df_revisado_5,
        excluidos_ronda_dormitorios,
        auditoria_dormitorios,
        balance_dormitorios,
    ) = aplicar_decisiones(
        datos=df_revisado_4,
        decisiones=decisiones_dormitorios,
    )

    # Mantener acumulada la trazabilidad.
    auditoria_total_5 = pd.concat(
        [auditoria_total_4, auditoria_dormitorios.assign(ronda=5)],
        ignore_index=True,
    )

    # Verificar cuántos casos siguen sin resolver.
    mascara_pendientes = (
        df_revisado_5["tipo_inmueble"].eq("cuarto")
        & df_revisado_5["dormitorios"].gt(1)
    )

    display(balance_dormitorios)

    print(
        "Habitaciones con dormitorios aún pendientes:",
        int(mascara_pendientes.sum()),
    )

    display(
        auditoria_dormitorios[
            ["id_anuncio", "variable", "valor_anterior", "valor_nuevo"]
        ]
    )



def etapa_050():
    """Celda de código 50 del notebook original."""
    global _, auditoria_dormitorios_no_verificados, auditoria_total_6, balance_dormitorios_final, decisiones_dormitorios_no_verificados, df_dormitorios_verificados, df_revisado_6, excluidos_dormitorios_revision, excluidos_dormitorios_total, mascara, sin_dormitorios
    # ============================================================
    # 17.3. DORMITORIOS NO VERIFICADOS Y CRITERIO DE INCLUSIÓN
    # ============================================================

    # Casos contrastados previamente: no hay descripción disponible
    # para determinar cuántos dormitorios tiene la unidad alquilada.
    mascara = (
        df_revisado_5["tipo_inmueble"].eq("cuarto")
        & df_revisado_5["dormitorios"].gt(1)
    )

    decisiones_dormitorios_no_verificados = (
        df_revisado_5.loc[mascara, ["id_anuncio", "dormitorios"]]
        .rename(columns={"dormitorios": "valor_esperado"})
        .copy()
    )

    decisiones_dormitorios_no_verificados["accion"] = "no_verificado"
    decisiones_dormitorios_no_verificados["variable"] = "dormitorios"
    decisiones_dormitorios_no_verificados["valor_nuevo"] = np.nan
    decisiones_dormitorios_no_verificados["evidencia"] = (
        "Anuncio clasificado como habitación con varios dormitorios. "
        "El contraste con la base original no permite verificar "
        "el número correspondiente a la unidad alquilada. "
        "No se asigna un dormitorio por suposición."
    )

    # 1. Registrar el valor original y sustituirlo por NaN.
    (
        df_dormitorios_verificados,
        _,
        auditoria_dormitorios_no_verificados,
        _,
    ) = aplicar_decisiones(
        datos=df_revisado_5,
        decisiones=decisiones_dormitorios_no_verificados,
    )

    # 2. Aplicar el mismo criterio de inclusión del bloque 8.
    sin_dormitorios = df_dormitorios_verificados["dormitorios"].isna()

    excluidos_dormitorios_revision = (
        df_dormitorios_verificados.loc[sin_dormitorios].copy()
    )

    excluidos_dormitorios_revision["motivo_exclusion"] = (
        "Dormitorios no verificables tras revisión; "
        "no cumple el criterio de inclusión del bloque 8."
    )

    df_revisado_6 = (
        df_dormitorios_verificados.loc[~sin_dormitorios].copy()
    )

    # 3. Acumular auditoría y exclusiones por dormitorios.
    auditoria_total_6 = pd.concat(
        [
            auditoria_total_5,
            auditoria_dormitorios_no_verificados.assign(ronda=6),
        ],
        ignore_index=True,
    )

    excluidos_dormitorios_total = pd.concat(
        [excluidos_dormitorios, excluidos_dormitorios_revision],
        ignore_index=True,
    )

    # 4. Verificaciones y balance.
    assert (
        len(df_revisado_5)
        == len(df_revisado_6) + len(excluidos_dormitorios_revision)
    )
    assert df_revisado_6["dormitorios"].notna().all()
    assert excluidos_dormitorios_total["id_anuncio"].is_unique

    balance_dormitorios_final = pd.DataFrame({
        "concepto": [
            "Registros de entrada",
            "Dormitorios no verificados reemplazados por NaN",
            "Registros excluidos por dormitorios no verificables",
            "Registros conservados",
            "Exclusiones acumuladas por dormitorios",
        ],
        "cantidad": [
            len(df_revisado_5),
            len(decisiones_dormitorios_no_verificados),
            len(excluidos_dormitorios_revision),
            len(df_revisado_6),
            len(excluidos_dormitorios_total),
        ],
    })

    display(balance_dormitorios_final)



def etapa_051():
    """Celda de código 51 del notebook original."""
    global auditoria_coherencia, auditoria_total_7, balance_coherencia, decisiones_coherencia, df_eda, excluidos_coherencia, piso_confirmado
    # ============================================================
    # 18. TRATAMIENTO POR CAMPO Y BASE DE TRABAJO DEL EDA
    # ============================================================

    decisiones_coherencia = pd.DataFrame(
        [
            (
                "adondevivir-145353217",
                "no_verificado",
                "precio_pen_pub",
                1.0,
                np.nan,
                "Precio registrado de S/1. La descripción y los campos "
                "monetarios disponibles no permiten verificar "
                "un importe mensual real.",
            ),
            (
                "urbania-65949884",
                "no_verificado",
                "precio_pen_pub",
                1.0,
                np.nan,
                "Precio registrado de S/1. La información original "
                "no proporciona un importe mensual verificable.",
            ),
            (
                "adondevivir-151060973",
                "no_verificado",
                "piso_departamento",
                7.0,
                np.nan,
                "Piso 7 incompatible con cant_pisos=4. "
                "El texto disponible no permite confirmar "
                "el piso de ubicación.",
            ),
            (
                "adondevivir-151060973",
                "no_verificado",
                "cant_pisos",
                4.0,
                np.nan,
                "Total de 4 pisos incompatible con piso_departamento=7. "
                "La información disponible no permite confirmar "
                "el número de pisos del edificio.",
            ),
            (
                "adondevivir-151463156",
                "invalidar_valor",
                "cant_pisos",
                2.0,
                np.nan,
                "La descripción confirma ubicación en piso 7 "
                "y describe dos niveles del dúplex. "
                "Los dos niveles no representan el total de pisos "
                "del edificio; ese total no está verificado.",
            ),
        ],
        columns=[
            "id_anuncio",
            "accion",
            "variable",
            "valor_esperado",
            "valor_nuevo",
            "evidencia",
        ],
    )

    # La función admite varias decisiones para un mismo anuncio,
    # siempre que correspondan a variables diferentes.
    (
        df_eda,
        excluidos_coherencia,
        auditoria_coherencia,
        balance_coherencia,
    ) = aplicar_decisiones(
        datos=df_revisado_6,
        decisiones=decisiones_coherencia,
    )

    # Conservar todas las modificaciones acumuladas.
    auditoria_total_7 = pd.concat(
        [
            auditoria_total_6,
            auditoria_coherencia.assign(ronda=7),
        ],
        ignore_index=True,
    )

    # Este bloque modifica campos, no retira anuncios.
    assert len(df_eda) == len(df_revisado_6)
    assert excluidos_coherencia.empty

    # Comprobar que el piso respaldado por la descripción se conserva.
    piso_confirmado = df_eda.loc[
        df_eda["id_anuncio"].eq("adondevivir-151463156"),
        "piso_departamento",
    ]
    assert piso_confirmado.eq(7).all()

    display(balance_coherencia)

    display(
        auditoria_coherencia[
            [
                "id_anuncio",
                "accion",
                "variable",
                "valor_anterior",
                "valor_nuevo",
            ]
        ]
    )



def etapa_053():
    """Celda de código 53 del notebook original."""
    global auditoria_banos, auditoria_total_8, balance_banos, decision, decisiones_banos, df_eda, df_eda_banos, excluidos_revision_banos, valor
    # ============================================================
    # 18.1. TRATAMIENTO DE INCONSISTENCIAS DE BAÑOS
    # ============================================================

    decisiones_banos = pd.DataFrame(
        [
            (
                "adondevivir-150394681",
                "banos",
                1.0,
                "El total registrado es 1 y los baños compartidos son 2. "
                "La descripción dice 'varios baños para compartir', "
                "sin confirmar una cantidad exacta.",
            ),
            (
                "adondevivir-150394681",
                "banos_compartidos",
                2.0,
                "La descripción confirma baños compartidos, "
                "pero no permite verificar que sean exactamente 2.",
            ),
            (
                "babilonia-160333",
                "banos",
                0.0,
                "La descripción contiene cantidades contradictorias: "
                "'Baños: 1' y '0 baños', además de referencias "
                "a acondicionar el baño. Cantidad no verificable.",
            ),
            (
                "babilonia-160333",
                "banos_propios",
                1.0,
                "El valor 1 no puede confirmarse porque la descripción "
                "es contradictoria sobre la existencia y cantidad "
                "de baños del departamento.",
            ),
        ],
        columns=[
            "id_anuncio",
            "variable",
            "valor_esperado",
            "evidencia",
        ],
    )

    decisiones_banos["accion"] = "no_verificado"
    decisiones_banos["valor_nuevo"] = np.nan

    (
        df_eda_banos,
        excluidos_revision_banos,
        auditoria_banos,
        balance_banos,
    ) = aplicar_decisiones(
        datos=df_eda,
        decisiones=decisiones_banos,
    )

    # Conservar la auditoría acumulada.
    auditoria_total_8 = pd.concat(
        [
            auditoria_total_7,
            auditoria_banos.assign(ronda=8),
        ],
        ignore_index=True,
    )

    # Verificar que solo cambiaron los campos indicados.
    assert len(df_eda_banos) == len(df_eda)
    assert excluidos_revision_banos.empty

    for decision in decisiones_banos.to_dict("records"):
        valor = df_eda_banos.loc[
            df_eda_banos["id_anuncio"].eq(decision["id_anuncio"]),
            decision["variable"],
        ]
        assert valor.isna().all()

    # Los siguientes bloques utilizarán esta versión actualizada.
    df_eda = df_eda_banos.copy()

    display(balance_banos)

    display(
        auditoria_banos[
            [
                "id_anuncio",
                "variable",
                "valor_anterior",
                "valor_nuevo",
                "accion",
            ]
        ]
    )



def etapa_055():
    """Celda de código 55 del notebook original."""
    global cobertura_area_precio, fig_area_precio, graficar_area_precio
    # ============================================================
    # 19. RELACIÓN ENTRE ÁREA Y PRECIO POR TIPO DE INMUEBLE
    # ============================================================

    def graficar_area_precio(datos):
        tipos = ["casa", "cuarto", "departamento"]
        nombres = ["Casas", "Habitaciones", "Departamentos"]
        colores = ["#256D85", "#D99A36", "#42958C"]

        fig, axes = plt.subplots(
            1, 3, figsize=(15, 5),
            sharex=True, sharey=True,
            layout="constrained",
        )

        cobertura = []

        for ax, tipo, nombre, color in zip(
            axes, tipos, nombres, colores
        ):
            grupo = datos.loc[datos["tipo_inmueble"].eq(tipo)]

            # Solo valores positivos y finitos para los ejes logarítmicos
            validos = (
                grupo["area_total_m2"].gt(0)
                & grupo["precio_pen_pub"].gt(0)
                & np.isfinite(grupo["area_total_m2"])
                & np.isfinite(grupo["precio_pen_pub"])
            )
            muestra = grupo.loc[validos]

            ax.scatter(
                muestra["area_total_m2"],
                muestra["precio_pen_pub"],
                s=18, alpha=0.35, color=color,
                edgecolors="none",
            )

            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_title(f"{nombre} · n = {len(muestra):,}")
            ax.set_xlabel("Área total (m²) · escala logarítmica")
            ax.grid(alpha=0.15)

            cobertura.append({
                "tipo_inmueble": tipo,
                "registros": len(grupo),
                "graficados": len(muestra),
                "no_graficados": len(grupo) - len(muestra),
                "cobertura_pct": round(
                    100 * len(muestra) / len(grupo), 2
                ) if len(grupo) else np.nan,
            })

        axes[0].set_ylabel("Alquiler ofertado (S/) · escala logarítmica")
        fig.suptitle(
            "Relación entre superficie y alquiler ofertado",
            fontsize=15, fontweight="bold",
        )

        return fig, pd.DataFrame(cobertura)


    fig_area_precio, cobertura_area_precio = graficar_area_precio(df_eda)

    plt.show()
    display(cobertura_area_precio)



def etapa_057():
    """Celda de código 57 del notebook original."""
    global auditoria_precios, auditoria_total_9, balance_precios, casos_conservados, decisiones_precios, df_eda_actualizado, evidencia, excluidos_ventas, filas_decisiones, identificador, ids_precio_no_verificado, precio, precios_no_verificados, ventas_confirmadas
    # ============================================================
    # 20. VENTAS CONFIRMADAS Y PRECIOS NO VERIFICADOS
    # ============================================================

    ventas_confirmadas = {
        "adondevivir-151370638":
            "La descripción indica precio de venta.",
        "adondevivir-150041850":
            "La descripción ofrece un departamento en venta en Breña.",
        "adondevivir-150077229":
            "La descripción ofrece un departamento en venta en Comas.",
        "urbania-151386771":
            "La descripción ofrece la venta de un departamento tríplex.",
        "urbania-60547860":
            "La descripción ofrece un departamento en venta en Comas.",
    }

    # Valores registrados antes del tratamiento.
    precios_no_verificados = {
        "urbania-143732413": (
            685000.0,
            "El texto combina venta y alquiler; no permite confirmar "
            "que el precio registrado corresponda al alquiler mensual.",
        ),
        "urbania-148197597": (
            175000.0,
            "Oferta para temporada de verano; no se confirma "
            "el período al que corresponde el precio.",
        ),
        "urbania-65299945": (
            174300.0,
            "Oferta de alquiler temporal; no se dispone "
            "de un importe mensual verificable.",
        ),
        "facebook_marketplace-1147697194265072": (
            780000.0,
            "Precio señalado para revisión. No hay descripción "
            "disponible para verificar el importe y su periodicidad.",
        ),
        "facebook_marketplace-1077055534670453": (
            520000.0,
            "Precio señalado para revisión. No hay descripción "
            "disponible para verificar el importe y su periodicidad.",
        ),
    }

    # ------------------------------------------------------------
    # 1. Preparar decisiones documentadas
    # ------------------------------------------------------------
    filas_decisiones = []

    for identificador, evidencia in ventas_confirmadas.items():
        filas_decisiones.append({
            "id_anuncio": identificador,
            "accion": "excluir",
            "variable": None,
            "valor_esperado": None,
            "valor_nuevo": None,
            "evidencia": evidencia,
        })

    for identificador, (precio, evidencia) in precios_no_verificados.items():
        filas_decisiones.append({
            "id_anuncio": identificador,
            "accion": "no_verificado",
            "variable": "precio_pen_pub",
            "valor_esperado": precio,
            "valor_nuevo": np.nan,
            "evidencia": evidencia,
        })

    decisiones_precios = pd.DataFrame(filas_decisiones)

    # ------------------------------------------------------------
    # 2. Aplicar decisiones desde la base del bloque 18.1
    # ------------------------------------------------------------
    (
        df_eda_actualizado,
        excluidos_ventas,
        auditoria_precios,
        balance_precios,
    ) = aplicar_decisiones(
        datos=df_eda,
        decisiones=decisiones_precios,
    )

    # ------------------------------------------------------------
    # 3. Acumular la auditoría
    # ------------------------------------------------------------
    auditoria_total_9 = pd.concat(
        [
            auditoria_total_8,
            auditoria_precios.assign(ronda=9),
        ],
        ignore_index=True,
    )

    # ------------------------------------------------------------
    # 4. Verificar que los precios desconocidos no eliminen anuncios
    # ------------------------------------------------------------
    ids_precio_no_verificado = list(precios_no_verificados)

    casos_conservados = df_eda_actualizado.loc[
        df_eda_actualizado["id_anuncio"].isin(
            ids_precio_no_verificado
        )
    ]

    assert len(casos_conservados) == len(ids_precio_no_verificado)
    assert casos_conservados["precio_pen_pub"].isna().all()

    assert not df_eda_actualizado["id_anuncio"].isin(
        ventas_confirmadas
    ).any()

    assert (
        len(df_eda_actualizado) + len(excluidos_ventas)
        == len(df_eda)
    )

    display(balance_precios)

    display(
        auditoria_precios[
            [
                "id_anuncio",
                "accion",
                "variable",
                "valor_anterior",
                "valor_nuevo",
            ]
        ]
    )



def etapa_060():
    """Celda de código 60 del notebook original."""
    global auditoria_area_extrema, auditoria_total_10, balance_area_extrema, caso, cobertura_area_precio, decision_area_extrema, df_eda_actualizado, df_eda_area_revisada, excluidos_revision_area, fig_area_precio
    # ============================================================
    # 21. TRATAR EL ÁREA NO VERIFICADA Y ACTUALIZAR EL GRÁFICO
    # ============================================================

    decision_area_extrema = pd.DataFrame([
        {
            "id_anuncio": "babilonia-167543",
            "accion": "no_verificado",
            "variable": "area_total_m2",
            "valor_esperado": 69090.0,
            "valor_nuevo": np.nan,
            "evidencia": (
                "Área registrada de 69,090 m². La descripción del "
                "departamento no proporciona una superficie que permita "
                "confirmar o corregir este valor. No se presume "
                "una corrección decimal."
            ),
        }
    ])

    (
        df_eda_area_revisada,
        excluidos_revision_area,
        auditoria_area_extrema,
        balance_area_extrema,
    ) = aplicar_decisiones(
        datos=df_eda_actualizado,
        decisiones=decision_area_extrema,
    )

    auditoria_total_10 = pd.concat(
        [
            auditoria_total_9,
            auditoria_area_extrema.assign(ronda=10),
        ],
        ignore_index=True,
    )

    # Verificar que se conserva el anuncio y se modifica solo su área.
    assert len(df_eda_area_revisada) == len(df_eda_actualizado)
    assert excluidos_revision_area.empty

    caso = df_eda_area_revisada.loc[
        df_eda_area_revisada["id_anuncio"].eq("babilonia-167543")
    ]
    assert len(caso) == 1
    assert caso["area_total_m2"].isna().all()

    # Actualizar la base utilizada por los siguientes bloques.
    df_eda_actualizado = df_eda_area_revisada.copy()

    # La función del bloque 19 utiliza pares con área y precio válidos.
    fig_area_precio, cobertura_area_precio = graficar_area_precio(
        df_eda_actualizado
    )

    plt.show()
    display(cobertura_area_precio)
    display(balance_area_extrema)



def etapa_063():
    """Celda de código 63 del notebook original."""
    global analizar_precio_por_distrito, distritos_graficados, fig_distritos, resumen_distritos
    # ============================================================
    # 22. ALQUILER POR DISTRITO Y TIPO DE INMUEBLE
    # ============================================================

    def analizar_precio_por_distrito(
        datos: pd.DataFrame,
        minimo: int = 10,
        top: int = 10,
    ):
        """Resume precios y grafica los distritos con mayor cobertura."""

        resumen = (
            datos.groupby(
                ["tipo_inmueble", "distrito"],
                observed=True,
                dropna=False,
            )
            .agg(
                anuncios=("precio_pen_pub", "count"),
                mediana=("precio_pen_pub", "median"),
                p25=("precio_pen_pub", lambda s: s.quantile(0.25)),
                p75=("precio_pen_pub", lambda s: s.quantile(0.75)),
            )
            .reset_index()
        )

        tipos = ["casa", "cuarto", "departamento"]
        nombres = ["Casas", "Habitaciones", "Departamentos"]
        colores = ["#256D85", "#D99A36", "#42958C"]

        fig, axes = plt.subplots(
            1, 3, figsize=(17, 7),
            layout="constrained",
        )

        seleccionados = []

        for ax, tipo, nombre, color in zip(
            axes, tipos, nombres, colores
        ):
            tabla = (
                resumen.loc[
                    resumen["tipo_inmueble"].eq(tipo)
                    & resumen["anuncios"].ge(minimo)
                ]
                .sort_values(
                    ["anuncios", "distrito"],
                    ascending=[False, True],
                )
                .head(top)
                .sort_values("mediana")
            )

            seleccionados.append(tabla)

            if tabla.empty:
                ax.set_title(nombre)
                ax.text(
                    0.5, 0.5,
                    "Sin grupos con el mínimo requerido",
                    ha="center", va="center",
                    transform=ax.transAxes,
                )
                ax.set_axis_off()
                continue

            posiciones = np.arange(len(tabla))

            ax.hlines(
                posiciones,
                tabla["p25"],
                tabla["p75"],
                color=color,
                linewidth=3,
                alpha=0.55,
            )

            ax.scatter(
                tabla["mediana"],
                posiciones,
                color=color,
                s=45,
                zorder=3,
            )

            etiquetas = [
                f"{str(distrito).title()} (n={cantidad})"
                for distrito, cantidad in zip(
                    tabla["distrito"], tabla["anuncios"]
                )
            ]

            ax.set_yticks(posiciones)
            ax.set_yticklabels(etiquetas)
            ax.set_xlabel("Alquiler ofertado (S/)")
            ax.set_title(nombre, fontweight="bold")
            ax.set_xlim(left=0)
            ax.grid(axis="x", alpha=0.15)
            ax.spines[["top", "right"]].set_visible(False)

        fig.suptitle(
            "Alquiler por distrito: mediana y rango P25–P75\n"
            "Distritos con más anuncios por tipo · escalas independientes",
            fontsize=14,
            fontweight="bold",
        )

        return resumen, pd.concat(seleccionados, ignore_index=True), fig


    resumen_distritos, distritos_graficados, fig_distritos = (
        analizar_precio_por_distrito(df_eda_actualizado)
    )

    plt.show()

    display(
        distritos_graficados[
            ["tipo_inmueble", "distrito", "anuncios", "mediana", "p25", "p75"]
        ].round(2)
    )



def etapa_066():
    """Celda de código 66 del notebook original."""
    global analizar_ambientes, fig_ambientes, resumen_ambientes
    # ============================================================
    # 23. ALQUILER SEGÚN DORMITORIOS Y BAÑOS
    # ============================================================

    def analizar_ambientes(datos: pd.DataFrame, minimo: int = 10):
        """Compara precios por cantidad de ambientes y tipo de inmueble."""

        tipos = ["casa", "cuarto", "departamento"]
        nombres = ["Casas", "Habitaciones", "Departamentos"]
        colores = ["#256D85", "#D99A36", "#42958C"]

        variables = {
            "dormitorios": "Dormitorios",
            "banos": "Baños",
        }

        fig, axes = plt.subplots(
            2, 3,
            figsize=(15, 9),
            layout="constrained",
        )

        tablas = []

        for fila, (variable, etiqueta) in enumerate(variables.items()):
            resumen = (
                datos.groupby(
                    ["tipo_inmueble", variable],
                    observed=True,
                    dropna=False,
                )
                .agg(
                    anuncios=("precio_pen_pub", "count"),
                    mediana=("precio_pen_pub", "median"),
                    p25=("precio_pen_pub", lambda s: s.quantile(0.25)),
                    p75=("precio_pen_pub", lambda s: s.quantile(0.75)),
                )
                .reset_index()
                .rename(columns={variable: "cantidad"})
            )

            resumen["variable"] = variable
            resumen["graficado"] = (
                resumen["cantidad"].notna()
                & resumen["anuncios"].ge(minimo)
            )

            tablas.append(resumen)

            for columna, (tipo, nombre, color) in enumerate(
                zip(tipos, nombres, colores)
            ):
                ax = axes[fila, columna]

                tabla = resumen.loc[
                    resumen["tipo_inmueble"].eq(tipo)
                    & resumen["graficado"]
                ].sort_values("cantidad")

                ax.set_title(f"{nombre} · {etiqueta}", fontweight="bold")

                if tabla.empty:
                    ax.text(
                        0.5, 0.5,
                        "Sin categorías con el mínimo requerido",
                        ha="center", va="center",
                        transform=ax.transAxes,
                    )
                    ax.set_axis_off()
                    continue

                posiciones = np.arange(len(tabla))

                ax.vlines(
                    posiciones,
                    tabla["p25"],
                    tabla["p75"],
                    color=color,
                    linewidth=3,
                    alpha=0.55,
                )

                ax.scatter(
                    posiciones,
                    tabla["mediana"],
                    color=color,
                    s=45,
                    zorder=3,
                )

                ax.set_xticks(posiciones)
                ax.set_xticklabels([
                    f"{cantidad:g}\n(n={n})"
                    for cantidad, n in zip(
                        tabla["cantidad"], tabla["anuncios"]
                    )
                ])

                ax.set_xlabel(etiqueta)
                ax.set_ylabel("Alquiler ofertado (S/)")
                ax.set_ylim(bottom=0)
                ax.grid(axis="y", alpha=0.15)
                ax.spines[["top", "right"]].set_visible(False)

        fig.suptitle(
            "Alquiler según dormitorios y baños\n"
            "Mediana y rango P25–P75 · escalas independientes",
            fontsize=15,
            fontweight="bold",
        )

        return pd.concat(tablas, ignore_index=True), fig


    resumen_ambientes, fig_ambientes = analizar_ambientes(
        df_eda_actualizado
    )

    plt.show()

    display(
        resumen_ambientes[
            [
                "tipo_inmueble", "variable", "cantidad",
                "anuncios", "mediana", "p25", "p75", "graficado",
            ]
        ].round(2)
    )



def etapa_069():
    """Celda de código 69 del notebook original."""
    global revisar_atributos_nlp, revision_nlp
    # ============================================================
    # 24. REVISIÓN DE ATRIBUTOS NLP
    # ============================================================

    def revisar_atributos_nlp(datos: pd.DataFrame) -> pd.DataFrame:
        """Resume la codificación y variación de los atributos NLP."""

        atributos = [
            columna for columna in datos.columns
            if columna.startswith("attr_")
        ]

        filas = []

        for atributo in atributos:
            serie = datos[atributo]

            ceros = int(serie.eq(0).sum())
            unos = int(serie.eq(1).sum())
            nulos = int(serie.isna().sum())

            invalidos = serie.notna() & ~serie.isin([0, 1])
            validos = ceros + unos

            filas.append({
                "variable": atributo,
                "ceros": ceros,
                "unos": unos,
                "nulos": nulos,
                "codigos_no_validos": int(invalidos.sum()),
                "detectado_pct": (
                    round(100 * unos / validos, 2)
                    if validos else np.nan
                ),
                "valores_distintos": serie.nunique(dropna=True),
            })

        return pd.DataFrame(
            filas,
            columns=[
                "variable", "ceros", "unos", "nulos",
                "codigos_no_validos", "detectado_pct",
                "valores_distintos",
            ],
        )


    revision_nlp = revisar_atributos_nlp(df_eda_actualizado)

    with pd.option_context("display.max_rows", None):
        display(revision_nlp)

    print(
        "Atributos con códigos no válidos:",
        int(revision_nlp["codigos_no_validos"].gt(0).sum()),
    )

    print(
        "Atributos con un único valor observado:",
        int(revision_nlp["valores_distintos"].eq(1).sum()),
    )



def etapa_071():
    """Celda de código 71 del notebook original."""
    global claves_duplicado, comparables, fuentes_por_grupo, posibles_duplicados, repetidos
    # ============================================================
    # 25. POSIBLES DUPLICADOS ENTRE FUENTES
    # ============================================================

    claves_duplicado = [
        "tipo_inmueble",
        "distrito",
        "precio_pen_pub",
        "area_total_m2",
        "dormitorios",
        "banos",
        "latitud",
        "longitud",
    ]

    # Exigir datos completos en las claves evita agrupar por nulos
    comparables = df_eda_actualizado.dropna(
        subset=claves_duplicado
    ).copy()

    repetidos = comparables.loc[
        comparables.duplicated(
            subset=claves_duplicado,
            keep=False,
        )
    ].copy()

    if not repetidos.empty:
        repetidos["grupo_revision"] = (
            repetidos.groupby(claves_duplicado, sort=False).ngroup() + 1
        )

        # Conservar únicamente grupos presentes en más de una fuente
        fuentes_por_grupo = (
            repetidos.groupby("grupo_revision")["portal"]
            .transform("nunique")
        )

        posibles_duplicados = repetidos.loc[
            fuentes_por_grupo.gt(1)
        ].sort_values(["grupo_revision", "portal"])

    else:
        posibles_duplicados = repetidos.assign(
            grupo_revision=pd.Series(dtype="int64")
        )

    print(f"Registros comparables: {len(comparables):,}")
    print(f"Anuncios candidatos: {len(posibles_duplicados):,}")
    print(
        "Grupos entre fuentes:",
        posibles_duplicados["grupo_revision"].nunique(),
    )

    display(
        posibles_duplicados[
            ["grupo_revision", "id_anuncio", "portal", *claves_duplicado]
        ]
    )



def etapa_072():
    """Celda de código 72 del notebook original."""
    global auditoria_chalet, decisiones_duplicados, df_eda_depurado, duplicados_retirados, es_chalet, ids_necesarios
    # ============================================================
    # 26. TRATAMIENTO DOCUMENTADO DE PUBLICACIONES REPETIDAS
    # ============================================================

    decisiones_duplicados = pd.DataFrame([
        ("babilonia-174147", "adondevivir-151370836",
         "Coinciden características detalladas, piso y condiciones."),
        ("urbania-151252558", "adondevivir-151252748",
         "Mismo texto, chalet, ubicación y anunciante."),
        ("urbania-151039081", "adondevivir-151039101",
         "Mismo anuncio con alternativas amoblada y sin amoblar."),
        ("babilonia-177044", "adondevivir-151524181",
         "Coinciden ubicación y características específicas de la casa."),
    ], columns=["id_retirado", "id_conservado", "evidencia"])

    ids_necesarios = set(
        decisiones_duplicados["id_retirado"]
    ) | set(decisiones_duplicados["id_conservado"])

    if not ids_necesarios.issubset(set(df_eda_actualizado["id_anuncio"])):
        raise ValueError("Faltan anuncios de los pares revisados.")

    # Conservar las filas retiradas y su relación con la publicación elegida
    duplicados_retirados = df_eda_actualizado.merge(
        decisiones_duplicados,
        left_on="id_anuncio",
        right_on="id_retirado",
        how="inner",
        validate="one_to_one",
    )

    df_eda_depurado = df_eda_actualizado.loc[
        ~df_eda_actualizado["id_anuncio"].isin(
            decisiones_duplicados["id_retirado"]
        )
    ].copy()

    # El texto describe una casa/chalet en quinta de dos niveles
    es_chalet = df_eda_depurado["id_anuncio"].eq("adondevivir-151252748")

    auditoria_chalet = pd.DataFrame([{
        "id_anuncio": "adondevivir-151252748",
        "variable": "tipo_inmueble",
        "valor_anterior": df_eda_depurado.loc[
            es_chalet, "tipo_inmueble"
        ].iloc[0],
        "valor_nuevo": "casa",
        "evidencia": "Título y descripción: casa/chalet en quinta de dos niveles.",
    }])

    df_eda_depurado.loc[es_chalet, "tipo_inmueble"] = "casa"

    print(f"Publicaciones retiradas: {len(duplicados_retirados)}")
    print(f"Registros conservados: {len(df_eda_depurado):,}")

    display(decisiones_duplicados)
    display(auditoria_chalet)



def etapa_074():
    """Celda de código 74 del notebook original."""
    global df_eda_control, faltan, pares_pendientes
    # ============================================================
    # 27. REGISTRO DE POSIBLES DUPLICADOS NO CONFIRMADOS
    # ============================================================

    pares_pendientes = pd.DataFrame([
        ("adondevivir-151257517", "DUP_11",
         "Misma dirección y piso; superficies descritas de 115 y 107 m²."),
        ("babilonia-167869", "DUP_11",
         "Misma dirección y piso; superficies descritas de 115 y 107 m²."),
        ("adondevivir-151471085", "DUP_12",
         "Falta confirmar si ambos anuncios corresponden al mismo minidúplex."),
        ("babilonia-176107", "DUP_12",
         "Falta confirmar si ambos anuncios corresponden al mismo minidúplex."),
        ("facebook_marketplace-2289832111587505", "DUP_26",
         "Sin descripción disponible; requiere comparar las publicaciones."),
        ("tiktok-7706682828678827265", "DUP_26",
         "Sin descripción disponible; requiere comparar las publicaciones."),
    ], columns=[
        "id_anuncio",
        "grupo_posible_duplicado",
        "motivo_revision_duplicado",
    ])

    faltan = set(pares_pendientes["id_anuncio"]) - set(
        df_eda_depurado["id_anuncio"]
    )

    if faltan:
        raise ValueError(f"No se encontraron estos anuncios: {sorted(faltan)}")

    # Crear una nueva versión sin modificar el respaldo anterior
    df_eda_control = df_eda_depurado.merge(
        pares_pendientes[
            ["id_anuncio", "grupo_posible_duplicado"]
        ],
        on="id_anuncio",
        how="left",
        validate="one_to_one",
    )

    df_eda_control["posible_duplicado_no_confirmado"] = (
        df_eda_control["grupo_posible_duplicado"].notna()
    )

    print(f"Registros conservados: {len(df_eda_control):,}")
    print(
        "Registros con duplicidad pendiente:",
        df_eda_control["posible_duplicado_no_confirmado"].sum(),
    )

    display(pares_pendientes)



def etapa_076():
    """Celda de código 76 del notebook original."""
    global Path, carpeta_salida
    from pathlib import Path

    carpeta_salida = Path(CARPETA_PROYECTO) / "resultados"
    carpeta_salida.mkdir(parents=True, exist_ok=True)

    df_eda_control.to_csv(
        carpeta_salida / "base_eda_avance.csv",
        index=False,
        encoding="utf-8-sig",
    )

    pares_pendientes.to_csv(
        carpeta_salida / "duplicados_pendientes.csv",
        index=False,
        encoding="utf-8-sig",
    )

    print(f"Archivos guardados en: {carpeta_salida.resolve()}")



def etapa_078():
    """Celda de código 78 del notebook original."""
    global fig_coordenadas, resumen_coordenadas, revisar_coordenadas
    # ============================================================
    # 28. DIAGNÓSTICO Y VISUALIZACIÓN DE COORDENADAS
    # ============================================================

    def revisar_coordenadas(datos: pd.DataFrame):
        """Revisa las coordenadas sin modificar la base."""

        lat = pd.to_numeric(datos["latitud"], errors="coerce")
        lon = pd.to_numeric(datos["longitud"], errors="coerce")

        completas = lat.notna() & lon.notna()
        validas = (
            completas
            & lat.between(-90, 90)
            & lon.between(-180, 180)
        )

        resumen = pd.DataFrame({
            "concepto": [
                "Registros totales",
                "Con ambas coordenadas originales",
                "Sin alguna coordenada original",
                "Con valores no convertibles a número",
                "Pares completos fuera de rangos válidos",
                "Pares numéricos dentro de rangos válidos",
            ],
            "registros": [
                len(datos),
                int(datos[["latitud", "longitud"]].notna().all(axis=1).sum()),
                int(datos[["latitud", "longitud"]].isna().any(axis=1).sum()),
                int((
                    (datos["latitud"].notna() & lat.isna())
                    | (datos["longitud"].notna() & lon.isna())
                ).sum()),
                int((completas & ~validas).sum()),
                int(validas.sum()),
            ],
        })

        fig, ax = plt.subplots(figsize=(8, 7))

        for tipo, color in [
            ("casa", "#256D85"),
            ("cuarto", "#D99A36"),
            ("departamento", "#42958C"),
        ]:
            mascara = validas & datos["tipo_inmueble"].eq(tipo)

            ax.scatter(
                lon.loc[mascara],
                lat.loc[mascara],
                s=10,
                alpha=0.35,
                color=color,
                label=tipo,
            )

        ax.set(
            xlabel="Longitud",
            ylabel="Latitud",
            title="Ubicación registrada de los anuncios",
        )
        ax.grid(alpha=0.15)
        ax.legend(title="Tipo de inmueble")
        fig.tight_layout()

        return resumen, fig


    resumen_coordenadas, fig_coordenadas = revisar_coordenadas(
        df_eda_control
    )

    display(resumen_coordenadas)
    plt.show()



def etapa_080():
    """Celda de código 80 del notebook original."""
    global identificar_coordenadas_alejadas, revision_geografica
    # ============================================================
    # 29. IDENTIFICAR COORDENADAS ALEJADAS PARA REVISIÓN
    # ============================================================

    def identificar_coordenadas_alejadas(datos, n=10):
        """Ordena puntos por distancia al centro mediano de la muestra."""

        lat = pd.to_numeric(datos["latitud"], errors="coerce")
        lon = pd.to_numeric(datos["longitud"], errors="coerce")

        validas = (
            lat.between(-90, 90)
            & lon.between(-180, 180)
        )

        revision = datos.loc[
            validas,
            ["id_anuncio", "portal", "tipo_inmueble", "distrito"],
        ].copy()

        if revision.empty:
            raise ValueError("No hay pares de coordenadas válidos.")

        revision["latitud"] = lat.loc[validas]
        revision["longitud"] = lon.loc[validas]

        # Punto de referencia descriptivo, no centro oficial de Lima
        lat_centro = revision["latitud"].median()
        lon_centro = revision["longitud"].median()

        lat_rad = np.radians(revision["latitud"])
        lon_rad = np.radians(revision["longitud"])
        lat0 = np.radians(lat_centro)
        lon0 = np.radians(lon_centro)

        # Distancia geográfica aproximada mediante Haversine
        a = (
            np.sin((lat_rad - lat0) / 2) ** 2
            + np.cos(lat0) * np.cos(lat_rad)
            * np.sin((lon_rad - lon0) / 2) ** 2
        )

        revision["distancia_centro_muestral_km"] = (
            6371 * 2 * np.arcsin(np.sqrt(np.clip(a, 0, 1)))
        )

        return revision.nlargest(
            n, "distancia_centro_muestral_km"
        )


    revision_geografica = identificar_coordenadas_alejadas(
        df_eda_control
    )

    with pd.option_context("display.max_columns", None):
        display(revision_geografica.round({
            "latitud": 6,
            "longitud": 6,
            "distancia_centro_muestral_km": 2,
        }))



def etapa_081():
    """Celda de código 81 del notebook original."""
    global _, accion, auditoria_geo, auditoria_total_11, balance_geo, caso, coordenadas_revisadas, decisiones_geo, df_eda_geo, esperado, evidencia, filas_geo, fuera_ambito, identificador, latitud, longitud, mascara, retirados_revision_geo, variable
    # ============================================================
    # 30. TRATAMIENTO DE UBICACIÓN Y PRECIO NO VERIFICADOS
    # ============================================================

    filas_geo = []

    # ------------------------------------------------------------
    # 1. Exclusiones respaldadas por la ubicación original
    # ------------------------------------------------------------
    fuera_ambito = {
        "facebook_marketplace-1713456763476558":
            "Ubicación original: San Andrés, Pisco.",
        "facebook_marketplace-928223053055015":
            "Ubicación original: La Planicie de San Benito, Imperial, Cañete.",
        "facebook_marketplace-2745062642557310":
            "Ubicación original: Chocaya–Asia, km 93.5.",
    }

    for identificador, evidencia in fuera_ambito.items():
        filas_geo.append({
            "id_anuncio": identificador,
            "accion": "excluir",
            "variable": None,
            "valor_esperado": None,
            "valor_nuevo": None,
            "evidencia": evidencia,
        })

    # ------------------------------------------------------------
    # 2. Coordenadas: errores confirmados y valores no verificados
    # Se utilizan los valores completos, no los redondeados de la tabla.
    # ------------------------------------------------------------
    coordenadas_revisadas = [
        (
            "babilonia-177042",
            -10.7476204, -77.7601907,
            "invalidar_valor",
            "Coordenadas incompatibles con la dirección original "
            "de Sáenz Peña, Barranco. No se dispone de reemplazo verificado.",
        ),
        (
            "facebook_marketplace-1053040894042081",
            -12.3389, -76.5186,
            "no_verificado",
            "Coordenadas señaladas para revisión. La ubicación original "
            "'Playa Central, Punta Hermosa' no permite confirmar "
            "el punto registrado ni recuperar coordenadas precisas.",
        ),
        (
            "facebook_marketplace-1324518349825648",
            -12.3333, -76.5167,
            "no_verificado",
            "Coordenadas señaladas para revisión. La referencia "
            "'A 1 cuadra del Boulevard de Punta Hermosa' "
            "no permite confirmar el punto ni recuperar uno preciso.",
        ),
        (
            "facebook_marketplace-907027365731170",
            -12.3364, -76.5186,
            "no_verificado",
            "Coordenadas señaladas para revisión. La ubicación original "
            "'Boulevard' es insuficiente para confirmar o corregir el punto.",
        ),
    ]

    for identificador, latitud, longitud, accion, evidencia in coordenadas_revisadas:
        for variable, esperado in [
            ("latitud", latitud),
            ("longitud", longitud),
        ]:
            filas_geo.append({
                "id_anuncio": identificador,
                "accion": accion,
                "variable": variable,
                "valor_esperado": esperado,
                "valor_nuevo": np.nan,
                "evidencia": evidencia,
            })

    # ------------------------------------------------------------
    # 3. Precio por temporada: no convertirlo a mensual por suposición
    # ------------------------------------------------------------
    filas_geo.append({
        "id_anuncio": "urbania-146768829",
        "accion": "no_verificado",
        "variable": "precio_pen_pub",
        "valor_esperado": 44400.0,
        "valor_nuevo": np.nan,
        "evidencia": (
            "La descripción indica alquiler por toda la temporada, "
            "del 27 de diciembre hasta Semana Santa. "
            "No permite confirmar un precio de alquiler mensual."
        ),
    })

    decisiones_geo = pd.DataFrame(filas_geo)

    # ------------------------------------------------------------
    # 4. Aplicar decisiones sobre la base del bloque 27
    # ------------------------------------------------------------
    (
        df_eda_geo,
        retirados_revision_geo,
        auditoria_geo,
        balance_geo,
    ) = aplicar_decisiones(
        datos=df_eda_control,
        decisiones=decisiones_geo,
    )

    # Registrar el estado geográfico sin afirmar que los demás
    # anuncios hayan sido validados individualmente.
    df_eda_geo["estado_revision_geo"] = "Sin validación distrital completa"

    for identificador, _, _, accion, _ in coordenadas_revisadas:
        mascara = df_eda_geo["id_anuncio"].eq(identificador)

        df_eda_geo.loc[mascara, "estado_revision_geo"] = (
            "Coordenadas invalidadas; sin reemplazo verificado"
            if accion == "invalidar_valor"
            else "Coordenadas no verificadas; reemplazadas por NaN"
        )

    # ------------------------------------------------------------
    # 5. Conservar la auditoría y comprobar el balance
    # ------------------------------------------------------------
    auditoria_total_11 = pd.concat(
        [
            auditoria_total_10,
            auditoria_geo.assign(ronda=11),
        ],
        ignore_index=True,
    )

    # La reclasificación del chalet sigue registrada en auditoria_chalet.
    # Los duplicados retirados siguen registrados en duplicados_retirados.

    assert len(df_eda_geo) + len(retirados_revision_geo) == len(df_eda_control)

    for identificador, _, _, _, _ in coordenadas_revisadas:
        caso = df_eda_geo.loc[
            df_eda_geo["id_anuncio"].eq(identificador),
            ["latitud", "longitud"],
        ]
        assert len(caso) == 1
        assert caso.isna().all().all()

    display(balance_geo)

    display(
        auditoria_geo[
            ["id_anuncio", "accion", "variable", "valor_anterior", "valor_nuevo"]
        ]
    )



def etapa_083():
    """Celda de código 83 del notebook original."""
    global balance_cierre, columna, df_cierre_eda, exclusiones_cierre, ids_conservados, ids_excluidos, ids_originales, resumen_faltantes_final, variables_revision
    # ============================================================
    # 31. CONTROL DE CIERRE: REGISTROS, EXCLUSIONES Y NULOS
    # ============================================================

    df_cierre_eda = df_eda_geo.copy()

    # ------------------------------------------------------------
    # 1. Consolidar los registros retirados y su procedencia
    # ------------------------------------------------------------
    exclusiones_cierre = pd.concat(
        [
            excluidos_dormitorios_total.assign(
                etapa_exclusion="Dormitorios sin información verificable"
            ),
            excluidos_acumulados_revision.assign(
                etapa_exclusion="Fuera del alcance: bloques 12 y 13"
            ),
            excluidos_ventas.assign(
                etapa_exclusion="Ventas confirmadas: bloque 20"
            ),
            duplicados_retirados.assign(
                etapa_exclusion="Publicaciones duplicadas: bloque 26"
            ),
            retirados_revision_geo.assign(
                etapa_exclusion="Fuera del ámbito geográfico: bloque 30"
            ),
        ],
        ignore_index=True,
    )

    # ------------------------------------------------------------
    # 2. Verificar integridad y correspondencia con la base original
    # ------------------------------------------------------------
    assert df_cierre_eda["id_anuncio"].notna().all()
    assert df_cierre_eda["id_anuncio"].is_unique
    assert exclusiones_cierre["id_anuncio"].is_unique

    ids_originales = set(df_original["id_anuncio"])
    ids_conservados = set(df_cierre_eda["id_anuncio"])
    ids_excluidos = set(exclusiones_cierre["id_anuncio"])

    assert ids_conservados.isdisjoint(ids_excluidos)
    assert ids_conservados | ids_excluidos == ids_originales

    # Reglas específicas acordadas para estas dos variables.
    assert df_cierre_eda["dormitorios"].notna().all()
    assert df_cierre_eda["estacionamientos"].notna().all()

    # ------------------------------------------------------------
    # 3. Balance de la base
    # ------------------------------------------------------------
    balance_cierre = pd.DataFrame({
        "concepto": [
            "Registros originales",
            "Registros retirados",
            "Registros conservados",
            "Conservados con precio desconocido",
            "Conservados con posible duplicidad no confirmada",
        ],
        "cantidad": [
            len(df_original),
            len(exclusiones_cierre),
            len(df_cierre_eda),
            int(df_cierre_eda["precio_pen_pub"].isna().sum()),
            int(df_cierre_eda["posible_duplicado_no_confirmado"].sum()),
        ],
    })

    display(balance_cierre)

    display(
        exclusiones_cierre.groupby("etapa_exclusion")
        .size()
        .rename("registros")
        .reset_index()
    )

    # ------------------------------------------------------------
    # 4. Resumen actualizado de valores faltantes
    # ------------------------------------------------------------
    variables_revision = [
        "precio_pen_pub",
        "area_total_m2",
        "dormitorios",
        "banos",
        "banos_propios",
        "banos_compartidos",
        "estacionamientos",
        "piso_departamento",
        "cant_pisos",
        "latitud",
        "longitud",
    ]

    resumen_faltantes_final = pd.DataFrame({
        "variable": variables_revision,
        "nulos": [
            df_cierre_eda[columna].isna().sum()
            for columna in variables_revision
        ],
        "nulos_pct": [
            round(df_cierre_eda[columna].isna().mean() * 100, 2)
            for columna in variables_revision
        ],
    })

    display(resumen_faltantes_final)



def etapa_085():
    """Celda de código 85 del notebook original."""
    global Path, archivos_exportar, auditoria_chalet_cierre, auditoria_final, carpeta_cierre, df_eda_final, nombre, resumen_variables_final, tabla
    # ============================================================
    # 32. VALIDACIÓN Y EXPORTACIÓN DE LA BASE REVISADA
    # ============================================================

    from pathlib import Path

    df_eda_final = df_cierre_eda.copy()

    # ------------------------------------------------------------
    # 1. Validaciones de integridad
    # ------------------------------------------------------------
    assert df_eda_final["id_anuncio"].notna().all()
    assert df_eda_final["id_anuncio"].is_unique
    assert (
        len(df_eda_final) + len(exclusiones_cierre)
        == len(df_original)
    )

    # ------------------------------------------------------------
    # 2. Incorporar la reclasificación documentada del chalet
    # ------------------------------------------------------------
    auditoria_chalet_cierre = auditoria_chalet.copy()
    auditoria_chalet_cierre["accion"] = "corregir"
    auditoria_chalet_cierre["fuente_evidencia"] = (
        "Título y descripción de la base original"
    )
    auditoria_chalet_cierre["ronda"] = "Revisión de duplicados"

    auditoria_final = pd.concat(
        [auditoria_total_11, auditoria_chalet_cierre],
        ignore_index=True,
    )

    # ------------------------------------------------------------
    # 3. Resumen de todas las variables
    # ------------------------------------------------------------
    resumen_variables_final = pd.DataFrame({
        "variable": df_eda_final.columns,
        "tipo_dato": df_eda_final.dtypes.astype(str).to_numpy(),
        "nulos": df_eda_final.isna().sum().to_numpy(),
        "nulos_pct": (
            df_eda_final.isna().mean().mul(100).round(2).to_numpy()
        ),
        "valores_unicos": df_eda_final.nunique().to_numpy(),
    })

    # ------------------------------------------------------------
    # 4. Exportar a una carpeta específica de esta revisión
    # ------------------------------------------------------------
    carpeta_cierre = Path(CARPETA_PROYECTO) / "resultados_eda_revisado"
    carpeta_cierre.mkdir(parents=True, exist_ok=True)

    archivos_exportar = {
        "base_alquileres_eda_final.csv": df_eda_final,
        "balance_cierre.csv": balance_cierre,
        "resumen_variables_final.csv": resumen_variables_final,
        "resumen_faltantes_final.csv": resumen_faltantes_final,
        "auditoria_cambios.csv": auditoria_final,
        "exclusiones_documentadas.csv": exclusiones_cierre,
        "estacionamientos_completados_con_cero.csv": cambios_estacionamientos,
        "duplicados_confirmados_retirados.csv": duplicados_retirados,
        "duplicados_pendientes.csv": pares_pendientes,
    }

    for nombre, tabla in archivos_exportar.items():
        tabla.to_csv(
            carpeta_cierre / nombre,
            index=False,
            encoding="utf-8-sig",
            na_rep="",
        )

    print(f"Registros exportados: {len(df_eda_final):,}")
    print(f"Columnas: {df_eda_final.shape[1]}")
    print(f"Archivos exportados: {len(archivos_exportar)}")
    print(f"Carpeta: {carpeta_cierre.resolve()}")



def etapa_087():
    """Celda de código 87 del notebook original."""
    global ETIQUETAS, Normalize, ScalarMappable, TIPOS, VARIABLES_POR_TIPO, calcular_correlaciones_area, correlaciones_area, fig_correlaciones_area, graficar_correlaciones_area, np, pd, plt
    # ============================================================
    # 33. CORRELACIÓN DEL ÁREA POR TIPO DE INMUEBLE
    # ============================================================

    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    from matplotlib.colors import Normalize
    from matplotlib.cm import ScalarMappable


    VARIABLES_POR_TIPO = {
        "casa": [
            "dormitorios", "banos", "banos_propios",
            "banos_compartidos", "precio_pen_pub", "estacionamientos",
        ],
        "cuarto": [
            "banos", "banos_propios", "banos_compartidos",
            "precio_pen_pub", "piso_departamento",
        ],
        "departamento": [
            "dormitorios", "banos", "banos_propios",
            "banos_compartidos", "precio_pen_pub",
            "estacionamientos", "piso_departamento",
        ],
    }

    ETIQUETAS = {
        "dormitorios": "Dormitorios",
        "banos": "Baños",
        "banos_propios": "Baños propios",
        "banos_compartidos": "Baños compartidos",
        "precio_pen_pub": "Alquiler ofertado",
        "estacionamientos": "Estacionamientos",
        "piso_departamento": "Piso de ubicación",
    }

    TIPOS = {
        "casa": "Casas",
        "cuarto": "Habitaciones",
        "departamento": "Departamentos",
    }


    def calcular_correlaciones_area(datos):
        """Calcula Spearman por pares válidos, sin modificar la base."""
        requeridas = {"tipo_inmueble", "area_total_m2"}
        for variables in VARIABLES_POR_TIPO.values():
            requeridas.update(variables)

        faltantes = sorted(requeridas - set(datos.columns))
        if faltantes:
            raise ValueError(f"Faltan columnas necesarias: {faltantes}")

        base = datos.copy()

        # Excluir del análisis las áreas pendientes de verificación.
        pendiente = pd.Series(False, index=base.index)

        if "area_pendiente_verificacion" in base.columns:
            pendiente |= (
                base["area_pendiente_verificacion"]
                .astype("string")
                .str.strip()
                .str.lower()
                .isin(["true", "1", "1.0"])
            )

        # Caso pendiente documentado durante el EDA.
        if "id_anuncio" in base.columns:
            pendiente |= base["id_anuncio"].eq("babilonia-167543")

        base = base.loc[~pendiente].copy()
        resultados = []

        for tipo, variables in VARIABLES_POR_TIPO.items():
            grupo = base.loc[base["tipo_inmueble"].eq(tipo)]

            for variable in variables:
                pares = (
                    grupo[["area_total_m2", variable]]
                    .apply(pd.to_numeric, errors="coerce")
                    .replace([np.inf, -np.inf], np.nan)
                    .dropna()
                )

                # Una superficie válida debe ser positiva.
                pares = pares.loc[pares["area_total_m2"].gt(0)]
                n = len(pares)

                if n < 3:
                    rho = np.nan
                    estado = "Menos de 3 pares válidos"
                elif pares.nunique().lt(2).any():
                    rho = np.nan
                    estado = "Variable constante"
                else:
                    # Spearman = Pearson entre rangos; admite empates.
                    rangos = pares.rank(method="average")
                    rho = rangos["area_total_m2"].corr(rangos[variable])
                    estado = "Calculada"

                resultados.append({
                    "tipo_inmueble": tipo,
                    "variable": variable,
                    "pares_validos": n,
                    "spearman": rho,
                    "estado": estado,
                })

        return pd.DataFrame(resultados)


    def graficar_correlaciones_area(resultados):
        """Dibuja un panel por tipo con una escala común de −1 a 1."""
        fig, axes = plt.subplots(
            1, 3, figsize=(12, 6), layout="constrained"
        )

        cmap = plt.get_cmap("RdBu").copy()
        cmap.set_bad("#eeeeee")
        norma = Normalize(vmin=-1, vmax=1)

        for ax, (tipo, titulo) in zip(axes, TIPOS.items()):
            tabla = (
                resultados.loc[resultados["tipo_inmueble"].eq(tipo)]
                .set_index("variable")
                .reindex(VARIABLES_POR_TIPO[tipo])
            )

            valores = tabla["spearman"].to_numpy(dtype=float)[:, None]

            ax.imshow(
                np.ma.masked_invalid(valores),
                cmap=cmap,
                norm=norma,
                aspect="auto",
            )

            ax.set_title(titulo, fontweight="bold", pad=12)
            ax.set_xticks([])
            ax.set_yticks(range(len(tabla)))
            ax.set_yticklabels(
                [ETIQUETAS[variable] for variable in tabla.index]
            )
            ax.tick_params(axis="y", length=0)

            for fila, (_, registro) in enumerate(tabla.iterrows()):
                rho = registro["spearman"]
                n = int(registro["pares_validos"])

                texto = (
                    f"NC\nn = {n:,}"
                    if pd.isna(rho)
                    else f"{rho:.2f}\nn = {n:,}"
                )
                color = (
                    "white" if pd.notna(rho) and abs(rho) >= 0.60
                    else "#222222"
                )

                ax.text(
                    0, fila, texto,
                    ha="center", va="center",
                    fontsize=10, color=color,
                )

            for borde in ax.spines.values():
                borde.set_visible(False)

        barra = fig.colorbar(
            ScalarMappable(norm=norma, cmap=cmap),
            ax=axes,
            shrink=0.85,
            pad=0.03,
        )
        barra.set_label("Correlación de Spearman")
        barra.set_ticks([-1, -0.5, 0, 0.5, 1])

        fig.suptitle(
            "Asociación del área total con las características del inmueble\n"
            "Spearman · n = pares válidos · NC = no calculable",
            fontsize=14,
            fontweight="bold",
        )

        return fig


    # Calcular y presentar resultados.
    correlaciones_area = calcular_correlaciones_area(df_eda_final)

    display(
        correlaciones_area
    )

    fig_correlaciones_area = graficar_correlaciones_area(
        correlaciones_area
    )
    plt.show()



def etapa_088():
    """Celda de código 88 del notebook original."""
    global Patch, fig_correlaciones_barras, graficar_correlaciones_barras, np, pd, plt
    # ============================================================
    # 34. CORRELACIONES DEL ÁREA: BARRAS HORIZONTALES
    # ============================================================

    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch


    def graficar_correlaciones_barras(resultados):
        """Presenta las correlaciones calculadas en tres paneles."""
        tipos = {
            "casa": "Casas",
            "cuarto": "Habitaciones",
            "departamento": "Departamentos",
        }

        etiquetas = {
            "dormitorios": "Dormitorios",
            "banos": "Baños",
            "banos_propios": "Baños propios",
            "banos_compartidos": "Baños compartidos",
            "precio_pen_pub": "Alquiler ofertado",
            "estacionamientos": "Estacionamientos",
            "piso_departamento": "Piso de ubicación",
        }

        positivo = "#247B97"
        negativo = "#C65D3B"

        fig, axes = plt.subplots(1, 3, figsize=(18, 7))
        fig.subplots_adjust(
            left=0.10, right=0.98, top=0.80,
            bottom=0.24, wspace=0.65,
        )

        for ax, (tipo, titulo) in zip(axes, tipos.items()):
            tabla = resultados.loc[
                resultados["tipo_inmueble"].eq(tipo)
            ].copy()

            # Mostrar primero las asociaciones de mayor magnitud.
            tabla["magnitud"] = tabla["spearman"].abs()
            tabla = tabla.sort_values(
                "magnitud", ascending=False, na_position="last"
            ).reset_index(drop=True)

            posiciones = np.arange(len(tabla))

            for posicion, fila in tabla.iterrows():
                rho = fila["spearman"]

                if pd.isna(rho):
                    ax.text(
                        0.04, posicion, "No calculable",
                        va="center", fontsize=10, color="#777777",
                    )
                    continue

                color = positivo if rho >= 0 else negativo

                ax.barh(
                    posicion, rho,
                    height=0.56, color=color, zorder=3,
                )

                # Un punto permite ver asociaciones casi iguales a cero.
                ax.scatter(rho, posicion, color=color, s=24, zorder=4)

                # Evitar presentar “−0.00” por redondeo.
                texto = "≈ 0.00" if abs(rho) < 0.005 else f"{rho:+.2f}"

                ax.text(
                    rho + (0.04 if rho >= 0 else -0.04),
                    posicion,
                    texto,
                    va="center",
                    ha="left" if rho >= 0 else "right",
                    fontsize=11,
                    fontweight="bold",
                    color="#222222",
                )

            rotulos = [
                f"{etiquetas[fila['variable']]}\n"
                f"(n = {int(fila['pares_validos']):,})"
                for _, fila in tabla.iterrows()
            ]

            ax.set_yticks(posiciones)
            ax.set_yticklabels(rotulos, fontsize=10)
            ax.set_ylim(len(tabla) - 0.5, -0.5)
            ax.set_xlim(-1.15, 1.15)
            ax.set_xticks([-1, -0.5, 0, 0.5, 1])
            ax.set_xticklabels(["−1", "−0.5", "0", "0.5", "1"])

            ax.axvline(0, color="#555555", linewidth=1)
            ax.grid(axis="x", color="#E5E5E5", linewidth=0.8)
            ax.set_axisbelow(True)

            ax.set_title(titulo, fontsize=15, fontweight="bold", pad=16)
            ax.set_xlabel("Correlación de Spearman", labelpad=10)
            ax.tick_params(axis="both", length=0)

            for borde in ax.spines.values():
                borde.set_visible(False)

        fig.suptitle(
            "¿Qué características se relacionan con una mayor superficie?",
            fontsize=18, fontweight="bold", y=0.96,
        )

        fig.text(
            0.5, 0.89,
            "Correlación con el área total · "
            "Barras más largas = asociación más marcada",
            ha="center", fontsize=12, color="#555555",
        )

        fig.legend(
            handles=[
                Patch(color=positivo, label="Positiva: tienden a aumentar juntas"),
                Patch(color=negativo, label="Negativa: relación inversa"),
            ],
            loc="lower center",
            bbox_to_anchor=(0.5, 0.10),
            ncol=2, frameon=False, fontsize=11,
        )

        fig.text(
            0.5, 0.035,
            "n = anuncios con ambos datos válidos. "
            "No calculable = variable constante o pares insuficientes.\n"
            "Las asociaciones no implican causalidad.",
            ha="center", fontsize=10, color="#666666",
        )

        return fig


    fig_correlaciones_barras = graficar_correlaciones_barras(
        correlaciones_area
    )
    plt.show()



def etapa_090():
    """Celda de código 90 del notebook original."""
    global CARPETA_GRAFICOS, Path, ScalarFormatter, TIPOS_GRAFICO, _, atributos, ax, axes, barras, color, colores, columna, conteos, etiqueta, etiquetas, fig, fila, frecuencias, frecuencias_nlp, grupo, guardar_mostrar, imagen, intervalos, maximo, minimo, n, nlp, nombre, np, obtener_numericos, orden, pd, plt, porcentajes, positivos, serie, tipo, titulo, todos, valor, valores, variable, variables_conteo, variables_continuas
    # ============================================================
    # 35. GRÁFICOS DESCRIPTIVOS DE LA BASE FINAL
    # ============================================================

    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    from matplotlib.ticker import ScalarFormatter
    from pathlib import Path

    TIPOS_GRAFICO = {
        "casa": ("Casas", "#256D85"),
        "cuarto": ("Habitaciones", "#D99A36"),
        "departamento": ("Departamentos", "#42958C"),
    }

    CARPETA_GRAFICOS = (
        Path(CARPETA_PROYECTO)
        / "resultados_eda_revisado"
        / "graficos_descriptivos"
    )
    CARPETA_GRAFICOS.mkdir(parents=True, exist_ok=True)


    def guardar_mostrar(figura, nombre):
        """Guarda la figura y la muestra en el notebook."""
        figura.savefig(
            CARPETA_GRAFICOS / nombre,
            dpi=200,
            bbox_inches="tight",
        )
        plt.show()
        plt.close(figura)


    def obtener_numericos(serie):
        """Conversión temporal: no modifica los datos originales."""
        return pd.to_numeric(
            serie, errors="coerce"
        ).replace([np.inf, -np.inf], np.nan)


    # ============================================================
    # 35.1. COMPOSICIÓN DE LA MUESTRA
    # Los porcentajes se calculan sobre todos los anuncios.
    # ============================================================

    fig, axes = plt.subplots(
        1, 2, figsize=(14, 5), layout="constrained"
    )

    for ax, variable, titulo in zip(
        axes,
        ["tipo_inmueble", "portal"],
        ["Por tipo de inmueble", "Por fuente"],
    ):
        conteos = (
            df_eda_final[variable]
            .fillna("Sin información")
            .value_counts()
            .sort_values()
        )

        etiquetas = [
            TIPOS_GRAFICO[valor][0]
            if valor in TIPOS_GRAFICO
            else str(valor).replace("_", " ").title()
            for valor in conteos.index
        ]

        barras = ax.barh(
            etiquetas, conteos.values, color="#256D85", alpha=0.85
        )

        ax.bar_label(
            barras,
            labels=[
                f"{n:,} ({100 * n / len(df_eda_final):.1f} %)"
                for n in conteos
            ],
            padding=5,
            fontsize=10,
        )

        ax.set_xlim(0, conteos.max() * 1.35)
        ax.set_title(titulo, fontweight="bold")
        ax.set_xlabel("Número de anuncios")
        ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle(
        f"Composición de la base · {len(df_eda_final):,} anuncios",
        fontsize=16,
        fontweight="bold",
    )

    guardar_mostrar(fig, "01_composicion.png")


    # ============================================================
    # 35.2. DISTRIBUCIÓN DE PRECIOS Y ÁREAS
    # Intervalos logarítmicos comunes por variable.
    # Altura: porcentaje de observaciones representadas en cada grupo.
    # ============================================================

    variables_continuas = {
        "precio_pen_pub": "Alquiler ofertado (S/)",
        "area_total_m2": "Área total (m²)",
    }

    fig, axes = plt.subplots(
        2, 3, figsize=(16, 9), layout="constrained"
    )

    for fila, (variable, etiqueta) in enumerate(
        variables_continuas.items()
    ):
        todos = obtener_numericos(df_eda_final[variable])
        positivos = todos.loc[todos.gt(0)]

        if positivos.empty:
            for ax in axes[fila]:
                ax.text(
                    0.5, 0.5, "Sin valores positivos disponibles",
                    ha="center", va="center", transform=ax.transAxes,
                )
                ax.set_axis_off()
            continue

        minimo, maximo = positivos.min(), positivos.max()

        if minimo == maximo:
            minimo, maximo = minimo / 1.1, maximo * 1.1

        intervalos = np.geomspace(minimo, maximo, 26)

        for columna, (tipo, (nombre, color)) in enumerate(
            TIPOS_GRAFICO.items()
        ):
            ax = axes[fila, columna]
            grupo = df_eda_final.loc[
                df_eda_final["tipo_inmueble"].eq(tipo)
            ]
            serie = obtener_numericos(grupo[variable])
            valores = serie.loc[serie.gt(0)]

            if not valores.empty:
                ax.hist(
                    valores,
                    bins=intervalos,
                    weights=np.full(len(valores), 100 / len(valores)),
                    color=color,
                    edgecolor="white",
                    alpha=0.85,
                )
                ax.axvline(
                    valores.median(),
                    color="#333333",
                    linestyle="--",
                    linewidth=1.5,
                    label=f"Mediana: {valores.median():,.1f}",
                )
                ax.legend(fontsize=9)

            ax.set_xscale("log")
            ax.set_xlim(intervalos[0], intervalos[-1])
            ax.set_title(
                f"{nombre} · n={len(valores):,}\n"
                f"Sin representar: {len(grupo) - len(valores):,}",
                fontsize=11,
            )
            ax.set_xlabel(f"{etiqueta} · escala logarítmica")
            ax.set_ylabel("Anuncios representados (%)")
            ax.grid(axis="y", alpha=0.15)
            ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle(
        "Distribución de alquileres y superficies\n"
        "Sin recorte de extremos · línea discontinua: mediana",
        fontsize=15,
        fontweight="bold",
    )

    guardar_mostrar(fig, "02_distribucion_precio_area.png")


    # ============================================================
    # 35.3. FRECUENCIAS DE DORMITORIOS, BAÑOS Y ESTACIONAMIENTOS
    # Se mantienen las categorías originales, incluidos medios baños.
    # ============================================================

    variables_conteo = {
        "dormitorios": "Dormitorios",
        "banos": "Baños",
        "estacionamientos": "Estacionamientos",
    }

    fig, axes = plt.subplots(
        3, 3, figsize=(17, 12), layout="constrained"
    )

    for fila, (variable, etiqueta) in enumerate(
        variables_conteo.items()
    ):
        for columna, (tipo, (nombre, color)) in enumerate(
            TIPOS_GRAFICO.items()
        ):
            ax = axes[fila, columna]
            grupo = df_eda_final.loc[
                df_eda_final["tipo_inmueble"].eq(tipo)
            ]
            serie = obtener_numericos(grupo[variable])
            frecuencias = serie.dropna().value_counts().sort_index()

            if frecuencias.empty:
                ax.text(
                    0.5, 0.5, "Sin información",
                    ha="center", va="center", transform=ax.transAxes,
                )
                ax.set_axis_off()
                continue

            porcentajes = frecuencias / frecuencias.sum() * 100

            ax.bar(
                np.arange(len(frecuencias)),
                porcentajes.values,
                color=color,
                alpha=0.85,
            )

            ax.set_xticks(np.arange(len(frecuencias)))
            ax.set_xticklabels(
                [f"{valor:g}" for valor in frecuencias.index],
                rotation=45 if len(frecuencias) > 8 else 0,
            )
            ax.set_title(
                f"{nombre} · n={frecuencias.sum():,}\n"
                f"Sin dato numérico: {serie.isna().sum():,}",
                fontsize=11,
            )
            ax.set_xlabel(etiqueta)
            ax.set_ylabel("Anuncios con dato (%)")
            ax.grid(axis="y", alpha=0.15)
            ax.spines[["top", "right"]].set_visible(False)

    fig.suptitle(
        "Características físicas por tipo de inmueble\n"
        "Estacionamientos: incluye los vacíos completados con cero",
        fontsize=15,
        fontweight="bold",
    )

    guardar_mostrar(fig, "03_caracteristicas_fisicas.png")


    # ============================================================
    # 35.4. ATRIBUTOS NLP POR TIPO DE INMUEBLE
    # Porcentaje de unos entre códigos válidos 0/1.
    # Cero significa no detectado, no ausencia física comprobada.
    # ============================================================

    atributos = [
        columna for columna in df_eda_final.columns
        if columna.startswith("attr_")
    ]

    if atributos:
        nlp = df_eda_final[atributos].apply(
            pd.to_numeric, errors="coerce"
        )
        nlp = nlp.where(nlp.isin([0, 1]))
        nlp["tipo_inmueble"] = df_eda_final["tipo_inmueble"]

        frecuencias_nlp = (
            nlp.groupby("tipo_inmueble")[atributos]
            .mean()
            .mul(100)
            .T
            .reindex(columns=list(TIPOS_GRAFICO))
        )

        orden = frecuencias_nlp.mean(axis=1).sort_values(
            ascending=False
        ).index
        frecuencias_nlp = frecuencias_nlp.loc[orden]

        fig, ax = plt.subplots(
            figsize=(9, max(8, len(atributos) * 0.34)),
            layout="constrained",
        )

        colores = plt.get_cmap("YlGnBu").copy()
        colores.set_bad("#EEEEEE")

        imagen = ax.imshow(
            np.ma.masked_invalid(frecuencias_nlp.to_numpy()),
            cmap=colores,
            vmin=0,
            vmax=100,
            aspect="auto",
        )

        ax.set_xticks(range(len(TIPOS_GRAFICO)))
        ax.set_xticklabels([
            nombre for nombre, _ in TIPOS_GRAFICO.values()
        ])
        ax.set_yticks(range(len(frecuencias_nlp)))
        ax.set_yticklabels([
            variable.removeprefix("attr_").replace("_", " ").capitalize()
            for variable in frecuencias_nlp.index
        ])

        for fila in range(len(frecuencias_nlp)):
            for columna in range(len(TIPOS_GRAFICO)):
                valor = frecuencias_nlp.iloc[fila, columna]
                ax.text(
                    columna, fila,
                    "Sin datos" if pd.isna(valor) else f"{valor:.1f} %",
                    ha="center",
                    va="center",
                    fontsize=9,
                    color="white" if pd.notna(valor) and valor > 55 else "black",
                )

        fig.colorbar(
            imagen, ax=ax, label="Detección entre códigos válidos (%)",
            shrink=0.75,
        )
        ax.set_title(
            "Atributos detectados por NLP\n"
            "Frecuencia de detección, no presencia física verificada",
            fontsize=14,
            fontweight="bold",
            pad=15,
        )

        guardar_mostrar(fig, "04_atributos_nlp.png")

    print(f"Gráficos guardados en: {CARPETA_GRAFICOS.resolve()}")



def etapa_091():
    """Celda de código 91 del notebook original."""
    global Path, ax, barras, cantidad, carpeta, distritos, fig, pd, plt, porcentaje, resumen_distritos_muestra, total_anuncios
    # ============================================================
    # 36. DISTRIBUCIÓN PORCENTUAL DE LA MUESTRA POR DISTRITO
    # ============================================================

    import pandas as pd
    import matplotlib.pyplot as plt
    from pathlib import Path

    # Agrupar sin modificar la base.
    distritos = (
        df_eda_final["distrito"]
        .astype("string")
        .str.strip()
        .str.lower()
        .replace("", pd.NA)
        .fillna("Sin distrito informado")
    )

    resumen_distritos_muestra = (
        distritos.value_counts()
        .rename_axis("distrito")
        .reset_index(name="anuncios")
    )

    total_anuncios = len(df_eda_final)

    resumen_distritos_muestra["porcentaje"] = (
        resumen_distritos_muestra["anuncios"]
        .div(total_anuncios)
        .mul(100)
    )

    resumen_distritos_muestra = (
        resumen_distritos_muestra
        .sort_values(
            ["anuncios", "distrito"],
            ascending=[False, True],
        )
        .reset_index(drop=True)
    )

    # Gráfico de todos los distritos de la muestra.
    fig, ax = plt.subplots(
        figsize=(12, max(6, len(resumen_distritos_muestra) * 0.35)),
        layout="constrained",
    )

    barras = ax.barh(
        resumen_distritos_muestra["distrito"].str.title(),
        resumen_distritos_muestra["porcentaje"],
        color="#256D85",
        height=0.72,
    )

    ax.bar_label(
        barras,
        labels=[
            f"{porcentaje:.2f}%  ·  n={cantidad:,}"
            for porcentaje, cantidad in zip(
                resumen_distritos_muestra["porcentaje"],
                resumen_distritos_muestra["anuncios"],
            )
        ],
        padding=5,
        fontsize=9,
    )

    ax.invert_yaxis()
    ax.set_xlim(
        0,
        resumen_distritos_muestra["porcentaje"].max() * 1.30,
    )
    ax.set_xlabel("Porcentaje del total de anuncios (%)")
    ax.set_ylabel("")
    ax.set_title(
        "Participación de cada distrito en la muestra\n"
        f"Casas, departamentos y habitaciones · N = {total_anuncios:,}",
        fontsize=15,
        fontweight="bold",
        pad=15,
    )

    ax.set_axisbelow(True)
    ax.grid(axis="x", alpha=0.15)
    ax.tick_params(axis="y", length=0, labelsize=10)
    ax.spines[["top", "right", "left"]].set_visible(False)

    # Guardar gráfico y tabla.
    carpeta = (
        Path(CARPETA_PROYECTO)
        / "resultados_eda_revisado"
        / "graficos_descriptivos"
    )
    carpeta.mkdir(parents=True, exist_ok=True)

    fig.savefig(
        carpeta / "05_porcentaje_todos_distritos.png",
        dpi=200,
        bbox_inches="tight",
    )

    resumen_distritos_muestra.to_csv(
        carpeta / "porcentaje_todos_distritos.csv",
        index=False,
        encoding="utf-8-sig",
    )

    plt.show()

    display(
        resumen_distritos_muestra
    )



def etapa_093():
    """Celda de código 93 del notebook original."""
    global MAX_COMBINACIONES, Path, UpSet, carpeta_upset, columna, completos, ejes, fig, incompletos, indicadores_nulos, patrones_con_nulos, patrones_nulos, pd, plt, tabla_patrones_nulos, tiene_nulos, upset, variables_analisis, variables_con_nulos, variables_disponibles
    # ============================================================
    # 37. UPSET: COMBINACIONES DE VALORES FALTANTES
    # ============================================================

    import pandas as pd
    import matplotlib.pyplot as plt
    from upsetplot import UpSet
    from pathlib import Path

    # Variables analíticas: se excluyen columnas de auditoría.
    # Por ejemplo, grupo_posible_duplicado vacío no es un dato
    # inmobiliario faltante.
    variables_analisis = [
        "tipo_inmueble",
        "distrito",
        "precio_pen_pub",
        "area_total_m2",
        "dormitorios",
        "banos",
        "banos_propios",
        "banos_compartidos",
        "estacionamientos",
        "piso_departamento",
        "cant_pisos",
        "latitud",
        "longitud",
    ]

    variables_analisis += [
        columna for columna in df_eda_final.columns
        if columna.startswith("attr_")
    ]

    variables_disponibles = [
        columna for columna in variables_analisis
        if columna in df_eda_final.columns
    ]

    # Incluir únicamente variables que efectivamente tienen nulos.
    variables_con_nulos = [
        columna for columna in variables_disponibles
        if df_eda_final[columna].isna().any()
    ]

    carpeta_upset = (
        Path(CARPETA_PROYECTO)
        / "resultados_eda_revisado"
        / "graficos_descriptivos"
    )
    carpeta_upset.mkdir(parents=True, exist_ok=True)

    if not variables_con_nulos:
        print("No hay nulos en las variables analíticas seleccionadas.")

    else:
        # True indica que la variable está vacía en ese anuncio.
        indicadores_nulos = (
            df_eda_final[variables_con_nulos]
            .isna()
            .reset_index(drop=True)
        )

        # Cada anuncio pertenece a una única combinación exacta.
        patrones_nulos = (
            indicadores_nulos
            .groupby(
                variables_con_nulos,
                observed=True,
                sort=False,
            )
            .size()
            .rename("anuncios")
        )

        # La combinación de todos False corresponde a registros
        # completos en las variables analíticas consideradas.
        tiene_nulos = (
            patrones_nulos.index
            .to_frame(index=False)
            .any(axis=1)
            .to_numpy()
        )

        patrones_con_nulos = patrones_nulos.loc[tiene_nulos]
        completos = int(patrones_nulos.loc[~tiene_nulos].sum())
        incompletos = int(patrones_con_nulos.sum())

        assert completos + incompletos == len(df_eda_final)

        # Tabla de todas las combinaciones para revisión.
        tabla_patrones_nulos = (
            patrones_con_nulos
            .reset_index()
            .sort_values("anuncios", ascending=False)
            .reset_index(drop=True)
        )

        tabla_patrones_nulos["porcentaje_base"] = (
            tabla_patrones_nulos["anuncios"]
            .div(len(df_eda_final))
            .mul(100)
        )

        # Limitar la visualización para que sea legible.
        # Todas las combinaciones permanecen en la tabla exportada.
        MAX_COMBINACIONES = 20

        upset = UpSet(
            patrones_con_nulos,
            subset_size="sum",
            sort_by="cardinality",
            sort_categories_by="cardinality",
            max_subset_rank=MAX_COMBINACIONES,
            show_counts=True,
            show_percentages=False,
            facecolor="#256D85",
            element_size=34,
            intersection_plot_elements=6,
            totals_plot_elements=3,
        )

        fig = plt.figure(figsize=(16, 9))
        ejes = upset.plot(fig=fig)

        ejes["intersections"].set_ylabel(
            "Anuncios por combinación exacta"
        )
        ejes["totals"].set_xlabel("Total de nulos")

        fig.suptitle(
            "¿Qué variables faltan conjuntamente?\n"
            "Combinaciones más frecuentes de valores nulos",
            fontsize=16,
            fontweight="bold",
            y=1.04,
        )

        fig.savefig(
            carpeta_upset / "06_upset_valores_faltantes.png",
            dpi=200,
            bbox_inches="tight",
        )

        tabla_patrones_nulos.to_csv(
            carpeta_upset / "combinaciones_valores_faltantes.csv",
            index=False,
            encoding="utf-8-sig",
        )

        plt.show()

        print(f"Registros analizados: {len(df_eda_final):,}")
        print(f"Sin nulos en las variables seleccionadas: {completos:,}")
        print(f"Con al menos un nulo: {incompletos:,}")
        print(f"Combinaciones distintas con nulos: {len(patrones_con_nulos):,}")
        print(
            "El gráfico muestra las 20 combinaciones más frecuentes "
            "(puede incluir más si hay empates)."
        )

        display(
            tabla_patrones_nulos.head(20)
        )



def etapa_094():
    """Celda de código 94 del notebook original."""
    global Path, PercentFormatter, ax, base_grafico, cantidad, carpeta, colores, columna, conteos_distrito_tipo, fig, formato, inicio, nombres, np, orden, pd, plt, porcentaje, porcentaje_distrito, porcentajes_distrito_tipo, posicion, posiciones, tabla_distrito_tipo, tipo, tipos, total_distrito, total_muestra, valores
    # ============================================================
    # 36. PARTICIPACIÓN POR DISTRITO Y TIPO DE INMUEBLE
    # Denominador: todos los anuncios de df_eda_final.
    # ============================================================

    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    from pathlib import Path
    from matplotlib.ticker import PercentFormatter

    # Copia temporal: no modifica la base final.
    base_grafico = df_eda_final[
        ["distrito", "tipo_inmueble"]
    ].copy()

    base_grafico["distrito"] = (
        base_grafico["distrito"]
        .astype("string")
        .str.strip()
        .str.lower()
        .replace("", pd.NA)
        .fillna("sin distrito informado")
    )

    tipos = ["departamento", "cuarto", "casa"]

    nombres = {
        "departamento": "Departamentos",
        "cuarto": "Habitaciones",
        "casa": "Casas",
    }

    colores = {
        "departamento": "#42958C",
        "cuarto": "#D99A36",
        "casa": "#256D85",
    }

    # Evitar que categorías desconocidas queden fuera del gráfico.
    if not base_grafico["tipo_inmueble"].isin(tipos).all():
        raise ValueError(
            "Existen tipos de inmueble vacíos o no reconocidos. "
            "Revisarlos antes de calcular los porcentajes."
        )

    total_muestra = len(base_grafico)

    if total_muestra == 0:
        raise ValueError("La base no contiene anuncios.")

    # Cantidad de anuncios por distrito y tipo.
    conteos_distrito_tipo = pd.crosstab(
        base_grafico["distrito"],
        base_grafico["tipo_inmueble"],
    ).reindex(columns=tipos, fill_value=0)

    # Ordenar distritos por cantidad total de anuncios.
    orden = (
        conteos_distrito_tipo.sum(axis=1)
        .rename("total")
        .reset_index()
        .sort_values(
            ["total", "distrito"],
            ascending=[False, True],
        )["distrito"]
    )

    conteos_distrito_tipo = conteos_distrito_tipo.loc[orden]

    # Todos los porcentajes utilizan el mismo denominador.
    porcentajes_distrito_tipo = (
        conteos_distrito_tipo.div(total_muestra).mul(100)
    )

    total_distrito = conteos_distrito_tipo.sum(axis=1)
    porcentaje_distrito = porcentajes_distrito_tipo.sum(axis=1)

    assert int(total_distrito.sum()) == total_muestra
    assert np.isclose(porcentaje_distrito.sum(), 100)

    # ------------------------------------------------------------
    # Gráfico horizontal de barras apiladas
    # ------------------------------------------------------------
    fig, ax = plt.subplots(
        figsize=(14, max(7, len(conteos_distrito_tipo) * 0.38)),
        layout="constrained",
    )

    posiciones = np.arange(len(conteos_distrito_tipo))
    inicio = np.zeros(len(conteos_distrito_tipo))

    for tipo in tipos:
        valores = porcentajes_distrito_tipo[tipo].to_numpy()

        ax.barh(
            posiciones,
            valores,
            left=inicio,
            height=0.75,
            label=nombres[tipo],
            color=colores[tipo],
        )

        inicio += valores

    # Etiqueta final: porcentaje total y cantidad del distrito.
    for posicion, porcentaje, cantidad in zip(
        posiciones,
        porcentaje_distrito,
        total_distrito,
    ):
        ax.annotate(
            f"{porcentaje:.2f}% · n={cantidad:,}",
            xy=(porcentaje, posicion),
            xytext=(6, 0),
            textcoords="offset points",
            va="center",
            fontsize=9,
        )

    ax.set_yticks(posiciones)
    ax.set_yticklabels(
        conteos_distrito_tipo.index.str.title(),
        fontsize=10,
    )
    ax.invert_yaxis()

    ax.set_xlim(0, porcentaje_distrito.max() * 1.35)
    ax.xaxis.set_major_formatter(PercentFormatter(xmax=100))
    ax.set_xlabel("Porcentaje del total de la muestra")
    ax.set_ylabel("")

    ax.set_title(
        "Participación por distrito y tipo de inmueble\n"
        f"Todos los porcentajes se calculan sobre N = {total_muestra:,} anuncios",
        fontsize=15,
        fontweight="bold",
        pad=18,
    )

    ax.legend(
        loc="lower right",
        title="Tipo de inmueble",
        frameon=False,
    )

    ax.set_axisbelow(True)
    ax.grid(axis="x", alpha=0.15)
    ax.tick_params(axis="y", length=0)
    ax.spines[["top", "right", "left"]].set_visible(False)

    # ------------------------------------------------------------
    # Tabla con porcentajes exactos, incluidos segmentos pequeños
    # ------------------------------------------------------------
    tabla_distrito_tipo = porcentajes_distrito_tipo.rename(
        columns={
            tipo: f"{nombres[tipo]} (%)"
            for tipo in tipos
        }
    ).copy()

    tabla_distrito_tipo["Total distrito (%)"] = porcentaje_distrito
    tabla_distrito_tipo["Anuncios"] = total_distrito
    tabla_distrito_tipo = tabla_distrito_tipo.reset_index()

    # Guardar resultados.
    carpeta = (
        Path(CARPETA_PROYECTO)
        / "resultados_eda_revisado"
        / "graficos_descriptivos"
    )
    carpeta.mkdir(parents=True, exist_ok=True)

    fig.savefig(
        carpeta / "porcentaje_distrito_por_inmueble.png",
        dpi=200,
        bbox_inches="tight",
    )

    tabla_distrito_tipo.to_csv(
        carpeta / "porcentaje_distrito_por_inmueble.csv",
        index=False,
        encoding="utf-8-sig",
    )

    plt.show()

    formato = {
        columna: "{:.2f}%"
        for columna in tabla_distrito_tipo.columns
        if "(%)" in columna
    }
    formato["Anuncios"] = "{:,.0f}"

    display(tabla_distrito_tipo)



def etapa_096():
    """Celda de código 96 del notebook original."""
    global Path, carpeta, cols_mantener, columna, columnas_ausentes, datos, df_modelo, entrada, pd, resumen, salida, seleccion
    import pandas as pd
    from pathlib import Path

    # 1. Cargar la base final del EDA y definir ruta final en data/interim/
    carpeta = Path(CARPETA_PROYECTO) / "resultados_eda_revisado"
    entrada = carpeta / "base_alquileres_eda_final.csv"
    salida = Path(ARCHIVO_MODELO_SALIDA)
    salida.parent.mkdir(parents=True, exist_ok=True)

    datos = pd.read_csv(entrada, encoding="utf-8-sig")

    # 2. Seleccionar únicamente las variables solicitadas.
    cols_mantener = [
        'distrito',
        'ambito',
        'tipo_inmueble',
        'precio_pen_pub',
        'dormitorios',
        'estacionamientos',
        'latitud',
        'longitud',
        'banos_propios',
        'banos_compartidos',
        'attr_amoblado',
        'attr_piscina',
        'attr_jardin',
        'attr_terraza',
        'attr_seguridad',
        'attr_ascensor',
        'attr_mascotas',
        'attr_lavanderia',
        'attr_cuarto_servicio',
        'attr_aire_acondicionado',
        'attr_gimnasio',
        'attr_a_estrenar',
        'attr_remodelado',
        'attr_linea_blanca',
        'attr_agua_caliente',
        'attr_walk_in_closet',
        'attr_coworking',
        'attr_zona_parrilla',
        'attr_servicios_basicos',
        'attr_internet'
    ]

    columnas_ausentes = [
        columna for columna in cols_mantener
        if columna not in datos.columns
    ]
    if columnas_ausentes:
        raise ValueError(f"Columnas no encontradas: {columnas_ausentes}")

    seleccion = datos.loc[:, cols_mantener].copy()

    # Reconocer también como faltantes las celdas vacías o con espacios.
    seleccion = seleccion.replace(r"^\s*$", pd.NA, regex=True)

    # 3. Eliminar filas con al menos un faltante en las variables seleccionadas.
    df_modelo = seleccion.dropna(how="any").reset_index(drop=True)

    # 4. Guardar el resultado final del modelo en data/interim/silver_alquileres_eda.csv
    df_modelo.to_csv(salida, index=False, encoding="utf-8-sig")

    resumen = pd.DataFrame({
        "concepto": [
            "Registros de entrada",
            "Registros eliminados por faltantes",
            "Registros conservados",
            "Variables conservadas"
        ],
        "cantidad": [
            len(datos),
            len(datos) - len(df_modelo),
            len(df_modelo),
            df_modelo.shape[1]
        ]
    })

    display(resumen)
    print(f"Archivo guardado: {salida}")

def etapa_097():
    """Celda de código 97 del notebook original."""
    global ARCHIVO, CARPETA_BASE, CARPETA_GRAFICOS, COLORES, FuncFormatter, MIN_ANUNCIOS, Path, TIPOS, atributos, ax, barra, barras, base_tipo, c, caja, cajas, caracteristicas, conteos, correlacion, d, datos, datos_precio, desplazamiento, desplazamientos, errores, etiqueta, etiquetas, fig, formato_numero, frecuencia, guardar_grafico, i, imagen, j, n, niveles, nota, np, numero, orden, pd, plt, porcentajes, posiciones, precios_validos, resumen_precio, s, series, sub, t, tabla, tipo, tipos_desconocidos, tipos_presentes, titulo, v, valor, variable, variables_con_variacion, variables_correlacion, x, y
    # ============================================================
    # GRÁFICOS PARA EL INFORME: BASE COMPLETA PARA MODELAMIENTO
    # Cada gráfico se muestra y guarda como una imagen independiente.
    # ============================================================

    from pathlib import Path
    import numpy as np
    import pandas as pd
    import matplotlib.pyplot as plt
    from matplotlib.ticker import FuncFormatter

    # ------------------------------------------------------------
    # 1. CONFIGURACIÓN Y CARGA
    # ------------------------------------------------------------

    CARPETA_BASE = Path(CARPETA_PROYECTO) / "resultados_eda_revisado"
    ARCHIVO = Path(ARCHIVO_MODELO_SALIDA)
    CARPETA_GRAFICOS = CARPETA_BASE / "graficos_modelamiento"
    CARPETA_GRAFICOS.mkdir(parents=True, exist_ok=True)

    datos = pd.read_csv(ARCHIVO, encoding="utf-8-sig")
    datos = datos.replace(r"^\s*$", pd.NA, regex=True)

    if datos.empty:
        raise ValueError("La base no contiene registros.")

    if datos.isna().any().any():
        raise ValueError(
            "La base contiene faltantes. Revisa el bloque de casos completos."
        )

    TIPOS = {
        "casa": "Casas",
        "cuarto": "Habitaciones",
        "departamento": "Departamentos"
    }

    COLORES = {
        "casa": "#256D85",
        "cuarto": "#D99A36",
        "departamento": "#42958C"
    }

    tipos_desconocidos = set(datos["tipo_inmueble"]) - set(TIPOS)
    if tipos_desconocidos:
        raise ValueError(f"Tipos no reconocidos: {tipos_desconocidos}")

    MIN_ANUNCIOS = 10

    plt.rcParams.update({
        "font.size": 11,
        "axes.titlesize": 14,
        "axes.labelsize": 11,
        "figure.facecolor": "white",
        "axes.spines.top": False,
        "axes.spines.right": False
    })

    formato_numero = FuncFormatter(lambda valor, _: f"{valor:,.0f}")


    def guardar_grafico(fig, nombre, nota):
        """Guarda y muestra una figura independiente."""
        fig.text(
            0.01, 0.01, nota,
            fontsize=9, color="#555555",
            ha="left", va="bottom"
        )
        fig.tight_layout(rect=(0, 0.07, 1, 1))
        fig.savefig(
            CARPETA_GRAFICOS / f"{nombre}.png",
            dpi=300, bbox_inches="tight"
        )
        plt.show()
        plt.close(fig)


    def resumen_precio(base, grupos):
        """Cantidad, mediana y rango intercuartílico del alquiler."""
        return (
            base.groupby(grupos, observed=True)["precio_pen_pub"]
            .agg(
                anuncios="count",
                mediana="median",
                p25=lambda x: x.quantile(0.25),
                p75=lambda x: x.quantile(0.75)
            )
            .reset_index()
        )


    # Copia para los gráficos de precio con escala logarítmica.
    # No modifica la base ni elimina registros del archivo original.
    precios_validos = (
        np.isfinite(datos["precio_pen_pub"])
        & datos["precio_pen_pub"].gt(0)
    )
    datos_precio = datos.loc[precios_validos].copy()

    print(f"Registros de la base: {len(datos):,}")
    print(f"Variables: {datos.shape[1]}")
    print(
        "Registros no representables en gráficos de precio:",
        int((~precios_validos).sum())
    )


    # ------------------------------------------------------------
    # GRÁFICO 1. COMPOSICIÓN POR TIPO DE INMUEBLE
    # Permite conocer el peso de cada segmento en la muestra.
    # ------------------------------------------------------------

    conteos = (
        datos["tipo_inmueble"]
        .value_counts()
        .reindex(TIPOS, fill_value=0)
    )
    porcentajes = conteos / len(datos) * 100

    fig, ax = plt.subplots(figsize=(9, 5))

    barras = ax.barh(
        [TIPOS[t] for t in conteos.index],
        porcentajes,
        color=[COLORES[t] for t in conteos.index]
    )

    for barra, tipo in zip(barras, conteos.index):
        ax.text(
            barra.get_width() + 0.7,
            barra.get_y() + barra.get_height() / 2,
            f"{porcentajes[tipo]:.2f}% · n = {conteos[tipo]:,}",
            va="center"
        )

    ax.set_xlim(0, porcentajes.max() * 1.35)
    ax.invert_yaxis()
    ax.set_xlabel("Porcentaje del total de anuncios")
    ax.set_title("Composición de la muestra por tipo de inmueble")
    ax.grid(axis="x", alpha=0.2)
    ax.set_axisbelow(True)

    guardar_grafico(
        fig,
        "01_composicion_tipo",
        "Los porcentajes describen la muestra analizada, no la participación "
        "de cada tipo en el mercado inmobiliario."
    )


    # ------------------------------------------------------------
    # GRÁFICO 2. DISTRIBUCIÓN DEL ALQUILER POR TIPO
    # Compara mediana, dispersión y valores extremos.
    # ------------------------------------------------------------

    tipos_presentes = [
        t for t in TIPOS
        if datos_precio["tipo_inmueble"].eq(t).any()
    ]

    series = [
        datos_precio.loc[
            datos_precio["tipo_inmueble"].eq(t), "precio_pen_pub"
        ]
        for t in tipos_presentes
    ]

    fig, ax = plt.subplots(figsize=(10, 6))

    cajas = ax.boxplot(
        series,
        patch_artist=True,
        widths=0.55,
        medianprops={"color": "black", "linewidth": 1.7},
        flierprops={
            "marker": "o",
            "markersize": 3,
            "alpha": 0.25
        }
    )

    for caja, tipo in zip(cajas["boxes"], tipos_presentes):
        caja.set_facecolor(COLORES[tipo])
        caja.set_alpha(0.75)

    ax.set_xticks(range(1, len(tipos_presentes) + 1))
    ax.set_xticklabels([
        f"{TIPOS[t]}\n(n = {len(s):,})"
        for t, s in zip(tipos_presentes, series)
    ])

    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(formato_numero)
    ax.set_ylabel("Alquiler ofertado (S/) · escala logarítmica")
    ax.set_title("Distribución del alquiler ofertado por tipo de inmueble")
    ax.grid(axis="y", alpha=0.2)

    guardar_grafico(
        fig,
        "02_distribucion_alquiler",
        "La caja contiene el 50% central. Los puntos fuera de los bigotes "
        "son extremos estadísticos; no necesariamente errores."
    )


    # ------------------------------------------------------------
    # GRÁFICOS 3–5. ALQUILER POR DISTRITO
    # Una imagen por tipo de inmueble.
    # Incluye todos los distritos con al menos 10 anuncios de ese tipo.
    # ------------------------------------------------------------

    for numero, (tipo, titulo) in enumerate(TIPOS.items(), start=3):

        base_tipo = datos_precio.loc[
            datos_precio["tipo_inmueble"].eq(tipo)
        ]

        tabla = resumen_precio(base_tipo, ["distrito"])
        tabla = (
            tabla.loc[tabla["anuncios"].ge(MIN_ANUNCIOS)]
            .sort_values("mediana")
        )

        if tabla.empty:
            continue

        y = np.arange(len(tabla))

        fig, ax = plt.subplots(
            figsize=(11, max(5, len(tabla) * 0.35))
        )

        ax.hlines(
            y, tabla["p25"], tabla["p75"],
            color=COLORES[tipo], alpha=0.5, linewidth=4
        )
        ax.scatter(
            tabla["mediana"], y,
            color=COLORES[tipo], s=45, zorder=3
        )

        ax.set_yticks(y)
        ax.set_yticklabels([
            f"{d.title()} (n={n:,})"
            for d, n in zip(tabla["distrito"], tabla["anuncios"])
        ])

        ax.set_xlim(left=0)
        ax.xaxis.set_major_formatter(formato_numero)
        ax.set_xlabel("Alquiler ofertado (S/)")
        ax.set_title(
            f"{titulo}: alquiler por distrito\n"
            "Mediana y rango P25–P75"
        )
        ax.grid(axis="x", alpha=0.2)

        guardar_grafico(
            fig,
            f"{numero:02d}_alquiler_distrito_{tipo}",
            f"Se muestran distritos con ≥ {MIN_ANUNCIOS} anuncios. "
            "El intervalo representa el 50% central, no un intervalo de confianza."
        )


    # ------------------------------------------------------------
    # GRÁFICOS 6–8. ALQUILER Y CARACTERÍSTICAS FÍSICAS
    # Una imagen por variable; colores por tipo de inmueble.
    # Se muestran medianas e intervalos P25–P75.
    # ------------------------------------------------------------

    caracteristicas = {
        "dormitorios": "Número de dormitorios",
        "banos_propios": "Número de baños propios",
        "estacionamientos": "Número de estacionamientos"
    }

    for numero, (variable, etiqueta) in enumerate(
        caracteristicas.items(), start=6
    ):
        tabla = resumen_precio(
            datos_precio, ["tipo_inmueble", variable]
        )
        tabla = tabla.loc[tabla["anuncios"].ge(MIN_ANUNCIOS)]

        if tabla.empty:
            continue

        niveles = sorted(tabla[variable].unique())
        posiciones = {valor: i for i, valor in enumerate(niveles)}
        desplazamientos = {"casa": -0.22, "cuarto": 0, "departamento": 0.22}

        fig, ax = plt.subplots(
            figsize=(max(10, len(niveles) * 0.8), 6)
        )

        for tipo, titulo in TIPOS.items():
            sub = tabla.loc[tabla["tipo_inmueble"].eq(tipo)]
            if sub.empty:
                continue

            x = np.array([
                posiciones[v] for v in sub[variable]
            ]) + desplazamientos[tipo]

            errores = np.vstack([
                sub["mediana"] - sub["p25"],
                sub["p75"] - sub["mediana"]
            ])

            ax.errorbar(
                x, sub["mediana"],
                yerr=errores,
                fmt="o",
                color=COLORES[tipo],
                label=titulo,
                capsize=4,
                markersize=6,
                alpha=0.85
            )

        ax.set_xticks(range(len(niveles)))
        ax.set_xticklabels([f"{v:g}" for v in niveles])
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(formato_numero)
        ax.set_xlabel(etiqueta)
        ax.set_ylabel("Alquiler ofertado (S/) · escala logarítmica")
        ax.set_title(
            f"Alquiler según {etiqueta.lower()}\n"
            "Mediana y rango P25–P75"
        )
        ax.legend(title="Tipo de inmueble")
        ax.grid(axis="y", alpha=0.2)

        nota = (
            f"Solo grupos con ≥ {MIN_ANUNCIOS} anuncios. "
            "Las asociaciones no controlan por distrito ni otras características."
        )

        if variable == "estacionamientos":
            nota += "\nEl cero incluye los faltantes completados según la regla del EDA."

        guardar_grafico(
            fig,
            f"{numero:02d}_alquiler_segun_{variable}",
            nota
        )


    # ------------------------------------------------------------
    # GRÁFICO 9. ATRIBUTOS DETECTADOS POR TIPO
    # Permite comparar equipamiento y servicios mencionados.
    # ------------------------------------------------------------

    atributos = [c for c in datos.columns if c.startswith("attr_")]

    if atributos:

        if not datos[atributos].isin([0, 1]).all().all():
            raise ValueError("Hay atributos con códigos distintos de 0 y 1.")

        frecuencia = (
            datos.groupby("tipo_inmueble")[atributos]
            .mean()
            .mul(100)
            .reindex(TIPOS)
            .T
        )

        orden = datos[atributos].mean().sort_values(ascending=False).index
        frecuencia = frecuencia.loc[orden]

        etiquetas = [
            c.replace("attr_", "").replace("_", " ").capitalize()
            for c in frecuencia.index
        ]

        y = np.arange(len(frecuencia))
        fig, ax = plt.subplots(figsize=(11, max(7, len(atributos) * 0.4)))

        for desplazamiento, (tipo, titulo) in zip(
            [-0.22, 0, 0.22], TIPOS.items()
        ):
            ax.scatter(
                frecuencia[tipo], y + desplazamiento,
                color=COLORES[tipo], label=titulo, s=45
            )

        ax.set_yticks(y)
        ax.set_yticklabels(etiquetas)
        ax.invert_yaxis()
        ax.set_xlim(0, 105)
        ax.set_xlabel("Anuncios con atributo detectado dentro de cada tipo (%)")
        ax.set_title("Atributos detectados en las publicaciones")
        ax.legend()
        ax.grid(axis="x", alpha=0.2)

        guardar_grafico(
            fig,
            "09_atributos_por_tipo",
            "1 = atributo detectado por la extracción. "
            "0 = no detectado; no demuestra que el inmueble carezca del atributo."
        )


    # ------------------------------------------------------------
    # GRÁFICOS 10–12. CORRELACIONES POR TIPO
    # Spearman evalúa asociaciones monotónicas entre variables.
    # Se omiten variables constantes dentro de cada segmento.
    # ------------------------------------------------------------

    variables_correlacion = {
        "precio_pen_pub": "Alquiler",
        "dormitorios": "Dormitorios",
        "banos_propios": "Baños propios",
        "banos_compartidos": "Baños compartidos",
        "estacionamientos": "Estacionamientos"
    }

    for numero, (tipo, titulo) in enumerate(TIPOS.items(), start=10):

        base_tipo = datos_precio.loc[
            datos_precio["tipo_inmueble"].eq(tipo),
            list(variables_correlacion)
        ]

        variables_con_variacion = [
            c for c in base_tipo.columns
            if base_tipo[c].nunique() > 1
        ]

        if len(variables_con_variacion) < 2:
            continue

        # Correlación de Pearson sobre rangos = Spearman.
        correlacion = (
            base_tipo[variables_con_variacion]
            .rank(method="average")
            .corr()
        )

        fig, ax = plt.subplots(figsize=(8, 7))

        imagen = ax.imshow(
            correlacion,
            cmap="RdBu",
            vmin=-1, vmax=1
        )

        etiquetas = [
            variables_correlacion[c] for c in correlacion.columns
        ]

        ax.set_xticks(range(len(etiquetas)))
        ax.set_yticks(range(len(etiquetas)))
        ax.set_xticklabels(etiquetas, rotation=35, ha="right")
        ax.set_yticklabels(etiquetas)

        for i in range(len(etiquetas)):
            for j in range(len(etiquetas)):
                valor = correlacion.iloc[i, j]
                ax.text(
                    j, i, f"{valor:.2f}",
                    ha="center", va="center",
                    color="white" if abs(valor) >= 0.6 else "black"
                )

        barra = fig.colorbar(imagen, ax=ax, shrink=0.8)
        barra.set_label("Correlación de Spearman")

        ax.set_title(
            f"{titulo}: asociación entre variables\n"
            f"n = {len(base_tipo):,}"
        )

        guardar_grafico(
            fig,
            f"{numero:02d}_correlaciones_{tipo}",
            "Se omiten variables constantes. "
            "La correlación no demuestra causalidad ni importancia predictiva."
        )

    print(f"\nGráficos guardados en: {CARPETA_GRAFICOS}")



def eliminar_columnas(
    datos: pd.DataFrame,
    columnas: list[str],
) -> pd.DataFrame:
    """Retira las columnas indicadas sin modificar la base original."""
    no_encontradas = sorted(set(columnas) - set(datos.columns))

    if no_encontradas:
        raise ValueError(
            f"Estas columnas no existen en la base: {no_encontradas}"
        )

    return datos.drop(columns=columnas).copy()



def aplicar_tratamiento_inicial(datos: pd.DataFrame):
    """Aplica las reglas acordadas sin modificar el DataFrame recibido."""

    columnas_requeridas = [
        "id_anuncio",
        "tipo_inmueble",
        "portal",
        "dormitorios",
        "estacionamientos",
    ]

    faltantes = sorted(set(columnas_requeridas) - set(datos.columns))

    if faltantes:
        raise ValueError(f"Faltan columnas requeridas: {faltantes}")

    # --------------------------------------------------------
    # 1. Separar registros sin dormitorios
    # --------------------------------------------------------
    sin_dormitorios = datos["dormitorios"].isna()

    excluidos = datos.loc[sin_dormitorios].copy()
    excluidos["motivo_exclusion"] = "Dormitorios sin información"

    tratados = datos.loc[~sin_dormitorios].copy()

    # --------------------------------------------------------
    # 2. Registrar y completar estacionamientos faltantes
    #    Se aplica únicamente a los registros conservados.
    # --------------------------------------------------------
    sin_estacionamientos = tratados["estacionamientos"].isna()

    cambios = tratados.loc[
        sin_estacionamientos,
        ["id_anuncio", "tipo_inmueble", "portal", "estacionamientos"],
    ].copy()

    cambios = cambios.rename(
        columns={"estacionamientos": "valor_anterior"}
    )
    cambios["valor_nuevo"] = 0
    cambios["motivo"] = (
        "Vacío significa que no tiene estacionamiento, según el equipo"
    )

    tratados["estacionamientos"] = (
        tratados["estacionamientos"].fillna(0)
    )

    # --------------------------------------------------------
    # 3. Balance y verificaciones
    # --------------------------------------------------------
    balance = pd.DataFrame({
        "concepto": [
            "Registros de entrada",
            "Registros excluidos por dormitorios faltantes",
            "Registros conservados",
            "Estacionamientos completados con cero",
        ],
        "cantidad": [
            len(datos),
            len(excluidos),
            len(tratados),
            len(cambios),
        ],
    })

    assert len(datos) == len(tratados) + len(excluidos)
    assert tratados["dormitorios"].notna().all()
    assert tratados["estacionamientos"].notna().all()
    assert tratados.columns.equals(datos.columns)

    return tratados, excluidos, cambios, balance



def identificar_inconsistencias(datos: pd.DataFrame) -> pd.DataFrame:
    """Identifica problemas de dominio y sospechas sin modificar datos."""

    variables = [
        "precio_pen_pub", "area_total_m2", "dormitorios",
        "banos", "banos_propios", "banos_compartidos",
        "estacionamientos", "piso_departamento", "cant_pisos",
    ]

    requeridas = {"id_anuncio", "tipo_inmueble", "portal", *variables}
    faltantes = requeridas - set(datos.columns)

    if faltantes:
        raise ValueError(f"Faltan columnas: {sorted(faltantes)}")

    base = datos.reset_index(drop=True)
    numericas = base[variables].apply(pd.to_numeric, errors="coerce")
    registros = []

    def registrar(mascara, variable, categoria, motivo):
        for indice in base.index[mascara.fillna(False)]:
            registros.append({
                "id_anuncio": base.at[indice, "id_anuncio"],
                "tipo_inmueble": base.at[indice, "tipo_inmueble"],
                "portal": base.at[indice, "portal"],
                "variable": variable,
                "valor_original": base.at[indice, variable],
                "categoria": categoria,
                "motivo": motivo,
            })

    # 1. Formato y dominio de las variables.
    conteos_enteros = {
        "dormitorios", "banos_propios", "banos_compartidos",
        "estacionamientos", "piso_departamento", "cant_pisos",
    }

    for variable in variables:
        serie = numericas[variable]
        finitos = serie.notna() & np.isfinite(serie)

        registrar(
            base[variable].notna() & serie.isna(),
            variable, "Formato",
            "Valor no interpretable como número; contrastar fuente.",
        )
        registrar(
            serie.notna() & ~np.isfinite(serie),
            variable, "Dominio",
            "Valor infinito: no representa una medición válida.",
        )

        if variable != "piso_departamento":
            registrar(
                finitos & serie.lt(0),
                variable, "Dominio",
                "Valor negativo incompatible con la variable.",
            )

        if variable in {"precio_pen_pub", "area_total_m2", "cant_pisos"}:
            registrar(
                finitos & serie.eq(0),
                variable, "Dominio",
                "Cero no representa un valor válido para esta variable.",
            )

        if variable in conteos_enteros:
            fraccionario = ~np.isclose(
                serie.fillna(0), serie.fillna(0).round(),
                rtol=0, atol=1e-8,
            )
            registrar(
                finitos & fraccionario,
                variable, "Dominio",
                "El conteo debe expresarse como número entero.",
            )

    # 2. Valores sospechosos: requieren evidencia antes de corregir.
    registrar(
        numericas["area_total_m2"].gt(0)
        & numericas["area_total_m2"].lt(5),
        "area_total_m2", "Sospecha",
        "Área de hasta 5 m²: verificar unidad, extracción y espacio alquilado.",
    )
    registrar(
        numericas["precio_pen_pub"].gt(0)
        & numericas["precio_pen_pub"].le(1),
        "precio_pen_pub", "Sospecha",
        "Precio posiblemente simbólico; verificar alquiler mensual.",
    )
    registrar(
        base["tipo_inmueble"].eq("cuarto")
        & numericas["dormitorios"].gt(1),
        "dormitorios", "Sospecha",
        "Podría describir toda la vivienda y no la habitación alquilada.",
    )

    for variable in ["dormitorios", "banos"]:
        registrar(
            numericas[variable].eq(0),
            variable, "Sospecha",
            "Verificar significado del cero; no asumir que es un faltante.",
        )

    registrar(
        numericas["piso_departamento"].lt(0),
        "piso_departamento", "Sospecha",
        "Verificar si corresponde a un sótano.",
    )

    # 3. Coherencia entre variables.
    piso_incompatible = numericas["piso_departamento"].gt(
        numericas["cant_pisos"]
    )
    for variable in ["piso_departamento", "cant_pisos"]:
        registrar(
            piso_incompatible, variable, "Coherencia",
            "Piso de ubicación superior al total de pisos; revisar definiciones.",
        )

    for componente in ["banos_propios", "banos_compartidos"]:
        incompatibles = numericas[componente].gt(numericas["banos"])
        for variable in [componente, "banos"]:
            registrar(
                incompatibles, variable, "Coherencia",
                f"{componente} supera a banos; contrastar ambos campos.",
            )

    columnas = [
        "id_anuncio", "tipo_inmueble", "portal", "variable",
        "valor_original", "categoria", "motivo",
    ]
    return pd.DataFrame(registros, columns=columnas).drop_duplicates()



def aplicar_decisiones(
    datos: pd.DataFrame,
    decisiones: pd.DataFrame,
):
    """Aplica decisiones documentadas sin modificar la base recibida."""

    # --------------------------------------------------------
    # 1. Validar estructura e identificadores
    # --------------------------------------------------------
    columnas_requeridas = {
        "id_anuncio",
        "accion",
        "variable",
        "valor_esperado",
        "valor_nuevo",
        "evidencia",
    }

    faltantes = columnas_requeridas - set(decisiones.columns)

    if faltantes:
        raise ValueError(
            f"Faltan columnas en las decisiones: {sorted(faltantes)}"
        )

    if datos["id_anuncio"].isna().any():
        raise ValueError("Hay registros sin id_anuncio.")

    if datos["id_anuncio"].duplicated().any():
        raise ValueError("Hay identificadores repetidos en la base.")

    if decisiones["id_anuncio"].isna().any():
        raise ValueError("Hay decisiones sin id_anuncio.")

    acciones_permitidas = {
        "corregir",
        "excluir",
        "invalidar_valor",
        "no_verificado",
    }

    if not decisiones["accion"].isin(acciones_permitidas).all():
        raise ValueError("Hay acciones no reconocidas en las decisiones.")

    evidencia_vacia = (
        decisiones["evidencia"].isna()
        | decisiones["evidencia"].astype(str).str.strip().eq("")
    )

    if evidencia_vacia.any():
        raise ValueError("Toda decisión debe incluir evidencia o motivo.")

    # Permitir cambios en varias variables del mismo anuncio,
    # pero no dos decisiones para el mismo campo.
    decisiones_campos = decisiones.loc[
        ~decisiones["accion"].eq("excluir")
    ]

    if decisiones_campos.duplicated(
        ["id_anuncio", "variable"]
    ).any():
        raise ValueError(
            "Hay decisiones repetidas para un mismo anuncio y variable."
        )

    decisiones_exclusion = decisiones.loc[
        decisiones["accion"].eq("excluir")
    ]

    if decisiones_exclusion["id_anuncio"].duplicated().any():
        raise ValueError("Hay exclusiones repetidas.")

    ids_excluir = set(decisiones_exclusion["id_anuncio"])

    if ids_excluir & set(decisiones_campos["id_anuncio"]):
        raise ValueError(
            "Un anuncio no puede excluirse y modificarse "
            "en la misma ronda."
        )

    base = datos.set_index("id_anuncio", drop=False)

    # --------------------------------------------------------
    # 2. Verificar todas las decisiones antes de aplicar cambios
    # --------------------------------------------------------
    for decision in decisiones.to_dict("records"):
        identificador = decision["id_anuncio"]

        if identificador not in base.index:
            raise ValueError(f"No se encontró: {identificador}")

        if decision["accion"] == "excluir":
            continue

        variable = decision["variable"]

        if variable not in base.columns or variable == "id_anuncio":
            raise ValueError(
                f"Variable no válida para modificar: {variable}"
            )

        actual = base.at[identificador, variable]
        esperado = decision["valor_esperado"]

        coinciden = (
            (pd.isna(actual) and pd.isna(esperado))
            or (
                pd.notna(actual)
                and pd.notna(esperado)
                and actual == esperado
            )
        )

        if not coinciden:
            raise ValueError(
                f"{identificador} — {variable}: "
                f"se esperaba {esperado!r}, "
                f"pero se encontró {actual!r}."
            )

        if (
            decision["accion"] == "corregir"
            and pd.isna(decision["valor_nuevo"])
        ):
            raise ValueError(
                "Para reemplazar por NaN utiliza "
                "'invalidar_valor' o 'no_verificado'."
            )

    # --------------------------------------------------------
    # 3. Conservar los anuncios excluidos y sus motivos
    # --------------------------------------------------------
    excluidos = datos.loc[
        datos["id_anuncio"].isin(ids_excluir)
    ].copy()

    motivos_exclusion = decisiones_exclusion.set_index(
        "id_anuncio"
    )["evidencia"]

    excluidos["motivo_exclusion_revision"] = (
        excluidos["id_anuncio"].map(motivos_exclusion)
    )

    # --------------------------------------------------------
    # 4. Aplicar cambios y registrar la auditoría
    # --------------------------------------------------------
    resultado = datos.copy()
    registros_auditoria = []

    for decision in decisiones.to_dict("records"):
        identificador = decision["id_anuncio"]
        accion = decision["accion"]

        if accion == "excluir":
            variable = "pertenencia_base"
            anterior = "Incluido"
            nuevo = "Excluido"

        else:
            variable = decision["variable"]
            anterior = base.at[identificador, variable]

            nuevo = (
                np.nan
                if accion in {"invalidar_valor", "no_verificado"}
                else decision["valor_nuevo"]
            )

            mascara = resultado["id_anuncio"].eq(identificador)
            resultado.loc[mascara, variable] = nuevo

        registros_auditoria.append({
            "id_anuncio": identificador,
            "accion": accion,
            "variable": variable,
            "valor_anterior": anterior,
            "valor_nuevo": nuevo,
            "evidencia": decision["evidencia"],
            "fuente_evidencia": (
                "Cruce de textos y campos disponibles "
                "en la base original"
                if accion == "no_verificado"
                else "Evidencia documentada de la base original"
            ),
        })

    resultado = resultado.loc[
        ~resultado["id_anuncio"].isin(ids_excluir)
    ].copy()

    auditoria = pd.DataFrame(
        registros_auditoria,
        columns=[
            "id_anuncio",
            "accion",
            "variable",
            "valor_anterior",
            "valor_nuevo",
            "evidencia",
            "fuente_evidencia",
        ],
    )

    # --------------------------------------------------------
    # 5. Balance de registros y campos tratados
    # --------------------------------------------------------
    balance = pd.DataFrame({
        "concepto": [
            "Registros de entrada",
            "Registros excluidos",
            "Registros conservados",
            "Anuncios corregidos o reclasificados",
            "Campos corregidos",
            "Campos invalidados por error confirmado",
            "Campos no verificados reemplazados por NaN",
        ],
        "cantidad": [
            len(datos),
            len(excluidos),
            len(resultado),
            decisiones.loc[
                decisiones["accion"].eq("corregir"),
                "id_anuncio",
            ].nunique(),
            int(decisiones["accion"].eq("corregir").sum()),
            int(decisiones["accion"].eq("invalidar_valor").sum()),
            int(decisiones["accion"].eq("no_verificado").sum()),
        ],
    })

    assert len(resultado) + len(excluidos) == len(datos)
    assert resultado["id_anuncio"].is_unique

    return resultado, excluidos, auditoria, balance


COLS_MODELO = [
    'distrito',
    'ambito',
    'tipo_inmueble',
    'precio_pen_pub',
    'dormitorios',
    'estacionamientos',
    'latitud',
    'longitud',
    'banos_propios',
    'banos_compartidos',
    'attr_amoblado',
    'attr_piscina',
    'attr_jardin',
    'attr_terraza',
    'attr_seguridad',
    'attr_ascensor',
    'attr_mascotas',
    'attr_lavanderia',
    'attr_cuarto_servicio',
    'attr_aire_acondicionado',
    'attr_gimnasio',
    'attr_a_estrenar',
    'attr_remodelado',
    'attr_linea_blanca',
    'attr_agua_caliente',
    'attr_walk_in_closet',
    'attr_coworking',
    'attr_zona_parrilla',
    'attr_servicios_basicos',
    'attr_internet'
]


SHA256_ORIGINAL = 'a79234d66f9fec4d04f9ac74e5af55e1c4f8fea3cbfefaccaf38e8108b8d40c4'

COLS_AUXILIARES = [
    "grupo_inmueble",
    "n_anuncios_grupo",
    "canal",
    "origen_dato",
    "precio_usd_pub",
    "precio_convertido_usd",
    "precision_coord",
    "apto_modelo",
    "motivo_no_apto",
    "id_contenido",
    "fecha_publicacion",
    "modalidad",
    "titulo_anon",
    "ubicacion_texto",
    "motivo_temporalidad",
    "ofrece_temporal",
    "moneda_pub",
    "dormitorios_fuente",
    "dormitorios_conflicto",
    "banos_fuente",
    "banos_conflicto",
    "estacionamientos_fuente",
    "estacionamientos_conflicto",
    "area_titulo_m2",
    "banos_evidencia",
    "es_habitacion",
    "piso_fuente",
    "cant_pisos_fuente",
    "anio_construccion_texto",
    "antiguedad_anios",
    "mantenimiento_usd",
    "mantenimiento_fuente",
    "mantenimiento_incluido",
    "anio_construccion",
    "anio_construccion_fuente",
    "tipo_inmueble_homologado",
    "flag_area_total_menor_construida",
    "ids_anuncios_grupo",
    "descripcion_anon",
    "banos_tipo",
    "mantenimiento_pen",
    "attr_semi_amoblado",
    "attr_servicios_basicos_disponibles",
    "area_terreno_m2",
    "area_construida_m2",
    "area_techada_m2",
    "banos_visita",

]

ETAPAS = {
    int(nombre.split('_')[1]): funcion
    for nombre, funcion in list(globals().items())
    if nombre.startswith('etapa_') and callable(funcion)
}
ETAPAS_GRAFICAS = {4, 10, 20, 55, 63, 66, 78, 87, 88, 90, 91, 93, 94, 97}


def cargar_csv(ruta, separador=','):
    base = pd.read_csv(ruta, encoding='utf-8-sig', sep=separador, low_memory=False)
    base = base.replace(r'^\s*$', np.nan, regex=True)
    if base.empty:
        raise ValueError('La base está vacía.')
    if base.columns.duplicated().any():
        raise ValueError('Nombres de columnas duplicados.')
    return base


def preparar_modelo(base, ruta_salida=None):
    """Casos completos solo en las 30 columnas, con trazabilidad de filas."""
    if ruta_salida is None:
        ruta_salida = ARCHIVO_MODELO_SALIDA
    ruta_salida = Path(ruta_salida)
    ruta_salida.parent.mkdir(parents=True, exist_ok=True)

    faltan = sorted(set(COLS_MODELO) - set(base.columns))
    if faltan:
        raise ValueError(f'Faltan variables del modelo: {faltan}')
    seleccion = base[COLS_MODELO].replace(r'^\s*$', np.nan, regex=True).copy()
    mascara = seleccion.isna().any(axis=1)
    modelo = seleccion.loc[~mascara].reset_index(drop=True)

    # Exportar archivo final para el modelo en data/interim/silver_alquileres_eda.csv
    modelo.to_csv(ruta_salida, index=False, encoding='utf-8-sig')
    LOGGER.info('Archivo final para modelamiento guardado en: %s', ruta_salida)

    carpeta = CARPETA_PROYECTO / 'resultados_eda_revisado'
    carpeta.mkdir(parents=True, exist_ok=True)
    resumen = pd.DataFrame({
        'concepto': ['Entrada', 'Excluidos por faltantes', 'Conservados'],
        'registros': [len(base), int(mascara.sum()), len(modelo)],
        'porcentaje': [100, mascara.mean()*100, (~mascara).mean()*100],
    })
    resumen.to_csv(carpeta / 'balance_modelamiento.csv', index=False, encoding='utf-8-sig')
    seguimiento = pd.DataFrame({'fila_csv': np.arange(len(base)) + 2})
    if 'id_anuncio' in base:
        seguimiento['id_anuncio'] = base['id_anuncio'].to_numpy()
    seguimiento['conservado_modelo'] = (~mascara).to_numpy()
    seguimiento['variables_faltantes'] = seleccion.isna().apply(
        lambda fila: '|'.join(fila.index[fila]), axis=1
    ).to_numpy()
    seguimiento.to_csv(carpeta / 'trazabilidad_modelamiento.csv', index=False, encoding='utf-8-sig')
    # Comparar composición antes/después para documentar selección por faltantes.
    for grupo in ['tipo_inmueble', 'portal', 'distrito']:
        if grupo in base:
            impacto = base.groupby(grupo, dropna=False).size().rename('entrada').to_frame()
            impacto['conservados'] = base.loc[~mascara].groupby(grupo, dropna=False).size()
            impacto['conservados'] = impacto['conservados'].fillna(0).astype(int)
            impacto['excluidos'] = impacto['entrada'] - impacto['conservados']
            impacto['excluidos_pct'] = impacto['excluidos']/impacto['entrada']*100
            impacto.to_csv(carpeta / f'impacto_modelamiento_{grupo}.csv', encoding='utf-8-sig')
    display(resumen)
    return modelo


def ejecutar_nueva_base():
    """No reutiliza evidencias ni correcciones de los anuncios históricos."""
    global df_original, df_eda_final
    df_original = cargar_csv(ARCHIVO_DATOS, ARGUMENTOS.separador)
    requeridas = set(COLS_MODELO) | {
        'id_anuncio', 'portal', 'area_total_m2', 'banos',
        'piso_departamento', 'cant_pisos'
    }
    faltan = sorted(requeridas - set(df_original.columns))
    if faltan:
        raise ValueError(f'Faltan columnas para el EDA: {faltan}')
    if df_original.id_anuncio.isna().any() or not df_original.id_anuncio.is_unique:
        raise ValueError('Los id_anuncio deben ser únicos y no nulos.')
    tipos = set(df_original.tipo_inmueble.dropna())
    if tipos - {'casa', 'cuarto', 'departamento'}:
        raise ValueError(f'Tipos no normalizados: {tipos}')
    base = df_original.drop(columns=[c for c in COLS_AUXILIARES if c in df_original]).copy()
    numericas = (requeridas - {'id_anuncio','portal','distrito','ambito','tipo_inmueble'})
    for columna in sorted(numericas):
        base[columna] = pd.to_numeric(base[columna], errors='raise')
        if np.isinf(base[columna]).any():
            raise ValueError(f'{columna} contiene infinitos; requiere revisión.')
    base, excluidos, cambios, balance = aplicar_tratamiento_inicial(base)
    carpeta = CARPETA_PROYECTO / 'resultados_eda_revisado'
    carpeta.mkdir(parents=True, exist_ok=True)
    if ARGUMENTOS.decisiones:
        decisiones = cargar_csv(ARGUMENTOS.decisiones, ARGUMENTOS.separador)
        # Valores numéricos leídos como texto en columnas de tipos mixtos.
        for i, decision in decisiones.iterrows():
            variable = decision.get('variable')
            if variable in base and pd.api.types.is_numeric_dtype(base[variable]):
                for campo in ['valor_esperado', 'valor_nuevo']:
                    decisiones.at[i, campo] = pd.to_numeric(decision[campo], errors='raise')
        base, retirados, auditoria, _ = aplicar_decisiones(base, decisiones)
        retirados['motivo_exclusion'] = retirados['motivo_exclusion_revision']
        excluidos = pd.concat([excluidos, retirados], ignore_index=True)
        auditoria.to_csv(carpeta/'auditoria_cambios.csv', index=False, encoding='utf-8-sig')
        sin_dormitorios = base.dormitorios.isna()
        adicionales = base.loc[sin_dormitorios].assign(
            motivo_exclusion='Dormitorios sin información tras decisiones documentadas')
        excluidos = pd.concat([excluidos, adicionales], ignore_index=True)
        base = base.loc[~sin_dormitorios].copy()
    df_eda_final = base
    pd.DataFrame(columns=['id_anuncio','accion','variable','valor_esperado',
                          'valor_nuevo','evidencia']).to_csv(
        carpeta/'plantilla_decisiones.csv', index=False, encoding='utf-8-sig')
    pendientes = identificar_inconsistencias(base)
    pendientes.to_csv(carpeta/'campos_pendientes_revision.csv', index=False, encoding='utf-8-sig')
    claves = ['tipo_inmueble','distrito','precio_pen_pub','area_total_m2','dormitorios','banos','latitud','longitud']
    duplicados = base.loc[base[claves].notna().all(axis=1) & base.duplicated(claves, keep=False)]
    duplicados.to_csv(carpeta/'posibles_duplicados_nuevos.csv', index=False, encoding='utf-8-sig')
    base.to_csv(carpeta/'base_alquileres_eda_candidata.csv', index=False, encoding='utf-8-sig')
    excluidos.to_csv(carpeta/'exclusiones_documentadas.csv', index=False, encoding='utf-8-sig')
    cambios.to_csv(carpeta/'estacionamientos_completados_con_cero.csv', index=False, encoding='utf-8-sig')
    assert len(base) + len(excluidos) == len(df_original)
    assert base.id_anuncio.is_unique and excluidos.id_anuncio.is_unique
    assert set(base.id_anuncio).isdisjoint(excluidos.id_anuncio)
    preparar_modelo(base, ruta_salida=ARCHIVO_MODELO_SALIDA)
    LOGGER.warning('Nueva base candidata: %s alertas de campos y %s filas posiblemente duplicadas. '
                   'Revisar antes de declarar una base final.', len(pendientes), len(duplicados))
    if GENERAR_GRAFICOS:
        for numero in [90, 91, 94]:
            ejecutar_etapa(numero)


def main():
    global ARGUMENTOS, CARPETA_PROYECTO, ARCHIVO_DATOS, ARCHIVO_MODELO_SALIDA, CARPETA_LOGS, GENERAR_GRAFICOS, df_eda_final
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--entrada', type=Path, default=RUTA_ENTRADA_DEFAULT,
                        help=f'CSV de entrada (default: {RUTA_ENTRADA_DEFAULT})')
    parser.add_argument('--salida-modelo', type=Path, default=RUTA_SALIDA_MODELO_DEFAULT,
                        help=f'CSV final para modelamiento (default: {RUTA_SALIDA_MODELO_DEFAULT})')
    parser.add_argument('--salida', type=Path, default=RUTA_REPORTES_DEFAULT,
                        help=f'Carpeta de reportes y gráficos (default: {RUTA_REPORTES_DEFAULT})')
    parser.add_argument('--logs', type=Path, default=RUTA_LOGS_DEFAULT,
                        help=f'Carpeta de logs de ejecución (default: {RUTA_LOGS_DEFAULT})')
    parser.add_argument('--modo', choices=['historico', 'nuevo', 'desde-eda'], default='nuevo')
    parser.add_argument('--decisiones', type=Path, help='CSV con decisiones verificadas para una nueva extracción.')
    parser.add_argument('--separador', default=',')
    parser.add_argument('--sin-graficos', action='store_true', help='Solo datos, diagnósticos y auditorías.')
    parser.add_argument('--sobrescribir', action='store_true', default=True,
                        help='Permite reutilizar una carpeta de resultados (activado por defecto).')
    ARGUMENTOS = parser.parse_args()

    ARCHIVO_DATOS = ARGUMENTOS.entrada.expanduser().resolve()
    ARCHIVO_MODELO_SALIDA = ARGUMENTOS.salida_modelo.expanduser().resolve()
    CARPETA_PROYECTO = ARGUMENTOS.salida.expanduser().resolve()
    CARPETA_LOGS = ARGUMENTOS.logs.expanduser().resolve()
    GENERAR_GRAFICOS = not ARGUMENTOS.sin_graficos

    if not ARCHIVO_DATOS.is_file():
        parser.error(f'No existe el CSV: {ARCHIVO_DATOS}')
    if ARCHIVO_DATOS.is_relative_to(CARPETA_PROYECTO):
        parser.error('La carpeta de salida debe ser distinta y no contener el CSV de entrada.')
    if ARGUMENTOS.decisiones and ARGUMENTOS.modo != 'nuevo':
        parser.error('--decisiones se utiliza únicamente en modo nuevo.')
    if CARPETA_PROYECTO.exists() and any(CARPETA_PROYECTO.iterdir()) and not ARGUMENTOS.sobrescribir:
        parser.error('La carpeta de salida no está vacía. Usa otra o --sobrescribir.')

    huella = hashlib.sha256(ARCHIVO_DATOS.read_bytes()).hexdigest()
    if ARGUMENTOS.modo == 'historico' and huella != SHA256_ORIGINAL:
        parser.error('El modo histórico requiere el CSV original exacto de 7,061 filas. '
                     'Para otra extracción usa --modo nuevo; para el EDA final usa --modo desde-eda.')

    CARPETA_PROYECTO.mkdir(parents=True, exist_ok=True)
    CARPETA_LOGS.mkdir(parents=True, exist_ok=True)
    ARCHIVO_MODELO_SALIDA.parent.mkdir(parents=True, exist_ok=True)

    ruta_log = CARPETA_LOGS / 'ejecucion.log'
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s | %(levelname)s | %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(ruta_log, encoding='utf-8')
        ],
        force=True
    )

    if not GENERAR_GRAFICOS:
        Figure.savefig = lambda self, *args, **kwargs: None

    manifiesto = {
        'inicio_utc': datetime.now(timezone.utc).isoformat(),
        'entrada': str(ARCHIVO_DATOS),
        'salida_modelo': str(ARCHIVO_MODELO_SALIDA),
        'salida_reportes': str(CARPETA_PROYECTO),
        'ruta_log': str(ruta_log),
        'sha256_entrada': huella,
        'modo': ARGUMENTOS.modo,
        'python': platform.python_version(),
        'pandas': pd.__version__,
        'numpy': np.__version__,
        'matplotlib': matplotlib.__version__,
        'graficos': GENERAR_GRAFICOS,
        'estado': 'en_ejecucion',
    }
    if ARGUMENTOS.decisiones:
        manifiesto['sha256_decisiones'] = hashlib.sha256(ARGUMENTOS.decisiones.read_bytes()).hexdigest()

    try:
        if ARGUMENTOS.modo == 'historico':
            for numero in sorted(ETAPAS):
                if numero == 96:
                    preparar_modelo(df_eda_final, ruta_salida=ARCHIVO_MODELO_SALIDA)
                    continue
                if not GENERAR_GRAFICOS and numero in ETAPAS_GRAFICAS:
                    # La función del gráfico 19 también es usada por el bloque 21.
                    if numero != 55:
                        continue
                if numero == 93:
                    import importlib.util
                    if importlib.util.find_spec('upsetplot') is None:
                        LOGGER.warning('UpSet omitido: instalar upsetplot para incluir esta figura.')
                        continue
                ejecutar_etapa(numero)
        elif ARGUMENTOS.modo == 'desde-eda':
            df_eda_final = cargar_csv(ARCHIVO_DATOS, ARGUMENTOS.separador)
            preparar_modelo(df_eda_final, ruta_salida=ARCHIVO_MODELO_SALIDA)
            if GENERAR_GRAFICOS:
                ejecutar_etapa(97)
        else:
            ejecutar_nueva_base()

        manifiesto['estado'] = 'completado'
        manifiesto['registros_eda'] = len(df_eda_final)
        LOGGER.info('Proceso completado. Modelo: %s | Reportes: %s | Log: %s',
                    ARCHIVO_MODELO_SALIDA, CARPETA_PROYECTO, ruta_log)
    except Exception:
        manifiesto['estado'] = 'error'
        LOGGER.exception('Proceso interrumpido; revisar la última etapa registrada.')
        raise
    finally:
        manifiesto['fin_utc'] = datetime.now(timezone.utc).isoformat()
        (CARPETA_PROYECTO / 'manifiesto.json').write_text(
            json.dumps(manifiesto, ensure_ascii=False, indent=2), encoding='utf-8')

if __name__ == '__main__':
    main()
