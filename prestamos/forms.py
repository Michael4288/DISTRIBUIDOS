from decimal import Decimal
from datetime import date
from django import forms
from django.db.models import Sum
from admins.models import Socio, Cajera
from .models import Prestamo


class FormNewPrestamo(forms.Form):
    monto = forms.IntegerField(
        min_value=1, required=True,
        label='Monto:', initial=50000
    )

    plazo = forms.IntegerField(
        min_value=1, max_value=360,
        required=True, label='Plazo:',
        initial=48
    )

    tasa_interes = forms.DecimalField(
        min_value=0, max_value=100,
        decimal_places=2, required=True,
        label='Tasa de interés anual (%):',
        initial=6.00
    )

    fecha = forms.DateField(
        label='Fecha del préstamo:',
        initial=date.today,
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'type': 'date'}
        )
    )

    socio = forms.ModelChoiceField(
        queryset=Socio.objects.all(),
        label='Nombre del socio',
        required=True
    )


class FormNewAmortizacion(forms.Form):
    prestamo = forms.ModelChoiceField(
        queryset=Prestamo.objects.filter(vigente=True).select_related('socio__persona'),
        label='Préstamo:',
        required=True,
        empty_label='-- Seleccione un préstamo vigente --'
    )

    capital = forms.DecimalField(
        min_value=Decimal('0.00'),
        max_digits=12,
        decimal_places=2,
        required=True,
        label='Capital (Bs.):',
        initial=Decimal('0.00')
    )

    interes = forms.DecimalField(
        min_value=Decimal('0.00'),
        max_digits=12,
        decimal_places=2,
        required=True,
        label='Interés (Bs.):',
        initial=Decimal('0.00')
    )

    fecha = forms.DateField(
        label='Fecha de amortización:',
        initial=date.today,
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'type': 'date'}
        )
    )

    cajera = forms.ModelChoiceField(
        queryset=Cajera.objects.select_related('persona').all(),
        label='Cajera:',
        required=True,
        empty_label='-- Seleccione una cajera --'
    )

    def clean(self):
        cleaned_data = super().clean()
        prestamo = cleaned_data.get('prestamo')
        capital = cleaned_data.get('capital')
        interes = cleaned_data.get('interes')

        if capital is not None and interes is not None:
            if capital + interes <= 0:
                raise forms.ValidationError(
                    'El monto total de la amortización (capital + interés) debe ser mayor a 0.'
                )

        if prestamo and capital is not None:
            capital_pagado = (
                prestamo.amortizaciones.aggregate(total=Sum('capital'))['total']
                or Decimal('0.00')
            )
            saldo_pendiente = Decimal(prestamo.monto) - capital_pagado
            if capital > saldo_pendiente:
                raise forms.ValidationError(
                    f'El capital ingresado (Bs. {capital:.2f}) supera el saldo pendiente del préstamo (Bs. {saldo_pendiente:.2f}).'
                )

        return cleaned_data
