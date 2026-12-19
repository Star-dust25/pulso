# alerta_correo.py
# ============================================================
# MOTOR DE NOTIFICACION AUTOMATICA POR TRANSICION DE FASE (RESEND)
#
#   python scripts/alerta_correo.py
#   python scripts/alerta_correo.py --forzar
#
# Evalua el motor real de dos etapas + las 8 subzonas provinciales + el
# ICEN operativo corregido. Para no enviar correos repetidos todas las
# mañanas durante un episodio largo, guarda el ultimo estado notificado
# en data/salidas/estado_notificacion.json y SOLO dispara cuando:
#   1. El sistema escala de nivel (verde -> ambar, ambar -> rojo, verde -> rojo)
#   2. Nuevas provincias de Piura cruzan el umbral de confirmacion (+1.5 σ)
#   3. Se ejecuta manualmente con --forzar
# ============================================================

import argparse
import datetime as dt
import json
import os
import sys

CARPETA_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if CARPETA_BACKEND not in sys.path:
    sys.path.insert(0, CARPETA_BACKEND)

from core.core_alerta import (
    cargar_diario, anomalia_diaria, emitir_episodios, serie_msavi,
    UMBRAL_MSAVI,
)
from core import core_icen
from core.core_subzonas import estado_subzonas
from core import core_suscripciones as subs

RUTA_ESTADO_NOTIF = os.path.join(
    CARPETA_BACKEND, 'data', 'salidas', 'estado_notificacion.json'
)
CSV_SST_MENSUAL = os.path.join(CARPETA_BACKEND, 'data', 'datos', 'serie_sst.csv')
TXT_ICEN_OFICIAL = os.path.join(CARPETA_BACKEND, 'data', 'salidas', 'icen_oficial.txt')

ORDEN_NIVEL = {'verde': 0, 'ambar': 1, 'rojo': 2}


def leer_estado_previo():
    if not os.path.exists(RUTA_ESTADO_NOTIF):
        return {'nivel': 'verde', 'provincias_confirman': []}
    try:
        with open(RUTA_ESTADO_NOTIF, encoding='utf-8') as f:
            return json.load(f)
    except Exception:
        return {'nivel': 'verde', 'provincias_confirman': []}


def guardar_estado(estado):
    os.makedirs(os.path.dirname(RUTA_ESTADO_NOTIF), exist_ok=True)
    with open(RUTA_ESTADO_NOTIF, 'w', encoding='utf-8') as f:
        json.dump(estado, f, indent=2, ensure_ascii=False)


def diagnosticar():
    df, _ = emitir_episodios(anomalia_diaria(cargar_diario()))
    veg = serie_msavi()
    sub = estado_subzonas()

    ultimo = df.dropna(subset=['precursor']).iloc[-1]
    zs = veg['z_msavi'].dropna()
    z_act = float(zs.iloc[-1])
    mes_z = zs.index[-1]
    cob_z = veg.loc[mes_z, 'cobertura_montes']

    e1 = bool(ultimo['etapa1'])
    e2 = bool(z_act >= UMBRAL_MSAVI)
    nivel = 'rojo' if (e1 and e2) else ('ambar' if e1 else 'verde')

    icen_info = None
    if os.path.exists(CSV_SST_MENSUAL):
        recon = core_icen.construir_icen(CSV_SST_MENSUAL)
        oficial = core_icen.leer_oficial(TXT_ICEN_OFICIAL)
        sesgo = core_icen.estimar_sesgo(recon, oficial)
        icen_info = core_icen.estado_actual(recon, oficial, sesgo)

    provs_conf = [it['nombre'] for it in sub.get('items', [])
                  if it['nivel'] == 'confirma']
    provs_vig = [it['nombre'] for it in sub.get('items', [])
                 if it['nivel'] == 'vigilancia']

    return {
        'nivel': nivel,
        'etapa1_activa': e1,
        'etapa2_activa': e2,
        'precursor': round(float(ultimo['precursor']), 2),
        'fecha_precursor': ultimo.name.strftime('%d-%b-%Y'),
        'z_msavi': round(z_act, 2),
        'fecha_msavi': mes_z.strftime('%b-%Y'),
        'cobertura_msavi': None if cob_z != cob_z else round(float(cob_z), 3),
        'provincias_confirman': provs_conf,
        'provincias_vigilancia': provs_vig,
        'icen': icen_info,
    }


def construir_boletin(diag, email_destinatario):
    es_rojo = diag['nivel'] == 'rojo'
    color = '#dc2626' if es_rojo else '#d97706'
    etiqueta = (
        'ALERTA ROJA · MAR Y TERRITORIO COINCIDEN'
        if es_rojo
        else 'VIGILANCIA ACTIVA · PRECURSOR OCEÁNICO ACTIVO'
    )
    asunto = (
        f"🚨 Alerta Roja PULSO: Confirmación territorial en Piura ({diag['z_msavi']:+.2f} σ)"
        if es_rojo
        else f"⚠️ Vigilancia PULSO: Precursor oceánico activo ({diag['precursor']:+.2f} °C)"
    )

    provs_html = ''
    if diag['provincias_confirman']:
        lista = ', '.join(diag['provincias_confirman'])
        provs_html += (
            f'<p style="margin:6px 0;font-size:13px;color:#0f172a;">'
            f'<strong>Provincias con confirmación (≥ +1.5 σ):</strong> {lista}</p>'
        )
    if diag['provincias_vigilancia']:
        lista_v = ', '.join(diag['provincias_vigilancia'])
        provs_html += (
            f'<p style="margin:6px 0;font-size:13px;color:#475569;">'
            f'<strong>En vigilancia (+0.75 a +1.5 σ):</strong> {lista_v}</p>'
        )

    icen_html = ''
    ic = diag.get('icen')
    if ic:
        icen_html = (
            f'<p style="margin:6px 0;font-size:13px;color:#334155;">'
            f'<strong>ICEN Operativo PULSO ({ic["mes"]}):</strong> '
            f'{ic["icen_corregido"]:+.2f} °C · {ic["etiqueta"]}</p>'
        )

    url_baja = subs.enlace_baja(email_destinatario)
    pie_baja = (
        f'<p style="font-size:11px;color:#94a3b8;margin-top:22px;">'
        f'<a href="{url_baja}" style="color:#64748b;">Cancelar suscripción</a></p>'
        if url_baja else ''
    )

    cob_txt = (
        f" · {round(diag['cobertura_msavi'] * 100)}% área útil"
        if diag['cobertura_msavi'] is not None else ''
    )
    html = (
        '<div style="font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;'
        'max-width:580px;margin:0 auto;padding:24px;color:#1d1d1f;">'
        f'<div style="font-size:11px;font-weight:700;letter-spacing:0.1em;color:{color};margin-bottom:8px;">{etiqueta}</div>'
        '<h2 style="margin:0 0 14px;font-size:22px;letter-spacing:-0.02em;">Reporte Satelital de Alerta Temprana — Piura</h2>'
        '<div style="background:#f5f5f7;border-radius:16px;padding:18px;margin:16px 0;">'
        f'<p style="margin:6px 0;font-size:14px;"><strong>1. Precursor Oceánico (NOAA OISST):</strong> '
        f'{diag["precursor"]:+.2f} °C ({diag["fecha_precursor"]})</p>'
        f'<p style="margin:6px 0;font-size:14px;"><strong>2. Bosque Seco (Landsat 8–9):</strong> '
        f'{diag["z_msavi"]:+.2f} σ ({diag["fecha_msavi"]}{cob_txt})</p>'
        f'{icen_html}'
        f'{provs_html}'
        '</div>'
        '<p style="font-size:12px;color:#64748b;line-height:1.5;">'
        'Generado automáticamente por PULSO a partir de datos abiertos de NOAA, NASA/USGS, GORE Piura, MINAM, IGP e INDECI.'
        '</p>'
        f'{pie_baja}'
        '</div>'
    )
    return asunto, html


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--forzar', action='store_true',
                    help='Envía notificación aunque el estado no haya escalado.')
    args = ap.parse_args()

    diag = diagnosticar()
    previo = leer_estado_previo()

    nivel_actual = diag['nivel']
    nivel_previo = previo.get('nivel', 'verde')
    nuevas_provs = sorted(
        set(diag['provincias_confirman']) - set(previo.get('provincias_confirman', []))
    )

    escalo_nivel = ORDEN_NIVEL[nivel_actual] > ORDEN_NIVEL.get(nivel_previo, 0)
    escalo_territorio = (nivel_actual in ('ambar', 'rojo')) and len(nuevas_provs) > 0
    debe_notificar = args.forzar or (
        nivel_actual in ('ambar', 'rojo') and (escalo_nivel or escalo_territorio)
    )

    print(f"[Alerta] Nivel previo: {nivel_previo} -> actual: {nivel_actual} | "
          f"Nuevas provincias: {nuevas_provs or 'ninguna'}")

    nuevo_registro = {
        'actualizado_en': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),
        'nivel': nivel_actual,
        'precursor': diag['precursor'],
        'fecha_precursor': diag['fecha_precursor'],
        'z_msavi': diag['z_msavi'],
        'fecha_msavi': diag['fecha_msavi'],
        'provincias_confirman': diag['provincias_confirman'],
    }

    if not debe_notificar:
        print('[Alerta] Sin nueva escalada que notificar. Actualizando registro de estado.')
        guardar_estado(nuevo_registro)
        return

    destinatarios = subs.listar_suscriptores_activos()
    if not destinatarios:
        print('[Alerta] Escalada detectada, pero no hay suscriptores activos registrados.')
        guardar_estado(nuevo_registro)
        return

    tiene_clave = subs.tiene_despacho_correo()
    enviados = 0
    for correo in destinatarios:
        asunto, html = construir_boletin(diag, correo)
        if not tiene_clave:
            print(f'[Alerta · Simulación sin credenciales de correo] -> {correo} | {asunto}')
            continue
        ok, info = subs.enviar_correo(correo, asunto, html)
        if ok:
            enviados += 1
            print(f'[Resend] Enviado a {correo}')
        else:
            print(f'[Resend] Falló envío a {correo}: {info}')

    if tiene_clave:
        print(f'[Resend] Total enviados: {enviados}/{len(destinatarios)}')
    guardar_estado(nuevo_registro)


if __name__ == '__main__':
    main()
