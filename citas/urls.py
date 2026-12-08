from django.urls import path
from . import views

urlpatterns = [
    path('', views.inicio, name='inicio'),
    path('agendar/', views.agendar_cita, name='agendar_cita'),
    path('mis-citas/', views.mis_citas, name='mis_citas'),
    path('registro/', views.registro, name='registro'),
    path('atendida/<int:cita_id>/', views.marcar_atendida, name='marcar_atendida'),
    path('no-asistio/<int:cita_id>/', views.marcar_no_asistio, name='marcar_no_asistio'),
    path('eliminar/<int:cita_id>/', views.eliminar_cita, name='eliminar_cita'),
    path('reagendar/<int:cita_id>/', views.reagendar_cita, name='reagendar_cita'),
    path('reagendar/', views.reagendar_lista, name='reagendar_lista'),
    path('registro/usuario/', views.registro_usuario, name='registro_usuario'),
    path('registro/doctor/', views.registro_doctor, name='registro_doctor'),
]