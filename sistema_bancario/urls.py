from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import CuentaViewSet, TransferenciaBancariaAPIView, TransferenciaViewSet

router = DefaultRouter()
router.register('cuentas', CuentaViewSet, basename='cuenta')
router.register('historial', TransferenciaViewSet, basename='transferencia')

urlpatterns = [
    path('transferencias/', TransferenciaBancariaAPIView.as_view(), name='transferencia-crear'),
] + router.urls
