from django.urls import path
from . import views

urlpatterns = [
    path('', views.index_prestamos, name='index_prestamos'),
    path('nuevo/', views.nuevo_prestamo, name='nuevo_prestamos'),
    path('plan/<int:id>/', views.ver_plan_pagos, name='ver_plan_pagos'),
    path('estados/', views.estado_prestamos, name='estado_prestamos'),
    path('estado/<int:id>/', views.detalle_estado_prestamo, name='detalle_estado_prestamo'),
    path('amortizaciones/', views.lista_amortizaciones, name='lista_amortizaciones'),
    path('amortizaciones/nueva/', views.nueva_amortizacion, name='nueva_amortizacion'),
    path('amortizaciones/nueva/<int:prestamo_id>/', views.nueva_amortizacion, name='amortizar_prestamo'),
]
