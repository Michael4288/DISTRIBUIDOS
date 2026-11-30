from datetime import datetime, time
from decimal import Decimal, ROUND_HALF_UP
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from dateutil.relativedelta import relativedelta
from .forms import FormNewAmortizacion, FormNewPrestamo
from .models import Amortizacion, Prestamo


def _resumen_prestamo(prestamo):
    amortizaciones = prestamo.amortizaciones.select_related('cajera__persona').all()
    totales = amortizaciones.aggregate(
        capital_pagado=Sum('capital'),
        interes_pagado=Sum('interes')
    )
    capital_pagado = totales['capital_pagado'] or Decimal('0.00')
    interes_pagado = totales['interes_pagado'] or Decimal('0.00')
    total_pagado = capital_pagado + interes_pagado
    monto_decimal = Decimal(prestamo.monto)
    saldo_pendiente = max(Decimal('0.00'), monto_decimal - capital_pagado)
    cuotas_pagadas = amortizaciones.count()
    porcentaje_pagado = (
        ((capital_pagado / monto_decimal) * Decimal('100')).quantize(
            Decimal('0.01'), rounding=ROUND_HALF_UP
        )
        if monto_decimal > 0 else Decimal('0.00')
    )

    return {
        'prestamo': prestamo,
        'amortizaciones': amortizaciones,
        'capital_pagado': capital_pagado,
        'interes_pagado': interes_pagado,
        'total_pagado': total_pagado,
        'saldo_pendiente': saldo_pendiente,
        'cuotas_pagadas': cuotas_pagadas,
        'porcentaje_pagado': porcentaje_pagado,
    }


def index_prestamos(request):
    prestamos = Prestamo.objects.select_related('socio__persona').all()
    total_monto = prestamos.aggregate(total=Sum('monto'))['total'] or 0
    total_vigentes = prestamos.filter(vigente=True).count()
    total_cancelados = prestamos.filter(vigente=False).count()

    return render(
        request,
        'prestamos/index.html',
        {
            'prestamos': prestamos,
            'total_monto': total_monto,
            'total_vigentes': total_vigentes,
            'total_cancelados': total_cancelados,
        }
    )


def nuevo_prestamo(request):
    if request.method == 'GET':
        form = FormNewPrestamo()

    else:
        form = FormNewPrestamo(request.POST)

        if form.is_valid():
            datos = form.cleaned_data

            prestamo = Prestamo.objects.create(
                monto=datos['monto'],
                plazo=datos['plazo'],
                tasa_interes=datos['tasa_interes'],
                fecha=datos['fecha'],
                socio=datos['socio']
            )

            plan = plan_pagos(datos)
            return render(
                request,
                'prestamos/plan_pagos.html',
                {
                    'prestamo': prestamo,
                    'cuotas': plan['cuotas'],
                    'cuota_fija': plan['cuota_fija'],
                    'total_capital': plan['total_capital'],
                    'total_interes': plan['total_interes'],
                    'total_pagar': plan['total_pagar'],
                }
            )

    return render(
        request,
        'prestamos/nuevo.html',
        {'form': form}
    )


def ver_plan_pagos(request, id):
    prestamo = get_object_or_404(
        Prestamo.objects.select_related('socio__persona'),
        pk=id
    )
    datos = {
        'monto': prestamo.monto,
        'plazo': prestamo.plazo,
        'tasa_interes': prestamo.tasa_interes,
        'fecha': prestamo.fecha,
    }
    plan = plan_pagos(datos)
    return render(
        request,
        'prestamos/plan_pagos.html',
        {
            'prestamo': prestamo,
            'cuotas': plan['cuotas'],
            'cuota_fija': plan['cuota_fija'],
            'total_capital': plan['total_capital'],
            'total_interes': plan['total_interes'],
            'total_pagar': plan['total_pagar'],
        }
    )


def estado_prestamos(request):
    filtro = request.GET.get('estado', 'todos')
    prestamos_qs = Prestamo.objects.select_related('socio__persona').all()

    if filtro == 'vigentes':
        prestamos_qs = prestamos_qs.filter(vigente=True)
    elif filtro == 'cancelados':
        prestamos_qs = prestamos_qs.filter(vigente=False)

    estados = [_resumen_prestamo(p) for p in prestamos_qs]

    total_acordado = sum((Decimal(e['prestamo'].monto) for e in estados), Decimal('0.00'))
    total_capital = sum((e['capital_pagado'] for e in estados), Decimal('0.00'))
    total_interes = sum((e['interes_pagado'] for e in estados), Decimal('0.00'))
    total_saldo = sum((e['saldo_pendiente'] for e in estados), Decimal('0.00'))

    return render(
        request,
        'prestamos/estados.html',
        {
            'estados': estados,
            'filtro': filtro,
            'total_acordado': total_acordado,
            'total_capital': total_capital,
            'total_interes': total_interes,
            'total_saldo': total_saldo,
        }
    )


def detalle_estado_prestamo(request, id):
    prestamo = get_object_or_404(
        Prestamo.objects.select_related('socio__persona'),
        pk=id
    )
    resumen = _resumen_prestamo(prestamo)
    return render(request, 'prestamos/estado_detalle.html', resumen)


def lista_amortizaciones(request):
    amortizaciones = Amortizacion.objects.select_related(
        'prestamo__socio__persona',
        'cajera__persona'
    ).all()

    prestamo_id = request.GET.get('prestamo')
    prestamo_filtrado = None
    if prestamo_id:
        prestamo_filtrado = get_object_or_404(
            Prestamo.objects.select_related('socio__persona'),
            pk=prestamo_id
        )
        amortizaciones = amortizaciones.filter(prestamo=prestamo_filtrado)

    totales = amortizaciones.aggregate(
        total_capital=Sum('capital'),
        total_interes=Sum('interes')
    )
    total_capital = totales['total_capital'] or Decimal('0.00')
    total_interes = totales['total_interes'] or Decimal('0.00')
    total_general = total_capital + total_interes

    return render(
        request,
        'prestamos/amortizaciones.html',
        {
            'amortizaciones': amortizaciones,
            'prestamo_filtrado': prestamo_filtrado,
            'total_capital': total_capital,
            'total_interes': total_interes,
            'total_general': total_general,
        }
    )


def nueva_amortizacion(request, prestamo_id=None):
    resumen_inicial = None
    initial = {}

    if prestamo_id is not None:
        prestamo = get_object_or_404(
            Prestamo.objects.select_related('socio__persona'),
            pk=prestamo_id
        )
        resumen_inicial = _resumen_prestamo(prestamo)
        saldo = resumen_inicial['saldo_pendiente']
        capital_sugerido = Decimal('0.00')
        interes_sugerido = Decimal('0.00')
        if saldo > 0 and prestamo.plazo > 0:
            interes_sugerido = (
                saldo * (prestamo.tasa_interes / Decimal('12') / Decimal('100'))
            ).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
            cuota_fija_dec = Decimal(str(plan_pagos({
                'monto': prestamo.monto,
                'plazo': prestamo.plazo,
                'tasa_interes': prestamo.tasa_interes,
                'fecha': prestamo.fecha,
            })['cuota_fija']))
            capital_sugerido = min(
                saldo,
                max(Decimal('0.00'), cuota_fija_dec - interes_sugerido)
            )

        initial = {
            'prestamo': prestamo,
            'capital': capital_sugerido,
            'interes': interes_sugerido,
        }

    if request.method == 'GET':
        form = FormNewAmortizacion(initial=initial)
    else:
        form = FormNewAmortizacion(request.POST)
        if form.is_valid():
            datos = form.cleaned_data
            prestamo = datos['prestamo']

            Amortizacion.objects.create(
                capital=datos['capital'],
                interes=datos['interes'],
                fecha=datetime.combine(datos['fecha'], time.min),
                prestamo=prestamo,
                cajera=datos['cajera']
            )

            capital_pagado = (
                prestamo.amortizaciones.aggregate(total=Sum('capital'))['total']
                or Decimal('0.00')
            )
            if capital_pagado >= Decimal(prestamo.monto):
                prestamo.vigente = False
                prestamo.save()

            return redirect('detalle_estado_prestamo', id=prestamo.id)

    return render(
        request,
        'prestamos/nueva_amortizacion.html',
        {
            'form': form,
            'resumen_inicial': resumen_inicial,
        }
    )


def plan_pagos(datos):
    saldo = float(datos['monto'])
    plazo = int(datos['plazo'])
    fecha = datos['fecha']
    tasa_anual = float(datos['tasa_interes'])
    tasa_mensual = tasa_anual / 12 / 100

    if tasa_mensual > 0:
        factor = (1 + tasa_mensual) ** plazo
        cuota_fija = saldo * (tasa_mensual * factor) / (factor - 1)
    else:
        cuota_fija = saldo / plazo

    cuota_fija_redondeada = round(cuota_fija, 2)
    cuotas = []
    total_capital = 0.0
    total_interes = 0.0
    total_pagar = 0.0

    for p in range(1, plazo + 1):
        interes = round(saldo * tasa_mensual, 2)
        if p < plazo:
            capital_cuota = round(cuota_fija_redondeada - interes, 2)
            amortizacion = cuota_fija_redondeada
        else:
            capital_cuota = round(saldo, 2)
            amortizacion = round(capital_cuota + interes, 2)

        saldo = round(max(0.0, saldo - capital_cuota), 2)
        fecha = fecha + relativedelta(months=1)

        total_capital = round(total_capital + capital_cuota, 2)
        total_interes = round(total_interes + interes, 2)
        total_pagar = round(total_pagar + amortizacion, 2)

        cuotas.append({
            'numero': p,
            'capital': capital_cuota,
            'interes': interes,
            'amortizacion': amortizacion,
            'saldo': saldo,
            'fecha': fecha,
        })

    return {
        'cuota_fija': cuota_fija_redondeada,
        'cuotas': cuotas,
        'total_capital': total_capital,
        'total_interes': total_interes,
        'total_pagar': total_pagar,
    }
