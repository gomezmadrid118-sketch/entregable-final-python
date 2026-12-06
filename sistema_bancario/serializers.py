"""Validación y conversión de datos de cuentas y transferencias."""

from decimal import Decimal

from rest_framework import serializers

from .models import Cuenta, Transferencia


class CuentaSerializer(serializers.ModelSerializer):
    """Convierte registros de Cuenta entre Python y JSON."""

    class Meta:
        model = Cuenta
        fields = ['id', 'numero', 'titular', 'saldo', 'alerta_fraude']

    def update(self, instance, validated_data):
        # El saldo solo cambia mediante transferencias, nunca por PATCH
        validated_data.pop('saldo', None)
        return super().update(instance, validated_data)


class TransferenciaEntradaSerializer(serializers.Serializer):
    """Define y valida los datos que recibe una petición de transferencia."""

    cuenta_origen = serializers.CharField(max_length=20)
    cuenta_destino = serializers.CharField(max_length=20)
    monto = serializers.DecimalField(max_digits=14, decimal_places=2, min_value=Decimal('0.01'))
    sospechosa = serializers.BooleanField(default=False, required=False)


class TransferenciaSerializer(serializers.ModelSerializer):
    """Presenta una transferencia con los números de cuenta legibles."""

    cuenta_origen = serializers.CharField(source='origen.numero', read_only=True)
    cuenta_destino = serializers.CharField(source='destino.numero', read_only=True)

    class Meta:
        model = Transferencia
        fields = ['id', 'cuenta_origen', 'cuenta_destino', 'monto', 'creada_en']
