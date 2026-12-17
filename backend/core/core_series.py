# core_series.py
# ============================================================
# Motor de series temporales de PULSO
#
# Responsabilidad unica: extraer de Google Earth Engine la serie
# mensual de los tres ecosistemas. NO grafica, NO decide, NO opina.
#
# Correcciones respecto al codigo anterior:
#   1. SST de OISST (diario, desde sep-1981) en lugar de Landsat (16 dias,
#      2013+). Esto habilita el backtest de 1982/1997/2017/2023.
#   2. Landsat COLECCION 2 NIVEL 2 (reflectancia de superficie) en lugar de TOA.
#      Sin esto los indices no son comparables entre fechas.
#   3. Mascara de nubes real con QA_PIXEL (antes: ninguna).
#   4. NDMI (NIR-SWIR) para humedad del paramo, en lugar de NDWI de McFeeters
#      que solo detecta cuerpos de agua abiertos.
#
# ------------------------------------------------------------
# DOS DEFINICIONES DE ANOMALIA CONVIVEN EN EL PROYECTO
#
# Este modulo guarda 'anom_nino12' y 'anom_piura' leyendo la banda 'anom'
# de OISST, que trae la climatologia de referencia de la propia NOAA.
#
# core_icen.py NO usa esa banda: calcula su anomalia desde 'sst_nino12'
# contra la climatologia 1991-2020, que es la que exige el ICEN.
#
# Las dos son correctas para lo suyo, pero NO son el mismo numero:
#   - core_lag.py usa la de OISST. Para correlaciones da igual, porque un
#     desplazamiento constante no altera el coeficiente y ademas se
#     desestacionaliza antes.
#   - core_icen.py usa la propia, porque ahi el valor absoluto SI importa:
#     se compara contra umbrales de categoria.
#
# Si alguien pregunta por que dos modulos dan "la anomalia" distinta, la
# respuesta es esta. No es un error, es una base climatologica distinta.
# ============================================================

import ee

COL_LANDSAT5 = 'LANDSAT/LT05/C02/T1_L2'
COL_LANDSAT7 = 'LANDSAT/LE07/C02/T1_L2'
COL_LANDSAT8 = 'LANDSAT/LC08/C02/T1_L2'
COL_LANDSAT9 = 'LANDSAT/LC09/C02/T1_L2'
COL_OISST = 'NOAA/CDR/OISST/V2_1'

FACTOR_ESCALA_OISST = 0.01          # centesimas de grado -> grados C
FACTOR_ESCALA_SR = 0.0000275        # digital number -> reflectancia
OFFSET_SR = -0.2


# ------------------------------------------------------------
# Preprocesamiento Landsat
# ------------------------------------------------------------

def enmascarar_nubes(imagen):
    """
    Mascara de nubes usando la banda QA_PIXEL de Landsat Coleccion 2.
    Bits: 1 = nube dilatada, 2 = cirro, 3 = nube, 4 = sombra de nube.

    Enmascara PIXELES, no escenas. Una imagen con el 95% de nubes sigue
    formando parte de la coleccion: simplemente aporta muy pocos pixeles
    validos. Ver la nota de serie_vegetacion_anual() sobre 'n_escenas'.
    """
    qa = imagen.select('QA_PIXEL')
    mascara = (
        qa.bitwiseAnd(1 << 1).eq(0)
        .And(qa.bitwiseAnd(1 << 2).eq(0))
        .And(qa.bitwiseAnd(1 << 3).eq(0))
        .And(qa.bitwiseAnd(1 << 4).eq(0))
    )
    return imagen.updateMask(mascara)


def escalar_reflectancia(imagen):
    """Convierte los enteros de Landsat C2 L2 a reflectancia fisica [0,1]."""
    opticas = imagen.select('SR_B.').multiply(FACTOR_ESCALA_SR).add(OFFSET_SR)
    return imagen.addBands(opticas, None, True)


def anadir_indices(imagen):
    """
    NDMI y MSAVI para sensores OLI / OLI-2 (Landsat 8 y 9: 2013+).
    Bandas OLI: Red = SR_B4, NIR = SR_B5, SWIR1 = SR_B6.
    """
    ndmi = imagen.normalizedDifference(['SR_B5', 'SR_B6']).rename('NDMI')

    msavi = imagen.expression(
        '(2 * NIR + 1 - sqrt(pow((2 * NIR + 1), 2) - 8 * (NIR - RED))) / 2',
        {'NIR': imagen.select('SR_B5'), 'RED': imagen.select('SR_B4')}
    ).rename('MSAVI')

    return imagen.addBands([ndmi, msavi])


def anadir_indices_tm(imagen):
    """
    NDMI y MSAVI para sensores TM / ETM+ (Landsat 5 y 7: 1984-2012).
    Bandas TM/ETM+: Red = SR_B3, NIR = SR_B4, SWIR1 = SR_B5.
    """
    ndmi = imagen.normalizedDifference(['SR_B4', 'SR_B5']).rename('NDMI')

    msavi = imagen.expression(
        '(2 * NIR + 1 - sqrt(pow((2 * NIR + 1), 2) - 8 * (NIR - RED))) / 2',
        {'NIR': imagen.select('SR_B4'), 'RED': imagen.select('SR_B3')}
    ).rename('MSAVI')

    return imagen.addBands([ndmi, msavi])


def coleccion_landsat_tm_cruda(fecha_inicio, fecha_fin, region):
    """Constelacion historica Landsat 5 TM + Landsat 7 ETM+ C2 L2 (1985-2012)."""
    c5 = (ee.ImageCollection(COL_LANDSAT5)
          .filterDate(fecha_inicio, fecha_fin)
          .filterBounds(region))
    c7 = (ee.ImageCollection(COL_LANDSAT7)
          .filterDate(fecha_inicio, fecha_fin)
          .filterBounds(region))
    return c5.merge(c7)


def coleccion_landsat_tm_limpia(fecha_inicio, fecha_fin, region):
    """Landsat 5 + 7 C2 L2, sin nubes, escalado, con NDMI y MSAVI listos."""
    return (
        coleccion_landsat_tm_cruda(fecha_inicio, fecha_fin, region)
        .map(enmascarar_nubes)
        .map(escalar_reflectancia)
        .map(anadir_indices_tm)
        .select(['NDMI', 'MSAVI'])
    )


def coleccion_landsat_cruda(fecha_inicio, fecha_fin, region):
    """
    Constelacion Landsat 8 (OLI, 2013+) + Landsat 9 (OLI-2, oct-2021+).

    OLI-2 es un clon radiometrico de OLI en Coleccion 2 Nivel 2 (mismas
    bandas SR_B3..SR_B6, mismo factor 0.0000275 - 0.2 y misma banda
    QA_PIXEL) desfasado 8 dias en orbita, reduciendo la revisita efectiva
    de 16 a 8 dias sin alterar la linea base ni el umbral z(MSAVI).
    """
    c8 = (ee.ImageCollection(COL_LANDSAT8)
          .filterDate(fecha_inicio, fecha_fin)
          .filterBounds(region))
    c9 = (ee.ImageCollection(COL_LANDSAT9)
          .filterDate(fecha_inicio, fecha_fin)
          .filterBounds(region))
    return c8.merge(c9)


def coleccion_landsat_limpia(fecha_inicio, fecha_fin, region):
    """Landsat 8 + 9 C2 L2, sin nubes, escalado, con NDMI y MSAVI listos."""
    return (
        coleccion_landsat_cruda(fecha_inicio, fecha_fin, region)
        .map(enmascarar_nubes)
        .map(escalar_reflectancia)
        .map(anadir_indices)
        .select(['NDMI', 'MSAVI'])
    )


# ------------------------------------------------------------
# Geometrias de ecosistema
# ------------------------------------------------------------

def geometria_ecosistema(ruta_asset, campo, valores, tolerancia=500):
    """
    Devuelve la geometria disuelta de una lista de clases de ECO_REGION.
    Simplifica para que reduceRegion no colapse por exceso de vertices.

    OJO: los nombres de 'valores' deben coincidir EXACTAMENTE con los del
    asset, tildes incluidas. Un nombre mal escrito no lanza error: devuelve
    una geometria vacia y toda la serie sale nula. Por eso construir_series.py
    imprime el area como chequeo de cordura.
    """
    fc = ee.FeatureCollection(ruta_asset).filter(
        ee.Filter.inList(campo, ee.List(valores))
    )
    return fc.geometry().simplify(maxError=tolerancia)


def caja(coords):
    """(oeste, sur, este, norte) -> ee.Geometry.BBox"""
    oeste, sur, este, norte = coords
    return ee.Geometry.BBox(oeste, sur, este, norte)


# ------------------------------------------------------------
# Serie mensual: LITORAL (anomalia de SST)
# ------------------------------------------------------------

def serie_sst_anual(anio, region_nino12, region_local, escala=25000):
    """
    Media mensual de SST y de su ANOMALIA sobre dos regiones:
      - Nino 1+2 (referencia oficial, base del ICEN de ENFEN)
      - caja local frente a Piura (senal costera)

    La columna 'anom' viene de la banda homonima de OISST, con la
    climatologia de la NOAA. NO es la anomalia 1991-2020 que usa
    core_icen.py. Ver la nota del encabezado.

    'n_dias_sst' es el numero de imagenes OISST del mes. Como OISST es
    diario y de cobertura global, aqui SI equivale a dias con dato: es un
    indicador de completitud fiable, y core_icen.py lo usa para descartar
    los meses en curso (DIAS_MINIMOS_MES).

    Devuelve un ee.FeatureCollection de 12 features (uno por mes).
    """
    meses = ee.List.sequence(1, 12)

    def por_mes(m):
        m = ee.Number(m)
        inicio = ee.Date.fromYMD(anio, m, 1)
        fin = inicio.advance(1, 'month')

        col = ee.ImageCollection(COL_OISST).filterDate(inicio, fin)
        n_dias = col.size()

        # Los meses futuros (o sin dato) devuelven una coleccion vacia.
        # mean() sobre coleccion vacia da una imagen SIN BANDAS y multiply()
        # revienta. Devolvemos una imagen enmascarada -> reduceRegion da null.
        vacio = ee.Image.constant([0, 0]).rename(['sst', 'anom']).selfMask()
        img = ee.Image(ee.Algorithms.If(
            n_dias.gt(0),
            col.select(['sst', 'anom']).mean().multiply(FACTOR_ESCALA_OISST),
            vacio,
        ))

        n12 = img.reduceRegion(
            reducer=ee.Reducer.mean(), geometry=region_nino12,
            scale=escala, maxPixels=1e9, bestEffort=True
        )
        loc = img.reduceRegion(
            reducer=ee.Reducer.mean(), geometry=region_local,
            scale=escala, maxPixels=1e9, bestEffort=True
        )

        return ee.Feature(None, {
            'anio': anio,
            'mes': m,
            'sst_nino12': n12.get('sst'),
            'anom_nino12': n12.get('anom'),
            'sst_piura': loc.get('sst'),
            'anom_piura': loc.get('anom'),
            'n_dias_sst': n_dias,
        })

    return ee.FeatureCollection(meses.map(por_mes))


# ------------------------------------------------------------
# Serie mensual: ANDES y MONTES (vegetacion)
# ------------------------------------------------------------

BBOX_ANDES_REGIONAL = (-80.1, -5.75, -79.15, -4.50)
BBOX_PIURA_REGIONAL = (-81.6, -6.5, -79.0, -4.0)


def mascara_ecosistema(ruta_asset, campo, valores):
    """
    Devuelve la mascara raster binaria de una lista de clases de ECO_REGION
    sin invocar fc.geometry() en el servidor (evita el limite de agregaciones
    concurrentes de Earth Engine al combinarse con BBox constantes).
    """
    fc = ee.FeatureCollection(ruta_asset).filter(
        ee.Filter.inList(campo, ee.List(valores))
    )
    return ee.Image.constant(1).clipToCollection(fc).mask()


def serie_vegetacion_anual(anio, geom_andes, geom_montes,
                           escala_andes=60, escala_montes=200,
                           mask_andes=None, mask_montes=None,
                           mes_inicio=1, mes_fin=12):
    """
    Media mensual de NDMI (paramo+bofedal) y MSAVI (bosque seco costero).
    Si un mes no tiene escenas utiles tras la mascara de nubes, devuelve null:
    eso es informacion honesta, no un cero inventado.

    QUE ES 'n_escenas', Y QUE NO ES
    -------------------------------
    Es el numero de escenas Landsat que INTERSECTAN la union de ambas
    geometrias en ese mes. NO es un indicador de calidad del dato, por dos
    razones:

      1. Se cuenta ANTES de que la mascara de nubes elimine pixeles. Una
         escena con 95% de nubes suma 1 igual que una despejada.
      2. Es del area UNIDA (Andes + Montes), no de cada ecosistema por
         separado. Un mes puede tener 6 escenas todas sobre el bosque seco
         y ninguna util sobre el paramo: 'n_escenas' dira 6 para los dos.

    Sirve para saber si el mes esta VACIO (n=0 -> null garantizado), no
    para juzgar si esta bien cubierto. No filtrar por este campo creyendo
    que mide cobertura: no la mide.

    COBERTURA ESPACIAL REAL ('cobertura_montes' y 'cobertura_andes')
    ----------------------------------------------------------------
    Para medir que fraccion del ecosistema fue realmente observada tras
    enmascarar nubes y sombras, promediamos la mascara binaria (0 = nube o
    fuera de barrido, 1 = pixel limpio) sobre la geometria de cada unidad
    en la MISMA llamada a reduceRegion(). Asi un mes en curso con una sola
    escena en un borde (ej. dic-2026: n_escenas=1, cobertura_montes=0.019)
    queda identificado y puede descartarse antes de contaminar el Z-score.
    """
    meses = ee.List.sequence(mes_inicio, mes_fin)
    usar_mascara = (mask_andes is not None) and (mask_montes is not None)
    bbox_reg = ee.Geometry.BBox(*BBOX_PIURA_REGIONAL)
    reg_andes = ee.Geometry.BBox(*BBOX_ANDES_REGIONAL)
    reg_montes = bbox_reg
    region_busqueda = (bbox_reg
                       if usar_mascara
                       else geom_andes.union(geom_montes, 1000))
    usar_tm = int(anio) < 2013

    def por_mes(m):
        m = ee.Number(m)
        inicio = ee.Date.fromYMD(anio, m, 1)
        fin = inicio.advance(1, 'month')

        col = (coleccion_landsat_tm_limpia(inicio, fin, region_busqueda)
               if usar_tm
               else coleccion_landsat_limpia(inicio, fin, region_busqueda))
        n = col.size()

        # Si el mes esta vacio, generamos una imagen totalmente enmascarada
        # para que reduceRegion devuelva null en el indice y 0.0 en cobertura.
        vacio = ee.Image.constant([0, 0]).rename(['NDMI', 'MSAVI']).selfMask()
        img = ee.Image(ee.Algorithms.If(n.gt(0), col.median(), vacio))

        if usar_mascara:
            ndmi_a = img.select('NDMI').updateMask(mask_andes)
            cob_a = (img.select('NDMI').mask().unmask(0)
                     .updateMask(mask_andes).rename('cobertura_andes'))
            v_andes = ndmi_a.addBands(cob_a).reduceRegion(
                reducer=ee.Reducer.mean(), geometry=reg_andes,
                scale=escala_andes, maxPixels=1e10, bestEffort=True, tileScale=4
            )

            msavi_m = img.select('MSAVI').updateMask(mask_montes)
            cob_m = (img.select('MSAVI').mask().unmask(0)
                     .updateMask(mask_montes).rename('cobertura_montes'))
            v_montes = msavi_m.addBands(cob_m).reduceRegion(
                reducer=ee.Reducer.mean(), geometry=reg_montes,
                scale=escala_montes, maxPixels=1e10, bestEffort=True, tileScale=4
            )
        else:
            bandas_andes = img.select('NDMI').addBands(
                img.select('NDMI').mask().rename('cobertura_andes')
            )
            v_andes = bandas_andes.reduceRegion(
                reducer=ee.Reducer.mean(), geometry=geom_andes,
                scale=escala_andes, maxPixels=1e10, bestEffort=True, tileScale=4
            )

            bandas_montes = img.select('MSAVI').addBands(
                img.select('MSAVI').mask().rename('cobertura_montes')
            )
            v_montes = bandas_montes.reduceRegion(
                reducer=ee.Reducer.mean(), geometry=geom_montes,
                scale=escala_montes, maxPixels=1e10, bestEffort=True, tileScale=4
            )

        return ee.Feature(None, {
            'anio': anio,
            'mes': m,
            'ndmi_andes': v_andes.get('NDMI'),
            'msavi_montes': v_montes.get('MSAVI'),
            'n_escenas': n,
            'cobertura_andes': v_andes.get('cobertura_andes'),
            'cobertura_montes': v_montes.get('cobertura_montes'),
        })

    return ee.FeatureCollection(meses.map(por_mes))
