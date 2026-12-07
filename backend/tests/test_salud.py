from django.urls import reverse


def test_salud_responde_ok(client):
    respuesta = client.get(reverse("salud"))

    assert respuesta.status_code == 200
    assert respuesta.json() == {"estado": "ok"}
