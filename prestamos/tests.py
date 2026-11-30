from datetime import date
from decimal import Decimal
from django.test import TestCase
from django.urls import reverse
from admins.models import Cajera, Persona, Socio
from .models import Amortizacion, Prestamo


class PrestamosAmortizacionesTests(TestCase):
    def setUp(self):
        self.persona = Persona.objects.create(
            ci='12345678',
            nombres='Juan',
            apellidos='Perez',
            direccion='Av. Principal',
            telefono='70000001',
            fecha_nacimiento=date(1995, 5, 10),
            email='juan@example.com',
        )
        self.socio = Socio.objects.create(
            numero='SOC-001',
            persona=self.persona,
        )
        self.cajera = Cajera.objects.create(
            item='CAJ-01',
            persona=self.persona,
        )
        self.prestamo = Prestamo.objects.create(
            monto=1000,
            plazo=10,
            tasa_interes=Decimal('12.00'),
            fecha=date(2026, 11, 1),
            vigente=True,
            socio=self.socio,
        )

    def test_lista_prestamos_acordados(self):
        response = self.client.get(reverse('index_prestamos'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Lista de Préstamos Acordados')
        self.assertContains(response, 'SOC-001')

    def test_estado_prestamos_y_detalle(self):
        response = self.client.get(reverse('estado_prestamos'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Estado de Préstamos')

        detalle = self.client.get(reverse('detalle_estado_prestamo', args=[self.prestamo.id]))
        self.assertEqual(detalle.status_code, 200)
        self.assertContains(detalle, '1000,00')

        vigentes = self.client.get(reverse('estado_prestamos') + '?estado=vigentes')
        self.assertEqual(vigentes.status_code, 200)
        self.assertContains(vigentes, 'SOC-001')

        cancelados = self.client.get(reverse('estado_prestamos') + '?estado=cancelados')
        self.assertEqual(cancelados.status_code, 200)
        self.assertNotContains(cancelados, 'SOC-001')

    def test_registro_amortizacion_y_cancelacion_automatica(self):
        url = reverse('amortizar_prestamo', args=[self.prestamo.id])
        get_resp = self.client.get(url)
        self.assertEqual(get_resp.status_code, 200)

        # Primer pago parcial de 400 capital + 10 interes
        post_resp = self.client.post(url, {
            'prestamo': self.prestamo.id,
            'capital': '400.00',
            'interes': '10.00',
            'fecha': '2026-11-30',
            'cajera': self.cajera.id,
        })
        self.assertRedirects(post_resp, reverse('detalle_estado_prestamo', args=[self.prestamo.id]))
        self.prestamo.refresh_from_db()
        self.assertTrue(self.prestamo.vigente)
        self.assertEqual(Amortizacion.objects.count(), 1)

        # Intento de pago que supera el saldo pendiente (600)
        bad_resp = self.client.post(url, {
            'prestamo': self.prestamo.id,
            'capital': '700.00',
            'interes': '5.00',
            'fecha': '2026-11-30',
            'cajera': self.cajera.id,
        })
        self.assertEqual(bad_resp.status_code, 200)
        self.assertContains(bad_resp, 'supera el saldo pendiente')

        # Pago restante de 600 capital + 6 interes -> prestamo pasa a vigente=False
        final_resp = self.client.post(url, {
            'prestamo': self.prestamo.id,
            'capital': '600.00',
            'interes': '6.00',
            'fecha': '2026-11-30',
            'cajera': self.cajera.id,
        })
        self.assertRedirects(final_resp, reverse('detalle_estado_prestamo', args=[self.prestamo.id]))
        self.prestamo.refresh_from_db()
        self.assertFalse(self.prestamo.vigente)

        lista_resp = self.client.get(reverse('lista_amortizaciones'))
        self.assertEqual(lista_resp.status_code, 200)
        self.assertContains(lista_resp, '1016,00')

        filtrada = self.client.get(f"{reverse('lista_amortizaciones')}?prestamo={self.prestamo.id}")
        self.assertEqual(filtrada.status_code, 200)
        self.assertContains(filtrada, '1016,00')

    def test_guardar_prestamo_muestra_tabla_cuota_fija(self):
        resp = self.client.post(reverse('nuevo_prestamos'), {
            'monto': 10000,
            'plazo': 12,
            'tasa_interes': '12.00',
            'fecha': '2026-11-30',
            'socio': self.socio.id,
        })
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'Tabla de Amortización del Préstamo (Cuota Fija)')
        # Cuota fija para 10000 a 12 meses al 12% anual (1% mensual) = 888,49
        self.assertContains(resp, '888,49')
        self.assertEqual(len(resp.context['cuotas']), 12)
        self.assertEqual(resp.context['cuotas'][-1]['saldo'], 0.0)
        self.assertAlmostEqual(resp.context['total_capital'], 10000.0, places=2)

        nuevo_id = resp.context['prestamo'].id
        plan_resp = self.client.get(reverse('ver_plan_pagos', args=[nuevo_id]))
        self.assertEqual(plan_resp.status_code, 200)
        self.assertContains(plan_resp, '888,49')
