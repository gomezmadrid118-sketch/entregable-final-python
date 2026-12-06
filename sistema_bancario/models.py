"""Modelos de datos del sistema bancario."""

from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Cuenta(models.Model):
    """Representa una cuenta bancaria y los datos necesarios para validar transferencias."""
    numero = models.CharField(max_length=20, unique=True)
    titular = models.CharField(max_length=100)
    saldo = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal('0.00'),
                                validators=[MinValueValidator(Decimal('0.00'))])
    alerta_fraude = models.BooleanField(default=False)

    class Meta:
        ordering = ['numero']

    def __str__(self) -> str:
        return f"{self.numero} ({self.titular})"


class Transferencia(models.Model):
    """Registra una transferencia exitosa y relaciona las cuentas involucradas."""
    origen = models.ForeignKey(Cuenta, on_delete=models.PROTECT, related_name='transferencias_enviadas')
    destino = models.ForeignKey(Cuenta, on_delete=models.PROTECT, related_name='transferencias_recibidas')
    monto = models.DecimalField(max_digits=14, decimal_places=2)
    creada_en = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-creada_en', '-id']
