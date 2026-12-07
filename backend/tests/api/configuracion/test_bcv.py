from decimal import Decimal

import pytest
from django.core.exceptions import ValidationError

from ventas.services import extraer_tasa_usd_bcv


def test_extrae_dolar_bcv_formato_coma():
    valor = extraer_tasa_usd_bcv("USD 934,29540000 Fecha Valor")

    assert valor == Decimal("934.295400")


def test_extrae_dolar_bcv_formato_punto():
    valor = extraer_tasa_usd_bcv("USD 934.29540000")

    assert valor == Decimal("934.295400")


def test_rechaza_respuesta_sin_dolar():
    with pytest.raises(ValidationError):
        extraer_tasa_usd_bcv("Tipo de cambio sin información")
