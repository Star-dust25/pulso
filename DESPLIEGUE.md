# DESPLIEGUE — PULSO

Guía operativa para ejecutar PULSO en desarrollo local, reconstruir y auditar
las series satelitales/oficiales desde cero, y mantener el despliegue continuo
en **Vercel** junto con la automatización diaria en **GitHub Actions**.

---

## Arquitectura

Dos servicios acoplados en el mismo repositorio (`vercel.json`):

| Servicio | Directorio | Tecnología | Puerto local | Rutas en producción |
|---|---|---|---|---|
| Backend API + Estáticos | `backend/` | FastAPI (Python 3.11) | `8000` | `/api/*`, `/static/*` |
| Frontend Web | `frontend/` | SvelteKit + Tailwind | `5173` | `/*` |

El frontend consume los CSV y PNG precalculados a través del backend: ninguna
petición HTTP de usuario bloquea esperando cómputo en Google Earth Engine.

---

## PASO 1 — Levantar el backend en local

```powershell
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

Al iniciar debe mostrar la carpeta estática de mapas:

```text
[static] /static/mapas -> ...\data\salidas\mapas  (11 PNG)
```

Verifica los endpoints principales:
- `http://127.0.0.1:8000/api/alerta/estado`
- `http://127.0.0.1:8000/api/alerta/subzonas`
- `http://127.0.0.1:8000/api/alerta/icen`
- `http://127.0.0.1:8000/api/alerta/acoplamiento`

Para exponer el backend en red local durante una demostración:

```powershell
$env:PULSO_HOST="0.0.0.0"
python main.py
```

---

## PASO 2 — Levantar el frontend en local

En otra terminal:

```powershell
cd frontend
npm install
npm run dev
```

Abre `http://localhost:5173`. Si necesitas apuntar a otro backend, copia
`frontend/.env.example` a `frontend/.env` y define:

```env
PUBLIC_API_URL=http://127.0.0.1:8000
```

Para verificar la compilación de producción antes de subir cambios:

```powershell
cd frontend
npm run build
```

---

## Regenerar las series y figuras desde cero

Requiere credenciales de Google Earth Engine (`earthengine authenticate` en
local o `GEE_SERVICE_ACCOUNT` en CI).

### 1. Configurar `PYTHONPATH`

En PowerShell desde la raíz del repositorio:

```powershell
$env:PYTHONPATH="C:\Users\<usuario>\pulso\backend"
```

Comprueba la conexión con Earth Engine:

```powershell
python -c "import ee; ee.Initialize(project='monitor-bosqueseco'); print(ee.Number(1).getInfo())"
```

### 2. Orden exacto de ejecución

Ejecuta en este orden porque los validadores y gráficos dependen de las series
anteriores:

```powershell
# 1. Series satelitales en Google Earth Engine
python backend/scripts/construir_series.py          # serie_sst.csv (1982+) y serie_vegetacion.csv (1985+, Landsat 5-9)
python backend/scripts/construir_serie_diaria.py    # serie_sst_diaria.csv (OISST diario 1981+)
python backend/scripts/construir_reservorios.py     # serie_reservorios.csv (Poechos / San Lorenzo)
python backend/scripts/construir_subzonas.py        # serie_subzonas.csv (8 provincias de Piura, Landsat 8-9)

# 2. Serie oficial de impacto INDECI SINPAD (solo cuando INDECI publique un nuevo corte)
python backend/scripts/construir_sinpad.py          # piura_emergencias_hidro_mensual.csv (2003-2026)

# 3. Auditoría, validación ICEN, backtest de 2 etapas y mapas
python backend/scripts/verificar_datos.py           # auditoría de integridad sin duplicados
python backend/scripts/backtest_fen.py              # icen_reconstruido.csv + figuras 1 y 2
python backend/scripts/validar_icen.py --refrescar  # icen_oficial.txt + figura 3
python -c "from core import core_alerta; core_alerta.main()"   # episodios_evaluados.csv + figuras 5 y 6
python backend/scripts/construir_mapas.py           # 16 mapas regionales (actual + historicos) + indice.json

# 4. Sincronizar figuras servidas por la web y estado de notificaciones
Copy-Item backend\data\salidas\3_validacion_icen.png backend\data\salidas\mapas\ -Force
Copy-Item backend\data\salidas\5_dos_etapas_2015_vs_2017.png backend\data\salidas\mapas\ -Force
python backend/scripts/alerta_correo.py
```

> **Nota sobre caché en memoria:** `backend/api/alerta.py` cachea el precursor
> diario durante 30 minutos y la vegetación/subzonas/ICEN durante 1 hora. Si
> regeneras CSV con `uvicorn` encendido en local, reinicia el proceso para ver
> los nuevos valores de inmediato.

---

## Despliegue en producción (Vercel) y secretos de CI/CD

El archivo `vercel.json` en la raíz despliega conjuntamente `frontend/`
(SvelteKit) y `backend/` (`main:app` en Python Serverless), enrutando `/api/*` y
`/static/*` al backend.

### Variables de entorno recomendadas (Vercel y GitHub Secrets)

| Variable | Dónde se usa | Propósito |
|---|---|---|
| `GEE_SERVICE_ACCOUNT` | GitHub Actions | JSON completo (1 línea) de la cuenta de servicio de Earth Engine |
| `RESEND_API_KEY` | Vercel + GitHub Actions | API Key de Resend para persistir contactos en la nube y enviar alertas |
| `RESEND_AUDIENCE_ID` | Vercel + GitHub Actions | *(Opcional)* ID de audiencia en Resend Contacts (se autodetecta si se omite) |
| `RESEND_FROM` | Vercel + GitHub Actions | Remitente verificado (ej. `PULSO Alertas <alertas@tudominio.pe>`) |
| `PULSO_PUBLIC_URL` | Vercel + GitHub Actions | URL pública del despliegue para enlaces de monitoreo y baja en correos |
| `PULSO_UNSUB_SECRET` | Vercel + GitHub Actions | Secreto HMAC para firmar enlaces de cancelación de suscripción |
| `PUBLIC_API_URL` | Frontend local *(opcional)* | En Vercel puede omitirse o usar ruta relativa `/api`; en local `http://127.0.0.1:8000` |

---

## Automatización diaria (GitHub Actions)

| Flujo | Horario | Qué actualiza automáticamente |
|---|---|---|
| `datos-diarios.yml` | `08:00 UTC` (`03:00 PET`) | `serie_sst.csv`, `serie_vegetacion.csv`, `serie_sst_diaria.csv`, `serie_reservorios.csv`, `serie_subzonas.csv`, `icen_oficial.txt`, figuras `3`, `5`, `7` y `8`, `estado_notificacion.json` y despacho de alertas por correo |
| `mapas-diarios.yml` | `09:00 UTC` (`04:00 PET`) | Mapas satelitales diarios por ecosistema (`actual_2026`) + caché de 13 mapas históricos (`2023–24`, `2017`, `2015–16`, `1997–98`, `1982–83`) y `mapas/indice.json` |

> **Importante:** como `pulso-bot` hace commits diarios sobre `main`, ejecuta
> siempre `git pull --rebase origin main` antes de subir cambios locales. Además,
> recuerda que GitHub pausa los cron workflows tras 60 días sin actividad en el
> repositorio (reactivable con `workflow_dispatch` manual desde la pestaña
> *Actions*).

---

## Plan B sin conexión (presentaciones en vivo)

Todos los resultados auditados residen en disco y pueden inspeccionarse sin red:

| Recurso | Ubicación |
|---|---|
| Hallazgo central 2015–16 vs. 2017 | `backend/data/salidas/5_dos_etapas_2015_vs_2017.png` |
| Estado operativo actual | `backend/data/salidas/6_estado_actual.png` |
| Validación contra ICEN oficial (IGP) | `backend/data/salidas/3_validacion_icen.png` |
| Tabla completa de 36 episodios evaluados | `backend/data/salidas/episodios_evaluados.csv` |
| Mapas regionales pre-renderizados | `backend/data/salidas/mapas/*.png` |

Diagnóstico completo por terminal sin navegador:

```powershell
$env:PYTHONPATH="backend"
python -c "from core import core_alerta; core_alerta.main()"
python backend/core/core_lag.py
```
