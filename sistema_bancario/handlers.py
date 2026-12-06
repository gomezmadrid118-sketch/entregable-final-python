"""Manejador global de excepciones (se registra en settings.REST_FRAMEWORK).

DRF ya convierte cualquier ``APIException`` en una respuesta JSON usando su
``status_code`` y ``default_detail`` (polimorfismo). Este manejador solo AÑADE
el campo ``code`` para que los clientes distingan el tipo de error de dominio
sin interpretar el texto. Las vistas no cambian.
"""
from rest_framework.views import exception_handler

from .exceptions import CoreBancarioException


def manejador_excepciones(exc, context):
    # DRF crea la respuesta HTTP; el manejador solo identifica errores del dominio.
    response = exception_handler(exc, context)   # comportamiento estándar de DRF
    if response is not None and isinstance(exc, CoreBancarioException):
        response.data['code'] = exc.get_codes()
    return response
