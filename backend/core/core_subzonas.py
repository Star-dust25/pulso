# core_subzonas.py
# ============================================================
# DESAGREGACION ESPACIAL DE LA ETAPA 2 POR SUBZONA (PROVINCIA)
#
# El promedio regional de MONTES (~18,745 km2) resume en un solo numero
# territorios con regimenes pluviales distintos: desde el desierto costero
# de Sechura y Paita hasta el bosque seco de piedemonte en Morropon
# (Alto Piura / Chulucanas), Sullana (Chira) y Ayabaca.
#
# Cuando las primeras lluvias del Niño Costero aterrizan en las cuencas
# medias y altas, la llanura litoral aun seca diluye la media regional.
# Este modulo intersecta el poligono oficial de bosque seco (ECO_MONTES)
# con las 8 provincias de Piura (FAO/GAUL/2025/level2) y evalua z(MSAVI)
# contra la climatologia propia (2013-2025) de cada provincia.
# ============================================================

import os

import ee
import numpy as np
import pandas as pd

try:
    from config.config import RUTAS_ASSETS
    from config.config_ecosistemas import (
        CAMPO_ECOSISTEMA, ECO_MONTES, ESCALA_MONTES,
    )
    from core.core_series import (
        coleccion_landsat_cruda, enmascarar_nubes,
        escalar_reflectancia, anadir_indices,
    )
    from core.core_alerta import (
        UMBRAL_MSAVI, COBERTURA_MINIMA_MONTES,
        CLIM_VEG_INICIO, CLIM_VEG_FIN,
    )
except ImportError:
    from config import RUTAS_ASSETS
    from config_ecosistemas import (
        CAMPO_ECOSISTEMA, ECO_MONTES, ESCALA_MONTES,
    )
    from core_series import (
        coleccion_landsat_cruda, enmascarar_nubes,
        escalar_reflectancia, anadir_indices,
    )
    from core_alerta import (
        UMBRAL_MSAVI, COBERTURA_MINIMA_MONTES,
        CLIM_VEG_INICIO, CLIM_VEG_FIN,
    )

CARPETA_DATOS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'data', 'datos',
)
CSV_SUBZONAS = os.path.join(CARPETA_DATOS, 'serie_subzonas.csv')

COL_GAUL_NIVEL2 = 'FAO/GAUL/2025/level2'
BBOX_PIURA = (-81.6, -6.5, -79.0, -4.0)

UMBRAL_VIGILANCIA_SUBZONA = 0.75

# Metadatos hidro-territoriales por clave GAUL2_NAME (sin tildes en GAUL 2025).
META_SUBZONAS = {
    'Morropon': {
        'nombre': 'Morropón',
        'sector': 'Alto Piura · Chulucanas',
        'area_bosque_km2': 2475,
    },
    'Sullana': {
        'nombre': 'Sullana',
        'sector': 'Valle del Chira · Lancones',
        'area_bosque_km2': 4135,
    },
    'Piura': {
        'nombre': 'Piura',
        'sector': 'Medio y Bajo Piura · Tambo Grande',
        'area_bosque_km2': 3619,
    },
    'Ayabaca': {
        'nombre': 'Ayabaca',
        'sector': 'Piedemonte Noroccidental · Suyo',
        'area_bosque_km2': 1670,
    },
    'Huancabamba': {
        'nombre': 'Huancabamba',
        'sector': 'Vertiente Occidental · Canchaque',
        'area_bosque_km2': 719,
    },
    'Talara': {
        'nombre': 'Talara',
        'sector': 'Bosque Seco Litoral Norte',
        'area_bosque_km2': 2006,
    },
    'Paita': {
        'nombre': 'Paita',
        'sector': 'Bajo Chira · Colán',
        'area_bosque_km2': 1074,
    },
    'Sechura': {
        'nombre': 'Sechura',
        'sector': 'Llanura Costera Sur',
        'area_bosque_km2': 2920,
    },
}


def normalizar_clave(provincia):
    """Unifica 'Morropón' (GAUL 2015) y 'Morropon' (GAUL 2025)."""
    if not isinstance(provincia, str):
        return ''
    limpio = provincia.strip().replace('ó', 'o').replace('Ó', 'O')
    return limpio


def serie_subzonas_anual(anio, escala=ESCALA_MONTES):
    """
    Extrae MSAVI medio y cobertura libre de nubes sobre el bosque seco
    de cada una de las 8 provincias de Piura para los 12 meses de 'anio'.

    Usa enmascaramiento raster (clipToCollection) en lugar de interseccion
    vectorial poligono-a-poligono: calcula las 8 provincias en una sola
    pasada de reduceRegions() (~5 s por año en Earth Engine).
    """
    fc_montes = ee.FeatureCollection(RUTAS_ASSETS['ecosistemas_2022']).filter(
        ee.Filter.inList(CAMPO_ECOSISTEMA, ee.List(ECO_MONTES))
    )
    mascara_montes = ee.Image.constant(1).clipToCollection(fc_montes).mask()

    provincias = (
        ee.FeatureCollection(COL_GAUL_NIVEL2)
        .filter(ee.Filter.eq('ISO3_CODE', 'PER'))
        .filter(ee.Filter.eq('GAUL1_NAME', 'Piura'))
        .select(['GAUL2_NAME'])
    )
    region_piura = ee.Geometry.BBox(*BBOX_PIURA)
    meses = ee.List.sequence(1, 12)

    def por_mes(m):
        m = ee.Number(m)
        inicio = ee.Date.fromYMD(anio, m, 1)
        fin = inicio.advance(1, 'month')

        col = (
            coleccion_landsat_cruda(inicio, fin, region_piura)
            .map(enmascarar_nubes)
            .map(escalar_reflectancia)
            .map(anadir_indices)
            .select(['MSAVI'])
        )
        n = col.size()
        vacio = ee.Image.constant(0).rename('MSAVI').selfMask()
        msavi_raw = ee.Image(ee.Algorithms.If(n.gt(0), col.median(), vacio))

        # Solo evaluamos pixeles pertenecientes al bosque seco (ECO_MONTES)
        # dentro de cada provincia.
        msavi_m = msavi_raw.updateMask(mascara_montes).rename('msavi')
        cob_m = (msavi_raw.mask().unmask(0)
                 .updateMask(mascara_montes)
                 .rename('cobertura'))
        ambas = msavi_m.addBands(cob_m)

        reducido = ambas.reduceRegions(
            collection=provincias,
            reducer=ee.Reducer.mean(),
            scale=escala,
            tileScale=4,
        )
        return reducido.map(lambda f: ee.Feature(None, {
            'provincia': f.get('GAUL2_NAME'),
            'anio': anio,
            'mes': m,
            'msavi': f.get('msavi'),
            'cobertura': f.get('cobertura'),
            'n_escenas': n,
        }))

    return ee.FeatureCollection(meses.map(por_mes)).flatten()


def calcular_z_subzonas(ruta=CSV_SUBZONAS, fecha_corte=None):
    """
    Calcula z(MSAVI) por provincia usando su propia climatologia cerrada
    (2013-2025), descartando meses abiertos o con cobertura < 15 %.
    """
    if not os.path.exists(ruta):
        return pd.DataFrame()

    df = pd.read_csv(ruta)
    if df.empty:
        return pd.DataFrame()

    df['clave'] = df['provincia'].map(normalizar_clave)
    df['anio'] = pd.to_numeric(df['anio'], errors='coerce').astype(int)
    df['mes'] = pd.to_numeric(df['mes'], errors='coerce').astype(int)
    df['fecha'] = pd.to_datetime(dict(year=df.anio, month=df.mes, day=1))
    df['msavi'] = pd.to_numeric(df['msavi'], errors='coerce')
    df['cobertura'] = pd.to_numeric(df['cobertura'], errors='coerce').fillna(0.0)
    df['n_escenas'] = pd.to_numeric(df['n_escenas'], errors='coerce').fillna(0).astype(int)

    hoy = (pd.Timestamp(fecha_corte).normalize()
           if fecha_corte is not None
           else pd.Timestamp.today().normalize())
    df['mes_cerrado'] = (df['fecha'] + pd.DateOffset(months=1)) <= hoy
    df['cobertura_ok'] = df['cobertura'] >= COBERTURA_MINIMA_MONTES
    df['msavi_valido'] = df['msavi'].where(df['cobertura_ok'], np.nan)

    df = df.sort_values(['clave', 'fecha']).reset_index(drop=True)

    # Climatologia mensual y desviacion estandar por provincia (2013-2025)
    en_base = (df['anio'] >= CLIM_VEG_INICIO) & (df['anio'] <= CLIM_VEG_FIN)
    base = df[en_base].copy()

    medias = (base.groupby(['clave', 'mes'])['msavi_valido']
              .mean().rename('clim_prov'))
    df = df.merge(medias, on=['clave', 'mes'], how='left')
    df['anomalia'] = df['msavi_valido'] - df['clim_prov']

    stds = (df[en_base].groupby('clave')['anomalia']
            .std().rename('std_prov'))
    df = df.merge(stds, on='clave', how='left')

    z_todos = df['anomalia'] / df['std_prov']
    df['z_msavi'] = z_todos.where(df['mes_cerrado'], np.nan)
    df['z_preliminar'] = z_todos.where(~df['mes_cerrado'], np.nan)
    return df


def estado_subzonas(ruta=CSV_SUBZONAS, fecha_corte=None):
    """
    Resumen operativo de las 8 subzonas del bosque seco para la API y UI.
    Para cada provincia toma su ultimo mes cerrado con cobertura >= 15 %.
    """
    df = calcular_z_subzonas(ruta=ruta, fecha_corte=fecha_corte)
    if df.empty:
        return {
            'disponible': False,
            'umbral_confirmacion': float(UMBRAL_MSAVI),
            'umbral_vigilancia': float(UMBRAL_VIGILANCIA_SUBZONA),
            'cobertura_minima': float(COBERTURA_MINIMA_MONTES),
            'n_confirman': 0,
            'n_vigilancia': 0,
            'n_total': 0,
            'mes_referencia': None,
            'items': [],
        }

    validos = df.dropna(subset=['z_msavi'])
    items = []
    for clave, meta in META_SUBZONAS.items():
        sub = validos[validos['clave'] == clave]
        if sub.empty:
            continue
        ult = sub.sort_values('fecha').iloc[-1]
        z_val = float(ult['z_msavi'])
        if z_val >= UMBRAL_MSAVI:
            nivel = 'confirma'
            etiqueta = 'CONFIRMA'
        elif z_val >= UMBRAL_VIGILANCIA_SUBZONA:
            nivel = 'vigilancia'
            etiqueta = 'VIGILANCIA'
        else:
            nivel = 'normal'
            etiqueta = 'NORMAL'

        items.append({
            'clave': clave,
            'nombre': meta['nombre'],
            'sector': meta['sector'],
            'area_bosque_km2': meta['area_bosque_km2'],
            'z_msavi': round(z_val, 2),
            'msavi': round(float(ult['msavi']), 3),
            'cobertura': round(float(ult['cobertura']), 3),
            'mes': ult['fecha'].strftime('%b-%Y'),
            'nivel': nivel,
            'estado': etiqueta,
        })

    items.sort(key=lambda x: x['z_msavi'], reverse=True)
    n_conf = sum(1 for x in items if x['nivel'] == 'confirma')
    n_vig = sum(1 for x in items if x['nivel'] == 'vigilancia')
    mes_ref = validos['fecha'].max().strftime('%b-%Y') if not validos.empty else None

    return {
        'disponible': len(items) > 0,
        'umbral_confirmacion': float(UMBRAL_MSAVI),
        'umbral_vigilancia': float(UMBRAL_VIGILANCIA_SUBZONA),
        'cobertura_minima': float(COBERTURA_MINIMA_MONTES),
        'n_confirman': n_conf,
        'n_vigilancia': n_vig,
        'n_total': len(items),
        'mes_referencia': mes_ref,
        'items': items,
    }


if __name__ == '__main__':
    res = estado_subzonas()
    print(f"=== SUBZONAS BOSQUE SECO ({res['mes_referencia']}) ===")
    print(f"Confirman: {res['n_confirman']}/{res['n_total']} | "
          f"En vigilancia: {res['n_vigilancia']}/{res['n_total']}\n")
    for it in res['items']:
        print(f"  {it['nombre']:13s} ({it['sector']:33s}) | "
              f"z = {it['z_msavi']:+5.2f} σ | cob = {100*it['cobertura']:4.0f}% | "
              f"{it['mes']} | [{it['estado']}]")
