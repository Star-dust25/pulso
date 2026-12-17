from fastapi import APIRouter
from cachetools import cached, TTLCache
import os
import pandas as pd

from core.core_alerta import (
    cargar_diario, anomalia_diaria, emitir_episodios, serie_msavi,
    UMBRAL_PRECURSOR, UMBRAL_MSAVI, UMBRAL_MAGNITUD,
    COBERTURA_MINIMA_MONTES,
)
from core import core_icen, core_lag
from core.core_subzonas import estado_subzonas

CARPETA_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CSV_SST_MENSUAL = os.path.join(CARPETA_BACKEND, 'data', 'datos', 'serie_sst.csv')
TXT_ICEN_OFICIAL = os.path.join(CARPETA_BACKEND, 'data', 'salidas', 'icen_oficial.txt')

router = APIRouter()

# Cache de 30 min para la serie diaria, 1 h para la vegetacion mensual.
#
# OJO EN DEMOS: si regeneras los CSV con el servidor encendido, la web
# sigue mostrando lo viejo hasta media hora despues, SIN avisar. Reinicia
# uvicorn tras cualquier actualizacion de datos.
cache_alerta = TTLCache(maxsize=1, ttl=1800)
cache_msavi = TTLCache(maxsize=1, ttl=3600)
cache_subzonas = TTLCache(maxsize=1, ttl=3600)
cache_icen = TTLCache(maxsize=1, ttl=3600)
cache_lag = TTLCache(maxsize=1, ttl=3600)

# Ventana del grafico de evolucion, en dias, RELATIVA al ultimo dato.
#
# Antes era la fecha literal '2025-06'. Dos problemas con eso: el grafico
# crece indefinidamente segun pasa el tiempo, y el dia que la serie
# empiece despues de esa fecha el endpoint devuelve una lista vacia sin
# error. Una constante temporal escrita a mano es una bomba de relojeria.
VENTANA_GRAFICO_DIAS = 420

# Ventana del panel mensual de z(MSAVI), en MESES, no en dias: la serie de
# vegetacion es mensual, asi que medirla en dias no tiene sentido y
# desalinearia el corte respecto a los meses ya calculados. 18 meses da
# año y medio de contexto, similar a la ventana que usan los paneles del
# backtest historico (por ejemplo, el de 2015-16 cubre 16 meses).
VENTANA_MSAVI_MESES = 18


@cached(cache_alerta)
def get_alerta_data():
    """
    Serie diaria + episodios, leidos del CSV historico.

    POR QUE 'en_vivo' ES SIEMPRE False
    ----------------------------------
    core_vivo.fusionar() esta escrito y probado, pero NO esta conectado.
    Es una decision, no un olvido: preferimos servir un dato de fecha
    conocida a depender de una llamada externa que puede caerse en mitad
    de una demostracion.

    El CSV lo actualiza scripts/construir_serie_diaria.py, y el campo
    'ultimo_dato' dice hasta cuando llega. Un sistema de alerta que sirve
    datos congelados sin decirlo es peor que uno caido; por eso la fecha
    viaja en la respuesta.

    NOTA: el mensaje anterior decia "Earth Engine no conectado". Era falso:
    Earth Engine funciona —los scripts de descarga lo usan sin problema—.
    Lo que no existe es la fusion en vivo dentro de la API.
    """
    historico = cargar_diario()
    en_vivo = False
    motivo = ("Fusion en vivo no implementada: la API sirve el CSV "
              "historico, actualizado por scripts/construir_serie_diaria.py. "
              "Ver el campo 'ultimo_dato' para saber hasta cuando llega.")

    df = anomalia_diaria(historico)
    df, episodios = emitir_episodios(df)
    return df, episodios, en_vivo, motivo


@cached(cache_msavi)
def get_msavi_data():
    return serie_msavi()


@cached(cache_subzonas)
def get_subzonas_data():
    return estado_subzonas()


@cached(cache_icen)
def get_icen_data():
    if not os.path.exists(CSV_SST_MENSUAL):
        return None
    recon = core_icen.construir_icen(CSV_SST_MENSUAL)
    oficial = core_icen.leer_oficial(TXT_ICEN_OFICIAL)
    sesgo = core_icen.estimar_sesgo(recon, oficial)
    estado = core_icen.estado_actual(recon, oficial, sesgo)
    if estado is None:
        return None
    validacion = core_icen.validar(recon, oficial)
    return {
        **estado,
        "sesgo_ventana": {
            "desde": sesgo.get("desde"),
            "hasta": sesgo.get("hasta"),
            "n": sesgo.get("n"),
        },
        "validacion": (
            {
                "r": round(validacion["r"], 4),
                "n_total": validacion["n_total"],
                "eam_corregido": round(validacion["con_correccion"]["eam"], 3),
                "acierto_categoria": round(
                    validacion["con_correccion"]["acierto_categoria"], 3
                ),
            }
            if validacion else None
        ),
    }


@router.get("/subzonas")
def get_subzonas():
    return get_subzonas_data()


@router.get("/icen")
def get_icen():
    return get_icen_data() or {"disponible": False}


@cached(cache_lag)
def get_acoplamiento_data():
    return core_lag.resumen_acoplamiento()


@router.get("/acoplamiento")
def get_acoplamiento():
    return get_acoplamiento_data()


@router.get("/estado")
def get_estado():
    df, episodios, en_vivo, motivo = get_alerta_data()
    veg = get_msavi_data()

    ultimo = df.dropna(subset=['precursor']).iloc[-1]
    zs = veg['z_msavi'].dropna()
    z_act = zs.iloc[-1]
    mes_z = zs.index[-1]
    cob_z = veg.loc[mes_z, 'cobertura_montes']
    cobertura_msavi = None if pd.isna(cob_z) else round(float(cob_z), 3)

    etapa1_activa = bool(ultimo['etapa1'])
    etapa2_activa = bool(z_act >= UMBRAL_MSAVI)

    # Estado informativo del mes calendario en curso (si existe en el CSV):
    # nunca activa Etapa 2 hasta que el mes cierre y supere cobertura minima,
    # pero explica por que 'fecha_msavi' apunta al ultimo mes cerrado valido.
    mes_en_curso = None
    abiertos = veg[~veg['mes_cerrado'] & (veg['n_escenas'] > 0)]
    if not abiertos.empty:
        f_ab = abiertos.index[-1]
        fila_ab = abiertos.iloc[-1]
        cob_ab = fila_ab['cobertura_montes']
        z_pre = fila_ab['z_msavi_preliminar']
        mes_en_curso = {
            "mes": f_ab.strftime('%b-%Y'),
            "n_escenas": int(fila_ab['n_escenas']),
            "cobertura_montes": None if pd.isna(cob_ab) else round(float(cob_ab), 3),
            "cobertura_minima": float(COBERTURA_MINIMA_MONTES),
            "cobertura_ok": bool(fila_ab['cobertura_ok']),
            "z_preliminar": None if pd.isna(z_pre) else round(float(z_pre), 2),
        }

    # Ventana relativa al ultimo dato disponible, no a una fecha fija.
    inicio = df.index.max() - pd.Timedelta(days=VENTANA_GRAFICO_DIAS)
    # Solo las dos columnas que el grafico usa. Ademas de aligerar el
    # payload, evita que el .where() de abajo toque la columna booleana
    # 'etapa1': mezclar None con bool provoca un upcast a object y pandas
    # lanza un aviso — o un error, segun la version.
    recent = df.loc[inicio:, ['anomalia', 'precursor']].copy()

    # JSON no tiene NaN. Sin esta conversion, FastAPI serializa el literal
    # NaN, que JSON.parse() del navegador rechaza: el fetch falla entero.
    recent = recent.astype(object).where(pd.notnull(recent), None)

    historico_records = [
        {
            "fecha": fecha.strftime('%Y-%m-%d'),
            "anomalia": fila["anomalia"],
            "precursor": fila["precursor"],
        }
        for fecha, fila in recent.iterrows()
    ]

    # --- Serie mensual de z(MSAVI) para el panel "estado actual" ---
    #
    # Reutiliza 'veg' completo (no solo 'zs', que ya viene sin nulos): los
    # meses futuros del año en curso existen en el CSV con valor nulo, y
    # conservarlos deja huecos visibles en vez de que la barra del mes
    # que aun no ocurrio desaparezca sin explicacion.
    inicio_msavi = veg.index.max() - pd.DateOffset(months=VENTANA_MSAVI_MESES)
    veg_reciente = veg.loc[inicio_msavi:, ['z_msavi']].copy()
    veg_reciente = veg_reciente.astype(object).where(
        pd.notnull(veg_reciente), None)

    msavi_mensual = [
        {
            "mes": fecha.strftime('%Y-%m'),
            "z_msavi": fila["z_msavi"],
        }
        for fecha, fila in veg_reciente.iterrows()
    ]

    return {
        "etapa1_activa": etapa1_activa,
        "etapa2_activa": etapa2_activa,
        "precursor": float(ultimo['precursor']),
        "z_msavi": float(z_act),
        "umbral_precursor": float(UMBRAL_PRECURSOR),
        # Umbral de MAGNITUD (no de alerta): el pico minimo de precursor
        # oceanico que hace falta para escalar a Etapa 2, ademas del criterio
        # de persistencia de 15 dias. Es la segunda linea de referencia que
        # ya se dibuja en los paneles ETAPA 1 del backtest historico
        # (core_alerta.graficar); el grafico de evolucion diaria del Resumen
        # solo tenia la primera.
        "umbral_magnitud": float(UMBRAL_MAGNITUD),
        "umbral_msavi": float(UMBRAL_MSAVI),
        "fecha_precursor": ultimo.name.strftime('%d-%b-%Y'),
        # 'fecha_msavi' reporta siempre el ultimo mes CERRADO y con cobertura
        # espacial suficiente (>= 15 % del bosque seco libre de nubes). Los
        # meses en curso o con una sola escena de borde quedan excluidos de la
        # decision operativa y se informan aparte en 'mes_en_curso'.
        "fecha_msavi": mes_z.strftime('%b-%Y'),
        "cobertura_msavi": cobertura_msavi,
        "cobertura_minima_msavi": float(COBERTURA_MINIMA_MONTES),
        "mes_en_curso": mes_en_curso,
        # La frescura del dato es parte del diagnostico, no un detalle
        # tecnico. El frontend debe mostrarla cuando en_vivo es False.
        "en_vivo": en_vivo,
        "motivo": motivo,
        "ultimo_dato": df.index.max().strftime('%Y-%m-%d'),
        "historico": historico_records,
        # Serie mensual de z(MSAVI), para dibujar el mismo tipo de barras
        # que ya usa el panel "Etapa 2" del backtest historico, pero con
        # los meses recientes. 'z_msavi' puede venir null en meses futuros
        # del año en curso o sin escenas utiles: es informacion honesta
        # (mes no observado), no un cero.
        "msavi_mensual": msavi_mensual,
        "subzonas": get_subzonas_data(),
        "icen": get_icen_data(),
    }