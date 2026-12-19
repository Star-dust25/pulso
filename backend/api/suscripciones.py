from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from api.alerta import get_estado
from core import core_suscripciones as subs

router = APIRouter()


class SolicitudSuscripcion(BaseModel):
    email: str


def _resumen_rapido():
    try:
        est = get_estado()
        e1 = est.get('etapa1_activa')
        e2 = est.get('etapa2_activa')
        titulo = (
            'Alerta Roja (Mar y Territorio coinciden)'
            if (e1 and e2)
            else 'Vigilancia Activa (Precursor oceánico activo)'
            if e1
            else 'Condiciones Normales'
        )
        prec = est.get('precursor')
        z = est.get('z_msavi')
        return {
            'titulo': titulo,
            'precursor': f'{prec:+.2f} °C' if isinstance(prec, (int, float)) else '—',
            'msavi': f'{z:+.2f} σ ({est.get("fecha_msavi", "")})' if isinstance(z, (int, float)) else '—',
        }
    except Exception:
        return None


@router.post("")
def post_suscripcion(body: SolicitudSuscripcion, request: Request):
    base_url = subs.public_base_url() or str(request.base_url).rstrip('/')
    try:
        return subs.suscribir(
            body.email,
            resumen_estado=_resumen_rapido(),
            base_url=base_url,
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/baja", response_class=HTMLResponse)
def get_baja(email: str = Query(...), token: str = Query(...)):
    try:
        res = subs.desuscribir(email, token)
        html = (
            '<!doctype html><html lang="es"><head><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>Baja confirmada — PULSO</title></head>'
            '<body style="font-family:-apple-system,BlinkMacSystemFont,sans-serif;'
            'background:#f5f5f7;display:flex;align-items:center;justify-content:center;'
            'min-height:100vh;margin:0;padding:16px;">'
            '<div style="background:#fff;border-radius:24px;padding:32px;max-width:440px;'
            'box-shadow:0 10px 30px rgba(0,0,0,0.06);text-align:center;">'
            '<h1 style="font-size:22px;margin:0 0 12px;color:#1d1d1f;">Suscripción cancelada</h1>'
            f'<p style="font-size:14px;color:#475569;line-height:1.6;margin:0;">'
            f'El correo <strong>{res["email"]}</strong> fue retirado de las alertas automáticas de PULSO.'
            '</p></div></body></html>'
        )
        return HTMLResponse(content=html, status_code=200)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/salud")
def salud_suscripciones():
    activos = subs.listar_suscriptores_activos()
    g_user, _ = subs.gmail_credenciales()
    tiene_resend = subs.resend_api_key() is not None
    canal = (
        "gmail"
        if g_user is not None
        else ("resend" if tiene_resend else "ninguno")
    )
    return {
        "resend_configurado": tiene_resend,
        "gmail_configurado": g_user is not None,
        "canal_envio": canal,
        "total_activos": len(activos),
    }
