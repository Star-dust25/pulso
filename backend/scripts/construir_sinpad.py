# construir_sinpad.py
# ============================================================
# DESCARGA Y CONSOLIDACION OFICIAL DE EMERGENCIAS SINPAD (INDECI)
#
#   python scripts/construir_sinpad.py
#
# Fuente oficial abierta:
#   Plataforma Nacional de Datos Abiertos (datosabiertos.gob.pe)
#   Dataset: "Emergencias y daños a nivel nacional por departamento - INDECI"
#     - BD_2003-2025_EMERGENCIAS.csv  (2003-01 a 2025-12)
#     - BD_2026_Semestre_I.csv        (2026-01 a 2026-06)
#
# Filtra departamento = PIURA y fenomenos hidrometeorologicos asociados
# a precipitacion / escorrentia (lluvias intensas, inundaciones, huaicos,
# deslizamientos, derrumbes, granizadas, riadas y aluviones), excluyendo
# incendios urbanos/forestales, sismos, vientos y derrames.
#
# NOTA SOBRE FECHAS EN EL CSV DEL PORTAL:
# En 2003-2024 la columna de fecha viene en DD/MM/YYYY, pero en 2025-2026
# cambia a MM/DD/YY. Usar to_datetime(dayfirst=True) descarta la mitad de
# 2025 silenciosamente. Por eso agrupamos usando las columnas explicitas
# 'AÑO' y 'MES' ('ENERO'..'DICIEMBRE'), que son consistentes en todo el
# historico 2003-2026.
# ============================================================

import io
import os
import unicodedata
import urllib.request

import pandas as pd

CARPETA_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_SALIDA = os.path.join(
    CARPETA_BACKEND, 'data', 'datos', 'piura_emergencias_hidro_mensual.csv'
)

URLS_SINPAD = [
    'https://www.datosabiertos.gob.pe/sites/default/files/BD_2003-2025_EMERGENCIAS.csv',
    'https://www.datosabiertos.gob.pe/sites/default/files/BD_2026_Semestre_I.csv',
]

MESES_ES = {
    'ENERO': 1, 'FEBRERO': 2, 'MARZO': 3, 'ABRIL': 4,
    'MAYO': 5, 'JUNIO': 6, 'JULIO': 7, 'AGOSTO': 8,
    'SEPTIEMBRE': 9, 'SETIEMBRE': 9, 'OCTUBRE': 10,
    'NOVIEMBRE': 11, 'DICIEMBRE': 12,
}

# Fenomenos ligados a lluvias/escorrentia (mismo criterio de core_impacto.py).
RAICES_HIDRO = (
    'LLUVIA', 'INUNDAC', 'HUAYCO', 'HUAICO',
    'DESLIZAMIENTO', 'DERRUMBE', 'GRANIZ', 'RIADA', 'ALUVION',
)


def _norm(texto):
    texto = unicodedata.normalize('NFKD', str(texto))
    return texto.encode('ascii', 'ignore').decode('ascii').upper().strip()


def _descargar_csv(url):
    print(f'Descargando {url} ...')
    req = urllib.request.Request(
        url, headers={'User-Agent': 'PULSO-OpenData-Piura/2.0'}
    )
    with urllib.request.urlopen(req, timeout=90) as resp:
        bruto = resp.read()
    return pd.read_csv(
        io.BytesIO(bruto), encoding='latin-1', sep=';', low_memory=False
    )


def _extraer_piura_hidro(df):
    cols = {_norm(c): c for c in df.columns}
    col_dep = cols.get('DPTO.') or cols.get('DEP') or cols.get('DEPARTAMENTO')
    col_anio = cols.get('ANO')
    col_mes = cols.get('MES')
    col_pel = cols.get('PELIGRO')
    col_dam = cols.get('DAMNIFICADOS')
    col_afe = cols.get('AFECTADOS')
    col_viv = cols.get('VIVIENDAS DESTRUIDAS')

    faltan = [n for n, c in [
        ('DPTO/DEP', col_dep), ('AÑO', col_anio), ('MES', col_mes),
        ('PELIGRO', col_pel), ('DAMNIFICADOS', col_dam),
        ('AFECTADOS', col_afe), ('VIVIENDAS DESTRUIDAS', col_viv),
    ] if c is None]
    if faltan:
        raise RuntimeError(f'Columnas no encontradas en SINPAD: {faltan}')

    piu = df[df[col_dep].map(_norm) == 'PIURA'].copy()
    piu['_pel'] = piu[col_pel].map(_norm)
    hidro = piu[piu['_pel'].apply(
        lambda p: any(r in p for r in RAICES_HIDRO)
    )].copy()

    hidro['anio'] = pd.to_numeric(hidro[col_anio], errors='coerce')
    hidro['mes'] = hidro[col_mes].map(lambda m: MESES_ES.get(_norm(m)))
    hidro = hidro.dropna(subset=['anio', 'mes']).copy()
    hidro['ym'] = hidro.apply(
        lambda r: f"{int(r['anio']):04d}-{int(r['mes']):02d}", axis=1
    )

    for destino, origen in [
        ('damni', col_dam), ('afect', col_afe), ('viv_destr', col_viv)
    ]:
        hidro[destino] = pd.to_numeric(hidro[origen], errors='coerce').fillna(0.0)

    return hidro[['ym', 'damni', 'afect', 'viv_destr']]


def main():
    partes = []
    for url in URLS_SINPAD:
        df = _descargar_csv(url)
        partes.append(_extraer_piura_hidro(df))

    unido = pd.concat(partes, ignore_index=True)
    agrupado = unido.groupby('ym', as_index=False).agg(
        n=('ym', 'size'),
        damni=('damni', 'sum'),
        afect=('afect', 'sum'),
        viv_destr=('viv_destr', 'sum'),
    )

    # Calendario mensual continuo desde 2003-01 hasta el ultimo mes publicado
    ym_min, ym_max = agrupado['ym'].min(), agrupado['ym'].max()
    calendario = pd.period_range(ym_min, ym_max, freq='M').strftime('%Y-%m')
    completo = pd.DataFrame({'ym': calendario}).merge(
        agrupado, on='ym', how='left'
    )
    completo['n'] = completo['n'].fillna(0).astype(int)
    for c in ('damni', 'afect', 'viv_destr'):
        completo[c] = completo[c].fillna(0.0).round(1)

    os.makedirs(os.path.dirname(CSV_SALIDA), exist_ok=True)
    completo.to_csv(CSV_SALIDA, index=False)

    print(f'\nGuardado en {CSV_SALIDA}')
    print(f'Rango: {ym_min} a {ym_max} ({len(completo)} meses)')
    print(f'Total emergencias hidro Piura: {int(completo["n"].sum()):,}')
    print(f'Total damnificados           : {int(completo["damni"].sum()):,}')


if __name__ == '__main__':
    main()
