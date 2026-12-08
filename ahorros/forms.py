from datetime import date
from decimal import Decimal
from django import forms
from django.db.models import Sum
from admins.models import Cajera, Socio


class FormDeposito(forms.Form):
    
    socio = forms.ModelChoiceField(
        queryset=Socio.objects.select_related('persona').all(),
        label='Socio:',
        required=True,
        empty_label='-- Seleccione un socio --'
    )

    monto = forms.DecimalField(
        min_value=Decimal('0.01'),
        max_digits=12,
        decimal_places=2,
        required=True,
        label='Monto a depositar (Bs.):'
    )

    fecha = forms.DateField(
        label='Fecha:',
        initial=date.today,
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'type': 'date'}
        )
    )

    cajera = forms.ModelChoiceField(
        queryset=Cajera.objects.select_related('persona').all(),
        label='Cajera que recibe:',
        required=True,
        empty_label='-- Seleccione una cajera --'
    )


class FormRetiro(forms.Form):
    socio = forms.ModelChoiceField(
        queryset=Socio.objects.select_related('persona').all(),
        label='Socio:',
        required=True,
        empty_label='-- Seleccione un socio --'
    )

    monto = forms.DecimalField(
        min_value=Decimal('0.01'),
        max_digits=12,
        decimal_places=2,
        required=True,
        label='Monto a retirar (Bs.):'
    )

    fecha = forms.DateField(
        label='Fecha:',
        initial=date.today,
        widget=forms.DateInput(
            format='%Y-%m-%d',
            attrs={'type': 'date'}
        )
    )

    cajera = forms.ModelChoiceField(
        queryset=Cajera.objects.select_related('persona').all(),
        label='Cajera que entrega:',
        required=True,
        empty_label='-- Seleccione una cajera --'
    )

    def clean(self):
        cleaned_data = super().clean()
        socio = cleaned_data.get('socio')
        monto = cleaned_data.get('monto')

        if socio and monto is not None:
            totales = socio.ahorros.aggregate(
                total_credito=Sum('credito'),
                total_debito=Sum('debito')
            )
            total_credito = totales['total_credito'] or Decimal('0.00')
            total_debito = totales['total_debito'] or Decimal('0.00')
            saldo = total_credito - total_debito

            if monto > saldo:
                raise forms.ValidationError(
                    f'Saldo insuficiente. El saldo disponible del socio es Bs. {saldo:.2f}.'
                )

        return cleaned_data
