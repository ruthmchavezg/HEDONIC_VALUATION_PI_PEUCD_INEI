"""Una sola orden para ejecutar ENAHO completo y generar los 3 CSV finales.
Ejecutar desde la carpeta del proyecto: py ejecutar_entrega_enaho.py
"""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
for name in ('procesar_enaho.py', 'geo_utils.py', 'cerrar_enaho.py'):
    if not (ROOT / name).is_file():
        raise FileNotFoundError(f'Falta {name} en la carpeta del proyecto: {ROOT}')

for paso in ('procesar_enaho.py', 'cerrar_enaho.py'):
    print(f'\n=== EJECUTANDO {paso} ===', flush=True)
    subprocess.run([sys.executable, str(ROOT / paso)], cwd=str(ROOT), check=True)

out = ROOT / 'entrega_final_enaho'
for fn in ('01_BASE_ENAHO_INTEGRADA_AUDITADA.csv',
           '02_CONTROL_CALIDAD_ENAHO_FINAL.csv',
           '03_RESUMEN_ENAHO_FINAL.csv'):
    p = out / fn
    if not p.is_file():
        raise FileNotFoundError(f'No se generó {p}')
    print(f'OK: {p.name} ({p.stat().st_size:,} bytes)')
print(f'\nENTREGA LISTA EN: {out}')
