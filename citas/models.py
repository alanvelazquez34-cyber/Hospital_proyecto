from django.conf import settings
from django.db import models


class Medico(models.Model):
    nombre = models.CharField(max_length=100)
    especialidad = models.CharField(max_length=100)
    usuario = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
    )

    def __str__(self):
        return f"{self.nombre} ({self.especialidad})"


class Cita(models.Model):
    paciente = models.CharField(max_length=160)
    medico = models.ForeignKey(Medico, on_delete=models.CASCADE)
    fecha = models.DateField()
    hora = models.TimeField()
    atendida = models.BooleanField(default=False)
    no_asistio = models.BooleanField(default=False)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=['medico', 'fecha', 'hora'],
                name='cita_unica_por_medico_horario',
            )
        ]

    def __str__(self):
        return f"{self.paciente} - {self.medico.nombre} - {self.fecha} {self.hora}"