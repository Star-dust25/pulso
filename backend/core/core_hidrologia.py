# core_hidrologia.py
# ============================================================
# Etapa 3 de PULSO: Respuesta Hidrológica (Cuenca del Río Piura)
#
# Cierra la cadena física de PULSO:
#   Etapa 1 (Mar / OISST) -> Etapa 2 (Bosque Seco / Landsat MSAVI)
#   -> Etapa 3 (Tránsito de avenidas en el Río Piura / PECHP + SENAMHI)
#
# A diferencia de un monitor aislado de caudal, este módulo:
#   1. Sigue el eje longitudinal Ñácara -> Tambogrande -> Piura (Sánchez Cerro)
#      a partir de CSV oficiales descargables del PECHP / GORE Piura.
#   2. Estima los aportes intermedios por tramo (diferencia de picos entre
#      estaciones) y documenta los tiempos típicos de tránsito de la onda.
#   3. Contrasta el episodio actual (2026) contra los picos oficiales del
#      PECHP en El Niño Costero 2017 y Ciclón Yaku 2023.
#   4. Transparenta la diferencia de aforos entre PECHP y SENAMHI y señala
#      el vacío de monitoreo en Puente Independencia (Bajo Piura).
# ============================================================

from concurrent.futures import ThreadPoolExecutor
import csv
from datetime import date, datetime, timedelta
import io
import json
import os
import unicodedata
import urllib.request
import pandas as pd

CARPETA_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA_DATOS = os.path.join(CARPETA_BACKEND, 'data', 'datos')
CSV_PECHP = os.path.join(CARPETA_DATOS, 'serie_hidrologia_pechp.csv')
CSV_SENAMHI = os.path.join(CARPETA_DATOS, 'serie_hidrologia_senamhi.csv')
JSON_AVISOS_SENAMHI = os.path.join(CARPETA_DATOS, 'avisos_hidrologicos_senamhi.json')

PECHP_BASE = 'https://servicios.regionpiura.gob.pe/datosh'
SENAMHI_BASE = 'https://interoperabilidad.senamhi.gob.pe/api'

# Metadatos y umbrales operativos (m3/s) del eje longitudinal del Río Piura
ESTACIONES_EJE_PIURA = [
    {
        'id': 'nacara',
        'nombre': 'Puente Ñácara',
        'ubicacion': 'Chulucanas (cuenca media)',
        'orden': 1,
        'amarillo': 500,
        'naranja': 800,
        'rojo': 1100,
        'transito_siguiente': '6–10 h hasta Tambogrande',
        'fuente': 'PECHP / GORE Piura',
    },
    {
        'id': 'tambogrande',
        'nombre': 'Tambogrande',
        'ubicacion': 'Tramo medio del río Piura',
        'orden': 2,
        'amarillo': 500,
        'naranja': 700,
        'rojo': 1200,
        'transito_siguiente': '14–20 h hasta ciudad de Piura',
        'fuente': 'PECHP / GORE Piura',
    },
    {
        'id': 'sanchez_cerro',
        'nombre': 'Puente Sánchez Cerro',
        'ubicacion': 'Ciudad de Piura',
        'orden': 3,
        'amarillo': 900,
        'naranja': 1300,
        'rojo': 1900,
        'transito_siguiente': '7–8 h hacia Bajo Piura (sin aforo continuo)',
        'fuente': 'PECHP / GORE Piura',
    },
]

UMBRALES_POR_ID = {e['id']: e for e in ESTACIONES_EJE_PIURA}


def clasificar_nivel(estacion_id, caudal):
    if caudal is None or pd.isna(caudal):
        return 'sin_dato'
    meta = UMBRALES_POR_ID.get(estacion_id)
    if not meta:
        return 'informativo'
    if caudal >= meta['rojo']:
        return 'rojo'
    if caudal >= meta['naranja']:
        return 'naranja'
    if caudal >= meta['amarillo']:
        return 'amarillo'
    return 'normal'


def cargar_pechp():
    if not os.path.exists(CSV_PECHP):
        return pd.DataFrame()
    df = pd.read_csv(CSV_PECHP, parse_dates=['fecha'])
    for col in ('caudal_07h', 'promedio_24h', 'maximo_24h', 'precip_24h'):
        if col in df.columns:
            df[col] = pd.to_numeric(df[col], errors='coerce')
    # Valor representativo diario de crecida: maximo_24h si existe, si no caudal_07h o promedio_24h
    df['caudal_pico'] = (
        df['maximo_24h']
        .combine_first(df['caudal_07h'])
        .combine_first(df['promedio_24h'])
    )
    return df.sort_values(['fecha', 'estacion_id'])


def _resumen_episodio(df, nombre, inicio, fin):
    tramo = df[(df['fecha'] >= inicio) & (df['fecha'] <= fin)]
    if tramo.empty:
        return None
    picos = {}
    for est in ('nacara', 'tambogrande', 'sanchez_cerro'):
        sub = tramo[tramo['estacion_id'] == est].dropna(subset=['caudal_pico'])
        if sub.empty:
            picos[est] = {'pico': None, 'fecha': None}
        else:
            idx = sub['caudal_pico'].idxmax()
            picos[est] = {
                'pico': round(float(sub.loc[idx, 'caudal_pico']), 1),
                'fecha': sub.loc[idx, 'fecha'].strftime('%Y-%m-%d'),
            }

    aporte_medio = None
    if picos['tambogrande']['pico'] is not None and picos['nacara']['pico'] is not None:
        aporte_medio = round(picos['tambogrande']['pico'] - picos['nacara']['pico'], 1)
    aporte_bajo = None
    if picos['sanchez_cerro']['pico'] is not None and picos['tambogrande']['pico'] is not None:
        aporte_bajo = round(picos['sanchez_cerro']['pico'] - picos['tambogrande']['pico'], 1)

    return {
        'nombre': nombre,
        'ventana': f'{inicio} a {fin}',
        'nacara': picos['nacara'],
        'tambogrande': picos['tambogrande'],
        'sanchez_cerro': picos['sanchez_cerro'],
        'aporte_nacara_tambogrande': aporte_medio,
        'aporte_tambogrande_piura': aporte_bajo,
    }


def _normalizar_txt(texto):
    if not texto:
        return ''
    s = unicodedata.normalize('NFKD', str(texto))
    return ''.join(c for c in s if not unicodedata.combining(c)).upper()


def _senamhi_get_vivo(path, api_key, timeout=5):
    req = urllib.request.Request(
        f'{SENAMHI_BASE}{path}',
        headers={'User-Agent': 'PULSO/1.0', 'apikey': api_key},
    )
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = json.loads(r.read().decode('utf-8'))
    if isinstance(raw, dict) and raw.get('status'):
        return raw.get('data')
    return None


def _clasificar_estacion_pechp_vivo(cuenca, estacion):
    c = _normalizar_txt(cuenca)
    e = _normalizar_txt(estacion)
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


def _a_float_vivo(val):
    if val is None:
        return None
    s = str(val).strip().replace(',', '')
    if not s or s in ('-', 'SD', 'S/D', 'N/A', 'NULL'):
        return None
    try:
        return round(float(s), 3)
    except ValueError:
        return None


def _completar_pechp_en_vivo(df):
    """
    Revisa en vivo si el PECHP ya publicó días posteriores al CSV local
    (protegido por el TTLCache de 30 min en api/hidrologia.py).
    Así los reportes diarios de las 7:00 a. m. aparecen sin esperar 24 h al cron.
    """
    try:
        ultima_csv = df['fecha'].max().strftime('%Y-%m-%d') if not df.empty else ''
        hoy = date.today()
        meses = {(hoy.year, hoy.month)}
        prev = hoy - timedelta(days=30)
        meses.add((prev.year, prev.month))

        fkeys_nuevas = []
        for anio, mes in sorted(meses):
            req = urllib.request.Request(
                f'{PECHP_BASE}/data/{anio}/{mes:02d}',
                headers={'User-Agent': 'PULSO/1.0'},
            )
            with urllib.request.urlopen(req, timeout=4) as r:
                items = json.loads(r.read().decode('utf-8'))
            if isinstance(items, list):
                for it in items:
                    fk = it.get('fkey') if isinstance(it, dict) else None
                    if fk and fk > ultima_csv:
                        fkeys_nuevas.append(fk)

        if not fkeys_nuevas:
            return df

        nuevas_filas = []
        for fk in sorted(set(fkeys_nuevas))[-5:]:
            req = urllib.request.Request(
                f'{PECHP_BASE}/csv/{fk}',
                headers={'User-Agent': 'PULSO/1.0'},
            )
            with urllib.request.urlopen(req, timeout=5) as r:
                raw = r.read()
            texto = raw.decode('utf-8-sig', errors='ignore')
            for row in csv.DictReader(io.StringIO(texto)):
                clean = {(_normalizar_txt(k) if k else ''): (v.strip() if isinstance(v, str) else v)
                         for k, v in row.items()}
                est_id = _clasificar_estacion_pechp_vivo(clean.get('CUENCA', ''), clean.get('ESTACION', ''))
                if not est_id:
                    continue
                c07 = _a_float_vivo(clean.get('CAUDAL07H'))
                p24 = _a_float_vivo(clean.get('PROMEDIO24H'))
                m24 = _a_float_vivo(clean.get('MAXIMO24H'))
                pr24 = _a_float_vivo(clean.get('PRECIP24H'))
                pico = m24 if m24 is not None else (c07 if c07 is not None else p24)
                nuevas_filas.append({
                    'fecha': pd.Timestamp(fk),
                    'estacion_id': est_id,
                    'estacion': clean.get('ESTACION', ''),
                    'cuenca': clean.get('CUENCA', ''),
                    'unidad': clean.get('UNIDAD_MEDIDA', ''),
                    'caudal_07h': c07,
                    'promedio_24h': p24,
                    'maximo_24h': m24,
                    'precip_24h': pr24,
                    'caudal_pico': pico,
                })

        if nuevas_filas:
            df_new = pd.DataFrame(nuevas_filas)
            df = pd.concat([df, df_new], ignore_index=True)
            df = df.drop_duplicates(subset=['fecha', 'estacion_id'], keep='last')
            df = df.sort_values(['fecha', 'estacion_id'])
    except Exception:
        pass
    return df


def _cargar_senamhi_en_vivo():
    """
    Consulta en vivo la API oficial de interoperabilidad del SENAMHI en paralelo
    (protegida por el TTLCache de 30 min en api/hidrologia.py).
    Devuelve None si no hay clave o si falla, para caer al respaldo local.
    """
    api_key = os.environ.get('SENAMHI_API_KEY', '').strip()
    if not api_key:
        return None

    resultado = {
        'disponible': False,
        'en_vivo': True,
        'actualizado': datetime.now().strftime('%Y-%m-%dT%H:%M:%S'),
        'avisos': [],
        'nivel_nacara': None,
    }

    def _traer_avisos():
        avisos = _senamhi_get_vivo('/hydrological-warnings/active', api_key, timeout=5) or []
        filtrados = []
        for a in avisos:
            txt = _normalizar_txt(json.dumps(a, ensure_ascii=False))
            if any(k in txt for k in ('PIURA', 'CHIRA', 'EGUIGUREN', 'NACARA', 'TAMBOGRANDE')):
                filtrados.append(a)

        def _detalle(a):
            aid = a.get('id')
            det = None
            if aid:
                try:
                    det = _senamhi_get_vivo(f'/hydrological-warnings/{aid}', api_key, timeout=4)
                except Exception:
                    det = None
            fuente = det or a
            hidro = fuente.get('hydrogram') or []
            ult_pt = hidro[-1] if hidro else None
            est = fuente.get('station') or {}
            niv = fuente.get('level') or {}
            return {
                'id': fuente.get('id'),
                'numero': fuente.get('number'),
                'titulo': fuente.get('title'),
                'estacion': est.get('name'),
                'codigo_estacion': est.get('code'),
                'rio': (fuente.get('waterBody') or {}).get('name') if isinstance(fuente.get('waterBody'), dict) else fuente.get('waterBody'),
                'nivel_codigo': niv.get('code'),
                'nivel_nombre': niv.get('name'),
                'nivel_color': niv.get('color'),
                'tendencia': fuente.get('trend'),
                'emision': fuente.get('emissionDate'),
                'vigencia_hasta': fuente.get('endDate'),
                'unidad': fuente.get('unit') or 'm3/s',
                'ultimo_valor': (ult_pt or {}).get('value') or (fuente.get('lastReading') or {}).get('value'),
                'ultima_hora': (ult_pt or {}).get('date') or (fuente.get('lastReading') or {}).get('date'),
                'umbrales': fuente.get('thresholds'),
            }

        if not filtrados:
            return []
        with ThreadPoolExecutor(max_workers=6) as subpool:
            return list(subpool.map(_detalle, filtrados))

    def _traer_nacara():
        ts = _senamhi_get_vivo('/stations/47E0415A/time-series', api_key, timeout=5)
        if not isinstance(ts, dict):
            return None
        lecturas = []
        for r in ts.get('readings') or []:
            f_str, h_str = r.get('date'), r.get('time')
            if not f_str or not h_str:
                continue
            vals = {v.get('column'): v.get('value') for v in (r.get('values') or [])}
            nv = vals.get('N_NIVELAGUA')
            if nv is None:
                continue
            try:
                dt = datetime.strptime(f'{f_str} {h_str}', '%d/%m/%Y %H:%M')
                lecturas.append((dt.strftime('%Y-%m-%dT%H:%M'), round(float(nv), 2)))
            except (ValueError, TypeError):
                continue
        if lecturas:
            lecturas.sort()
            fh, nv = lecturas[-1]
            return {'nivel_m': nv, 'fecha_hora': fh}
        return None

    with ThreadPoolExecutor(max_workers=2) as pool:
        fut_av = pool.submit(_traer_avisos)
        fut_nc = pool.submit(_traer_nacara)
        try:
            resultado['avisos'] = fut_av.result()
            resultado['disponible'] = True
        except Exception:
            pass
        try:
            nc = fut_nc.result()
            if nc is not None:
                resultado['nivel_nacara'] = nc
                resultado['disponible'] = True
        except Exception:
            pass

    return resultado if resultado['disponible'] else None


def resumen_hidrologia(dias_ventana=60):
    df = cargar_pechp()
    if df.empty:
        return {
            'disponible': False,
            'motivo': 'Aún no se ha ejecutado backend/scripts/construir_hidrologia.py.',
        }

    df = _completar_pechp_en_vivo(df)

    ultima_fecha = df['fecha'].max()
    anio_actual = int(ultima_fecha.year)

    # 1. Estado actual por estacion del eje del Río Piura
    estaciones = []
    for meta in ESTACIONES_EJE_PIURA:
        sub = df[df['estacion_id'] == meta['id']].dropna(subset=['caudal_pico'])
        if sub.empty:
            estaciones.append({**meta, 'ultimo_valor': None, 'fecha': None, 'nivel': 'sin_dato'})
            continue
        ult = sub.iloc[-1]
        prev = sub.iloc[-2] if len(sub) >= 2 else None
        val = round(float(ult['caudal_pico']), 1)
        delta = round(val - float(prev['caudal_pico']), 1) if prev is not None else None
        estaciones.append({
            **meta,
            'ultimo_valor': val,
            'caudal_07h': round(float(ult['caudal_07h']), 1) if pd.notna(ult['caudal_07h']) else None,
            'promedio_24h': round(float(ult['promedio_24h']), 1) if pd.notna(ult['promedio_24h']) else None,
            'precip_24h': round(float(ult['precip_24h']), 1) if pd.notna(ult['precip_24h']) else None,
            'delta_dia': delta,
            'fecha': ult['fecha'].strftime('%Y-%m-%d'),
            'nivel': clasificar_nivel(meta['id'], val),
        })

    # 2. Contexto del sistema (Poechos y Río Chira)
    contexto_sistema = {}
    for est_id, clave in (
        ('poechos_volumen', 'poechos_volumen_mmc'),
        ('poechos_entrada', 'poechos_entrada_m3s'),
        ('chira_sullana', 'chira_sullana_m3s'),
    ):
        sub = df[df['estacion_id'] == est_id].dropna(subset=['caudal_pico'])
        if not sub.empty:
            ult = sub.iloc[-1]
            contexto_sistema[clave] = {
                'valor': round(float(ult['caudal_pico']), 1),
                'fecha': ult['fecha'].strftime('%Y-%m-%d'),
                'unidad': ult['unidad'] if pd.notna(ult['unidad']) else '',
            }

    # 3. Serie reciente alineada (ultimos N dias respecto a la ultima fecha)
    desde = ultima_fecha - pd.Timedelta(days=dias_ventana)
    rec = df[(df['fecha'] >= desde) & (df['estacion_id'].isin(['nacara', 'tambogrande', 'sanchez_cerro']))]
    piv = rec.pivot_table(index='fecha', columns='estacion_id', values='caudal_pico', aggfunc='max').sort_index()
    serie_reciente = []
    for fecha, row in piv.iterrows():
        n_val = round(float(row['nacara']), 1) if 'nacara' in row and pd.notna(row['nacara']) else None
        t_val = round(float(row['tambogrande']), 1) if 'tambogrande' in row and pd.notna(row['tambogrande']) else None
        p_val = round(float(row['sanchez_cerro']), 1) if 'sanchez_cerro' in row and pd.notna(row['sanchez_cerro']) else None
        serie_reciente.append({
            'fecha': fecha.strftime('%Y-%m-%d'),
            'nacara': n_val,
            'tambogrande': t_val,
            'sanchez_cerro': p_val,
        })

    # 4. Comparativa historica oficial PECHP (2017 vs 2023 vs temporada actual)
    anio_temp_ini = anio_actual - 1 if int(ultima_fecha.month) <= 5 else anio_actual
    anio_temp_fin = anio_temp_ini + 1
    etiqueta_actual = (
        f'Temporada actual ({anio_temp_ini}–{str(anio_temp_fin)[-2:]})'
        if int(ultima_fecha.month) <= 5
        else f'Episodio actual (Nov–Dic {anio_temp_ini})'
    )
    comparativa = [
        _resumen_episodio(df, 'El Niño Costero 2017', '2017-02-01', '2017-04-30'),
        _resumen_episodio(df, 'Ciclón Yaku 2023', '2023-03-01', '2023-04-30'),
        _resumen_episodio(df, etiqueta_actual, f'{anio_temp_ini}-11-01', f'{anio_temp_fin}-04-30'),
    ]
    comparativa = [c for c in comparativa if c is not None]

    # 5. Avisos SENAMHI y nivel horario en metros (en vivo con caché de 30 min, o respaldo local)
    senamhi_info = _cargar_senamhi_en_vivo()
    if senamhi_info is None:
        senamhi_info = {'disponible': False, 'en_vivo': False, 'avisos': [], 'nivel_nacara': None}
        if os.path.exists(JSON_AVISOS_SENAMHI):
            try:
                with open(JSON_AVISOS_SENAMHI, encoding='utf-8') as f:
                    sen_data = json.load(f)
                senamhi_info['disponible'] = True
                senamhi_info['actualizado'] = sen_data.get('actualizado')
                senamhi_info['avisos'] = sen_data.get('avisos', [])
            except Exception:
                pass

        if os.path.exists(CSV_SENAMHI):
            try:
                df_sen = pd.read_csv(CSV_SENAMHI)
                df_sen['nivel_m'] = pd.to_numeric(df_sen['nivel_m'], errors='coerce')
                sub_n = df_sen[(df_sen['estacion_id'] == 'nacara')].dropna(subset=['nivel_m'])
                if not sub_n.empty:
                    ult_n = sub_n.sort_values('fecha_hora').iloc[-1]
                    senamhi_info['disponible'] = True
                    senamhi_info['nivel_nacara'] = {
                        'nivel_m': round(float(ult_n['nivel_m']), 2),
                        'fecha_hora': str(ult_n['fecha_hora']),
                    }
            except Exception:
                pass

    # Nivel global de la Etapa 3 (el mayor nivel activo entre las 3 estaciones)
    prioridad = {'rojo': 4, 'naranja': 3, 'amarillo': 2, 'normal': 1, 'sin_dato': 0}
    nivel_global = max((e['nivel'] for e in estaciones), key=lambda x: prioridad.get(x, 0))

    return {
        'disponible': True,
        'ultima_fecha_pechp': ultima_fecha.strftime('%Y-%m-%d'),
        'nivel_global': nivel_global,
        'estaciones': estaciones,
        'contexto_sistema': contexto_sistema,
        'serie_reciente': serie_reciente,
        'comparativa_historica': comparativa,
        'senamhi': senamhi_info,
        'brecha_bajo_piura': {
            'estacion_faltante': 'Puente Independencia (Bajo Piura)',
            'transito_estimado': '7–8 h aguas abajo de la ciudad de Piura',
            'nota': (
                'No existe aforo telemétrico público continuo aguas abajo de Piura; '
                'se recomienda instrumentar Puente Independencia para estimar tiempos '
                'de llegada y cotas de desborde hacia Catacaos y Cura Mori.'
            ),
        },
        'nota_metodologica': (
            'Datos oficiales diarios del Proyecto Especial Chira-Piura (PECHP / GORE Piura). '
            'Se reporta el caudal máximo diario (MAXIMO24H) en el eje Ñácara → Tambogrande → '
            'Puente Sánchez Cerro. Las diferencias observadas frente a SENAMHI (Puente Eguiguren) '
            'responden a curvas de aforo y ubicaciones distintas que requieren actualización conjunta.'
        ),
    }
