"""Pruebas funcionales de transferencias y excepciones bancarias."""

from decimal import Decimal

from django.test import SimpleTestCase
from rest_framework.test import APITestCase

from .exceptions import (AlertaFraudeException, CoreBancarioException,
                         FondosInsuficientesException,
                         RestriccionTransaccionalException)
from .models import Cuenta, Transferencia

URL = '/api/sistema_bancario/transferencias/'


class TransferenciaAPITests(APITestCase):
    """Comprueba transferencias válidas, rechazos y reglas de seguridad."""

    def setUp(self):
        # Crea una cuenta con fondos suficientes y otra cuenta de destino.
        self.a = Cuenta.objects.create(numero='111', titular='Ana', saldo=Decimal('50000.00'))
        self.b = Cuenta.objects.create(numero='222', titular='Beto', saldo=Decimal('1000.00'))

    def transferir(self, **extra):
        # Genera una petición estándar y permite modificar algún dato del caso.
        datos = {'cuenta_origen': '111', 'cuenta_destino': '222', 'monto': '10000'}
        datos.update(extra)
        return self.client.post(URL, datos)

    def saldos(self):
        self.a.refresh_from_db(); self.b.refresh_from_db()
        return self.a.saldo, self.b.saldo

    def test_transferencia_exitosa(self):
        r = self.transferir()
        self.assertEqual(r.status_code, 200, r.data)
        self.assertEqual(r.data['mensaje'], 'Transferencia ejecutada con éxito.')
        self.assertEqual(self.saldos(), (Decimal('40000.00'), Decimal('11000.00')))
        self.assertEqual(Transferencia.objects.count(), 1)

    def test_fondos_insuficientes_422(self):
        r = self.transferir(monto='50000.01')
        self.assertEqual(r.status_code, 422)
        self.assertEqual(r.data['code'], 'fondos_insuficientes')
        self.assertEqual(self.saldos(), (Decimal('50000.00'), Decimal('1000.00')))
        self.assertEqual(Transferencia.objects.count(), 0)

    def test_saldo_exacto_si_se_puede_transferir(self):
        self.assertEqual(self.transferir(monto='50000').status_code, 200)

    def test_alerta_de_fraude_por_dispositivo_403_con_detalle_personalizado(self):
        r = self.transferir(sospechosa=True)
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data['code'], 'alerta_fraude_activa')
        self.assertEqual(r.data['detail'], 'IP no reconocida en el dispositivo del usuario.')
        self.assertEqual(self.saldos(), (Decimal('50000.00'), Decimal('1000.00')))

    def test_alerta_de_fraude_por_cuenta_marcada_403(self):
        self.client.patch(f'/api/sistema_bancario/cuentas/{self.a.pk}/', {'alerta_fraude': True})
        r = self.transferir()
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.data['code'], 'alerta_fraude_activa')

    def test_fraude_tiene_prioridad_sobre_fondos(self):
        r = self.transferir(monto='99999', sospechosa=True)
        self.assertEqual(r.status_code, 403)

    def test_limite_operativo_400_con_excepcion_especifica(self):
        Cuenta.objects.filter(pk=self.a.pk).update(saldo=Decimal('99999999'))
        r = self.transferir(monto='5000000.01')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data['code'], 'restriccion_transaccional')

    def test_misma_cuenta_400(self):
        r = self.transferir(cuenta_destino='111')
        self.assertEqual(r.status_code, 400)
        self.assertEqual(r.data['code'], 'restriccion_transaccional')

    def test_cuenta_inexistente_400(self):
        self.assertEqual(self.transferir(cuenta_destino='999').status_code, 400)
        self.assertEqual(self.transferir(cuenta_origen='999').status_code, 400)

    def test_monto_invalido_es_error_de_validacion_estandar(self):
        for monto in ('0', '-10', 'abc'):
            r = self.transferir(monto=monto)
            self.assertEqual(r.status_code, 400, monto)
            self.assertIn('monto', r.data)

    def test_saldo_no_se_modifica_por_patch(self):
        self.client.patch(f'/api/sistema_bancario/cuentas/{self.a.pk}/', {'saldo': '999999'})
        self.assertEqual(self.saldos()[0], Decimal('50000.00'))

    def test_historial(self):
        self.transferir()
        r = self.client.get('/api/sistema_bancario/historial/')
        self.assertEqual(len(r.data), 1)
        self.assertEqual(r.data[0]['cuenta_origen'], '111')


class JerarquiaExcepcionesTests(SimpleTestCase):
    """Verifica la herencia y los códigos HTTP de la taxonomía de errores."""

    def test_herencia(self):
        self.assertTrue(issubclass(FondosInsuficientesException, CoreBancarioException))
        self.assertTrue(issubclass(AlertaFraudeException, CoreBancarioException))
        self.assertTrue(issubclass(RestriccionTransaccionalException, CoreBancarioException))

    def test_codigos_http(self):
        self.assertEqual(CoreBancarioException.status_code, 400)
        self.assertEqual(RestriccionTransaccionalException.status_code, 400)
        self.assertEqual(FondosInsuficientesException.status_code, 422)
        self.assertEqual(AlertaFraudeException.status_code, 403)

    def test_detalle_por_defecto_y_personalizado(self):
        self.assertEqual(str(FondosInsuficientesException().detail), FondosInsuficientesException.default_detail)
        self.assertEqual(str(AlertaFraudeException(detail='otro').detail), 'otro')
