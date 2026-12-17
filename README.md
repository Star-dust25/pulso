# PULSO

**Plataforma Analítica del Litoral, Montes y Andes**  
Sistema de Alerta Temprana ante El Niño Costero — Región Piura, Perú

---

## Qué es

Un sistema operativo de alerta temprana que acopla el monitoreo satelital diario
del océano costero con la respuesta territorial del bosque seco de Piura para
anticipar el impacto real del Fenómeno El Niño Costero y descartar falsas
alarmas puramente oceánicas.

Construido íntegramente sobre **datos abiertos**:
- **NOAA OISST v2.1** (temperatura superficial del mar diaria, 1981–presente)
- **USGS Landsat Collection 2 Level 2 a 30 m**: constelación armonizada
  **Landsat 5 TM + Landsat 7 ETM+ (1985–2012)** y **Landsat 8 OLI + Landsat 9
  OLI-2 (2013–presente, revisita combinada de 8 días)**
- **Mapa Regional de Ecosistemas del Departamento de Piura** (Gobierno Regional
  de Piura / MINAM, Ordenanza Regional N° 492-2023/GRP-CR)
- **Registro oficial SINPAD del INDECI** (282 meses continuos de emergencias
  hidrometeorológicas en Piura, `2003-01` a `2026-06`, vía la Plataforma
  Nacional de Datos Abiertos) e **ICEN oficial del IGP / ENFEN**

---

## El hallazgo

**El Niño de 2015–16 calentó más el mar que el de 2017. Su impacto en Piura fue
doce veces menor.**

| Evento | Pico precursor SST | z(MSAVI) bosque seco | Damnificados pico/mes | Veredicto SINPAD |
|---|---|---|---|---|
| El Niño 2015–16 | **+2.51 °C** | +1.40 σ | 5,788 (mar-2015) · 3,214 (mar-2016) | Desastre menor |
| Niño costero 2017 | +2.03 °C | **+3.29 σ** | **72,965** (mar-2017) | Catástrofe · 3,468 m³/s |

El índice oficial (ICEN) clasificó 2015–16 como **FUERTE** (pico de 2.23 en
octubre 2015) y a 2017 como **MODERADO** (pico de 1.31 en marzo 2017). Gritó
más fuerte el año equivocado.

El contraste es de **magnitud**, no de ocurrencia: en 2015 sí hubo daño. Lo que
ningún indicador puramente oceánico anticipa es la **escala** territorial de ese
daño. **La confirmación en el bosque seco sí.**

---

## Arquitectura: alerta en dos etapas + desagregación provincial

### ETAPA 1 — Precursor oceánico *(diario, NOAA OISST v2.1)*
Anomalía diaria de TSM en la región Niño 1+2 (1982–presente, >16,300 días)
suavizada en ventana móvil retrasada de 30 días (sin fuga de información
futura), con criterio operativo de persistencia: **15 días consecutivos sobre
+0.4 °C** (y umbral de magnitud **≥ +2.0 °C** para Alerta Roja).

Sola, la Etapa 1 prioriza sensibilidad a costa de precisión: **22 % de
precisión** (7 episodios con daño frente a 25 falsas alarmas sobre 32 episodios
cerrados evaluables).

### ETAPA 2 — Confirmación territorial *(mensual cerrada, Landsat 5–9 a 30 m)*
El vigor vegetal del bosque seco de Piura (~18,673 km², índice **MSAVI** para
minimizar el brillo del suelo árido) responde a la anomalía oceánica con un
desfase óptimo de **+1 a +2 meses** sobre **42 años continuos (`1985–2026`, 504
meses)**:
- **r = +0.451** en `+2 meses` (`r = +0.441` en `+1 mes`; significativo entre
  `0` y `+5` meses)
- **n = 405 meses válidos**, **N_eff = 112.6** observaciones efectivas tras
  penalización por autocorrelación serial (**Bartlett / Pyper & Peterman 1998**)
- **p_eff = 1.0 × 10⁻⁶ < 0.0038** (corrección de **Bonferroni** sobre 13
  desfases) e **IC 95 % Moving Block Bootstrap (L = 6 meses, B = 2,000) =
  `[+0.284, +0.586]`**

Para evitar falsos positivos operativos y sesgos inter-sensor, `z(MSAVI)` aplica
tres salvaguardas estrictas:
1. **Filtro de cobertura espacial real (`cobertura_montes ≥ 15 %`)**: descarta
   compuestos nubosos o bordes parciales de órbita tras aplicar `QA_PIXEL`.
2. **Bloqueo de mes en curso (`mes_cerrado`)**: un mes aún abierto nunca
   dispara confirmación territorial; se reporta solo como diagnóstico
   preliminar.
3. **Estandarización por era espectral**: TM/ETM+ (`1985–2012`, NIR ancho
   `0.76–0.90 µm`) y OLI/OLI-2 (`2013–2025`, NIR estrecho `0.85–0.88 µm`) se
   estandarizan cada uno contra su propia media y desviación estacional fija.

> El mar dice *"viene"*. El bosque seco confirma *"ya aterrizó en el territorio"*.

### Desagregación en las 8 provincias de Piura *(gradiente piedemonte–costa)*
Para evitar que las planicies hiperáridas del litoral diluyan las lluvias
tempranas de la sierra baja y valles altos, PULSO desagrega mensualmente el
bosque seco en las **8 provincias de Piura** (`serie_subzonas.csv`, 1,344
registros `2013–2026`: Ayabaca, Huancabamba, Morropón, Sullana, Piura, Talara,
Paita y Sechura) usando la constelación **Landsat 8 + 9**.

### Matriz de confusión (36 episodios: 32 evaluables, 1 en curso, 3 excluidos)

| Regla de decisión | Aciertos | Falsas alarmas | Perdidos | Precisión |
|---|---|---|---|---|
| Solo Etapa 1 (océano ≥ +0.4 °C, 15 d) | 7 | 25 | 0 | **22 %** |
| Etapa 1 + Etapa 2 (≥ +2.0 °C y z ≥ +1.5 σ) | **4** | **0** | 3 | **100 %** |

La Etapa 2 **rechazó las 25 falsas alarmas oceánicas** y detectó el **100 % de
los Desastres Mayores (4 de 4: `1982–83`, `1997–98`, `2017` y `2023–24`)**, a
cambio de no clasificar como Alerta Roja 3 desastres menores (`2008`, `2015–16`
y `2025`, entre 3,204 y 4,345 damnificados/mes).

---

## Validación científica

### 1. Contra el ICEN oficial del IGP / ENFEN (operativo con corrección de sesgo)
PULSO reconstruye la media móvil trimestral de anomalía en Niño 1+2 desde OISST
v2.1 (climatología 1991–2020) y corrige dinámicamente la deriva OISST–ERSSTv5
sobre una ventana móvil de 10 años (121 meses), clasificándola según la **Nota
Técnica ENFEN 01-2024**:
- **Correlación histórica**: **r = 0.9732** sobre **536 meses** (`1982–2026`)
- **Error absoluto medio corregido**: **0.126 °C** (`±0.15 °C` incertidumbre)
- **Acierto de categoría fuera de muestra**: **82.2 %**
- **Ventaja operativa**: **+1 a +2 meses de adelanto** respecto al último
  boletín publicado del IGP, usando únicamente meses cerrados (≥ 25 días).

### 2. Backtest de anticipación sobre grandes desastres (sin fuga temporal)
La emisión de Etapa 2 se contabiliza estrictamente en el **día 1 del mes
siguiente** al cierre del compuesto satelital que supera `z ≥ +1.5 σ`:

| Evento histórico (fecha pico desastre) | Etapa 1 (OISST diario) | Etapa 2 (Landsat 5–9, 30 m) |
|---|---|---|
| FEN 1982–83 (01-may-1983) | **+244 días** (30-ago-1982) | Sin dato 30 m — previo a Landsat 5 en Piura (1985) |
| **Mega-Niño 1997–98** (01-mar-1998) | **+320 días** (15-abr-1997) | **+28 días** (compuesto ene-1998, cierra 01-feb-1998, **z = +4.29 σ**) |
| **Niño costero 2017** (27-mar-2017) | **+68 días** (18-ene-2017) | **+26 días** (compuesto feb-2017, cierra 01-mar-2017, **z = +3.21 σ**) |
| Ciclón Yaku / FEN 2023–24 (15-mar-2023) | **+12 días** (03-mar-2023) | −47 días respecto a Yaku (abr-2023, cierra 01-may-2023, z = +3.05 σ) |

Contraste directo en **El Niño Costero 2017** (desborde del río Piura, 27 de
marzo de 2017):
- Regla diagnóstica ICEN (3 meses consecutivos): **−5 días** (llega después)
- PULSO Etapa 1 (precursor diario): **+68 días** (18-ene-2017)
- PULSO Etapa 2 (confirmación territorial cerrada): **+26 días** (01-mar-2017)

---

## Limitaciones declaradas

1. **Cobertura de Etapa 2 en 6 de 7 eventos con daño**: Landsat 5–9 cubre Piura
   a 30 m de forma continua desde 1985 (`1997–98`, `2008`, `2015–16`, `2017`,
   `2023–24` y `2025`); solo `1982–83` carece de imágenes Landsat en la región.
2. **Intercambio precisión vs. desastres menores**: para sostener **100 % de
   precisión en Alerta Roja** (0 falsas alarmas) y capturar el **100 % de los
   Desastres Mayores**, el sistema deja fuera 3 episodios de daño menor:

   | Episodio | Pico SST | z(MSAVI) | Damnificados | Motivo de no activación de Alerta Roja |
   |---|---|---|---|---|
   | Mar-2008 | +0.90 °C | +3.04 σ | 4,345 | Lluvia intensa detectada en tierra, pero océano < +2.0 °C |
   | Abr-2015 | +2.51 °C | +1.40 σ | 3,214 | Respuesta vegetal por debajo del umbral de +1.5 σ |
   | Mar-2025 | +1.29 °C | +0.89 σ | 3,204 | Por debajo de ambos umbrales (+2.0 °C y +1.5 σ) |

3. **Solape en episodios menores**: entre los episodios cerrados sin daño
   registrado existen pulsos pluviales con `z(MSAVI)` de hasta `+2.27 σ` pero
   océano frío/moderado (`pico < +2.0 °C`). Es precisamente la **conjunción**
   mar + territorio la que separa los grandes Niños costeros.
4. **Eventos sinópticos rápidos**: el ciclón Yaku (marzo 2023) descargó lluvias
   en pocos días; un compuesto mensual de 8–16 días de revisita óptica no
   anticipa ciclones súbitos, aunque sí confirma el episodio Niño 2023–2024.
5. **Calibración sobre muestra finita**: los umbrales operativos (`+0.4 °C`,
   `+2.0 °C`, `z = +1.5 σ`) se calibraron sobre el registro histórico de 44
   años disponible.

---

## Hallazgos negativos (controles científicos)

Ambos contradicen hipótesis iniciales y validan la especificidad física del
indicador territorial:

1. **El páramo andino no responde a la anomalía térmica costera**: sobre 42 años
   (`n = 293` meses válidos, `N_eff = 149.0`), la correlación máxima es
   **r = +0.084** (`p_eff = 0.306`, IC 95 % `[-0.060, +0.214]`, nula).
2. **El espejo de agua del reservorio de Poechos no sirve como eslabón
   intermedio**: ni `Litoral → Poechos` (`r = −0.209`, `p_eff = 0.155`) ni
   `Poechos → Bosque seco` (`r = −0.312`, `p_eff = 0.039 > 0.0038`) superan la
   corrección de Bartlett + Bonferroni; el embalse responde a reglas de
   operación hidráulica humana y pierde 33 % de meses por nubosidad.

---

## Endpoints principales y alertas por correo

- `GET /api/alerta/estado` — estado integral Etapa 1 + Etapa 2, series para
  gráficos, diagnóstico del mes en curso, subzonas provinciales e ICEN operativo
- `GET /api/alerta/subzonas` — ranking y `z(MSAVI)` de las 8 provincias de Piura
- `GET /api/alerta/icen` — ICEN operativo corregido por sesgo vs. boletín IGP
- `GET /api/alerta/acoplamiento` — métricas en vivo del motor de rezagos
  (`N_eff` de Bartlett, `p_eff` Bonferroni e IC 95 % Block Bootstrap)
- `GET /api/mapas/indice` — índice y metadatos de los 16 mapas satelitales (`Actual`, `2023–24`, `2017`, `2015–16`, `1997–98` y `1982–83`)
- `POST /api/suscripciones/` y `GET /api/suscripciones/baja` — alta de alertas
  ciudadanas compatible con entornos serverless (**Resend Contacts API** +
  respaldo SQLite local) y baja firmada con HMAC

---

## Ejecución local y automatización

### Backend (FastAPI)

```bash
cd backend
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
```

### Frontend (SvelteKit)

```bash
cd frontend
npm install
npm run dev
```

Configura `frontend/.env` a partir de `.env.example`:

```env
PUBLIC_API_URL=http://127.0.0.1:8000
```

La aplicación funciona de inmediato sin conexión a Google Earth Engine leyendo
los CSV auditados de `backend/data/datos/` y los PNG de
`backend/data/salidas/mapas/`.

### Automatización diaria (GitHub Actions + Vercel)

El repositorio opera de forma autónoma mediante dos flujos diarios en GitHub
Actions y despliegue continuo multi-servicio en Vercel (`vercel.json`):
- **`.github/workflows/datos-diarios.yml` (`08:00 UTC` / `03:00 PET`)**:
  actualiza las series de SST, vegetación, reservorios y 8 subzonas
  provinciales en GEE, audita integridad, recalcula el ICEN operativo y las
  figuras de backtest, despacha correos ante nuevas escaladas de alerta
  (`alerta_correo.py`) y publica los cambios en `main`.
- **`.github/workflows/mapas-diarios.yml` (`09:00 UTC` / `04:00 PET`)**:
  regenera los mapas satelitales operativos del día (`indice.json` + PNG,
  conservando en caché los periodos históricos cerrados) y los commitea
  automáticamente.

Consulta `DESPLIEGUE.md` para el orden exacto de reconstrucción manual y las
variables de entorno de producción.

---

## Fuentes

- **NOAA OISST v2.1** — temperatura superficial del mar diaria desde sep-1981
- **USGS Landsat 5 TM, 7 ETM+, 8 OLI y 9 OLI-2 (Collection 2 Level 2)** —
  reflectancia de superficie a 30 m (`1985–2026`)
- **Gobierno Regional de Piura / MINAM** — *Mapa Regional de Ecosistemas del
  Departamento de Piura* (Ordenanza Regional N° 492-2023/GRP-CR) y *Zonificación
  Ecológica Económica* (Ordenanza Regional N° 261-2013/GRP-CR)
- **INDECI (SINPAD)** — emergencias hidrometeorológicas de Piura (`2003–2026`,
  Plataforma Nacional de Datos Abiertos `datosabiertos.gob.pe`)
- **IGP / ENFEN** — serie oficial del Índice Costero El Niño y **Nota Técnica
  ENFEN 01-2024** (`backend/config/config_icen.py`)

---

Proyecto desarrollado para la **Datathon Ambiental Universitaria 2026**  
(MINAM · Gobierno Regional de Piura · CIP Piura · Proyecto Bosque Seco).
