# core_suscripciones.py
# ============================================================
# GESTION DE SUSCRIPCIONES Y NOTIFICACIONES POR CORREO (RESEND + SQLITE)
#
# Diseñado para operar en DOS entornos sin romperse:
#   1. PRODUCCION SERVERLESS (Vercel + GitHub Actions): el sistema de
#      archivos del contenedor web es de solo lectura (/var/task). Cuando
#      RESEND_API_KEY esta configurada, los contactos viven de forma
#      persistente en Resend Contacts API (https://api.resend.com/contacts),
#      compartidos directamente con el cron diario de GitHub Actions.
#   2. DESARROLLO LOCAL / DOCKER / VPS: persiste tambien en SQLite
#      (data/datos/suscriptores.db), cayendo automaticamente a /tmp si el
#      disco local es de solo lectura y aun no se configuro RESEND_API_KEY.
# ============================================================

import datetime as dt
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.utils import formataddr
import hashlib
import hmac
import json
import os
import re
import smtplib
import sqlite3
import ssl
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

CARPETA_BACKEND = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CARPETA_DATOS = os.path.join(CARPETA_BACKEND, 'data', 'datos')
DB_PREFERIDA = os.path.join(CARPETA_DATOS, 'suscriptores.db')
DB_TEMPORAL = os.path.join(tempfile.gettempdir(), 'pulso_suscriptores.db')

PATRON_EMAIL = re.compile(
    r'^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,24}$'
)

PLACEHOLDERS_KEY = {'', 're_123456789', 're_xxxxxxxxx'}


def resend_api_key():
    clave = (os.environ.get('RESEND_API_KEY') or '').strip()
    return None if clave in PLACEHOLDERS_KEY else clave


def resend_from():
    return os.environ.get(
        'RESEND_FROM', 'PULSO Alertas <onboarding@resend.dev>'
    ).strip()


def gmail_credenciales():
    """Devuelve (correo_gmail, app_password_sin_espacios) o (None, None).
    Permite despachar correos reales a CUALQUIER destinatario externo sin
    comprar ni configurar un dominio propio en Resend."""
    usuario = normalizar_email(os.environ.get('GMAIL_USER', ''))
    # Google muestra las contraseñas de aplicacion en 4 bloques con espacios
    # ('abcd efgh ijkl mnop'); los eliminamos automaticamente.
    clave = re.sub(r'\s+', '', os.environ.get('GMAIL_APP_PASSWORD') or '')
    if usuario and len(clave) >= 12:
        return usuario, clave
    return None, None


def frontend_relay_url():
    base = (
        os.environ.get('PULSO_FRONTEND_URL')
        or 'https://pulso-self-tau.vercel.app'
    ).strip().rstrip('/')
    return f'{base}/relay-correo' if base else None


def public_base_url():
    return (os.environ.get('PULSO_PUBLIC_URL') or '').strip().rstrip('/')


def normalizar_email(email):
    if not isinstance(email, str):
        return None
    limpio = email.strip().lower()
    if len(limpio) > 254 or not PATRON_EMAIL.match(limpio):
        return None
    return limpio


def _secreto_hmac():
    semilla = (
        os.environ.get('PULSO_SECRET')
        or resend_api_key()
        or 'pulso-piura-alerta-temprana-hmac'
    )
    return semilla.encode('utf-8')


def generar_token_baja(email):
    limpio = (email or '').strip().lower().encode('utf-8')
    return hmac.new(_secreto_hmac(), limpio, hashlib.sha256).hexdigest()[:24]


def verificar_token_baja(email, token):
    if not email or not token:
        return False
    esperado = generar_token_baja(email)
    return hmac.compare_digest(esperado, str(token).strip())


def enlace_baja(email, base_url=None):
    base = (base_url if base_url is not None else public_base_url()).rstrip('/')
    if not base:
        return None
    qs = urllib.parse.urlencode({
        'email': email,
        'token': generar_token_baja(email),
    })
    return f'{base}/api/suscripciones/baja?{qs}'


# ------------------------------------------------------------
# Capa SQLite tolerante a entornos Serverless (solo lectura)
# ------------------------------------------------------------

def _ruta_sqlite():
    for candidata in (DB_PREFERIDA, DB_TEMPORAL):
        try:
            carpeta = os.path.dirname(candidata)
            if carpeta:
                os.makedirs(carpeta, exist_ok=True)
            conn = sqlite3.connect(candidata, timeout=5)
            conn.execute(
                'CREATE TABLE IF NOT EXISTS suscriptores ('
                '  email TEXT PRIMARY KEY,'
                '  activo INTEGER NOT NULL DEFAULT 1,'
                '  creado_en TEXT NOT NULL,'
                '  actualizado_en TEXT NOT NULL'
                ')'
            )
            conn.commit()
            conn.close()
            return candidata
        except OSError:
            continue
        except sqlite3.OperationalError:
            continue
    return None


def _guardar_sqlite(email, activo=True):
    ruta = _ruta_sqlite()
    if not ruta:
        return False
    ahora = dt.datetime.now(dt.timezone.utc).isoformat()
    estado = 1 if activo else 0
    conn = sqlite3.connect(ruta, timeout=5)
    try:
        conn.execute(
            'INSERT INTO suscriptores (email, activo, creado_en, actualizado_en) '
            'VALUES (?, ?, ?, ?) '
            'ON CONFLICT(email) DO UPDATE SET '
            '  activo = excluded.activo, '
            '  actualizado_en = excluded.actualizado_en',
            (email, estado, ahora, ahora),
        )
        conn.commit()
        return True
    finally:
        conn.close()


def listar_sqlite_activos():
    ruta = DB_PREFERIDA if os.path.exists(DB_PREFERIDA) else (
        DB_TEMPORAL if os.path.exists(DB_TEMPORAL) else None
    )
    if not ruta:
        return []
    try:
        conn = sqlite3.connect(ruta, timeout=5)
        filas = conn.execute(
            'SELECT email FROM suscriptores WHERE activo = 1 ORDER BY creado_en'
        ).fetchall()
        conn.close()
        return [f[0] for f in filas if normalizar_email(f[0])]
    except sqlite3.Error:
        return []


# ------------------------------------------------------------
# Capa Resend REST API (Contacts + Emails)
# ------------------------------------------------------------

def _resend_request(metodo, ruta, payload=None):
    clave = resend_api_key()
    if not clave:
        return None, 'RESEND_API_KEY no configurada'

    url = f'https://api.resend.com{ruta}'
    headers = {
        'Authorization': f'Bearer {clave}',
        'Content-Type': 'application/json',
        'User-Agent': 'PULSO-Piura/2.0',
    }
    cuerpo = json.dumps(payload).encode('utf-8') if payload is not None else None
    req = urllib.request.Request(url, data=cuerpo, headers=headers, method=metodo)
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            texto = resp.read().decode('utf-8', errors='replace')
            return (json.loads(texto) if texto else {}), None
    except urllib.error.HTTPError as e:
        detalle = e.read().decode('utf-8', errors='replace')
        return None, f'HTTP {e.code}: {detalle[:200]}'
    except Exception as e:
        return None, str(e)


def _registrar_contacto_resend(email):
    audience_id = (os.environ.get('RESEND_AUDIENCE_ID') or '').strip()
    base_ruta = (f'/audiences/{audience_id}/contacts'
                 if audience_id else '/contacts')

    datos, err = _resend_request(
        'POST', base_ruta, {'email': email, 'unsubscribed': False}
    )
    if err is None:
        return True, None

    # Si el contacto ya existia, lo reactivamos con PATCH por email.
    email_q = urllib.parse.quote(email, safe='')
    _, err_patch = _resend_request(
        'PATCH', f'{base_ruta}/{email_q}', {'unsubscribed': False}
    )
    if err_patch is None:
        return True, None
    return False, err


def _baja_contacto_resend(email):
    audience_id = (os.environ.get('RESEND_AUDIENCE_ID') or '').strip()
    base_ruta = (f'/audiences/{audience_id}/contacts'
                 if audience_id else '/contacts')
    email_q = urllib.parse.quote(email, safe='')
    _, err = _resend_request(
        'PATCH', f'{base_ruta}/{email_q}', {'unsubscribed': True}
    )
    return err is None, err


def listar_contactos_resend():
    audience_id = (os.environ.get('RESEND_AUDIENCE_ID') or '').strip()
    base_ruta = (f'/audiences/{audience_id}/contacts'
                 if audience_id else '/contacts')
    datos, err = _resend_request('GET', base_ruta)
    if err or not isinstance(datos, dict):
        return []
    lista = datos.get('data') or []
    salida = []
    for item in lista:
        if not isinstance(item, dict):
            continue
        if item.get('unsubscribed'):
            continue
        correo = normalizar_email(item.get('email'))
        if correo:
            salida.append(correo)
    return salida


def _enviar_gmail_smtp_directo(usuario, clave_app, destinatario, asunto, html):
    msg = MIMEMultipart('alternative')
    msg['Subject'] = asunto
    msg['From'] = formataddr(('PULSO Alertas', usuario))
    msg['To'] = destinatario
    msg.attach(MIMEText(html, 'html', 'utf-8'))

    contexto = ssl.create_default_context()
    with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=10, context=contexto) as srv:
        srv.login(usuario, clave_app)
        srv.sendmail(usuario, [destinatario], msg.as_string())
    return True, {'canal': 'gmail-smtp-directo'}


def _enviar_gmail_via_relay(usuario, clave_app, destinatario, asunto, html):
    """Render Free bloquea los puertos TCP 25/465/587 salientes. En ese entorno
    enviamos la orden firmada con HMAC por HTTPS (puerto 443) al endpoint
    serverless /relay-correo de Vercel, donde el puerto 465 esta abierto."""
    url = frontend_relay_url()
    secreto = (os.environ.get('RESEND_API_KEY') or os.environ.get('PULSO_SECRET') or '').strip()
    if not url or not secreto:
        return False, 'Falta RESEND_API_KEY o PULSO_FRONTEND_URL para usar el relay HTTPS'

    cuerpo = json.dumps({
        'gmail_user': usuario,
        'gmail_app_password': clave_app,
        'from_name': 'PULSO Alertas',
        'to': destinatario,
        'subject': asunto,
        'html': html,
    }).encode('utf-8')

    ts = str(int(time.time()))
    mensaje_firma = f'{ts}.{cuerpo.decode("utf-8")}'.encode('utf-8')
    firma = hmac.new(secreto.encode('utf-8'), mensaje_firma, hashlib.sha256).hexdigest()

    req = urllib.request.Request(
        url,
        data=cuerpo,
        headers={
            'Content-Type': 'application/json',
            'X-Pulso-Timestamp': ts,
            'X-Pulso-Signature': firma,
            'User-Agent': 'PULSO-Backend/2.0',
        },
        method='POST',
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            datos = json.loads(resp.read().decode('utf-8', errors='replace') or '{}')
            if datos.get('ok'):
                return True, {'canal': 'gmail-relay-https', 'id': datos.get('messageId')}
            return False, datos.get('error', 'Error desconocido en relay')
    except urllib.error.HTTPError as e:
        detalle = e.read().decode('utf-8', errors='replace')
        return False, f'Relay HTTP {e.code}: {detalle[:200]}'
    except Exception as e:
        return False, f'Relay error: {e}'


def tiene_despacho_correo():
    g_user, _ = gmail_credenciales()
    return (g_user is not None) or (resend_api_key() is not None)


def enviar_correo(destinatario, asunto, html):
    """Prioriza Gmail (entrega a cualquier correo externo sin requerir dominio
    propio) y cae a Resend /emails si no se configuro Gmail."""
    g_user, g_pass = gmail_credenciales()
    if g_user and g_pass:
        # En GitHub Actions o PC local el puerto 465 esta abierto -> SMTP directo.
        # En Render Free (variable RENDER presente) el puerto 465 esta bloqueado ->
        # usamos directamente el relay HTTPS 443 en Vercel sin esperar timeout.
        en_render = bool(os.environ.get('RENDER'))
        if not en_render:
            try:
                return _enviar_gmail_smtp_directo(g_user, g_pass, destinatario, asunto, html)
            except Exception as err_smtp:
                ok_rel, info_rel = _enviar_gmail_via_relay(
                    g_user, g_pass, destinatario, asunto, html
                )
                if ok_rel:
                    return True, info_rel
                return False, f'SMTP: {err_smtp} | {info_rel}'
        return _enviar_gmail_via_relay(g_user, g_pass, destinatario, asunto, html)

    datos, err = _resend_request(
        'POST',
        '/emails',
        {
            'from': resend_from(),
            'to': [destinatario],
            'subject': asunto,
            'html': html,
        },
    )
    return (err is None), (datos or err)


# ------------------------------------------------------------
# Operaciones publicas de negocio
# ------------------------------------------------------------

def listar_suscriptores_activos():
    """Union deduplicada de contactos activos en Resend + SQLite local."""
    activos = set(listar_sqlite_activos())
    if resend_api_key():
        activos.update(listar_contactos_resend())
    extra = normalizar_email(os.environ.get('CORREO_DESTINO', ''))
    if extra:
        activos.add(extra)
    return sorted(activos)


def html_confirmacion_suscripcion(email, resumen_estado=None, base_url=None):
    url_baja = enlace_baja(email, base_url=base_url)
    bloque_estado = ''
    if resumen_estado:
        bloque_estado = (
            f'<div style="background:#f5f5f7;border-radius:14px;padding:16px 18px;margin:18px 0;">'
            f'<div style="font-size:11px;text-transform:uppercase;letter-spacing:0.08em;color:#64748b;font-weight:700;">Estado actual del sistema</div>'
            f'<p style="margin:8px 0 4px;font-size:15px;color:#0f172a;"><strong>Diagnóstico:</strong> {resumen_estado.get("titulo", "Monitoreo activo")}</p>'
            f'<p style="margin:4px 0;font-size:13px;color:#334155;">Precursor oceánico: <strong>{resumen_estado.get("precursor", "—")}</strong> · '
            f'Confirmación bosque seco: <strong>{resumen_estado.get("msavi", "—")}</strong></p>'
            f'</div>'
        )
    pie_baja = (
        f'<p style="font-size:12px;color:#94a3b8;margin-top:24px;">'
        f'Si deseas dejar de recibir alertas, puedes '
        f'<a href="{url_baja}" style="color:#64748b;">darte de baja en un clic</a>.</p>'
        if url_baja else ''
    )
    return (
        '<div style="font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif;'
        'max-width:560px;margin:0 auto;padding:24px;color:#1d1d1f;">'
        '<h2 style="margin:0 0 12px;font-size:22px;letter-spacing:-0.02em;">Suscripción activada en PULSO</h2>'
        '<p style="font-size:14px;line-height:1.6;color:#475569;">'
        'Recibirás notificaciones automáticas cuando el sistema satelital de alerta temprana '
        'para la región Piura detecte cambios de fase entre el precursor oceánico (NOAA OISST) '
        'y la confirmación territorial del bosque seco (Landsat 8–9).'
        '</p>'
        f'{bloque_estado}'
        f'{pie_baja}'
        '</div>'
    )


def suscribir(email, resumen_estado=None, base_url=None):
    limpio = normalizar_email(email)
    if not limpio:
        raise ValueError('Ingresa un correo electrónico válido.')

    ok_local = _guardar_sqlite(limpio, activo=True)
    tiene_resend = resend_api_key() is not None
    tiene_correo = tiene_despacho_correo()
    ok_resend = False
    correo_enviado = False

    if tiene_resend:
        ok_resend, _ = _registrar_contacto_resend(limpio)

    if tiene_correo:
        html = html_confirmacion_suscripcion(
            limpio, resumen_estado=resumen_estado, base_url=base_url
        )
        correo_enviado, _ = enviar_correo(
            limpio, 'Suscripción confirmada — Alertas Tempranas PULSO', html
        )

    if not ok_local and not ok_resend:
        raise RuntimeError(
            'No se pudo registrar la suscripción en este momento.'
        )

    modo = 'resend' if ok_resend else 'local'
    mensaje = (
        'Suscripción activada. Te enviamos un correo de confirmación.'
        if correo_enviado
        else 'Correo registrado correctamente en la lista de alertas tempranas.'
    )
    return {
        'ok': True,
        'email': limpio,
        'modo': modo,
        'confirmacion_enviada': correo_enviado,
        'mensaje': mensaje,
    }


def desuscribir(email, token):
    limpio = normalizar_email(email)
    if not limpio or not verificar_token_baja(limpio, token):
        raise ValueError('Enlace de baja inválido o expirado.')

    _guardar_sqlite(limpio, activo=False)
    if resend_api_key():
        _baja_contacto_resend(limpio)

    return {'ok': True, 'email': limpio}
