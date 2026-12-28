# construir_hidrologia.py
# ============================================================
# Etapa 3 de PULSO: Respuesta Hidrológica (Cuenca del Río Piura)
#
#   Ejecutar DESDE backend/:
#       python scripts/construir_hidrologia.py
#
# Descarga datos oficiales estructurados (sin scraping de redes sociales):
#   1. PECHP / GORE Piura (CSV oficiales diarios):
#      https://servicios.regionpiura.gob.pe/datosh/
#      -> backend/data/datos/serie_hidrologia_pechp.csv
#      Estaciones clave del eje del río Piura:
#        - PTE. ÑACARA (Chulucanas, cuenca media)
#        - TAMBOGRANDE (tramo medio)
#        - PTE. SÁNCHEZ CERRO (ciudad de Piura)
#      Más contexto de sistema:
#        - RESERVORIO POECHOS (volumen y entrada)
#        - RÍO CHIRA (Sullana)
#
#   2. SENAMHI Observatorio (API REST oficial, horaria):
#      https://servicios.senamhi.gob.pe/api
#      -> backend/data/datos/serie_hidrologia_senamhi.csv
#      -> backend/data/datos/avisos_hidrologicos_senamhi.json
#      Requiere SENAMHI_API_KEY (gratuita en observatorio.senamhi.gob.pe)
#      si el gateway exige autenticación; si SENAMHI está caído o sin clave,
#      el script conserva lo previo y NO falla.
# ============================================================

from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import date, timedelta
import io
import json
import os
import unicodedata
import urllib.error
import urllib.request

CARPETA_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA_DATOS = os.path.join(CARPETA_BACKEND, 'data', 'datos')
CSV_PECHP = os.path.join(CARPETA_DATOS, 'serie_hidrologia_pechp.csv')
CSV_SENAMHI = os.path.join(CARPETA_DATOS, 'serie_hidrologia_senamhi.csv')
JSON_AVISOS_SENAMHI = os.path.join(CARPETA_DATOS, 'avisos_hidrologicos_senamhi.json')

PECHP_BASE = 'https://servicios.regionpiura.gob.pe/datosh'
SENAMHI_BASE = 'https://servicios.senamhi.gob.pe/api'

CAMPOS_PECHP = [
    'fecha', 'estacion_id', 'estacion', 'cuenca', 'unidad',
    'caudal_07h', 'promedio_24h', 'maximo_24h', 'precip_24h',
]

# Meses historicos clave para contrastar crecidas (FEN 2017 y Yaku 2023)
MESES_HISTORICOS_REFERENCIA = [
    (2017, 2), (2017, 3), (2017, 4),
    (2023, 3), (2023, 4),
]

HEADERS_HTTP = {'User-Agent': 'PULSO-Hidrologia/1.0 (Monitor Cuenca Piura)'}


def _normalizar(texto):
    if not texto:
        return ''
    s = unicodedata.normalize('NFKD', str(texto))
    s = ''.join(c for c in s if not unicodedata.combining(c))
    return s.upper().strip()


def _a_float(valor):
    if valor is None:
        return ''
    s = str(valor).strip().replace(',', '')
    if not s or s in ('-', 'SD', 'S/D', 'N/A', 'NULL'):
        return ''
    try:
        return round(float(s), 3)
    except ValueError:
        return ''


def _clasificar_estacion_pechp(cuenca, estacion):
    c = _normalizar(cuenca)
    e = _normalizar(estacion)
    if 'NACARA' in e:
        return 'nacara'
    if 'TAMBOGRANDE' in e:
        return 'tambogrande'
    if 'SANCHEZ CERRO' in e:
        return 'sanchez_cerro'
    if 'POECHOS' in c and e == 'VOLUMEN':
        return 'poechos_volumen'
    if 'POECHOS' in c and e == 'ENTRADA':
        return 'poechos_entrada'
    if 'CHIRA' in e and 'SULLANA' in e:
        return 'chira_sullana'
    return None


def _http_get_texto(url, headers=None, timeout=15):
    hdrs = dict(HEADERS_HTTP)
    if headers:
        hdrs.update(headers)
    req = urllib.request.Request(url, headers=hdrs)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
        for enc in ('utf-8-sig', 'utf-8', 'latin-1'):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        return raw.decode('utf-8', errors='ignore')


def listar_dias_pechp(anio, mes):
    url = f'{PECHP_BASE}/data/{anio}/{mes:02d}'
    try:
        data = json.loads(_http_get_texto(url, timeout=12))
        if isinstance(data, list):
            return [item['fkey'] for item in data if isinstance(item, dict) and item.get('fkey')]
        return []
    except Exception:
        return []


def descargar_dia_pechp(fkey):
    url = f'{PECHP_BASE}/csv/{fkey}'
    try:
        texto = _http_get_texto(url, timeout=15)
    except Exception:
        return []

    filas = []
    lector = csv.DictReader(io.StringIO(texto))
    for row in lector:
        # Limpiar posibles espacios o BOM en cabeceras
        clean = {(_normalizar(k) if k else ''): (v.strip() if isinstance(v, str) else v)
                 for k, v in row.items()}
        cuenca = clean.get('CUENCA', '')
        estacion = clean.get('ESTACION', '')
        est_id = _clasificar_estacion_pechp(cuenca, estacion)
        if not est_id:
            continue
        filas.append({
            'fecha': fkey,
            'estacion_id': est_id,
            'estacion': estacion,
            'cuenca': cuenca,
            'unidad': clean.get('UNIDAD_MEDIDA', ''),
            'caudal_07h': _a_float(clean.get('CAUDAL07H')),
            'promedio_24h': _a_float(clean.get('PROMEDIO24H')),
            'maximo_24h': _a_float(clean.get('MAXIMO24H')),
            'precip_24h': _a_float(clean.get('PRECIP24H')),
        })
    return filas


def leer_pechp_existente():
    if not os.path.exists(CSV_PECHP):
        return {}
    registros = {}
    with open(CSV_PECHP, newline='', encoding='utf-8') as f:
        for row in csv.DictReader(f):
            if row.get('fecha') and row.get('estacion_id'):
                registros[(row['fecha'], row['estacion_id'])] = row
    return registros


def escribir_pechp(registros):
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    claves = sorted(registros.keys())
    with open(CSV_PECHP, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS_PECHP)
        w.writeheader()
        for k in claves:
            w.writerow({c: registros[k].get(c, '') for c in CAMPOS_PECHP})
    return len(claves)


def actualizar_pechp():
    hoy = date.today()
    registros = leer_pechp_existente()
    fechas_existentes = {k[0] for k in registros}

    # Ventana de meses a consultar: año actual + meses historicos clave (2017, 2023)
    meses_objetivo = list(MESES_HISTORICOS_REFERENCIA)
    for m in range(1, hoy.month + 1):
        meses_objetivo.append((hoy.year, m))
    meses_objetivo = sorted(set(meses_objetivo))

    # Re-descargar ultimos 7 dias aunque existan (por correcciones tardias del PECHP)
    corte_refresco = (hoy - timedelta(days=7)).isoformat()

    fkeys_pendientes = []
    for anio, mes in meses_objetivo:
        dias = listar_dias_pechp(anio, mes)
        for fkey in dias:
            if fkey not in fechas_existentes or fkey >= corte_refresco:
                fkeys_pendientes.append(fkey)

    fkeys_pendientes = sorted(set(fkeys_pendientes))
    print(f'[PECHP] {len(fechas_existentes)} días ya guardados; {len(fkeys_pendientes)} días por descargar.')

    if fkeys_pendientes:
        descargados = 0
        with ThreadPoolExecutor(max_workers=6) as pool:
            futuros = {pool.submit(descargar_dia_pechp, fk): fk for fk in fkeys_pendientes}
            for fut in as_completed(futuros):
                filas = fut.result()
                if filas:
                    descargados += 1
                    for fila in filas:
                        registros[(fila['fecha'], fila['estacion_id'])] = fila
        total = escribir_pechp(registros)
        print(f'[PECHP] OK: {descargados} días actualizados -> {total} filas en {CSV_PECHP}')
    else:
        print(f'[PECHP] Ya al día ({len(registros)} filas).')


def actualizar_senamhi():
    """
    Conector opcional para la API REST oficial del SENAMHI:
      https://servicios.senamhi.gob.pe/api
    Usa SENAMHI_API_KEY si esta definida en el entorno. Si el servicio
    devuelve 401/403/503, reporta el motivo sin abortar la actualizacion.
    """
    api_key = os.environ.get('SENAMHI_API_KEY', '').strip()
    headers = {}
    if api_key:
        headers['X-API-Key'] = api_key
        headers['Authorization'] = f'Bearer {api_key}'

    url_avisos = f'{SENAMHI_BASE}/hydrological-warnings/active'
    try:
        raw = json.loads(_http_get_texto(url_avisos, headers=headers, timeout=12))
        if isinstance(raw, dict) and raw.get('status') and raw.get('data') is not None:
            avisos = raw['data']
            piura = [
                a for a in avisos
                if 'piura' in _normalizar(json.dumps(a, ensure_ascii=False))
                or 'chira' in _normalizar(json.dumps(a, ensure_ascii=False))
            ]
            os.makedirs(CARPETA_DATOS, exist_ok=True)
            with open(JSON_AVISOS_SENAMHI, 'w', encoding='utf-8') as f:
                json.dump({'actualizado': date.today().isoformat(), 'avisos': piura}, f, ensure_ascii=False, indent=2)
            print(f'[SENAMHI] OK: {len(piura)} avisos hidrológicos vigentes en Piura/Chira.')
        else:
            print('[SENAMHI] Respuesta sin datos activos; se conserva respaldo local.')
    except urllib.error.HTTPError as e:
        nota = ' (configura SENAMHI_API_KEY en el entorno)' if e.code in (401, 403) else ''
        print(f'[SENAMHI] Servicio no disponible por ahora (HTTP {e.code}){nota}. Se continúa con PECHP.')
    except Exception as e:
        print(f'[SENAMHI] No se pudo consultar ahora ({e}). Se continúa con PECHP.')


def main():
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    actualizar_pechp()
    actualizar_senamhi()


if __name__ == '__main__':
    main()
