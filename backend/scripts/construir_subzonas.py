# construir_subzonas.py
# ============================================================
#   Ejecutar DESDE backend/:
#       python scripts/construir_subzonas.py
#
# Genera data/datos/serie_subzonas.csv (2013 - hoy, mensual x 8 provincias)
# usando la constelacion Landsat 8 + Landsat 9 sobre el bosque seco de Piura.
# ============================================================

import csv
import os
import sys
import time
from datetime import date

import ee

CARPETA_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if CARPETA_BACKEND not in sys.path:
    sys.path.insert(0, CARPETA_BACKEND)

from config.config import PROYECTO_ID
from core.core_subzonas import CSV_SUBZONAS, serie_subzonas_anual

CARPETA_DATOS = os.path.dirname(CSV_SUBZONAS)
ANIO_INICIO = 2013
ANIO_FIN = date.today().year

CAMPOS = ['provincia', 'anio', 'mes', 'msavi', 'cobertura', 'n_escenas']


def leer_filas(ruta):
    if not os.path.exists(ruta):
        return []
    with open(ruta, newline='', encoding='utf-8') as f:
        return [fila for fila in csv.DictReader(f) if fila.get('anio')]


def escribir_filas(ruta, filas):
    vistas = {}
    for fila in filas:
        clave = (fila['provincia'], int(fila['anio']), int(fila['mes']))
        vistas[clave] = fila

    with open(ruta, 'w', newline='', encoding='utf-8') as f:
        escritor = csv.DictWriter(f, fieldnames=CAMPOS)
        escritor.writeheader()
        for clave in sorted(vistas):
            escritor.writerow({c: vistas[clave].get(c) for c in CAMPOS})
    return len(vistas)


def descargar_anio(anio, intentos=3):
    for intento in range(1, intentos + 1):
        try:
            datos = serie_subzonas_anual(anio).getInfo()['features']
            return [{c: d['properties'].get(c) for c in CAMPOS}
                    for d in datos]
        except Exception as e:
            if intento == intentos:
                print(f'  {anio}  FALLO tras {intentos} intentos: {e}')
                return None
            espera = 5 * intento
            print(f'  {anio}  reintento {intento} en {espera}s...')
            time.sleep(espera)
    return None


def main():
    bruto = os.environ.get('GEE_SERVICE_ACCOUNT')
    if bruto:
        import json as _json
        info = _json.loads(bruto)
        cred = ee.ServiceAccountCredentials(info['client_email'], key_data=bruto)
        ee.Initialize(cred, project=PROYECTO_ID)
    else:
        ee.Initialize(project=PROYECTO_ID)
    os.makedirs(CARPETA_DATOS, exist_ok=True)

    filas = leer_filas(CSV_SUBZONAS)
    por_anio = {}
    for f in filas:
        por_anio.setdefault(int(f['anio']), []).append(f)
    hechos = {a for a, fs in por_anio.items() if len(fs) >= 96}

    pendientes = [a for a in range(ANIO_INICIO, ANIO_FIN) if a not in hechos]
    if pendientes:
        print(f'[SUBZONAS] faltan {len(pendientes)} años cerrados.')
        for anio in pendientes:
            nuevas = descargar_anio(anio)
            if nuevas is None:
                continue
            filas = [f for f in filas if int(f['anio']) != anio]
            filas.extend(nuevas)
            print(f'  {anio}  ok  ({len(nuevas)} registros)')
    else:
        print('[SUBZONAS] años cerrados: completos.')

    nuevas = descargar_anio(ANIO_FIN)
    if nuevas is None:
        print(f'[SUBZONAS] no se pudo actualizar {ANIO_FIN}. Se conserva lo previo.')
    else:
        antes = sum(1 for f in filas if int(f['anio']) == ANIO_FIN)
        filas = [f for f in filas if int(f['anio']) != ANIO_FIN]
        filas.extend(nuevas)
        print(f'[SUBZONAS] {ANIO_FIN}: {antes} -> {len(nuevas)} registros')

    total = escribir_filas(CSV_SUBZONAS, filas)
    print(f'\nListo. {total} filas en {CSV_SUBZONAS}')


if __name__ == '__main__':
    main()
