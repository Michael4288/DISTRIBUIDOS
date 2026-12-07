from django.urls import path
from . import views

urlpatterns = [
    path('', views.index_ahorros, name='index_ahorros'),
    path('deposito/', views.nuevo_deposito, name='nuevo_deposito'),
    path('deposito/<int:socio_id>/', views.nuevo_deposito, name='depositar_socio'),
    path('retiro/', views.nuevo_retiro, name='nuevo_retiro'),
    path('retiro/<int:socio_id>/', views.nuevo_retiro, name='retirar_socio'),
    path('saldos/', views.saldos_socios, name='saldos_socios'),
    path('extracto/<int:socio_id>/', views.extracto_socio, name='extracto_socio'),
]
