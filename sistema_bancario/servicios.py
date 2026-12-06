"""Capa de servicios: reglas de negocio del core bancario.

Solo hace ``raise`` de excepciones de dominio; no sabe nada de HTTP.
"""
from decimal import Decimal

from django.db import transaction

from .exceptions import (AlertaFraudeException, CoreBancarioException,
                         FondosInsuficientesException,
                         RestriccionTransaccionalException)
from .models import Cuenta, Transferencia

LIMITE_POR_TRANSFERENCIA = Decimal('5000000.00')


@transaction.atomic
def ejecutar_transferencia(cuenta_origen: str, cuenta_destino: str, monto: Decimal,
                           sospechosa: bool = False) -> Transferencia:
    """Ejecuta las validaciones y aplica el movimiento entre los dos saldos."""
    # Una cuenta no puede enviarse dinero a sí misma.
    if cuenta_origen == cuenta_destino:
        raise RestriccionTransaccionalException(
            detail="La cuenta de origen y la de destino no pueden ser la misma.")

    # Bloquear las filas evita cambios concurrentes durante la operación.
    cuentas = {c.numero: c for c in
               Cuenta.objects.select_for_update().filter(numero__in=[cuenta_origen, cuenta_destino]).order_by('numero')}
    origen, destino = cuentas.get(cuenta_origen), cuentas.get(cuenta_destino)
    if origen is None:
        raise CoreBancarioException(detail=f"La cuenta de origen '{cuenta_origen}' no existe.")
    if destino is None:
        raise CoreBancarioException(detail=f"La cuenta de destino '{cuenta_destino}' no existe.")

    # 1. Antifraude -> 403
    if origen.alerta_fraude:
        raise AlertaFraudeException(detail="La cuenta de origen tiene una alerta de fraude activa.")
    if sospechosa:
        raise AlertaFraudeException(detail="IP no reconocida en el dispositivo del usuario.")

    # 2. Límites operativos generales -> 400
    if monto > LIMITE_POR_TRANSFERENCIA:
        raise RestriccionTransaccionalException(
            detail=f"El monto supera el límite operativo por transferencia (${LIMITE_POR_TRANSFERENCIA:,.0f}).")

    # 3. Disponibilidad de fondos -> 422
    if monto > origen.saldo:
        raise FondosInsuficientesException()

    origen.saldo -= monto
    destino.saldo += monto
    origen.save(update_fields=['saldo'])
    destino.save(update_fields=['saldo'])
    return Transferencia.objects.create(origen=origen, destino=destino, monto=monto)
