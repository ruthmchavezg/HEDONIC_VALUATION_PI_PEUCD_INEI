
# Valoración Hedónica de la Renta mediante Web Scraping para Lima Metropolitana, Perú

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Playwright](<https://img.shields.io/badge/Scraping-Playwright%20Stealth-2EAD33?style=flat-square&logo=playwright&logoColor=white>)](https://playwright.dev/)
[![Pydantic v2](<https://img.shields.io/badge/Validation-Pydantic%20v2-E92063?style=flat-square&logo=pydantic&logoColor=white>)](https://docs.pydantic.dev/)
[![Architecture](<https://img.shields.io/badge/Data%20Architecture-Medallion-FF9900?style=flat-square>)](https://www.databricks.com/glossary/medallion-architecture)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

> **Programa de Extensión Universitaria en Ciencia del Dato (PEU-CD)**
> **Instituto Nacional de Estadística e Informática (INEI) — Lima, Perú (Noviembre 2026)**

Plataforma modular *End-to-End* de ingeniería y ciencia de datos para la extracción automatizada (*Web Scraping*), limpieza híbrida (Python/Regex + NLP + LLM), control de calidad, enriquecimiento geoespacial y valoración hedónica mediante *Machine Learning* del mercado de alquileres (**departamentos, casas y habitaciones**) en Lima Metropolitana.

---

## Tabla de Contenidos

1. [Contexto y Problema de Investigación](#1-contexto-y-problema-de-investigación)
2. [Objetivos del Proyecto](#2-objetivos-del-proyecto)
3. [Arquitectura del Sistema (Medallion)](#3-arquitectura-del-sistema-medallion)
4. [Fuentes de Datos y Cobertura Empírica](#4-fuentes-de-datos-y-cobertura-empírica)
5. [Estructura del Repositorio](#5-estructura-del-repositorio)
6. [Stack Tecnológico](#6-stack-tecnológico)
7. [Instalación y Configuración](#7-instalación-y-configuración)
8. [Guía de Ejecución de Pipelines (CLI)](#8-guía-de-ejecución-de-pipelines-cli)
9. [Metodología NLP, Calidad y Privacidad](#9-metodología-nlp-calidad-y-privacidad)
10. [Pruebas Automatizadas](#10-pruebas-automatizadas)
11. [Limitaciones y Extensiones Futuras](#11-limitaciones-y-extensiones-futuras)
12. [Equipo de Investigación y Licencia](#12-equipo-de-investigación-y-licencia)

---

## 1. Contexto y Problema de Investigación

Cuando un hogar ocupa una vivienda propia, no existe un pago mensual de alquiler observable directamente. Para aproximar este valor, la **Encuesta Nacional de Hogares (ENAHO)** del **INEI** recoge el monto que el hogar estima que pagaría por alquilar la vivienda que habita (*alquiler imputado*), cifra sujeta a la percepción del informante sobre el mercado.

Este proyecto aborda el reto de **estimar con precisión el precio mensual de oferta de alquiler en Lima Metropolitana** a partir de las características observables del inmueble y su entorno, evaluando diferencias entre **departamentos, casas y habitaciones**. Para ello, se integran anuncios de portales inmobiliarios y redes sociales mediante *web scraping*, se estructuran sus descripciones mediante Procesamiento de Lenguaje Natural (NLP) y análisis geoespacial, y se contrastan modelos de precios hedónicos tradicionales con algoritmos de *Machine Learning* como insumo complementario para las mediciones estadísticas del INEI.

---

## 2. Objetivos del Proyecto

### Objetivo General

Desarrollar un modelo de valoración hedónica inmobiliaria para Lima Metropolitana mediante *web scraping* y *Machine Learning*, orientado a optimizar la medición del INEI del valor de alquiler de viviendas, departamentos y habitaciones.

### Objetivos Específicos

1. **Ingesta masiva:** Desarrollar un *pipeline* de extracción (*web scraping*) de ofertas de alquiler y variables relevantes en Lima Metropolitana.
2. **Estructuración y depuración:** Procesar y estandarizar los anuncios mediante NLP, limpieza de texto, anonimización y validación estructurada.
3. **Modelamiento y validación:** Implementar y comparar modelos hedónicos y de *Machine Learning* mediante métricas de evaluación predictiva.
4. **Estimación automatizada:** Generar estimaciones reproducibles del valor de alquiler por tipo de inmueble como referencia complementaria para el INEI.

---

## 3. Arquitectura del Sistema (Medallion)

El repositorio está diseñado como un **monorepo modular desacoplado** sobre una **Arquitectura Medallion** (*Data Lakehouse* local), asegurando trazabilidad completa desde la captura cruda hasta la matriz analítica de modelamiento:

```mermaid
flowchart LR
    subgraph INGESTA["1. Ingesta Multi-Fuente"]
        A[Portales Inmobiliarios<br/>Adondevivir · Urbania · Babilonia]
        B[Redes Sociales<br/>Facebook Marketplace · TikTok]
        C[Fuentes Oficiales / Externas<br/>API BCRP · ENAHO · OSM · DATACRIN]
    end

    subgraph MEDALLION["2. Almacenamiento Medallion"]
        D[(Bronze<br/>data/raw/<br/>CSVs crudos & sesiones)]
        E[(Silver<br/>data/interim/<br/>NLP + Gemini LLM + Pydantic v2)]
        F[(Gold<br/>data/processed/ · datafinal/<br/>Base analítica consolidada)]
    end

    subgraph ANALITICA["3. Ciencia de Datos"]
        G[EDA, Calidad & Deduplicación]
        H[Modelos Hedónicos & ML<br/>Evaluación y Tasación]
    end

    A & B --> D
    C --> E
    D -->|Adaptadores por fuente<br/>Anonimización + Regex/Léxico| E
    E -->|Homologación PEN<br/>Deduplicación y filtros| F
    F --> G --> H
```

* **Capa Bronze (`data/raw/`):** Almacena las extracciones originales en CSV de portales (`portals/`) y redes sociales (`social/`), junto con perfiles de sesión persistentes (`sessions/`, excluidos de Git).
* **Capa Silver (`data/interim/`):** Contiene los datos depurados, validados y estandarizados: extracción semántica por lotes con Gemini API + Pydantic para redes sociales (`social_clean/alquileres_social_silver.csv` y `alquileres_social_descartados.csv`) y salida homologada del *pipeline* NLP (`silver_alquileres_scraping_nlp.csv`).
* **Capa Gold (`data/processed/` y `datafinal/`):** Consolida la base analítica unificada en soles (PEN), deduplicada, filtrada para Lima Metropolitana y lista para el análisis econométrico y de *Machine Learning*.

---

## 4. Fuentes de Datos y Cobertura Empírica

La recolección se ejecutó durante aproximadamente tres semanas en **noviembre de 2026**, integrando cinco fuentes primarias digitales y fuentes secundarias de control:

### Fuentes Primarias (Captura Inicial: 7,061 anuncios · 45 variables)

| Fuente                         | Categoría              | Registros Iniciales | Participación | Estrategia de Extracción                                      |
| :----------------------------- | :---------------------- | :-----------------: | :------------: | :------------------------------------------------------------- |
| **Adondevivir**          | Portal inmobiliario     |        2,270        |     32.1%     | Playwright + extracción de fichas, pestañas y coordenadas    |
| **Facebook Marketplace** | Red social              |        1,912        |     27.1%     | Playwright con cookies persistentes + bloqueo de medios        |
| **Urbania**              | Portal inmobiliario     |        1,675        |     23.7%     | Playwright + OCR (OpenCV/Tesseract) + Geopy (casas y dptos.)   |
| **Babilonia**            | Portal inmobiliario     |         869         |     12.3%     | Motor *Stealth* + JSON-LD/DOM + Regex + *Delta Load*       |
| **TikTok**               | Red social              |         335         |      4.7%      | Intercepción XHR/SSR/DOM + sesión autenticada por QR         |
| **Total Inicial**        | **5 plataformas** |   **7,061**   | **100%** | **5,610 departamentos · 868 habitaciones · 583 casas** |

### Embudo de Depuración (EDA y Preparación para Modelamiento)

* **Base inicial consolidada:** `7,061` anuncios.
* **Base revisada tras auditoría EDA:** `6,833` anuncios (`228` excluidos: 211 por inconsistencias de dormitorios, 10 ofertas fuera de alcance, 3 fuera del ámbito geográfico y 4 duplicados confirmados).
* **Base analítica de casos completos (30 variables):** `6,404` observaciones (`93.72%` de retención sin imputación artificial).

### Fuentes Secundarias y Oficiales

* **API del BCRP (Serie `PD04640PD`):** Tipo de cambio diario oficial (con respaldo *fallback*) para homologación monetaria USD → PEN.
* **ENAHO (INEI):** Contraste referencial frente al alquiler imputado declarado por los hogares.
* **OpenStreetMap (OSM) y DATACRIN (MININTER):** Variables espaciales, distancias a infraestructura urbana e indicadores de entorno.

---

## 5. Estructura del Repositorio

```text
HEDONIC_VALUATION_PI_PEUCD_INEI/
├── .github/                              # Plantillas de Issues/PRs y flujos CI/CD
│   ├── ISSUE_TEMPLATE/                   # bug_scraper.md, task_etapa.md
│   └── workflows/                        # Cron scraping, CI lint/tests y despliegue docs
├── config/                               # Configuración desacoplada del código
│   ├── settings.py                       # Rutas Medallion, BCRP, 43 distritos de Lima y Regex
│   ├── settings.yaml                     # Parámetros NLP, umbrales de calidad y deduplicación
│   ├── distritos.yaml                    # Catálogo y normalización geográfica de Lima
│   ├── lexicon.yaml                      # Léxico inmobiliario base y negadores
│   └── lexicon_extra.yaml                # Atributos cualitativos ampliados y exclusiones
├── data/                                 # Almacenamiento Medallion local
│   ├── raw/
│   │   ├── portals/                      # CSVs Bronze: Adondevivir, Babilonia, Urbania
│   │   └── social/                       # CSVs Bronze: Facebook y TikTok
│   └── interim/
│       ├── silver_alquileres_scraping_nlp.csv
│       └── social_clean/                 # alquileres_social_silver.csv y descartados
├── docs/                                 # Documentación técnica (MkDocs)
├── logs/                                 # Bitácoras de auditoría de ejecuciones
├── notebooks/                            # Notebooks numerados por etapa metodológica
│   ├── 01_auditoria_scraping_portales.ipynb
│   ├── 02_eda_limpieza_y_outliers.ipynb
│   ├── 03_nlp_extraccion_atributos.ipynb
│   ├── 04_geoespacial_osm_distancias.ipynb
│   └── 05_modelamiento_hedonico_ml.ipynb
├── pipelines/                            # Orquestadores CLI ejecutables por etapa
│   ├── 01_run_babilonia_scraper.py       # Extracción incremental de Babilonia
│   ├── 02_run_adondevivir_scraper.py     # Extracción de fichas y pestañas de Adondevivir
│   ├── 03_run_urbania_scraper_casas.py   # Extracción de casas en Urbania (OCR + Geo)
│   ├── 04_run_urbania_scraper_departamentos.py  # Extracción de departamentos en Urbania
│   ├── 05_run_facebook_scraper.py        # Extracción de Facebook Marketplace con sesión
│   ├── 06_run_tiktok_scraper.py          # Extracción de TikTok con soporte --login
│   ├── 07_run_socialbronce_cleaning.py   # Limpieza LLM (Gemini) a 58 columnas Silver
│   └── 08_run_silver_scraping_nlp.py     # Integración, NLP, deduplicación y base final
├── reports/                              # Reportes analíticos (social_cleansilver_report.ipynb)
├── scripts/                              # Utilidades e integración con R (ENAHO)
│   ├── agregar_fecha_captura.py
│   └── r_integration/cruce_enaho_imputacion.R
├── src/                                  # Paquete fuente modular en Python
│   ├── schemas/                          # Contratos Pydantic v2 (property_schema, social_schema)
│   ├── scraping/                         # bcrp_client, stealth_fetcher, parsers, proxy_manager, storage
│   ├── social_scraping/                  # Parsers, scrapers y storage de Facebook y TikTok
│   ├── cleaning/
│   │   ├── social_llm_extractor.py       # Extractor semántico por lotes con Gemini API
│   │   ├── social_geocoder.py            # Resolución geográfica para redes sociales
│   │   └── cleaning_silver/              # Motor modular NLP (adaptadores, anonimizar, banos,
│   │                                     # calidad, costos, dedup, extraccion, geografia,
│   │                                     # lexicon, pisos, precio, silver, temporalidad, texto)
│   ├── features/                         # Enriquecimiento textual y geoespacial (OSM)
│   ├── modeling/                         # Regresión hedónica, ML, evaluación y tasación
│   └── dashboard/                        # Interfaz analítica
├── tests/                                # Suite de pruebas unitarias (Pytest)
├── LICENSE                               # Licencia MIT
├── pyproject.toml                        # Empaquetado editable del proyecto
└── requirements.txt                      # Dependencias Open Source
```

---

## 6. Stack Tecnológico

Implementado con herramientas de código abierto en **Python 3.11+**:

| Capa                                    | Herramientas y Librerías                                                                       | Propósito Técnico                                                                     |
| :-------------------------------------- | :---------------------------------------------------------------------------------------------- | :-------------------------------------------------------------------------------------- |
| **Web Scraping y Red**            | `playwright`, `playwright-stealth`, `curl_cffi`, `beautifulsoup4`, `tenacity`         | Navegación dinámica antibot, sesiones persistentes, parsing HTML/JSON-LD y reintentos |
| **Validación y Datos**           | `pydantic` (v2), `pandas`, `pyarrow`, `PyYAML`                                          | Contratos de datos estrictos, manipulación tabular y configuración declarativa        |
| **NLP, LLM, OCR y Geo**           | `google-generativeai` (Gemini), `re` (Regex), `opencv-python`, `pytesseract`, `geopy` | Estructuración semántica por lotes, extracción léxica/Regex, OCR y geolocalización |
| **Modelamiento y Visualización** | `scikit-learn`, `matplotlib`, `seaborn`                                                   | Análisis exploratorio, evaluación y modelos predictivos                               |
| **Gobernanza y Calidad**          | `Git`, `GitHub`, `pytest`, `python-dotenv`                                              | Control de versiones, pruebas automatizadas y gestión segura de credenciales           |

---

## 7. Instalación y Configuración

### Requisitos Previos

* **Python 3.11** o superior.
* **Git** instalado.
* *(Opcional — solo para scrapers de Urbania con OCR)* **Tesseract-OCR** instalado en el sistema.
* *(Opcional — solo para limpieza LLM de redes sociales)* Clave de API de **Google Gemini**.

### Pasos de Instalación

```bash
# 1. Clonar el repositorio
git clone [https://github.com/ruthmchavezg/HEDONIC_VALUATION_PI_PEUCD_INEI.git](https://github.com/ruthmchavezg/HEDONIC_VALUATION_PI_PEUCD_INEI.git)
cd HEDONIC_VALUATION_PI_PEUCD_INEI

# 2. Crear y activar el entorno virtual
python -m venv venv
# En Windows (PowerShell / CMD):
venv\Scripts\activate
# En Linux / macOS:
source venv/bin/activate

# 3. Instalar dependencias y el paquete en modo editable
pip install --upgrade pip
pip install -r requirements.txt
pip install -e .

# 4. Instalar el navegador Chromium para Playwright
playwright install chromium
```

### Variables de Entorno (`.env`)

Para ejecutar `pipelines/07_run_socialbronce_cleaning.py` (extracción semántica con Gemini), crea un archivo `.env` en la raíz del proyecto (ignorado por Git):

```env
GEMINI_API_KEY=tu_clave_api_aqui
```

---

## 8. Guía de Ejecución de Pipelines (CLI)

Todos los comandos deben ejecutarse desde la **raíz del repositorio** con el entorno virtual activo.

### A. Ingesta de Portales Inmobiliarios (Capa Bronze)

```bash
# Babilonia (extracción incremental con guardado seguro ante Ctrl+C)
python -m pipelines.01_run_babilonia_scraper --portal babilonia

# Adondevivir (departamentos, casas y habitaciones en Lima)
python -m pipelines.02_run_adondevivir_scraper --navegador --solo-lima --pausa 5 --salida data/raw/portals/bronce_alquileres_adondevivir.csv

# Urbania (casas y departamentos)
python -m pipelines.03_run_urbania_scraper_casas
python -m pipelines.04_run_urbania_scraper_departamentos
```

### B. Ingesta de Redes Sociales (Capa Bronze)

```bash
# Facebook Marketplace (usa sesión persistente en data/raw/sessions/facebook_session)
python -m pipelines.05_run_facebook_scraper

# TikTok: 1) Login manual para guardar cookies | 2) Recolección de publicaciones
python -m pipelines.06_run_tiktok_scraper --login
python -m pipelines.06_run_tiktok_scraper
```

### C. Limpieza Silver, NLP e Integración Final

```bash
# 1. Limpieza híbrida con Gemini API + Pydantic para redes sociales (58 columnas Silver)
python -m pipelines.07_run_socialbronce_cleaning

# 2. Integración multi-fuente, NLP, homologación a PEN, deduplicación y consolidación final
python -m pipelines.08_run_silver_scraping_nlp
```

También es posible ejecutar el módulo NLP directamente por fuente desde línea de comandos:

```bash
python -m src.cleaning.cleaning_silver run \
  --input urbania:alquiler=data/raw/portals/bronce_alquileres_urbania_departamentos.csv \
  --input adondevivir:alquiler=data/raw/portals/bronce_alquileres_adondevivir.csv \
  --out data/processed
```

---

## 9. Metodología NLP, Calidad y Privacidad

El módulo `src/cleaning/cleaning_silver/` implementa controles específicos para garantizar rigor estadístico y cumplimiento ético:

* **Anonimización y Protección de Datos (Ley N.° 29733 — Perú):** `anonimizar.py` enmascara teléfonos, correos electrónicos y enlaces personales presentes en las descripciones textuales antes del análisis.
* **Prevención de Fuga de Información (*Data Leakage*):** Enmascaramiento automático de montos monetarios dentro del texto libre para impedir que el precio objetivo se filtre en las variables explicativas (tolerancia configurada en `config/settings.yaml`: `tolerancia_fuga: 0.01`).
* **Extracción Estructural y Cualitativa con Negaciones:** Combina expresiones regulares (`extraccion.py`, `banos.py`, `pisos.py`, `costos.py`) con diccionarios declarativos (`config/lexicon.yaml` y `config/lexicon_extra.yaml`) que distinguen atributos afirmados de atributos expresamente descartados (ej. *"no mascotas"*, *"sin cochera"*) y excluyen falsos positivos.
* **Control de Calidad y Deduplicación:** Validación de rangos plausibles (`area_max_m2`, `max_dormitorios`, `ratio_pen_usd`) y detección de anuncios duplicados dentro y entre plataformas (`umbral_texto: 0.85`, tolerancia de área `5%` y precio `10%`).

---

## 10. Pruebas Automatizadas

El repositorio cuenta con una suite de pruebas unitarias en `tests/` que valida adaptadores de fuentes, anonimización, extracción de baños/pisos/precios, geografía, temporalidad, léxico, cliente BCRP y esquemas Pydantic:

```bash
pytest -v
```

---

## 11. Limitaciones y Extensiones Futuras

### Limitaciones

* **Precios de oferta vs. transacción:** Los montos capturados reflejan precios publicados en anuncios y pueden diferir del alquiler finalmente pactado en contrato.
* **Cobertura de mercado:** Los portales y redes sociales capturan un segmento específico de la oferta limeña, con heterogeneidad de formatos y disponibilidad desigual por distrito.
* **Estabilidad temporal y técnica:** El periodo de captura acotado y las defensas antibot o cambios de estructura en las plataformas condicionan la continuidad automática del scraping.

### Extensiones Propuestas

* Ampliar la cobertura geográfica hacia otras ciudades del Perú y construir series históricas longitudinales.
* Incorporar visión por computadora sobre galerías de imágenes y videos de anuncios para evaluar estado de conservación y acabados.
* Contrastar precios de oferta con registros administrativos o contractuales (p. ej., SUNARP) y profundizar el cruce con microdatos de la **ENAHO** para validar su uso como insumo estadístico oficial del INEI.

---

## 12. Equipo de Investigación y Licencia

**Integrantes — PEU-CD INEI (2026):**

* Apaza Bautista, Andrés Joel
* Chavez Gutierrez, Ruth Mery
* Cisneros Quispe, Evelyn Mariluz
* Falconi Lucano, Giorgio Stefano
* Rivera Choccña, Roque
* Rosales Escalante, Paulo César

Este proyecto se distribuye bajo la **Licencia MIT**. Consulta el archivo [LICENSE](LICENSE) para más detalles.
