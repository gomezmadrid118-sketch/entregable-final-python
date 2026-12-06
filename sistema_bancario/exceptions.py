"""Excepciones de negocio para el core bancario de transferencias."""

from rest_framework import status
from rest_framework.exceptions import APIException


class CoreBancarioException(APIException):
    """Base para los errores propios del dominio bancario."""

    status_code = status.HTTP_400_BAD_REQUEST
    default_detail = "Error general en la transacción bancaria."
    default_code = "error_core_bancario"


class RestriccionTransaccionalException(CoreBancarioException):
    """La transferencia incumple un límite o regla operativa."""

    default_detail = "La transferencia incumple una restricción transaccional."
    default_code = "restriccion_transaccional"


class AlertaFraudeException(CoreBancarioException):
    """La cuenta o el dispositivo presenta actividad sospechosa."""

    status_code = status.HTTP_403_FORBIDDEN
    default_detail = "Transacción bloqueada por prevención de fraude."
    default_code = "alerta_fraude_activa"


class FondosInsuficientesException(CoreBancarioException):
    """El saldo disponible no cubre el monto de la transferencia."""

    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    default_detail = "La cuenta no posee saldo disponible para completar la transferencia."
    default_code = "fondos_insuficientes"
