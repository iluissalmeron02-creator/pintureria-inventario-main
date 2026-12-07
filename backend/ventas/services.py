import html
import os
import re
import ssl
import urllib.error
import urllib.request
from datetime import date
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from catalogo.models import Presentacion
from comun.models import Configuracion
from inventario.models import MovimientoInventario
from inventario.services import saldo_actual
from usuarios.roles import es_administrador, puede_vender
from ventas.models import DetalleVenta, MetodoPago, TasaCambio, Venta

PRECISION_CANTIDAD = Decimal("0.001")
PRECISION_PORCENTAJE = Decimal("0.01")
PRECISION_TASA = Decimal("0.000001")
DESCUENTO_POR_DEFECTO = Decimal("5.00")
BCV_URL = os.environ.get("BCV_URL", "https://www.bcv.org.ve/")
BCV_TIMEOUT_SEGUNDOS = int(os.environ.get("BCV_TIMEOUT_SEGUNDOS", "15"))


def _cuantizar(valor, precision: Decimal, campo: str) -> Decimal:
    try:
        numero = Decimal(str(valor))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({campo: "Debe ser un número."}) from None

    if not numero.is_finite():
        raise ValidationError({campo: "Debe ser un número finito."})

    return numero.quantize(precision, rounding=ROUND_HALF_UP)


def _exigir_administrador(usuario) -> None:
    if not es_administrador(usuario):
        raise PermissionDenied("Solo el Administrador puede realizar esta operación.")


def _exigir_permiso_venta(usuario) -> None:
    if not puede_vender(usuario):
        raise PermissionDenied("El usuario no tiene permiso para registrar ventas.")


def registrar_tasa_cambio(*, fecha, valor, usuario) -> TasaCambio:
    """Registra o corrige la tasa de cambio de una fecha."""
    _exigir_administrador(usuario)

    if not isinstance(fecha, date):
        raise ValidationError({"fecha": "La fecha de la tasa es obligatoria."})

    valor = _cuantizar(valor, PRECISION_TASA, "valor")
    if valor <= 0:
        raise ValidationError({"valor": "La tasa debe ser mayor que cero."})

    with transaction.atomic():
        try:
            tasa = TasaCambio.objects.select_for_update().get(fecha=fecha)
        except TasaCambio.DoesNotExist:
            return TasaCambio.objects.create(
                fecha=fecha,
                valor=valor,
                creado_por=usuario,
                actualizado_por=usuario,
            )

        tasa.valor = valor
        tasa.actualizado_por = usuario
        tasa.save()
        return tasa


def tasa_del_dia(fecha=None) -> TasaCambio:
    """Devuelve la tasa registrada para la fecha indicada o la de hoy."""
    if fecha is None:
        fecha = timezone.localdate()

    if not isinstance(fecha, date):
        raise ValidationError({"fecha": "La fecha de la tasa es inválida."})

    try:
        return TasaCambio.objects.get(fecha=fecha)
    except TasaCambio.DoesNotExist:
        raise ValidationError(
            {"tasa_cambio": "No hay tasa de cambio registrada para la fecha."}
        ) from None


def configuracion_actual() -> Configuracion:
    """Devuelve la configuración guardada o una instancia transitoria por defecto."""
    configuracion = Configuracion.objects.filter(pk=1).first()
    if configuracion is not None:
        return configuracion

    return Configuracion(descuento_maximo_vendedor=DESCUENTO_POR_DEFECTO)


def actualizar_configuracion(*, descuento_maximo_vendedor, usuario) -> Configuracion:
    """Crea o actualiza la fila única de configuración."""
    _exigir_administrador(usuario)

    descuento = _cuantizar(
        descuento_maximo_vendedor,
        PRECISION_PORCENTAJE,
        "descuento_maximo_vendedor",
    )
    if descuento < 0 or descuento > 100:
        raise ValidationError(
            {"descuento_maximo_vendedor": "El descuento debe estar entre 0 y 100."}
        )

    with transaction.atomic():
        try:
            configuracion = Configuracion.objects.select_for_update().get(pk=1)
        except Configuracion.DoesNotExist:
            return Configuracion.objects.create(
                descuento_maximo_vendedor=descuento,
                creado_por=usuario,
                actualizado_por=usuario,
            )

        configuracion.descuento_maximo_vendedor = descuento
        configuracion.actualizado_por = usuario
        configuracion.save()
        return configuracion


def _normalizar_lineas(lineas) -> list[dict]:
    if not isinstance(lineas, (list, tuple)) or not lineas:
        raise ValidationError({"lineas": "La venta debe tener al menos un renglón."})

    normalizadas = []
    ids_presentaciones = set()

    for linea in lineas:
        if not isinstance(linea, dict):
            raise ValidationError({"lineas": "Cada renglón debe ser un diccionario."})

        presentacion = linea.get("presentacion")
        if presentacion is None or getattr(presentacion, "pk", None) is None:
            raise ValidationError({"presentacion": "La presentación debe estar guardada."})

        if presentacion.pk in ids_presentaciones:
            raise ValidationError(
                {"presentacion": "No se puede repetir una presentación en la venta."}
            )

        cantidad = _cuantizar(linea.get("cantidad"), PRECISION_CANTIDAD, "cantidad")
        if cantidad <= 0:
            raise ValidationError({"cantidad": "La cantidad debe ser mayor que cero."})

        ids_presentaciones.add(presentacion.pk)
        normalizadas.append({"presentacion": presentacion, "cantidad": cantidad})

    return normalizadas


def registrar_venta(
    *,
    usuario,
    metodo_pago,
    lineas,
    descuento_porcentaje=0,
) -> Venta:
    """Registra una venta confirmada, descuenta existencias y genera el Kardex."""
    _exigir_permiso_venta(usuario)

    if metodo_pago is None or getattr(metodo_pago, "pk", None) is None:
        raise ValidationError({"metodo_pago": "El método de pago debe estar guardado."})

    if not isinstance(metodo_pago, MetodoPago):
        raise ValidationError({"metodo_pago": "El método de pago no es válido."})

    lineas = _normalizar_lineas(lineas)

    descuento = _cuantizar(
        descuento_porcentaje,
        PRECISION_PORCENTAJE,
        "descuento_porcentaje",
    )
    if descuento < 0 or descuento > 100:
        raise ValidationError({"descuento_porcentaje": "El descuento debe estar entre 0 y 100."})

    if not es_administrador(usuario):
        limite = configuracion_actual().descuento_maximo_vendedor
        if descuento > limite:
            raise ValidationError(
                {"descuento_porcentaje": (f"El descuento supera el máximo permitido ({limite} %).")}
            )

    tasa = tasa_del_dia()

    with transaction.atomic():
        ids_presentaciones = sorted(linea["presentacion"].pk for linea in lineas)
        presentaciones = {
            presentacion.pk: presentacion
            for presentacion in Presentacion.objects.select_for_update()
            .filter(pk__in=ids_presentaciones)
            .order_by("pk")
        }

        if len(presentaciones) != len(ids_presentaciones):
            raise ValidationError(
                {"presentaciones": "No se encontraron todas las presentaciones de la venta."}
            )

        saldos = {}
        for linea in lineas:
            presentacion = presentaciones[linea["presentacion"].pk]
            saldo_anterior = saldo_actual(presentacion)
            if saldo_anterior - linea["cantidad"] < 0:
                raise ValidationError(
                    {
                        "cantidad": (
                            f"No hay existencia suficiente de {presentacion}: "
                            f"disponible {saldo_anterior}."
                        )
                    }
                )
            saldos[presentacion.pk] = saldo_anterior

        venta = Venta.objects.create(
            metodo_pago=metodo_pago,
            tasa_cambio=tasa.valor,
            descuento_porcentaje=descuento,
            creado_por=usuario,
            actualizado_por=usuario,
        )

        detalles = []
        for linea in lineas:
            presentacion = presentaciones[linea["presentacion"].pk]
            detalle = DetalleVenta.objects.create(
                venta=venta,
                presentacion=presentacion,
                cantidad=linea["cantidad"],
                precio_unitario=presentacion.precio_venta,
                creado_por=usuario,
                actualizado_por=usuario,
            )
            detalles.append(detalle)

        for detalle in detalles:
            saldo_anterior = saldos[detalle.presentacion_id]
            MovimientoInventario.objects.create(
                presentacion=detalle.presentacion,
                tipo=MovimientoInventario.Tipo.SALIDA_VENTA,
                cantidad=detalle.cantidad,
                saldo_anterior=saldo_anterior,
                saldo_resultante=saldo_anterior - detalle.cantidad,
                detalle_venta=detalle,
                creado_por=usuario,
            )

    return venta


def anular_venta(*, venta, motivo, usuario) -> Venta:
    """Anula una venta y genera los movimientos inversos de Kardex."""
    _exigir_administrador(usuario)

    if venta is None or getattr(venta, "pk", None) is None:
        raise ValidationError({"venta": "La venta debe estar guardada."})

    if not isinstance(motivo, str) or not motivo.strip():
        raise ValidationError({"motivo": "El motivo de la anulación es obligatorio."})

    with transaction.atomic():
        venta_bloqueada = Venta.objects.select_for_update().get(pk=venta.pk)

        if venta_bloqueada.esta_anulada:
            raise ValidationError({"venta": "La venta ya está anulada."})

        detalles = list(
            DetalleVenta.objects.filter(venta=venta_bloqueada).order_by("presentacion_id")
        )
        if not detalles:
            raise ValidationError({"detalles": "La venta no tiene renglones para anular."})

        ids_presentaciones = [detalle.presentacion_id for detalle in detalles]
        presentaciones = {
            presentacion.pk: presentacion
            for presentacion in Presentacion.objects.select_for_update()
            .filter(pk__in=ids_presentaciones)
            .order_by("pk")
        }

        if len(presentaciones) != len(set(ids_presentaciones)):
            raise ValidationError(
                {"presentaciones": "No se encontraron todas las presentaciones de la venta."}
            )

        for detalle in detalles:
            presentacion = presentaciones[detalle.presentacion_id]
            saldo_anterior = saldo_actual(presentacion)
            MovimientoInventario.objects.create(
                presentacion=presentacion,
                tipo=MovimientoInventario.Tipo.ANULACION_VENTA,
                cantidad=detalle.cantidad,
                saldo_anterior=saldo_anterior,
                saldo_resultante=saldo_anterior + detalle.cantidad,
                detalle_venta=detalle,
                creado_por=usuario,
            )

        ahora = timezone.now()
        Venta.objects.filter(pk=venta_bloqueada.pk).update(
            anulada_en=ahora,
            motivo_anulacion=motivo.strip(),
            anulada_por=usuario,
            actualizado_en=ahora,
            actualizado_por=usuario,
        )

        venta_bloqueada.refresh_from_db()

    return venta_bloqueada


def extraer_tasa_usd_bcv(html_bcv: str) -> Decimal:
    """Extrae el valor oficial USD publicado por el BCV desde su HTML."""
    texto = html.unescape(html_bcv)
    coincidencia = re.search(
        r"USD\s*[^0-9]*([0-9]{1,3}(?:[.,][0-9]+)+)",
        texto,
        flags=re.IGNORECASE,
    )
    if coincidencia is None:
        raise ValidationError(
            {"bcv": "No se encontró la tasa oficial USD en la respuesta del BCV."}
        )

    valor_texto = coincidencia.group(1)
    if "," in valor_texto:
        valor_texto = valor_texto.replace(".", "").replace(",", ".")
    elif valor_texto.count(".") == 1:
        entero, decimal = valor_texto.rsplit(".", 1)
        if 6 <= len(decimal) <= 10:
            valor_texto = entero + "." + decimal
        else:
            valor_texto = valor_texto.replace(".", "")

    try:
        valor = Decimal(valor_texto)
    except InvalidOperation:
        raise ValidationError(
            {"bcv": "La tasa oficial USD publicada por el BCV no es válida."}
        ) from None

    valor = valor.quantize(PRECISION_TASA, rounding=ROUND_HALF_UP)
    if valor <= 0:
        raise ValidationError(
            {"bcv": "La tasa oficial USD publicada por el BCV debe ser mayor que cero."}
        )
    return valor


def consultar_tasa_bcv() -> Decimal:
    """Consulta el dólar oficial desde la página pública del BCV."""
    url = BCV_URL
    solicitud = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; Colormax/1.0)",
            "Accept": "text/html,*/*",
        },
    )

    try:
        contexto = ssl.create_default_context()
        with urllib.request.urlopen(
            solicitud,
            timeout=BCV_TIMEOUT_SEGUNDOS,
            context=contexto,
        ) as respuesta:
            html_bcv = respuesta.read().decode("utf-8", errors="replace")
    except (urllib.error.URLError, TimeoutError, ssl.SSLError, OSError) as fallo:
        raise ValidationError({"bcv": f"No fue posible consultar el BCV: {fallo}"}) from None

    return extraer_tasa_usd_bcv(html_bcv)


def sincronizar_tasa_bcv(*, usuario) -> TasaCambio:
    """Consulta el BCV y guarda la tasa oficial para el día local."""
    _exigir_administrador(usuario)
    valor = consultar_tasa_bcv()
    return registrar_tasa_cambio(
        fecha=timezone.localdate(),
        valor=valor,
        usuario=usuario,
    )
