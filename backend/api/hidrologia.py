import os
from fastapi import APIRouter
from cachetools import cached, TTLCache

from core.core_hidrologia import resumen_hidrologia, CSV_PECHP, CSV_SENAMHI, JSON_AVISOS_SENAMHI

router = APIRouter()

cache_hidro = TTLCache(maxsize=2, ttl=1800)


def _clave_archivos():
    m1 = os.path.getmtime(CSV_PECHP) if os.path.exists(CSV_PECHP) else 0
    m2 = os.path.getmtime(JSON_AVISOS_SENAMHI) if os.path.exists(JSON_AVISOS_SENAMHI) else 0
    m3 = os.path.getmtime(CSV_SENAMHI) if os.path.exists(CSV_SENAMHI) else 0
    return (m1, m2, m3)


@cached(cache_hidro)
def _cargar_hidrologia(_clave):
    return resumen_hidrologia(dias_ventana=60)


@router.get("/cuenca")
def get_cuenca_piura():
    """
    Etapa 3 de PULSO: seguimiento hidrológico oficial del eje
    Ñácara -> Tambogrande -> Puente Sánchez Cerro (PECHP / GORE Piura)
    y contraste con FEN 2017 y Ciclón Yaku 2023.
    """
    return _cargar_hidrologia(_clave_archivos())
