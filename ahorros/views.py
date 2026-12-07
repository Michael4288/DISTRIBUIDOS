from datetime import datetime, time
from decimal import Decimal
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render
from admins.models import Socio
from .forms import FormDeposito, FormRetiro
from .models import Ahorro


def _resumen_socio(socio):
    movimientos = socio.ahorros.select_related('cajera__persona').order_by('fecha', 'id')
    totales = movimientos.aggregate(
        total_depositos=Sum('credito'),
        total_retiros=Sum('debito')
    )
    total_depositos = totales['total_depositos'] or Decimal('0.00')
    total_retiros = totales['total_retiros'] or Decimal('0.00')
    saldo = total_depositos - total_retiros

    return {
        'socio': socio,
        'movimientos': movimientos,
        'total_depositos': total_depositos,
        'total_retiros': total_retiros,
        'saldo': saldo,
        'cantidad': movimientos.count(),
    }


def index_ahorros(request):
    tipo = request.GET.get('tipo', 'todos')
    ahorros = Ahorro.objects.select_related(
        'socio__persona',
        'cajera__persona'
    ).all()

    if tipo == 'depositos':
        ahorros = ahorros.filter(credito__gt=0)
    elif tipo == 'retiros':
        ahorros = ahorros.filter(debito__gt=0)

    totales = ahorros.aggregate(
        total_depositos=Sum('credito'),
        total_retiros=Sum('debito')
    )
    total_depositos = totales['total_depositos'] or Decimal('0.00')
    total_retiros = totales['total_retiros'] or Decimal('0.00')
    saldo_neto = total_depositos - total_retiros

    return render(
        request,
        'ahorros/index.html',
        {
            'ahorros': ahorros,
            'tipo': tipo,
            'total_depositos': total_depositos,
            'total_retiros': total_retiros,
            'saldo_neto': saldo_neto,
        }
    )


def nuevo_deposito(request, socio_id=None):
    resumen_socio = None
    initial = {}

    if socio_id is not None:
        socio = get_object_or_404(Socio.objects.select_related('persona'), pk=socio_id)
        resumen_socio = _resumen_socio(socio)
        initial = {'socio': socio}

    if request.method == 'GET':
        form = FormDeposito(initial=initial)
    else:
        form = FormDeposito(request.POST)
        if form.is_valid():
            datos = form.cleaned_data
            socio = datos['socio']

            Ahorro.objects.create(
                credito=datos['monto'],
                debito=Decimal('0.00'),
                fecha=datetime.combine(datos['fecha'], time.min),
                socio=socio,
                cajera=datos['cajera']
            )
            return redirect('extracto_socio', socio_id=socio.id)

    return render(
        request,
        'ahorros/deposito.html',
        {
            'form': form,
            'resumen_socio': resumen_socio,
        }
    )


def nuevo_retiro(request, socio_id=None):
    resumen_socio = None
    initial = {}

    if socio_id is not None:
        socio = get_object_or_404(Socio.objects.select_related('persona'), pk=socio_id)
        resumen_socio = _resumen_socio(socio)
        initial = {'socio': socio}

    if request.method == 'GET':
        form = FormRetiro(initial=initial)
    else:
        form = FormRetiro(request.POST)
        if form.is_valid():
            datos = form.cleaned_data
            socio = datos['socio']

            Ahorro.objects.create(
                debito=datos['monto'],
                credito=Decimal('0.00'),
                fecha=datetime.combine(datos['fecha'], time.min),
                socio=socio,
                cajera=datos['cajera']
            )
            return redirect('extracto_socio', socio_id=socio.id)

    return render(
        request,
        'ahorros/retiro.html',
        {
            'form': form,
            'resumen_socio': resumen_socio,
        }
    )


def saldos_socios(request):
    socios = Socio.objects.select_related('persona').all()
    resumenes = [_resumen_socio(s) for s in socios]

    total_depositos = sum((r['total_depositos'] for r in resumenes), Decimal('0.00'))
    total_retiros = sum((r['total_retiros'] for r in resumenes), Decimal('0.00'))
    total_saldo = total_depositos - total_retiros

    return render(
        request,
        'ahorros/saldos.html',
        {
            'resumenes': resumenes,
            'total_depositos': total_depositos,
            'total_retiros': total_retiros,
            'total_saldo': total_saldo,
        }
    )


def extracto_socio(request, socio_id):
    socio = get_object_or_404(Socio.objects.select_related('persona'), pk=socio_id)
    resumen = _resumen_socio(socio)

    saldo_acumulado = Decimal('0.00')
    detalle = []
    for mov in resumen['movimientos']:
        saldo_acumulado = saldo_acumulado + mov.credito - mov.debito
        detalle.append({
            'movimiento': mov,
            'saldo': saldo_acumulado,
        })

    return render(
        request,
        'ahorros/extracto.html',
        {
            'socio': socio,
            'detalle': detalle,
            'total_depositos': resumen['total_depositos'],
            'total_retiros': resumen['total_retiros'],
            'saldo': resumen['saldo'],
        }
    )
