# PULSO

**Plataforma Analítica del Litoral, Montes y Andes**  
Sistema Satelital de Alerta Temprana ante El Niño Costero — Región Piura, Perú

- **Aplicación Web en Producción (Vercel · SvelteKit 5):** [https://pulso-self-tau.vercel.app/](https://pulso-self-tau.vercel.app/)
- **API REST y Servidor de Activos (Render · FastAPI + Docker):** [https://pulso-1.onrender.com](https://pulso-1.onrender.com) · Salud: [`/api/mapas/salud`](https://pulso-1.onrender.com/api/mapas/salud) · [`/api/suscripciones/salud`](https://pulso-1.onrender.com/api/suscripciones/salud)
- **Operación Autónoma:** 2 pipelines ETL diarios en GitHub Actions (`08:00 UTC` series/alertas y `09:00 UTC` mapas satelitales)

---

## Qué es

**PULSO** es un sistema operativo de alerta temprana que acopla el monitoreo
satelital diario del océano costero con la respuesta territorial del bosque seco
de Piura para anticipar el impacto real del Fenómeno El Niño Costero semanas
antes del pico de daños y descartar falsas alarmas puramente oceánicas.

Construido al 100 % sobre **datos abiertos** (44+ años de cobertura oceánica y
42 años de teledetección terrestre a 30 m):

| Fuente oficial / satelital | Cobertura y volumen verificado en `main` | Uso en el sistema |
|---|---|---|
| **NOAA OISST v2.1** (`0.25°` / ~28 km) | **16,421+ registros diarios** (`1982–presente`) y **540 registros mensuales** (Niño 1+2 y mar de Piura) | Etapa 1 (precursor térmico diario) e ICEN operativo |
| **USGS Landsat 5 TM, 7 ETM+, 8 OLI y 9 OLI-2** (`C2 L2`, **30 m**) | **504 registros mensuales** (`1985–2026`, 42 años continuos; revisita de **8 días** con Landsat 8+9) y **336 registros** en 2 reservorios | Etapa 2 (`z(MSAVI)` en bosque seco, `NDMI` en páramo y `MNDWI` en embalses) |
| **GORE Piura / MINAM + FAO GAUL Nivel 2** | **18,673 km²** de bosque seco (5 formaciones), **467 km²** de páramo/bofedal y **1,344 registros provinciales** (`8 provincias × 168 meses`) | Máscaras ecosistémicas oficiales y desagregación subzonal costa–piedemonte |
| **INDECI — Registro Oficial SINPAD** | **282 meses** (`2003-01` a `2026-06`, 23.5 años): **2,472 emergencias**, **208,474 damnificados**, **1,223,304 afectados** y **82,699 viviendas destruidas** | Verdad de terreno objetiva por percentiles empíricos ($P_{95}$ y $P_{99}$) |
| **IGP / ENFEN — Serie Oficial ICEN** | **921 registros mensuales** (`1950-01` a `2026-09`; **536 meses solapados** con OISST) + **Nota Técnica ENFEN 01-2024** | Calibración dinámica de sesgo OISST–ERSSTv5 y validación oficial |

---

## El hallazgo

**El Niño de 2015–16 calentó más el mar que el de 2017. Su peor mes de daño en
Piura fue doce veces menor.**

| Evento | Pico precursor SST | z(MSAVI) bosque seco | Damnificados pico/mes (SINPAD) | Veredicto |
|---|---|---|---|---|
| El Niño 2015–16 | **+2.51 °C** | +1.40 σ | 5,788 (mar-2015) · 3,214 (mar-2016) | Desastre menor |
| Niño costero 2017 | +2.03 °C | **+3.29 σ** | **72,965** (mar-2017) | Catástrofe · 3,468 m³/s |

El índice oficial (ICEN) clasificó 2015–16 como **FUERTE** (2.23, pico de
octubre 2015) y a 2017 como **MODERADO** (1.31, pico de marzo 2017). Gritó más
fuerte el año equivocado.

El contraste es de **magnitud**, no de ocurrencia: en 2015 sí hubo daño. Lo que
ningún indicador puramente oceánico anticipa es la **escala** territorial de ese
daño. **La confirmación en el bosque seco sí.**

---

## Modelo analítico: alerta en dos etapas + desagregación provincial

### ETAPA 1 — Precursor oceánico *(diario, NOAA OISST v2.1)*
Anomalía diaria de TSM en Niño 1+2 respecto a la climatología circular suavizada
(31 días, base 1991–2020), integrada en una **media móvil retrasada de 30 días**
(sin fuga de datos futuros). Activa vigilancia con **15 días consecutivos sobre
+0.4 °C** (parámetro operativo propio de alerta temprana, más sensible que el
+0.5 °C diagnóstico mensual del ICEN) y exige **pico ≥ +2.0 °C** para escalar a
Alerta Roja.

Sola, la Etapa 1 es altamente sensible pero ruidosa: **21.9 % de precisión**
(7 episodios con daño frente a 25 falsas alarmas sobre 32 episodios cerrados).

### ETAPA 2 — Confirmación territorial *(mensual cerrada, Landsat 5–9 a 30 m)*
El vigor vegetal del bosque seco (**MSAVI**, que corrige el brillo del suelo
árido) responde a la anomalía térmica marina con un desfase óptimo de **+1 a +2
meses** a lo largo de **42 años (`1985–2026`)**:
- **Correlación cruzada**: **r = +0.451** en `+2 meses` (`r = +0.441` en `+1 mes`;
  estadísticamente significativa entre `0` y `+5` meses)
- **Rigor frente a autocorrelación serial y comparaciones múltiples**: **n = 405
  meses válidos**, tamaño muestral efectivo **N_eff = 112.6** (**Bartlett /
  Pyper & Peterman 1998**), **p_eff = 1.0 × 10⁻⁶ < 0.0038** (corrección de
  **Bonferroni** para 13 desfases) e **IC 95 % Moving Block Bootstrap (bloques de
  6 meses, B = 2,000) = `[+0.284, +0.586]`**

Para evitar falsos positivos operativos y sesgos entre sensores, `z(MSAVI)`
aplica tres blindajes en `backend/core/core_alerta.py`:
1. **Filtro de cobertura espacial libre de nubes (`cobertura_montes ≥ 15 %`)**:
   calculado sobre la máscara `QA_PIXEL` dentro de `reduceRegion`, descartando
   escenas aisladas de borde o meses cubiertos por nubosidad.
2. **Bloqueo estricto de mes abierto (`mes_cerrado`)**: un mes en curso jamás
   activa confirmación; la emisión se evalúa en el **día 1 del mes siguiente**
   (cero *data leakage*).
3. **Armonización espectral por familia de sensor**: TM/ETM+ (`1985–2012`, NIR
   ancho `0.76–0.90 µm`) y OLI/OLI-2 (`2013–2025`, NIR estrecho `0.85–0.88 µm`)
   se desestacionalizan y estandarizan contra su propia línea base cerrada.

> El mar dice *"viene"*. El bosque seco confirma *"ya aterrizó en el territorio"*.

### Desagregación espacial en las 8 provincias de Piura
Para evitar que las planicies hiperáridas del litoral (Sechura, Paita) diluyan
las lluvias tempranas de cuenca media y piedemonte, PULSO intersecta el bosque
seco con las **8 provincias de Piura** (`Ayabaca`, `Huancabamba`, `Morropón`,
`Sullana`, `Piura`, `Talara`, `Paita` y `Sechura`; `1,344` registros en
`serie_subzonas.csv`), clasificando cada provincia en *Confirmación*
(`≥ +1.5 σ`), *Vigilancia* (`+0.75 a +1.5 σ`) o *Normal*.

### Matriz de confusión (36 episodios en 44 años: 32 evaluables, 1 en curso, 3 excluidos)

| Regla de decisión | Aciertos (TP) | Falsas alarmas (FP) | Perdidos (FN) | Precisión | Detección Desastres Mayores |
|---|---|---|---|---|---|
| Solo Etapa 1 (océano ≥ +0.4 °C, 15 d) | 7 | 25 | 0 | **21.9 %** | 4 / 4 (100 %) |
| **Etapa 1 + Etapa 2** (≥ +2.0 °C y z ≥ +1.5 σ) | **4** | **0** | 3 | **100.0 %** | **4 / 4 (100 %)** |

La Etapa 2 **eliminó las 25 falsas alarmas oceánicas (0 falsos positivos)** y
capturó el **100 % de los Desastres Mayores (`≥ 10,000` damnificados/mes:
`1982–83`, `1997–98`, `2017` y `2023–24`)**, con un *Recall* global de `57.1 %`
(`F1 = 0.73`) al priorizar precisión sobre 3 eventos de daño menor (`2008`,
`2015–16` y `2025`, entre `3,204` y `4,345` damnificados/mes).

---

## Validación científica

### 1. Reconstrucción operativa del ICEN frente al IGP / ENFEN
PULSO reconstruye la media móvil trimestral en Niño 1+2 desde OISST v2.1
(climatología 1991–2020, exigiendo meses cerrados con `≥ 25 días`), estima
dinámicamente el sesgo móvil de los últimos 10 años (`121` meses) para corregir
la deriva frente a ERSSTv5 y clasifica según los intervalos asimétricos de la
**Nota Técnica ENFEN 01-2024**:
- **Correlación histórica**: **r = 0.9732** (`r = 0.973`) sobre **536 meses**
  continuos (`1982–2026`), manteniéndose `> 0.97` en cada subperiodo
- **Validación fuera de muestra (`2023–2026`, `n = 45` meses de prueba tras
  entrenar con `491`)**: reducción del Error Absoluto Medio (EAM) de **−34.4 %**
  (`0.192 °C → 0.126 °C`, incertidumbre `±0.15 °C`) y aumento de exactitud de
  categoría oficial de **75.6 % a 82.2 %**
- **Ventaja operativa**: **+1 a +2 meses de adelanto** respecto al último
  boletín publicado del IGP

### 2. Backtest de anticipación sobre grandes eventos históricos

| Evento histórico (fecha pico desastre) | Etapa 1 (OISST diario) | Etapa 2 (Landsat 5–9, 30 m, sin *data leakage*) |
|---|---|---|
| FEN 1982–83 (`01-may-1983`) | **+244 días** (`30-ago-1982`) | Sin cobertura 30 m — previo a Landsat 5 en Piura (1985) |
| **Mega-Niño 1997–98** (`01-mar-1998`) | **+320 días** (`15-abr-1997`) | **+28 días** (`ene-1998`, cierra `01-feb-1998`, **z = +4.29 σ**, pico `+4.64 σ`) |
| **Niño costero 2017** (`27-mar-2017`) | **+68 días** (`18-ene-2017`) | **+26 días** (`feb-2017`, cierra `01-mar-2017`, **z = +3.21 σ**, pico `+3.29 σ`) |
| Ciclón Yaku / FEN 2023–24 (`15-mar-2023`) | **+12 días** (`03-mar-2023`) | `−47 días` ante Yaku (`abr-2023`, cierra `01-may-2023`, `z = +3.05 σ`, pico `+3.35 σ`) |

Contraste directo en **El Niño Costero 2017** (desborde del río Piura,
`3,468 m³/s`, `27-mar-2017`):

| Criterio | Anticipación respecto al desborde |
|---|---|
| Regla diagnóstica ICEN (3 meses consecutivos) | **−5 días** (llega después del impacto) |
| **PULSO Etapa 1** · precursor oceánico diario | **+68 días** (`18-ene-2017`) |
| **PULSO Etapa 2** · confirmación territorial cerrada | **+26 días** (`01-mar-2017`) |

---

## Relación con ENFEN, limitaciones y controles negativos

### Relación con la autoridad oficial (ENFEN)
PULSO **no compite con el ENFEN ni pretende reemplazarlo**. El ICEN es un índice
de diagnóstico retrospectivo y el propio ENFEN opera desde 2015 un sistema de
alerta independiente. PULSO aporta la **Etapa 2 territorial a 30 m y escala
provincial**, confirmando cuándo la anomalía oceánica ya rompió la aridez y
empezó a saturar las cuencas de Piura (un aviso estratégico-táctico de semanas,
complementario al monitoreo hidrológico horario de caudales del SENAMHI / ANA).

### Limitaciones declaradas
1. **Muestra histórica de Etapa 2 (`6 de 7` eventos con daño)**: Landsat 5–9
   cubre Piura de forma continua desde 1985 (`1997–98`, `2008`, `2015–16`,
   `2017`, `2023–24` y `2025`); solo `1982–83` es previo al sensor en la región.
2. **Intercambio precisión vs. desastres menores**: el 100 % de precisión se
   paga dejando fuera de Alerta Roja 3 episodios de daño menor:

   | Episodio | Pico SST | z(MSAVI) | Damnificados | Por qué no activó Alerta Roja |
   |---|---|---|---|---|
   | Mar-2008 | +0.90 °C | +3.04 σ | 4,345 | Lluvia detectada en tierra, pero océano < +2.0 °C |
   | Abr-2015 | +2.51 °C | +1.40 σ | 3,214 | Respuesta vegetal por debajo del umbral de +1.5 σ |
   | Mar-2025 | +1.29 °C | +0.89 σ | 3,204 | Por debajo de ambos umbrales (+2.0 °C y +1.5 σ) |

3. **Solape aislado sin conjunción marina y daño fuera de ventana**: existen
   pulsos pluviales sin daño registrado con `z(MSAVI)` de hasta `+2.27 σ` pero
   con océano frío/moderado (`< +2.0 °C`); además, en `2015–16` el pico de
   marzo 2015 (`5,788` damnificados) ocurrió un mes antes de activarse la Etapa
   1 (`17-abr-2015`).
4. **Eventos sinópticos rápidos**: el ciclón Yaku (`15-mar-2023`) descargó en
   pocos días; un compuesto mensual confirma el episodio Niño 2023–24 pero no
   anticipa ciclones repentinos.
5. **Calibración sobre registro finito**: los umbrales (`+0.4 °C`, `+2.0 °C`,
   `z = +1.5 σ`) fueron calibrados sobre los 44 años disponibles.

### Hallazgos negativos (controles experimentales)
Ambos contradicen hipótesis iniciales del proyecto y se reportan íntegros:
1. **El páramo andino no responde a la anomalía costera**: `r = +0.084` sobre
   `n = 293` meses (`N_eff = 149.0`, `p_eff = 0.306`, IC 95 % `[-0.060, +0.214]`).
   Este control nulo confirma que la señal del bosque seco no es ruido regional.
2. **El espejo de agua del reservorio de Poechos no sirve como proxy
   hidrológico**: ni `Litoral → Poechos` (`r = −0.208`, `n = 114`, `p_eff =
   0.175`) ni `Poechos → Bosque seco` (`r = −0.323`, `n = 109`, `p_eff = 0.040 >
   0.0038`) son significativos tras Bartlett + Bonferroni; el embalse está
   dominado por operación humana y pierde `32.1 %` (`54/168`) de meses por nubes.

---

## Arquitectura de ingeniería y stack en producción

El sistema evolucionó desde un prototipo monolítico en Streamlit + Folium hacia
una **arquitectura distribuida desacoplada** diseñada para latencia de
milisegundos, operación desatendida y tolerancia a contenedores efímeros:

- **Backend (`backend/`, desplegado en Render con Docker `python:3.11-slim`):**
  FastAPI, Uvicorn, Google Earth Engine API, Pandas, NumPy, Matplotlib (`Agg` a
  160 DPI) y **5 capas `TTLCache`** en memoria (`1,800 s` para la serie diaria
  de 16,421 días; `3,600 s` para `msavi`, `subzonas`, `icen` y `lag`).
- **Pre-cómputo geoespacial (de 10–40 s a milisegundos):** las consultas web no
  bloquean en Earth Engine; consumen CSV auditados y **20 activos PNG** servidos
  por `/static/mapas/*` (**16 mapas satelitales** con KPIs remuestreados a
  `300 m` —reduciendo ~100x los píxeles evaluados sin pérdida a 3 decimales— +
  **4 láminas analíticas**).
- **Frontend (`frontend/`, desplegado en Vercel):** SvelteKit 2.63 + **Svelte 5
  (*Runes*)**, TypeScript 6.0, Vite 8, Tailwind CSS 4.3 (modo claro/oscuro),
  Chart.js 4.5, Driver.js (tours guiados) y **4 vistas**: Resumen (`/`),
  Monitoreo Satelital (`/monitoreo` con 16 mapas: `Actual`, `2023–24`, `2017`,
  `2015–16`, `1997–98` y `1982–83`), Backtest (`/backtest` con 3 láminas
  comparativas) y Validación Científica (`/impacto`).
- **Suscripciones *stateless* y relay criptográfico HTTPS → SMTP:**
  - Persistencia dual en **Resend Contacts API** (inmune a reinicios de Render
    Free) + respaldo **SQLite** local, y baja en un clic firmada con
    **HMAC-SHA256** (`hmac.compare_digest`).
  - Como Render Free bloquea los puertos SMTP salientes (`25/465/587`), el
    backend despacha hacia el endpoint serverless `/relay-correo` en Vercel por
    **HTTPS (`443`)** firmado con **HMAC-SHA256 + sello temporal anti-*replay*
    (`±300 s`, `crypto.timingSafeEqual`)**, desde donde `nodemailer` entrega por
    TLS (`465`) a cualquier correo externo. En GitHub Actions, `alerta_correo.py`
    deduplica estados en `estado_notificacion.json` para notificar solo ante
    escaladas de fase o nuevas provincias confirmadas.
- **CI/CD y Calidad (`GitHub Actions`):**
  - `.github/workflows/datos-diarios.yml` (`08:00 UTC`): ejecuta 9 pasos de
    ingesta GEE, auditoría sin duplicados sobre **2,724 registros mensuales**
    (`verificar_datos.py`), validación de **17 casos de frontera** del ICEN
    (`config_icen.py`), regeneración de láminas, envío de alertas y *auto-commit*.
  - `.github/workflows/mapas-diarios.yml` (`09:00 UTC`): regenera los mapas
    operativos `actual_2026`, reutiliza en caché los 13 mapas históricos
    inmutables y valida integridad antes de publicar.

### Superficie de API (10 endpoints REST en FastAPI + 2 endpoints serverless)

| Servicio | Método y Ruta | Responsabilidad |
|---|---|---|
| FastAPI (Render) | `GET /` | Healthcheck raíz del servicio |
| FastAPI (Render) | `GET /api/alerta/estado` | Estado Etapas 1 y 2, `mes_en_curso`, últimos 420 días SST, 18 meses `z(MSAVI)`, subzonas e ICEN |
| FastAPI (Render) | `GET /api/alerta/subzonas` | Ranking `z(MSAVI)` y cobertura útil de las 8 provincias de Piura |
| FastAPI (Render) | `GET /api/alerta/icen` | ICEN operativo corregido por sesgo móvil (10 años) vs. último boletín IGP |
| FastAPI (Render) | `GET /api/alerta/acoplamiento` | Correlaciones cruzadas en vivo (`N_eff` Bartlett, `p_eff` Bonferroni, IC 95 % Bootstrap) |
| FastAPI (Render) | `GET /api/mapas/indice` | Metadatos, KPIs y URLs verificadas en disco de los 16 mapas satelitales |
| FastAPI (Render) | `GET /api/mapas/salud` | Diagnóstico externo de disponibilidad (`16/16` mapas) |
| FastAPI (Render) | `POST /api/suscripciones` | Alta de suscriptor en Resend Contacts + SQLite y correo HTML de confirmación |
| FastAPI (Render) | `GET /api/suscripciones/baja` | Cancelación de suscripción en un clic verificada por token HMAC-SHA256 |
| FastAPI (Render) | `GET /api/suscripciones/salud` | Estado de canales de correo (`gmail` / `resend`) y conteo de suscriptores activos |
| SvelteKit (Vercel) | `GET /relay-correo` | Diagnóstico de configuración del puente serverless SMTP |
| SvelteKit (Vercel) | `POST /relay-correo` | Despacho SMTP TLS `465` autenticado por firma HMAC-SHA256 anti-*replay* |

---

## Ejecución local y reconstrucción de datos

### 1. Backend (FastAPI)

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

### 2. Frontend (SvelteKit)

```bash
cd frontend
npm install
npm run dev
```

Copia `frontend/.env.example` a `frontend/.env`:

```env
PUBLIC_API_URL=http://127.0.0.1:8000
```

La interfaz funciona **100 % sin conexión a Google Earth Engine**, sirviendo los
CSV ya auditados de `backend/data/datos/` y los PNG de
`backend/data/salidas/mapas/`.

### 3. Reconstruir las series desde cero (requiere cuenta de Earth Engine)

Configura `PYTHONPATH` apuntando a `backend/` y ejecuta en orden (detalle
completo y variables de producción para Render, Vercel y GitHub Actions en
`DESPLIEGUE.md`):

```bash
python backend/scripts/construir_series.py          # SST mensual (1982+) y vegetación Landsat 5-9 (1985+)
python backend/scripts/construir_serie_diaria.py    # SST diaria OISST (16,421+ días)
python backend/scripts/construir_reservorios.py     # Espejo de agua en Poechos y San Lorenzo
python backend/scripts/construir_subzonas.py        # Bosque seco en las 8 provincias de Piura
python backend/scripts/construir_sinpad.py          # Emergencias hidrometeorológicas INDECI (2003-2026)
python backend/scripts/verificar_datos.py           # Auditoría de integridad (2,724 filas, 0 duplicados)
python backend/scripts/backtest_fen.py              # Reconstrucción histórica del ICEN
python backend/scripts/validar_icen.py --refrescar  # Contraste contra serie oficial del IGP
python -c "from core import core_alerta; core_alerta.main()"  # Matriz de confusión y láminas PNG
python backend/scripts/construir_mapas.py           # 16 mapas regionales + indice.json
python backend/scripts/alerta_correo.py             # Evaluación y despacho deduplicado de alertas
```

---

## Fuentes

- **NOAA OISST v2.1** — temperatura superficial del mar diaria desde sep-1981
- **USGS Landsat 5 TM, 7 ETM+, 8 OLI y 9 OLI-2 (Collection 2 Level 2)** —
  reflectancia de superficie a 30 m (`1985–2026`)
- **Gobierno Regional de Piura / MINAM** — *Mapa Regional de Ecosistemas del
  Departamento de Piura* (Ordenanza Regional N° 492-2023/GRP-CR) y *Zonificación
  Ecológica Económica* (Ordenanza Regional N° 261-2013/GRP-CR), cruzado con
  límites provinciales **FAO GAUL Nivel 2**
- **INDECI (SINPAD)** — registro histórico de emergencias hidrometeorológicas en
  Piura (`2003–2026`), vía la Plataforma Nacional de Datos Abiertos
  (`datosabiertos.gob.pe`)
- **IGP / ENFEN** — Índice Costero El Niño (ICEN) oficial y **Nota Técnica ENFEN
  01-2024** (*Definición operacional de los eventos El Niño Costero y La Niña
  Costera en el Perú*, implementada en `backend/config/config_icen.py`)

---

Proyecto desarrollado para la **Datathon Ambiental Universitaria 2026**  
(MINAM · Gobierno Regional de Piura · CIP Piura · Proyecto Bosque Seco).
