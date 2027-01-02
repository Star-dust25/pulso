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
#   2. SENAMHI Observatorio (API REST oficial de interoperabilidad):
#      https://interoperabilidad.senamhi.gob.pe/api
#      Requiere cabecera `apikey` desde la variable de entorno SENAMHI_API_KEY.
#      -> backend/data/datos/avisos_hidrologicos_senamhi.json
#         (avisos vigentes de Piura/Chira + último caudal horario e hidrograma)
#      -> backend/data/datos/serie_hidrologia_senamhi.csv
#         (lecturas horarias de nivel de río en metros en Puente Ñácara)
# ============================================================

from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
from datetime import date, datetime, timedelta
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
SENAMHI_BASE = 'https://interoperabilidad.senamhi.gob.pe/api'

# Estaciones automáticas SENAMHI en la cuenca del río Piura con serie horaria
ESTACIONES_SENAMHI_HORARIAS = [
    ('47E0415A', 'nacara', 'Puente Ñácara'),
]

CAMPOS_PECHP = [
    'fecha', 'estacion_id', 'estacion', 'cuenca', 'unidad',
    'caudal_07h', 'promedio_24h', 'maximo_24h', 'precip_24h',
]

CAMPOS_SENAMHI = [
    'fecha_hora', 'estacion_id', 'station_code', 'estacion',
    'nivel_m', 'lluvia_mmh',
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


def _http_get_texto(url, headers=None, timeout=20):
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

    meses_objetivo = list(MESES_HISTORICOS_REFERENCIA)
    for m in range(1, hoy.month + 1):
        meses_objetivo.append((hoy.year, m))
    # Incluir siempre los últimos 2 meses anteriores para no perder días en el cambio de año (dic -> ene)
    for dias_atras in (30, 60):
        prev = hoy - timedelta(days=dias_atras)
        meses_objetivo.append((prev.year, prev.month))
    meses_objetivo = sorted(set(meses_objetivo))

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


def _senamhi_get(path, api_key):
    url = f'{SENAMHI_BASE}{path}'
    raw = json.loads(_http_get_texto(url, headers={'apikey': api_key}, timeout=20))
    if isinstance(raw, dict) and raw.get('status'):
        return raw.get('data')
    return None


def actualizar_senamhi():
    """
    Descarga desde la API oficial de interoperabilidad del SENAMHI:
      1. Avisos hidrológicos vigentes de Piura y Chira (con detalle, último
         caudal horario, umbrales y centros poblados).
      2. Serie horaria de nivel de agua (m) en estaciones automáticas de Piura.
    """
    api_key = os.environ.get('SENAMHI_API_KEY', '').strip()
    if not api_key:
        print('[SENAMHI] SENAMHI_API_KEY no definida; se conserva respaldo local.')
        return

    # 1. Avisos hidrológicos vigentes en Piura / Chira
    try:
        avisos = _senamhi_get('/hydrological-warnings/active', api_key) or []
        piura_avisos = []
        for a in avisos:
            texto = _normalizar(json.dumps(a, ensure_ascii=False))
            if not any(k in texto for k in ('PIURA', 'CHIRA', 'EGUIGUREN', 'NACARA', 'TAMBOGRANDE')):
                continue
            aid = a.get('id')
            detalle = _senamhi_get(f'/hydrological-warnings/{aid}', api_key) if aid else None
            fuente = detalle or a
            hidrograma = fuente.get('hydrogram') or []
            ultimo_punto = hidrograma[-1] if hidrograma else None
            est = fuente.get('station') or {}
            nivel = fuente.get('level') or {}
            piura_avisos.append({
                'id': fuente.get('id'),
                'numero': fuente.get('number'),
                'titulo': fuente.get('title'),
                'estacion': est.get('name'),
                'codigo_estacion': est.get('code'),
                'rio': (fuente.get('waterBody') or {}).get('name') if isinstance(fuente.get('waterBody'), dict) else fuente.get('waterBody'),
                'nivel_codigo': nivel.get('code'),
                'nivel_nombre': nivel.get('name'),
                'nivel_color': nivel.get('color'),
                'tendencia': fuente.get('trend'),
                'emision': fuente.get('emissionDate'),
                'vigencia_hasta': fuente.get('endDate'),
                'unidad': fuente.get('unit') or 'm3/s',
                'ultimo_valor': (ultimo_punto or {}).get('value') or (fuente.get('lastReading') or {}).get('value'),
                'ultima_hora': (ultimo_punto or {}).get('date') or (fuente.get('lastReading') or {}).get('date'),
                'umbrales': fuente.get('thresholds'),
                'hidrograma_reciente': hidrograma[-24:],
            })

        os.makedirs(CARPETA_DATOS, exist_ok=True)
        payload = {
            'actualizado': datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
            'avisos': piura_avisos,
        }
        with open(JSON_AVISOS_SENAMHI, 'w', encoding='utf-8') as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print(f'[SENAMHI] OK: {len(piura_avisos)} avisos hidrológicos vigentes en Piura/Chira.')
    except urllib.error.HTTPError as e:
        nota = ' (revisa SENAMHI_API_KEY o IP autorizada en tu cuenta SENAMHI)' if e.code in (401, 403) else ''
        print(f'[SENAMHI] Avisos no disponibles (HTTP {e.code}){nota}. Se conserva respaldo.')
    except Exception as e:
        print(f'[SENAMHI] Error consultando avisos ({e}). Se conserva respaldo.')

    # 2. Lecturas horarias de nivel de río (m) en estaciones automáticas de Piura
    try:
        registros = {}
        if os.path.exists(CSV_SENAMHI):
            with open(CSV_SENAMHI, newline='', encoding='utf-8') as f:
                for row in csv.DictReader(f):
                    if row.get('fecha_hora') and row.get('estacion_id'):
                        registros[(row['fecha_hora'], row['estacion_id'])] = row

        nuevas = 0
        for code, est_id, nombre in ESTACIONES_SENAMHI_HORARIAS:
            ts = _senamhi_get(f'/stations/{code}/time-series', api_key)
            if not isinstance(ts, dict):
                continue
            for r in ts.get('readings') or []:
                f_str = r.get('date')
                h_str = r.get('time')
                if not f_str or not h_str:
                    continue
                try:
                    dt = datetime.strptime(f'{f_str} {h_str}', '%d/%m/%Y %H:%M')
                    fh = dt.strftime('%Y-%m-%dT%H:%M')
                except ValueError:
                    continue
                vals = {v.get('column'): v.get('value') for v in (r.get('values') or [])}
                nivel_m = _a_float(vals.get('N_NIVELAGUA'))
                lluvia = _a_float(vals.get('N_LLUVIA'))
                if nivel_m == '' and lluvia == '':
                    continue
                registros[(fh, est_id)] = {
                    'fecha_hora': fh,
                    'estacion_id': est_id,
                    'station_code': code,
                    'estacion': nombre,
                    'nivel_m': nivel_m,
                    'lluvia_mmh': lluvia,
                }
                nuevas += 1

        if registros:
            with open(CSV_SENAMHI, 'w', newline='', encoding='utf-8') as f:
                w = csv.DictWriter(f, fieldnames=CAMPOS_SENAMHI)
                w.writeheader()
                for k in sorted(registros.keys()):
                    w.writerow({c: registros[k].get(c, '') for c in CAMPOS_SENAMHI})
            print(f'[SENAMHI] OK: {nuevas} lecturas horarias procesadas -> {len(registros)} filas en {CSV_SENAMHI}')
    except Exception as e:
        print(f'[SENAMHI] Error en serie horaria ({e}).')


def main():
    os.makedirs(CARPETA_DATOS, exist_ok=True)
    actualizar_pechp()
    actualizar_senamhi()


if __name__ == '__main__':
    main()
