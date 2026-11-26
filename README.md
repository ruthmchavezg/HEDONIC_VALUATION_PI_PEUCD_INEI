# Valoración hedónica inmobiliaria mediante web scraping para Lima Metropolitana, Perú

[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Arquitectura](https://img.shields.io/badge/Arquitectura-Medallion-orange)](#3-arquitectura-de-datos)
[![Licencia](https://img.shields.io/badge/Licencia-MIT-blue.svg)](LICENSE)

**Programa de Extensión Universitaria – Ciencia del Dato (PEU-CD)**  
**Instituto Nacional de Estadística e Informática (INEI)**  
**Lima, Perú · Noviembre de 2026**

Proyecto de ciencia de datos orientado a construir referencias de precios mensuales de oferta de alquiler de departamentos, casas y habitaciones en Lima Metropolitana. Integra anuncios de portales inmobiliarios y redes sociales, procesamiento de texto, controles de calidad, enriquecimiento geoespacial y comparación de modelos hedónicos y de aprendizaje automático. El propósito es generar un insumo complementario para el análisis del alquiler imputado en la Encuesta Nacional de Hogares (ENAHO), no sustituir las mediciones oficiales.

---

## Tabla de contenidos

1. [Problema y objetivos](#1-problema-y-objetivos)
2. [Alcance y fuentes de información](#2-alcance-y-fuentes-de-información)
3. [Arquitectura de datos](#3-arquitectura-de-datos)
4. [Flujo de procesamiento](#4-flujo-de-procesamiento)
5. [Estructura del repositorio](#5-estructura-del-repositorio)
6. [Tecnologías](#6-tecnologías)
7. [Instalación y configuración](#7-instalación-y-configuración)
8. [Ejecución de los pipelines](#8-ejecución-de-los-pipelines)
9. [Preparación estadística y modelamiento](#9-preparación-estadística-y-modelamiento)
10. [Resultados principales](#10-resultados-principales)
11. [Pruebas](#11-pruebas)
12. [Limitaciones](#12-limitaciones)
13. [Equipo](#13-equipo)
14. [Licencia](#14-licencia)

## 1. Problema y objetivos

Cuando un hogar ocupa una vivienda propia, no existe un pago de alquiler observable. La ENAHO recoge el monto que el hogar estima que pagaría por alquilar la vivienda que ocupa. Esta respuesta puede depender del conocimiento y de la percepción que tenga el informante sobre el mercado local.

Los anuncios digitales ofrecen referencias externas de precios solicitados para inmuebles con características y ubicaciones observables. Sin embargo, comparar anuncios requiere tratar la heterogeneidad de los inmuebles, la diversidad de formatos, los datos faltantes, las publicaciones repetidas y la información relevante que aparece únicamente en descripciones textuales.

### Objetivo general

Estimar el precio mensual de oferta de alquiler de departamentos, casas y habitaciones en Lima Metropolitana a partir de sus características físicas y territoriales, comparando una regresión hedónica con modelos de *Machine Learning*, para aportar una referencia complementaria al análisis del alquiler imputado de la ENAHO.

### Objetivos específicos

- Recopilar anuncios de alquiler y sus atributos mediante *web scraping*.
- Homologar, limpiar y validar la información de distintas fuentes.
- Extraer atributos estructurales y cualitativos de las descripciones mediante NLP.
- Incorporar indicadores geoespaciales del entorno de los inmuebles.
- Comparar modelos mediante validación fuera de muestra y métricas ponderadas.
- Generar estimaciones de alquiler imputado para hogares no inquilinos de la ENAHO, utilizando variables compatibles con la encuesta.

## 2. Alcance y fuentes de información

La captura de anuncios descrita en el informe se realizó durante aproximadamente tres semanas de noviembre de 2026. La base inicial consolidó **7.061 anuncios y 45 variables**.

### Fuentes primarias

| Plataforma | Tipo | Registros iniciales |
|---|---|---:|
| Adondevivir | Portal inmobiliario | 2.270 |
| Facebook Marketplace | Red social | 1.912 |
| Urbania | Portal inmobiliario | 1.675 |
| Babilonia | Portal inmobiliario | 869 |
| TikTok | Red social | 335 |
| **Total** | | **7.061** |

La composición inicial por tipo de inmueble fue de 5.610 departamentos, 868 habitaciones y 583 casas. Los registros representan anuncios recopilados, no necesariamente inmuebles únicos ni contratos de alquiler efectivamente celebrados.

### Fuentes secundarias y de contexto

- **ENAHO (INEI):** información de hogares, tenencia y alquiler autorreportado, utilizada para entrenamiento y validación externa según el régimen de tenencia.
- **REDATAM – Censos 2025:** marco de viviendas alquiladas por distrito y tipología, empleado en la postestratificación.
- **OpenStreetMap / Geofabrik:** vías, parques, hospitales y dependencias policiales.
- **DATACRIM (MININTER):** denuncias georreferenciadas utilizadas para construir un indicador de entorno.
- **INEI – IPC de Lima Metropolitana:** subíndice 04.1.1 (alquileres de vivienda), utilizado para expresar los alquileres en soles constantes con base diciembre de 2021 = 100.

La cobertura de cada fuente depende de la disponibilidad de anuncios, atributos y archivos de datos. Las plataformas no constituyen un marco exhaustivo de todas las viviendas en alquiler de Lima Metropolitana.

## 3. Arquitectura de datos

El repositorio adopta una organización modular inspirada en la **Arquitectura Medallion**, que separa los datos originales de los datos depurados y de las bases analíticas.

### Bronze – datos originales

Ubicación principal: `data/raw/`

Contiene las capturas originales de portales y redes sociales:

- `data/raw/portals/`: Adondevivir, Babilonia y archivos de Urbania para casas y departamentos.
- `data/raw/social/`: Facebook Marketplace y TikTok.
- Las sesiones y perfiles de navegador se almacenan localmente y están excluidos del control de versiones.

### Silver – datos limpios y homologados

Ubicación principal: `data/interim/`

Incluye resultados del procesamiento NLP de anuncios de portales y datos estructurados de redes sociales:

- `silver_alquileres_scraping_nlp.csv`
- `social_clean/alquileres_social_silver.csv`
- `social_clean/alquileres_social_descartados.csv`

Los registros descartados se conservan separadamente para permitir su revisión y evitar incorporar automáticamente publicaciones que no cumplen los criterios del estudio.

### Gold / bases analíticas

El repositorio contiene resultados intermedios y bases procesadas en `data/processed/`, además de salidas de etapas específicas bajo `src/modeling/`. La ubicación efectiva de salida de cada script debe verificarse en su configuración: no todos los módulos escriben en una única carpeta Gold común.

La construcción estadística posterior genera bases diferenciadas para scraping, fuentes combinadas de scraping y ENAHO, y ENAHO de hogares no inquilinos.

## 4. Flujo de procesamiento

```mermaid
flowchart TD
    A["Portales inmobiliarios"] --> B["Captura Bronze"]
    C["Facebook y TikTok"] --> B
    B --> D["Adaptadores por fuente"]
    D --> E["Limpieza y normalización"]
    E --> F["Anonimización y prevención de fuga"]
    F --> G["Extracción NLP: Regex y léxicos"]
    G --> H["Validación y control de calidad"]
    H --> I["Detección de duplicados"]
    I --> J["Integración de fuentes y precios en PEN"]
    J --> K["Base de anuncios depurada"]
    K --> L["Enriquecimiento geoespacial"]
    L --> M["Postestratificación y combinación con ENAHO"]
    M --> N["Modelos hedónicos y Machine Learning"]
    N --> O["Estimación complementaria del alquiler imputado"]
```

Las principales etapas son:

1. **Extracción:** captura de anuncios, precios, ubicación, características y descripciones.
2. **Adaptación:** conversión de los campos particulares de cada plataforma a una estructura común.
3. **Limpieza:** normalización de textos, categorías, variables numéricas, precios y distritos.
4. **Anonimización:** enmascaramiento de teléfonos, correos y enlaces personales.
5. **Extracción de atributos:** uso de expresiones regulares y léxicos para recuperar áreas, dormitorios, baños, estacionamientos, antigüedad y atributos cualitativos.
6. **Control de calidad:** identificación de faltantes, valores inconsistentes, ofertas fuera del alcance y posibles fugas de información.
7. **Deduplicación:** identificación de anuncios que corresponden al mismo inmueble, considerando texto, precio, área, ubicación y características estructurales.
8. **Integración:** homologación de fuentes y conversión de precios a soles.
9. **Enriquecimiento territorial:** incorporación de indicadores de estrato, accesibilidad y delincuencia.
10. **Modelamiento:** estimación y comparación de modelos ponderados y generación de alquileres imputados.

## 5. Estructura del repositorio

La siguiente estructura resume los directorios y archivos de código relevantes presentes en el repositorio:

```text
HEDONIC_VALUATION_PI_PEUCD_INEI/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   └── workflows/                 # Automatización de scraping, CI y documentación
├── config/
│   ├── settings.py                # Rutas, parámetros y configuración de portales
│   ├── settings.yaml              # Umbrales de calidad y deduplicación
│   ├── distritos.yaml             # Catálogo territorial
│   ├── lexicon.yaml               # Léxico inmobiliario
│   └── lexicon_extra.yaml         # Atributos y exclusiones adicionales
├── data/
│   ├── external/                  # Referencias a fuentes externas
│   ├── raw/
│   │   ├── portals/               # Capturas Bronze de portales
│   │   └── social/                # Capturas Bronze de redes sociales
│   ├── interim/
│   │   └── social_clean/          # Silver social y descartados
│   └── processed/                 # Resultados procesados y EDA
├── docs/                          # Arquitectura, instalación, diccionario y API
├── logs/                          # Bitácoras de ejecución
├── pipelines/                    # Secuencia de ejecutables del flujo de captura y procesamiento
│   ├── 01_run_babilonia_scraper.py
│   ├── 02_run_adondevivir_scraper.py
│   ├── 03_run_urbania_scraper_casas.py
│   ├── 04_run_urbania_scraper_departamentos.py
│   ├── 05_run_facebook_scraper.py
│   ├── 06_run_tiktok_scraper.py
│   ├── 07_run_socialbronce_cleaning.py
│   ├── 08_run_silver_scraping_nlp.py
│   └── 09_run_silver_eda.py
├── reports/                       # Informes y análisis exploratorio
├── scripts/
│   ├── agregar_fecha_captura.py
│   └── r_integration/
├── src/
│   ├── modeling/                  # Modelos hedónicos, predicción y georreferenciación
│   ├── cleaning/
│   │   ├── cleaning_silver/       # Adaptadores, NLP, calidad y deduplicación
│   │   ├── social_geocoder.py
│   │   └── social_llm_extractor.py
│   ├── schemas/                   # Esquemas Pydantic
│   ├── scraping/                  # Clientes, parsers y almacenamiento
│   └── social_scraping/           # Captura y parsing de redes sociales
├── tests/                         # Pruebas automatizadas
├── pyproject.toml
├── requirements.txt
├── LICENSE
└── README.md
```

La carpeta `pipelines/` contiene los ejecutables numerados que organizan la secuencia de captura, limpieza, integración y exploración de los datos. Por su parte, `src/modeling/` reúne los scripts del modelamiento estadístico y Machine Learning, así como los programas de georreferenciación y construcción de indicadores territoriales. En `src/modeling/` también se encuentran los programas y productos del procesamiento geoespacial de ENAHO y de los indicadores territoriales. Los subdirectorios `historico/` conservan versiones y resultados de etapas anteriores; no deben confundirse con las salidas vigentes.

## 6. Tecnologías

| Área | Herramientas principales |
|---|---|
| Lenguaje y entorno | Python 3.11+, Git, GitHub, Visual Studio Code |
| Extracción web | Playwright, Playwright Stealth, `curl_cffi`, BeautifulSoup |
| Resiliencia | Tenacity |
| Datos y validación | Pandas, NumPy, PyArrow, Pydantic v2, PyYAML |
| NLP y extracción | Regex, léxicos inmobiliarios, Google Gemini |
| OCR | OpenCV, Tesseract / Pytesseract |
| Geoespacial | GeoPandas, Shapely, GeoPy, OpenStreetMap, QGIS |
| Modelamiento | scikit-learn, TensorFlow/Keras, SciPy |
| Visualización y exportación | Matplotlib, Seaborn, OpenPyXL |
| Pruebas | Pytest |

Las dependencias del entorno se declaran en `requirements.txt` y `pyproject.toml`.

## 7. Instalación y configuración

### Requisitos

- Python 3.11 o superior.
- Git.
- Chromium para Playwright.
- Tesseract OCR, si se ejecutan procesos que utilizan OCR.
- Clave de Google Gemini, si se ejecuta la extracción semántica de redes sociales.
- QGIS es útil para inspección cartográfica, pero no es necesario para todos los pipelines.

### Clonar e instalar

```bash
git clone https://github.com/ruthmchavezg/HEDONIC_VALUATION_PI_PEUCD_INEI.git
cd HEDONIC_VALUATION_PI_PEUCD_INEI

python -m venv venv

# Windows PowerShell
.\venv\Scripts\Activate.ps1

# Linux / macOS
source venv/bin/activate

python -m pip install --upgrade pip
pip install -r requirements.txt
pip install -e .
playwright install chromium
```

### Variables de entorno

Crea un archivo `.env` en la raíz del proyecto cuando utilices servicios que requieran credenciales:

```env
GEMINI_API_KEY=tu_clave_de_gemini
GOOGLE_MAPS_API_KEY=tu_clave_de_google_maps
```

No publiques este archivo ni incluyas credenciales en el repositorio. `.env` está contemplado en `.gitignore`.

### Configuración

- `config/settings.py` define rutas base, directorios de datos, parámetros de extracción y perfiles de portales.
- `config/settings.yaml` contiene parámetros de calidad, límites plausibles y umbrales de deduplicación.
- `config/distritos.yaml` y los archivos `lexicon*.yaml` contienen catálogos y reglas declarativas.

Los scripts deben ejecutarse desde la raíz del repositorio, salvo que indiquen expresamente otra cosa.

## 8. Ejecución de los pipelines

La **secuencia de ejecutables del proceso de captura y preparación de datos se encuentra en `pipelines/`**, organizada mediante scripts numerados. Esta carpeta concentra los programas para la captura de portales y redes sociales, la limpieza, integración y exploración de los datos. Los programas de modelamiento y georreferenciación se encuentran en `src/modeling/` y corresponden a una etapa posterior, que utiliza las bases preparadas y los insumos territoriales.

Los scripts deben ejecutarse desde la raíz del repositorio. Antes de ejecutar cada uno, revisa sus opciones, rutas de entrada y salida, parámetros y requerimientos. La ejecución efectiva depende de que existan los archivos de entrada, las sesiones necesarias y las credenciales de cada fuente.

### 8.1 Captura de portales inmobiliarios

Los ejecutables de captura de portales se encuentran en `pipelines/`:

```bash
python -m pipelines.01_run_babilonia_scraper --help
python -m pipelines.02_run_adondevivir_scraper --help
python -m pipelines.03_run_urbania_scraper_casas --help
python -m pipelines.04_run_urbania_scraper_departamentos --help
```

Consulta `--help` antes de ejecutar cada scraper para revisar sus argumentos y opciones disponibles. Los procesos de Urbania y Adondevivir pueden depender de los mecanismos de acceso y configuración implementados para cada portal.

### 8.2 Captura de redes sociales

```bash
python -m pipelines.05_run_facebook_scraper --help
python -m pipelines.06_run_tiktok_scraper --help
```

Facebook y TikTok pueden requerir una sesión autenticada. No compartas ni subas cookies, perfiles de navegador o credenciales.

### 8.3 Limpieza Silver de redes sociales

```bash
python -m pipelines.07_run_socialbronce_cleaning
```

Este proceso utiliza el extractor semántico basado en Gemini y produce archivos Silver y de registros descartados en `data/interim/social_clean/`. Requiere la variable `GEMINI_API_KEY` y los archivos Bronze correspondientes.

### 8.4 Limpieza NLP, integración y EDA

```bash
python -m pipelines.08_run_silver_scraping_nlp
python -m pipelines.09_run_silver_eda
```

El pipeline 08 integra los anuncios de portales y, cuando están disponibles, los archivos Silver de redes sociales. Su configuración de entradas, criterios de inclusión, deduplicación y rutas de salida se encuentra al inicio de `pipelines/08_run_silver_scraping_nlp.py`. Revisa esas rutas antes de ejecutarlo.

**Dependencia adicional de integración social:** el código del pipeline 08 utiliza el módulo `pi_nlp.silver` para cargar el archivo Silver social. Verifica que el módulo y sus dependencias estén disponibles en tu entorno antes de ejecutar la integración.

### 8.5 Modelamiento y georreferenciación

Los programas que realizan el modelamiento estadístico, la predicción y los procesos de georreferenciación se encuentran en `src/modeling/`. Esta etapa no corresponde a la secuencia de ejecutables de captura de `pipelines/`; trabaja con bases preparadas y archivos de entrada territoriales o estadísticos.

Revisa los archivos y subdirectorios de `src/modeling/` para identificar el programa correspondiente a cada etapa, así como las rutas de entrada y salida requeridas. Algunos programas utilizan rutas locales y datasets externos que deben estar disponibles y configurados antes de ejecutarlos.

## 9. Preparación estadística y modelamiento

El análisis econométrico descrito en el informe utiliza bases preparadas a partir de los anuncios y de la ENAHO. Esta fase debe distinguirse de los pipelines de scraping y NLP.

### Enriquecimiento geoespacial

Las coordenadas se trabajan inicialmente en WGS 84 (EPSG:4326) y se transforman a WGS 84 / UTM zona 18S (EPSG:32718) para calcular distancias en metros. Se utilizan manzanas y estratos del INEI, infraestructura de OpenStreetMap/Geofabrik y denuncias georreferenciadas de DATACRIM.

Se construyeron cuatro indicadores:

- `IND_ESTRATO`: estrato socioeconómico de la manzana asignada o del entorno ENAHO.
- `IND_ACCESIBILIDAD`: puntaje de 0 a 10 derivado de distancias a parque, hospital, establecimiento policial y vía, con ponderaciones de 35 %, 25 %, 25 % y 15 %.
- `IND_DELINCUENCIA`: conteo de denuncias DATACRIM dentro de 500 metros del punto representativo de la manzana; no es una tasa por habitante.
- `IND_ESTRATO_PREDOMINANTE_DISTRITO`: moda de los estratos de las manzanas del distrito; se emplea como variable auxiliar de ponderación y no como predictor del modelo.

Para ENAHO, el punto geográfico corresponde al conglomerado y no a la vivienda individual. Por ello, el procedimiento caracteriza el entorno mediante manzanas cuyos centroides se encuentran a 250 metros o menos del punto de referencia, dentro del mismo UBIGEO. Este radio no debe confundirse con los 500 metros usados para el conteo de denuncias.

### Construcción de bases y ponderación

El informe documenta tres bases finales:

1. **Solo Scraping:** 6.303 anuncios, con postestratificación en 10 celdas definidas por cinco estratos socioeconómicos y dos tipologías de vivienda.
2. **Scraping + ENAHO Alquiler:** 6.722 registros válidos, mediante un estimador compuesto *dual-frame*.
3. **ENAHO No Alquiler:** 1.674 observaciones reservadas para la imputación y validación externa.

El marco censal utilizado comprende 706.204 viviendas alquiladas en los 43 distritos de Lima Metropolitana. La postestratificación de Solo Scraping aplicó *trimming* con tope de 15 veces la media. Para comparar ENAHO 2025 y anuncios 2026, los alquileres se expresaron en soles constantes con base diciembre de 2021 = 100 mediante el subíndice de alquileres de vivienda del IPC de Lima Metropolitana.

### Modelos comparados

Se estimaron ocho modelos ponderados: cuatro para Solo Scraping y cuatro para Scraping + ENAHO.

- Regresión hedónica log-lineal estimada mediante mínimos cuadrados ponderados (WLS).
- LASSO con validación cruzada de 10 pliegues.
- Random Forest de 500 árboles.
- Redes neuronales multicapa (MLP), con capas densas ReLU, Dropout, optimizador Adam y parada temprana.

La variable objetivo fue el logaritmo del alquiler constante. La retransfomación a soles se realizó con el *smearing* de Duan calculado en entrenamiento. La partición fue 70 % entrenamiento, 15 % validación y 15 % prueba; la base ENAHO No Alquiler se mantuvo fuera del entrenamiento.

Los indicadores de evaluación incluyeron MSE ponderado en escala logarítmica, MSE relativo al modelo hedónico, R² ponderado y MAE en soles constantes.

### Archivos de modelamiento

En el repositorio están versionados, entre otros:

- `src/modeling/Posestratificación.py`
- `src/modeling/MODELO Y PREDICCION.py`
- `src/modeling/Proyecto Cartografia y Georeferenciacion_Base Enaho/`
- `src/modeling/Proyecto Cartografía y Georeferenciación_INEI/`

**Importante:** algunos programas de modelamiento contienen rutas locales absolutas de Windows y esperan archivos de entrada que no necesariamente están en el repositorio. Antes de ejecutarlos, configura `CARPETA_ENTRADA` y `CARPETA_SALIDA` para tu equipo y verifica la disponibilidad y versión de las bases requeridas. La presencia de un script no implica que pueda ejecutarse sin preparar previamente esos insumos.

## 10. Resultados principales

Los resultados siguientes corresponden al informe final del proyecto y a las bases evaluadas allí:

- La captura inicial reunió **7.061 anuncios** y 45 variables.
- La revisión EDA conservó **6.833 anuncios**; se excluyeron 228 por inconsistencias, ofertas fuera del alcance, ubicación fuera del ámbito o duplicidad confirmada.
- El análisis de casos completos para 30 variables dejó **6.404 observaciones**.
- El enriquecimiento geoespacial produjo **6.303 anuncios** completos en los cuatro indicadores territoriales.
- En la comparación de modelos, Random Forest obtuvo el mejor desempeño en ambas bases de entrenamiento.

| Base | Modelo líder | MSE de Test | R² ponderado | MAE |
|---|---|---:|---:|---:|
| Solo Scraping | Random Forest | 0,2143 | 0,7951 | S/ 1.493,35 |
| Scraping + ENAHO | Random Forest | 0,3132 | 0,7608 | S/ 1.263,88 |

En comparación con WLS, Random Forest redujo el MSE en 17,8 % para Solo Scraping y 14,2 % para Scraping + ENAHO.

Para la imputación externa se seleccionó el Random Forest de Scraping + ENAHO, debido a que utiliza siete variables compatibles con la ENAHO. Se aplicó a **1.674 viviendas no alquiladas**, con un factor de *smearing* de 1,1107.

En ese subconjunto, la mediana del alquiler imputado fue S/ 1.101,33 y la del alquiler autorreportado S/ 686,40; el MAE fue S/ 597,02 y la correlación reportada fue 0,5671. La comparación mostró diferencias por estrato socioeconómico.

Estos resultados describen el desempeño en las muestras y procedimientos documentados; no demuestran que los precios de oferta sean equivalentes a los alquileres pactados ni que el modelo reemplace a la ENAHO o al IPC.

## 11. Pruebas

El repositorio contiene pruebas para adaptadores, parsers, anonimización, extracción de atributos, precios, calidad, deduplicación, geografía, temporalidad y esquemas Pydantic.

Ejecuta desde la raíz, con el entorno virtual activo:

```bash
pytest -v
```

La ejecución de pruebas puede requerir dependencias instaladas y fixtures o archivos de prueba disponibles. Los resultados deben revisarse en el entorno local; este README no presupone que toda la suite haya sido ejecutada en cada versión del repositorio.

## 12. Limitaciones

- **Precios de oferta:** los anuncios muestran montos solicitados, que pueden diferir de los alquileres finalmente pactados.
- **Cobertura:** las plataformas representan solo una parte del mercado y su presencia varía entre distritos y segmentos.
- **Duplicidad:** la republicación y permanencia de anuncios puede producir registros repetidos que no siempre pueden confirmarse.
- **Datos faltantes:** la precisión depende de la disponibilidad de características físicas, textuales y geográficas.
- **Periodo de observación:** la captura se concentra en noviembre de 2026 y no constituye por sí sola una serie histórica.
- **Comparabilidad:** ENAHO, anuncios e IPC tienen diferencias conceptuales, temporales y de cobertura. Las estimaciones deben interpretarse como referencias complementarias.

Entre las extensiones propuestas están ampliar las capturas periódicas, fortalecer la deduplicación temporal, profundizar la corrección de sesgos de cobertura, enriquecer los indicadores territoriales e incorporar características visuales de inmuebles cuando existan datos y condiciones de uso adecuados.

## 13. Equipo

Proyecto Integrador – Programa de Extensión Universitaria en Ciencia del Dato, INEI:

- Apaza Bautista, Andrés Joel
- Chavez Gutierrez, Ruth Mery
- Cisneros Quispe, Evelyn Mariluz
- Falconi Lucano, Giorgio Stefano
- Rivera Choccña, Roque
- Rosales Escalante, Paulo César

## 14. Licencia

Este repositorio incluye un archivo `LICENSE` con los términos de distribución del proyecto. Consulta dicho archivo para conocer las condiciones aplicables.
