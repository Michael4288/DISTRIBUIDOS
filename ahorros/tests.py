from datetime import date
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from admins.models import Cajera, Persona, Socio
from .models import Ahorro


class AhorrosTests(TestCase):
    def setUp(self):
        self.persona = Persona.objects.create(
            ci='12345678',
            nombres='Michael',
            apellidos='Jara',
            direccion='Av. Principal',
            telefono='70000001',
            fecha_nacimiento=date(2000, 5, 10),
            email='micha@gmail.com',
        )
        self.socio = Socio.objects.create(
            numero='001',
            persona=self.persona,
        )
        self.cajera = Cajera.objects.create(
            item='CAJ-01',
            persona=self.persona,
        )

    def test_deposito_retiro_validacion_y_extracto(self):
        # 1. Registrar deposito de Bs. 500
        dep_resp = self.client.post(reverse('nuevo_deposito'), {
            'socio': self.socio.id,
            'monto': '500.00',
            'fecha': '2026-12-07',
            'cajera': self.cajera.id,
        })
        self.assertRedirects(dep_resp, reverse('extracto_socio', args=[self.socio.id]))
        self.assertEqual(Ahorro.objects.count(), 1)
        mov = Ahorro.objects.first()
        self.assertEqual(mov.credito, Decimal('500.00'))
        self.assertEqual(mov.debito, Decimal('0.00'))
        self.assertEqual(mov.tipo, 'Depósito')

        # 2. Intentar retirar Bs. 600 (supera el saldo de 500)
        bad_retiro = self.client.post(reverse('retirar_socio', args=[self.socio.id]), {
            'socio': self.socio.id,
            'monto': '600.00',
            'fecha': '2026-12-07',
            'cajera': self.cajera.id,
        })
        self.assertEqual(bad_retiro.status_code, 200)
        self.assertContains(bad_retiro, 'Saldo insuficiente')
        self.assertEqual(Ahorro.objects.count(), 1)

        # 3. Registrar retiro valido de Bs. 200
        ok_retiro = self.client.post(reverse('retirar_socio', args=[self.socio.id]), {
            'socio': self.socio.id,
            'monto': '200.00',
            'fecha': '2026-12-07',
            'cajera': self.cajera.id,
        })
        self.assertRedirects(ok_retiro, reverse('extracto_socio', args=[self.socio.id]))
        self.assertEqual(Ahorro.objects.count(), 2)

        # 4. Verificar extracto, saldos y lista general con filtros
        extracto = self.client.get(reverse('extracto_socio', args=[self.socio.id]))
        self.assertEqual(extracto.status_code, 200)
        self.assertContains(extracto, '300,00')

        saldos = self.client.get(reverse('saldos_socios'))
        self.assertEqual(saldos.status_code, 200)
        self.assertContains(saldos, '300,00')

        index = self.client.get(reverse('index_ahorros'))
        self.assertEqual(index.status_code, 200)
        self.assertContains(index, '500,00')
        self.assertContains(index, '200,00')

        solo_dep = self.client.get(reverse('index_ahorros') + '?tipo=depositos')
        self.assertEqual(solo_dep.status_code, 200)
        self.assertEqual(len(solo_dep.context['ahorros']), 1)

        solo_ret = self.client.get(reverse('index_ahorros') + '?tipo=retiros')
        self.assertEqual(solo_ret.status_code, 200)
        self.assertEqual(len(solo_ret.context['ahorros']), 1)
