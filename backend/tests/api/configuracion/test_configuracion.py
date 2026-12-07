import pytest

RUTA = "/api/ventas/"


@pytest.mark.django_db
def test_vendedor_no_actualiza_configuracion(cliente_vendedor):
    tasa = cliente_vendedor.post(
        f"{RUTA}tasa-dia/",
        {"fecha": "2026-12-03", "valor": "36.500000"},
        format="json",
    )
    descuento = cliente_vendedor.post(
        f"{RUTA}configuracion/",
        {"descuento_maximo_vendedor": "10.00"},
        format="json",
    )

    assert tasa.status_code == 403
    assert descuento.status_code == 403


@pytest.mark.django_db
def test_administrador_actualiza_tasa_y_descuento(cliente_administrador):
    tasa = cliente_administrador.post(
        f"{RUTA}tasa-dia/",
        {"fecha": "2026-12-03", "valor": "36.500000"},
        format="json",
    )
    descuento = cliente_administrador.post(
        f"{RUTA}configuracion/",
        {"descuento_maximo_vendedor": "7.50"},
        format="json",
    )

    assert tasa.status_code == 201, tasa.json()
    assert float(tasa.json()["valor"]) == 36.5
    assert descuento.status_code == 200, descuento.json()
    assert float(descuento.json()["descuento_maximo_vendedor"]) == 7.5


@pytest.mark.django_db
def test_administrador_consulta_historial(cliente_administrador):
    cliente_administrador.post(
        f"{RUTA}tasa-dia/",
        {"fecha": "2026-12-03", "valor": "36.500000"},
        format="json",
    )

    respuesta = cliente_administrador.get(f"{RUTA}tasas/")

    assert respuesta.status_code == 200
    assert respuesta.json()[0]["fecha"] == "2026-12-03"
