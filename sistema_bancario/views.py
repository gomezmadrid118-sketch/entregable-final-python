"""Vistas HTTP de la API bancaria."""

from rest_framework import mixins, status, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Cuenta, Transferencia
from .serializers import (CuentaSerializer, TransferenciaEntradaSerializer,
                          TransferenciaSerializer)
from .servicios import ejecutar_transferencia


class TransferenciaBancariaAPIView(APIView):
    """POST /transferencias/

    La vista NO tiene try/except ni construye respuestas de error: las reglas
    de negocio lanzan excepciones de dominio (``raise``) y el manejador global
    de DRF las traduce a 403 / 422 / 400.
    """

    def post(self, request):
        # Valida la entrada antes de ejecutar las reglas del core bancario.
        entrada = TransferenciaEntradaSerializer(data=request.data)
        entrada.is_valid(raise_exception=True)
        transferencia = ejecutar_transferencia(**entrada.validated_data)
        return Response(
            {
                "mensaje": "Transferencia ejecutada con éxito.",
                "transferencia": TransferenciaSerializer(transferencia).data,
                "saldo_origen": f"{transferencia.origen.saldo:.2f}",
            },
            status=status.HTTP_200_OK,
        )


class CuentaViewSet(mixins.CreateModelMixin, mixins.ListModelMixin,
                    mixins.RetrieveModelMixin, mixins.UpdateModelMixin,
                    viewsets.GenericViewSet):
    """Cuentas de prueba: crear, consultar y marcar/desmarcar alerta de fraude (PATCH)."""
    queryset = Cuenta.objects.all()
    serializer_class = CuentaSerializer
    http_method_names = ['get', 'post', 'patch', 'head', 'options']


class TransferenciaViewSet(mixins.ListModelMixin, mixins.RetrieveModelMixin, viewsets.GenericViewSet):
    """Historial de transferencias (solo lectura)."""
    queryset = Transferencia.objects.select_related('origen', 'destino')
    serializer_class = TransferenciaSerializer
