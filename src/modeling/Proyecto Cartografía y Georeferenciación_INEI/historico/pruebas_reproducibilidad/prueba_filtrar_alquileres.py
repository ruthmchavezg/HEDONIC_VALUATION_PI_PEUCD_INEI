"""Genera una base compacta para modelado: columnas originales + cuatro indicadores.
No modifica los insumos; excluye Ãºnicamente filas con algÃºn indicador faltante.
Ejecutar desde la carpeta principal del proyecto: py filtrar_base_modelo.py
"""
from pathlib import Path
import csv
import math
from collections import Counter

ROOT = Path(__file__).resolve().parent
ENTRADA = ROOT / 'auxiliares' / 'prueba_4_indicadores' / '01_BASE_INTEGRADA.csv'
SALIDA = ROOT / 'salidas' / 'prueba_entrega_modelo'
INDICADORES = [
    'IND_ESTRATO', 'IND_ACCESIBILIDAD', 'IND_DELINCUENCIA',
    'IND_ESTRATO_PREDOMINANTE_DISTRITO'
]
# Se preserva un identificador tÃ©cnico para rastrear cada registro sin duplicados.
ID = 'ID_REGISTRO_MODELO'
# Columnas originales: entre 'distrito' y 'attr_internet' en la base del equipo.
PRIMERA_ORIGINAL = 'distrito'
ULTIMA_ORIGINAL = 'attr_internet'


def es_faltante(valor):
    return valor is None or valor.strip().lower() in {'', 'na', 'n/a', 'nan', 'null', 'none', '<na>', 'missing', '.'}


def ejecutar():
    if not ENTRADA.is_file():
        raise FileNotFoundError(f'No se encuentra la base: {ENTRADA}')
    SALIDA.mkdir(parents=True, exist_ok=True)
    modelo = SALIDA / '01_BASE_MODELO_4_INDICADORES.csv'
    resumen = SALIDA / '02_RESUMEN_FILTRADO.csv'
    with ENTRADA.open(encoding='utf-8-sig', newline='') as f:
        reader = csv.DictReader(f)
        cabecera = reader.fieldnames or []
        obligatorias = [ID, PRIMERA_ORIGINAL, ULTIMA_ORIGINAL, *INDICADORES]
        ausentes = [c for c in obligatorias if c not in cabecera]
        if ausentes:
            raise ValueError('Faltan columnas: ' + ', '.join(ausentes))
        a = cabecera.index(PRIMERA_ORIGINAL)
        b = cabecera.index(ULTIMA_ORIGINAL)
        if b < a:
            raise ValueError('Orden de columnas originales inesperado')
        originales = cabecera[a:b + 1]
        if len(originales) != 30:
            raise ValueError(f'Se esperaban 30 columnas originales, encontradas {len(originales)}. Revisar la base antes de filtrar.')
        columnas_modelo = [ID] + originales + INDICADORES
        leidas = 0
        completas = 0
        descartadas = 0
        faltantes_por_indicador = Counter()
        ids = set()
        with modelo.open('w', encoding='utf-8-sig', newline='') as out:
            writer = csv.DictWriter(out, fieldnames=columnas_modelo)
            writer.writeheader()
            for r in reader:
                leidas += 1
                identificador = r[ID]
                if not identificador or identificador in ids:
                    raise ValueError(f'ID vacÃ­o o duplicado: {identificador!r}')
                ids.add(identificador)
                faltantes = [c for c in INDICADORES if es_faltante(r[c])]
                # Evitar valores no numÃ©ricos en columnas cuantitativas/codificadas.
                for c in INDICADORES:
                    if c not in faltantes:
                        try:
                            if not math.isfinite(float(r[c])):
                                faltantes.append(c)
                        except ValueError:
                            faltantes.append(c)
                if faltantes:
                    descartadas += 1
                    faltantes_por_indicador.update(set(faltantes))
                    continue
                # El cÃ³digo INEI 0 NO se considera missing: conserva valor original.
                writer.writerow({c: r[c] for c in columnas_modelo})
                completas += 1
    if completas + descartadas != leidas:
        raise AssertionError('El control de filas no cuadra')
    items = [
        ('registros_entrada', leidas),
        ('registros_modelo_completos', completas),
        ('registros_excluidos_por_indicadores_faltantes', descartadas),
        ('columnas_originales', len(originales)),
        ('columnas_indicadores', len(INDICADORES)),
        ('columnas_id', 1),
        ('columnas_entregable', len(columnas_modelo)),
        ('criterio_exclusion', 'solo valores faltantes en los 4 indicadores'),
        ('tratamiento_estrato_cero', 'conservado; interpretaciÃ³n pendiente'),
    ] + [(f'faltantes_{k}', faltantes_por_indicador[k]) for k in INDICADORES]
    with resumen.open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['concepto', 'valor'])
        w.writerows(items)
    print('LISTO - Base para modelado generada')
    print(f'Filas: {leidas} originales -> {completas} completas; {descartadas} excluidas')
    print(f'Columnas: {len(originales)} originales + {len(INDICADORES)} indicadores + ID = {len(columnas_modelo)}')
    print('Archivos:', modelo, resumen, sep='\n')


if __name__ == '__main__':
    ejecutar()

