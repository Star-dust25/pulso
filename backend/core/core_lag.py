# core_lag.py
# ============================================================
# EL MOTOR DE ACOPLAMIENTO DE PULSO (v3 — CORREGIDO POR AUTOCORRELACION)
#
# Evalua la cadena de desfases temporales:
#   anomalia SST  ->  llenado de Poechos  ->  respuesta del bosque seco
#   anomalia SST  ->  bosque seco (directo)
#   anomalia SST  ->  paramo andino (control experimental nulo)
#
# ------------------------------------------------------------
# CONTROLES ESTADISTICOS APLICADOS (LOS 4 COMPLETOS)
#
# 1. DESESTACIONALIZACION: resta la climatologia mensual de cada serie
#    para eliminar correlaciones espurias por ciclo anual compartido.
# 2. FILTRO DE COBERTURA ESPACIAL: descarta meses nublados (< 60 % en
#    Poechos, < 15 % en bosque seco, < 5 % en paramo) y meses abiertos.
# 3. CORRECCION DE BONFERRONI: 13 desfases probados por par (0..12 meses)
#    -> umbral estricto alfa = 0.05 / 13 = 0.003846.
# 4. CORRECCION POR AUTOCORRELACION SERIAL (NUEVO EN v3):
#    Las series climaticas mensuales tienen memoria: n=164 meses no son
#    164 observaciones independientes. Implementamos DOS metodos estandar
#    en geofisica sin dependencias externas:
#      (a) Tamaño muestral efectivo N_eff de Bartlett (1935) / Pyper &
#          Peterman (1998) con truncamiento en el primer cruce por cero y
#          distribucion t de Student exacta con (N_eff - 2) grados de
#          libertad -> p_eff.
#      (b) Moving Block Bootstrap (Künsch 1989, bloques de L=6 meses,
#          B=2,000 remuestreos deterministas) -> intervalo de confianza
#          al 95 % [ic95_inf, ic95_sup] robusto a autocorrelacion.
# ============================================================

import math
import os

import numpy as np
import pandas as pd

CARPETA_DATOS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    'data', 'datos',
)
CSV_SST = os.path.join(CARPETA_DATOS, 'serie_sst.csv')
CSV_VEG = os.path.join(CARPETA_DATOS, 'serie_vegetacion.csv')
CSV_RES = os.path.join(CARPETA_DATOS, 'serie_reservorios.csv')

LAG_MAXIMO = 12
MIN_OBSERVACIONES = 24
COBERTURA_MINIMA = 0.60          # fraccion del vaso visible bajo nubes
COBERTURA_MINIMA_MONTES = 0.15   # fraccion minima visible del bosque seco
COBERTURA_MINIMA_ANDES = 0.05    # fraccion minima visible del paramo
ALFA = 0.05
ALFA_BONFERRONI = ALFA / (LAG_MAXIMO + 1)

BLOQUE_BOOTSTRAP = 6             # meses por bloque (~N^(1/3) para N≈165)
N_BOOTSTRAP = 2000
SEMILLA_BOOTSTRAP = 42

RESERVORIO_PRINCIPAL = 'Poechos'


# ------------------------------------------------------------
# Carga y preparacion
# ------------------------------------------------------------

def cargar_series(silencioso=False):
    """Une SST, vegetacion y reservorio en un DataFrame mensual limpio."""
    sst = pd.read_csv(CSV_SST)
    veg = pd.read_csv(CSV_VEG)

    fechas_veg = pd.to_datetime(dict(year=veg.anio, month=veg.mes, day=1))
    mes_abierto = (
        (fechas_veg + pd.DateOffset(months=1)) > pd.Timestamp.today().normalize()
    )
    veg.loc[mes_abierto, ['ndmi_andes', 'msavi_montes']] = np.nan

    if 'cobertura_montes' in veg.columns:
        cob_m = pd.to_numeric(veg['cobertura_montes'], errors='coerce')
        veg.loc[cob_m < COBERTURA_MINIMA_MONTES, 'msavi_montes'] = np.nan
    if 'cobertura_andes' in veg.columns:
        cob_a = pd.to_numeric(veg['cobertura_andes'], errors='coerce')
        veg.loc[cob_a < COBERTURA_MINIMA_ANDES, 'ndmi_andes'] = np.nan

    df = pd.merge(sst, veg, on=['anio', 'mes'], how='outer')

    if os.path.exists(CSV_RES):
        res = pd.read_csv(CSV_RES)
        res = res[res['reservorio'] == RESERVORIO_PRINCIPAL].copy()

        if 'cobertura_valida' in res.columns:
            descartados = int((res['cobertura_valida'] < COBERTURA_MINIMA).sum())
            res.loc[res['cobertura_valida'] < COBERTURA_MINIMA, 'agua_ha'] = np.nan
            if not silencioso:
                print(f'[{RESERVORIO_PRINCIPAL}] {descartados}/{len(res)} meses '
                      f'descartados por cobertura < {COBERTURA_MINIMA:.0%}')
        res = res[['anio', 'mes', 'agua_ha']].rename(
            columns={'agua_ha': 'agua_poechos'}
        )
        df = pd.merge(df, res, on=['anio', 'mes'], how='outer')

    df['fecha'] = pd.to_datetime(dict(year=df.anio, month=df.mes, day=1))
    df = df.sort_values('fecha').set_index('fecha')

    for col in df.columns:
        if col not in ('anio', 'mes'):
            df[col] = pd.to_numeric(df[col], errors='coerce')

    return df


def desestacionalizar(serie):
    """Valor menos la media historica de ese mes del año."""
    climatologia = serie.groupby(serie.index.month).transform('mean')
    return serie - climatologia


def desestacionalizar_por_era(serie, anio_corte_oli=2013):
    """
    Resta la climatologia mensual dentro de cada familia de sensor
    (TM/ETM+ < 2013 vs. OLI/OLI-2 >= 2013) para evitar un escalon
    artificial por diferencia de banda espectral NIR.
    """
    salida = pd.Series(np.nan, index=serie.index, dtype=float)
    for mascara in (serie.index.year < anio_corte_oli,
                    serie.index.year >= anio_corte_oli):
        tramo = serie.loc[mascara]
        if tramo.notna().sum() >= 12:
            clim = tramo.groupby(tramo.index.month).transform('mean')
            salida.loc[mascara] = tramo - clim
    return salida


def preparar(df):
    salida = df.copy()
    salida['anom_ndmi_andes'] = desestacionalizar_por_era(salida['ndmi_andes'])
    salida['anom_msavi_montes'] = desestacionalizar_por_era(salida['msavi_montes'])
    if 'agua_poechos' in salida.columns:
        salida['anom_poechos'] = desestacionalizar(salida['agua_poechos'])
    return salida


# ------------------------------------------------------------
# Distribucion t de Student exacta + N_eff Bartlett + Block Bootstrap
# ------------------------------------------------------------

def _betacf(a, b, x):
    """Fraccion continua de Lentz para la funcion beta incompleta regularizada."""
    max_iter = 200
    eps = 3.0e-14
    fpmin = 1.0e-30
    qab = a + b
    qap = a + 1.0
    qam = a - 1.0
    c = 1.0
    d = 1.0 - qab * x / qap
    if abs(d) < fpmin:
        d = fpmin
    d = 1.0 / d
    h = d
    for m in range(1, max_iter + 1):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        if abs(d) < fpmin:
            d = fpmin
        c = 1.0 + aa / c
        if abs(c) < fpmin:
            c = fpmin
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < eps:
            break
    return h


def _betainc(a, b, x):
    """Funcion beta incompleta regularizada I_x(a, b), exacta en doble precision."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    lbeta = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b)
    bt = math.exp(lbeta + a * math.log(x) + b * math.log(1.0 - x))
    if x < (a + 1.0) / (a + b + 2.0):
        return bt * _betacf(a, b, x) / a
    return 1.0 - bt * _betacf(b, a, 1.0 - x) / b


def _p_student_dos_colas(t_val, df):
    """p-valor exacto de dos colas para t de Student con df > 0 reales."""
    if df <= 0 or not math.isfinite(t_val):
        return float('nan')
    x = df / (df + t_val * t_val)
    return float(max(0.0, min(1.0, _betainc(0.5 * df, 0.5, x))))


def n_efectivo_bartlett(x, y):
    """
    Tamaño muestral efectivo N_eff (Bartlett 1935; Pyper & Peterman 1998)
    sobre una malla mensual regular (con posibles huecos NaN respetando el
    espaciado real del calendario).

    1 / N_eff = 1 / N + (2 / N) * sum_{j=1..J} ((N - j) / N) * r_x(j) * r_y(j)
    truncando la suma en el primer desfase j donde r_x(j) * r_y(j) <= 0.
    """
    par_valido = x.notna() & y.notna()
    n = int(par_valido.sum())
    if n < 6:
        return float(n)

    xv = (x - x[par_valido].mean()).values
    yv = (y - y[par_valido].mean()).values
    vx = np.nanvar(xv)
    vy = np.nanvar(yv)
    if vx <= 0 or vy <= 0:
        return float(n)

    max_j = min(len(xv) // 3, 36)
    suma = 0.0
    for j in range(1, max_j + 1):
        x0, x1 = xv[:-j], xv[j:]
        y0, y1 = yv[:-j], yv[j:]
        mx = np.isfinite(x0) & np.isfinite(x1)
        my = np.isfinite(y0) & np.isfinite(y1)
        if mx.sum() < 6 or my.sum() < 6:
            break
        rx = float(np.mean(x0[mx] * x1[mx]) / vx)
        ry = float(np.mean(y0[my] * y1[my]) / vy)
        prod = rx * ry
        if prod <= 0.0:
            break
        suma += ((n - j) / n) * prod

    n_eff = n / (1.0 + 2.0 * suma)
    return float(max(4.0, min(float(n), n_eff)))


def block_bootstrap_ic95(x_arr, y_arr, bloque=BLOQUE_BOOTSTRAP,
                         n_boot=N_BOOTSTRAP, semilla=SEMILLA_BOOTSTRAP):
    """
    Intervalo de confianza al 95 % para r mediante Moving Block Bootstrap
    (preserva la dependencia serial dentro de bloques contiguos de 'bloque' meses).
    """
    n = len(x_arr)
    if n < max(12, bloque * 2):
        return (None, None)

    b = min(bloque, n // 2)
    n_bloques = math.ceil(n / b)
    max_inicio = n - b
    rng = np.random.default_rng(semilla)
    inicios = rng.integers(0, max_inicio + 1, size=(n_boot, n_bloques))
    offsets = np.arange(b)

    rs = np.empty(n_boot, dtype=float)
    validos = 0
    for i in range(n_boot):
        idx = (inicios[i][:, None] + offsets[None, :]).ravel()[:n]
        xb = x_arr[idx]
        yb = y_arr[idx]
        sx = xb.std()
        sy = yb.std()
        if sx > 0 and sy > 0:
            rs[validos] = float(np.corrcoef(xb, yb)[0, 1])
            validos += 1

    if validos < 100:
        return (None, None)
    q_lo, q_hi = np.quantile(rs[:validos], [0.025, 0.975])
    return (round(float(q_lo), 3), round(float(q_hi), 3))


def _evaluar_par(serie_x, serie_y):
    """
    Calcula r, n, n_eff (Bartlett), p_naive (independencia) y p_eff
    (corregido por autocorrelacion serial con Student-t sobre n_eff - 2 gl).
    """
    alineado = pd.concat([serie_x, serie_y], axis=1, keys=['x', 'y'])
    limpio = alineado.dropna()
    n = len(limpio)
    if n < 4:
        return float('nan'), float('nan'), float('nan'), n, float(n)

    xv = limpio['x'].values
    yv = limpio['y'].values
    r = float(np.corrcoef(xv, yv)[0, 1])
    if not math.isfinite(r):
        return float('nan'), float('nan'), float('nan'), n, float(n)
    if abs(r) >= 1.0:
        return r, 0.0, 0.0, n, float(n)

    # Reindexamos a calendario mensual continuo para medir los lags reales j=1..J
    idx_mensual = pd.date_range(limpio.index.min(), limpio.index.max(), freq='MS')
    malla = alineado.reindex(idx_mensual)
    n_eff = n_efectivo_bartlett(malla['x'], malla['y'])

    t_naive = r * math.sqrt((n - 2) / (1.0 - r * r))
    p_naive = _p_student_dos_colas(t_naive, n - 2)

    gl_eff = max(2.0, n_eff - 2.0)
    t_eff = r * math.sqrt(gl_eff / (1.0 - r * r))
    p_eff = _p_student_dos_colas(t_eff, gl_eff)

    return r, p_naive, p_eff, n, n_eff


def correlacion_cruzada(df, causa, efecto, lag_maximo=LAG_MAXIMO):
    """
    causa(t) vs efecto(t+k), para k = 0..lag_maximo.
    La significancia exige superar Bonferroni (p_eff < 0.003846) DESPUES de
    penalizar los grados de libertad por autocorrelacion serial.
    """
    if causa not in df.columns or efecto not in df.columns:
        return pd.DataFrame()

    filas = []
    for k in range(0, lag_maximo + 1):
        efecto_desp = df[efecto].shift(-k)
        par_limpio = pd.concat([df[causa], efecto_desp], axis=1).dropna()
        if len(par_limpio) < MIN_OBSERVACIONES:
            continue
        r, p_naive, p_eff, n, n_eff = _evaluar_par(df[causa], efecto_desp)
        filas.append({
            'lag': k,
            'r': round(r, 3),
            'n': n,
            'n_eff': round(n_eff, 1),
            'p_naive': round(p_naive, 4),
            'p_eff': round(p_eff, 4),
            'p_naive_exacto': p_naive,
            'p_eff_exacto': p_eff,
            'sig': 'SI' if p_eff < ALFA_BONFERRONI else '-',
        })
    return pd.DataFrame(filas)


def lag_optimo(df, causa, efecto, lag_maximo=LAG_MAXIMO):
    tabla = correlacion_cruzada(df, causa, efecto, lag_maximo)
    if tabla.empty:
        return None

    mejor = tabla.loc[tabla['r'].abs().idxmax()]
    k_opt = int(mejor['lag'])
    par_opt = pd.concat(
        [df[causa], df[efecto].shift(-k_opt)],
        axis=1, keys=['causa', 'efecto'],
    ).dropna()
    ic_inf, ic_sup = block_bootstrap_ic95(
        par_opt['causa'].values, par_opt['efecto'].values
    )

    p_eff = float(mejor['p_eff_exacto'])
    p_naive = float(mejor['p_naive_exacto'])
    return {
        'lag_meses': k_opt,
        'lag_dias_aprox': int(k_opt * 30),
        'r': float(mejor['r']),
        'ic95_bootstrap': [ic_inf, ic_sup],
        'p_valor': p_eff,
        'p_naive': p_naive,
        'n': int(mejor['n']),
        'n_eff': float(mejor['n_eff']),
        'significativo': p_eff < ALFA_BONFERRONI,
        'significativo_sin_autocorr': p_naive < ALFA_BONFERRONI,
        'sentido': 'positivo' if mejor['r'] > 0 else 'negativo',
        'tabla': tabla.drop(columns=['p_naive_exacto', 'p_eff_exacto']),
    }


def acoplamiento_completo(df):
    pares = {
        'CADENA 1: Litoral -> Poechos': ('anom_piura', 'anom_poechos'),
        'CADENA 2: Poechos -> Montes':  ('anom_poechos', 'anom_msavi_montes'),
        'DIRECTO:  Litoral -> Montes':  ('anom_piura', 'anom_msavi_montes'),
        'CONTROL:  Litoral -> Andes':   ('anom_piura', 'anom_ndmi_andes'),
    }
    return {nombre: lag_optimo(df, c, e) for nombre, (c, e) in pares.items()}


def resumen_acoplamiento():
    """Estructura JSON lista para la API y la vista de Validacion Cientifica."""
    datos = preparar(cargar_series(silencioso=True))
    completo = acoplamiento_completo(datos)

    def _serializar(res):
        if res is None:
            return None
        return {
            'lag_meses': res['lag_meses'],
            'r': res['r'],
            'ic95_bootstrap': res['ic95_bootstrap'],
            'n': res['n'],
            'n_eff': res['n_eff'],
            'p_eff': round(res['p_valor'], 6),
            'p_naive': round(res['p_naive'], 6),
            'significativo': bool(res['significativo']),
            'sentido': res['sentido'],
        }

    return {
        'alfa_bonferroni': round(ALFA_BONFERRONI, 4),
        'n_pruebas': LAG_MAXIMO + 1,
        'metodo_autocorrelacion': 'Bartlett / Pyper & Peterman (1998) + Moving Block Bootstrap (bloques de 6 meses, B=2000)',
        'directo_mar_bosque': _serializar(completo.get('DIRECTO:  Litoral -> Montes')),
        'control_mar_andes': _serializar(completo.get('CONTROL:  Litoral -> Andes')),
        'litoral_poechos': _serializar(completo.get('CADENA 1: Litoral -> Poechos')),
        'poechos_bosque': _serializar(completo.get('CADENA 2: Poechos -> Montes')),
    }


if __name__ == '__main__':
    datos = preparar(cargar_series())

    print('\n=== ACOPLAMIENTO MEDIDO (CORREGIDO POR AUTOCORRELACION SERIAL + BONFERRONI) ===')
    print(f'Umbral de significancia (Bonferroni, {LAG_MAXIMO + 1} desfases): '
          f'p_eff < {ALFA_BONFERRONI:.4f}')
    print(f'Autocorrelacion: N_eff (Bartlett / Pyper & Peterman 1998) + '
          f'Moving Block Bootstrap (L={BLOQUE_BOOTSTRAP}m, B={N_BOOTSTRAP})\n')

    for eslabon, res in acoplamiento_completo(datos).items():
        print(f'--- {eslabon}')
        if res is None:
            print('    datos insuficientes.\n')
            continue

        marca = 'SIGNIFICATIVO' if res['significativo'] else 'NO significativo'
        ic = res['ic95_bootstrap']
        ic_txt = f'[{ic[0]:+.3f}, {ic[1]:+.3f}]' if ic[0] is not None else 'S/D'
        print(f'    lag optimo : {res["lag_meses"]} meses (~{res["lag_dias_aprox"]} dias)')
        print(f'    r          : {res["r"]:+.3f} ({res["sentido"]})   IC95% bootstrap {ic_txt}')
        print(f'    muestra    : n = {res["n"]} meses  ->  N_eff = {res["n_eff"]:.1f} indep.')
        print(f'    p_naive    : {res["p_naive"]:.6f}  |  p_eff = {res["p_valor"]:.6f}   [{marca}]')
        print('    correlograma:')
        print(res['tabla'].to_string(index=False))
        print()
