from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, DatabaseError
from django.core.exceptions import ValidationError
from .models import Medico, Cita
from django.contrib.auth.forms import UserCreationForm
from datetime import date, time
from django.utils import timezone
import re
from django.db import transaction
from .forms import RegistroDoctorForm
from django.db.models import Q

HORA_INICIO = time(7,0)
HORA_FIN = time(20,0)
HORARIOS = [f'{h:02d}:{m:02d}' for h in range(7, 21) for m in (0, 30) if not (h == 20 and m == 30)]
NOMBRE_VALIDO = re.compile(r"[A-Za-zÁÉÍÓÚÜÑáéíóúüñ ]+")
def un_anio_despues(d):
    try:
        return d.replace(year=d.year + 1)
    except ValueError:  # 29 de febrero
        return d.replace(year=d.year + 1, day=28)

@login_required
def inicio(request):
    if request.user.is_superuser:
        return redirect('/admin/')
    if hasattr(request.user, 'medico'):
        return redirect('mis_citas')
    return redirect('agendar_cita')


@login_required
def mis_citas(request):
    medico = getattr(request.user, 'medico', None)
    if medico is None:
        return redirect('agendar_cita')
    citas = Cita.objects.filter(medico=medico).order_by('fecha', 'hora')
    return render(request, 'citas/mis_citas.html', {'medico': medico, 'citas': citas})


@login_required
def agendar_cita(request):
    if request.user.is_superuser:
        return redirect('/admin/')
    if hasattr(request.user, 'medico'):
        return redirect('mis_citas')

    if request.method == 'POST': 
        medico_id = request.POST.get('medico')
        nombre = request.POST.get('nombre', '').strip()
        apellido_paterno = request.POST.get('apellido_paterno', '').strip()
        apellido_materno = request.POST.get('apellido_materno', '').strip()
        campos = [nombre, apellido_paterno, apellido_materno]
        if not all(campos) or any(len(c) > 50 for c in campos):
            messages.error(request, 'Completa nombre y apellidos (máximo 50 caracteres cada uno).')
            return redirect('agendar_cita')
        if not all(NOMBRE_VALIDO.fullmatch(c) for c in campos):
            messages.error(request, 'El nombre y los apellidos solo pueden tener letras y espacios.')
            return redirect('agendar_cita')
        paciente = ' '.join(' '.join(campos).split())
        try:
            fecha = date.fromisoformat(request.POST.get('fecha', ''))
            hora = time.fromisoformat(request.POST.get('hora', ''))
        except ValueError:
            messages.error(request, 'Fecha u hora no válidas.')
            return redirect('agendar_cita')

        ahora = timezone.localtime()
        error = None
        if fecha < ahora.date():
            error = 'No se pueden agendar citas en fechas pasadas.'
        elif fecha == ahora.date() and hora <= ahora.time():
            error = 'La hora seleccionada ya pasó.'
        elif fecha > un_anio_despues(ahora.date()):
            error = 'Solo se pueden agendar citas dentro del próximo año.'
        elif not (HORA_INICIO <= hora <= HORA_FIN):
            error = 'Las citas solo se agendan de 07:00 a 20:00.'
        elif Cita.objects.filter(paciente__iexact=paciente, fecha=fecha, hora=hora).exists():
            error = 'El paciente ya tiene una cita en ese horario.'

        if error:
            messages.error(request, error)
            return redirect('agendar_cita')

        try:
            medico = Medico.objects.get(id=medico_id)
            Cita.objects.create(paciente=paciente, medico=medico, fecha=fecha, hora=hora)
            messages.success(request, 'Cita agendada correctamente.')
        except (Medico.DoesNotExist, ValueError):
            messages.error(request, 'Médico no válido.')
        except ValidationError:
            messages.error(request, 'Fecha u hora no válidas.')
        except IntegrityError:
            messages.error(request, 'Ese médico ya tiene una cita en ese horario.')
        except (Medico.DoesNotExist, ValueError):
            messages.error(request, 'Médico no válido.')
        except ValidationError:
            messages.error(request, 'Fecha u hora no válidas.')
        except IntegrityError:
            messages.error(request, 'Ese médico ya tiene una cita en ese horario.')
        except DatabaseError:
            messages.error(request, 'No se pudo guardar la cita. Intenta de nuevo.')
        return redirect('agendar_cita')

    medicos = Medico.objects.all()
    return render(request, 'citas/index.html', {'medicos': medicos, 'hoy': timezone.localdate(), 'horarios': HORARIOS})

def registro_usuario(request):
    if request.method == 'POST':
        form = UserCreationForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, 'Usuario creado. Ya puedes iniciar sesión.')
            return redirect('login')
    else:
        form = UserCreationForm()
    return render(request, 'citas/registro.html', {'form': form})

@login_required
def marcar_atendida(request, cita_id):
    if request.method == 'POST' and hasattr(request.user, 'medico'):
        cita = Cita.objects.filter(id=cita_id, medico=request.user.medico).first()
        if cita:
            cita.atendida = True
            cita.save(update_fields=['atendida'])
            messages.success(request, 'Cita marcada como atendida.')
        else:
            messages.error(request, 'No se encontró la cita.')
    return redirect('mis_citas')

@login_required
def marcar_no_asistio(request, cita_id):
    if request.method == 'POST' and hasattr(request.user, 'medico'):
        cita = Cita.objects.filter(id=cita_id, medico=request.user.medico).first()
        if cita:
            cita.no_asistio = True
            cita.save(update_fields=['no_asistio'])
            messages.success(request, 'Cita marcada como "No asistió".')
        else:
            messages.error(request, 'No se encontró la cita.')
    return redirect('mis_citas')


@login_required
def eliminar_cita(request, cita_id):
    if request.user.is_superuser:
        return redirect('/admin/')
    es_medico = hasattr(request.user, 'medico')
    destino = 'mis_citas' if es_medico else 'reagendar_lista'

    if request.method == 'POST':
        if es_medico:
            cita = Cita.objects.filter(id=cita_id, medico=request.user.medico).first()
        else:
            cita = Cita.objects.filter(id=cita_id).first()
        if cita:
            cita.delete()
            messages.success(request, 'Cita eliminada correctamente.')
        else:
            messages.error(request, 'No se encontró la cita.')
    return redirect(destino)

@login_required
def reagendar_lista(request):
    if request.user.is_superuser:
        return redirect('/admin/')
    if hasattr(request.user, 'medico'):
        return redirect('mis_citas')

    q = request.GET.get('q', '').strip()
    fecha_txt = request.GET.get('fecha', '').strip()
    especialidad = request.GET.get('especialidad', '').strip()

    ahora = timezone.localtime()
    citas = (
        Cita.objects.filter(atendida=False)
        .filter(Q(fecha__gt=ahora.date()) | Q(fecha=ahora.date(), hora__gt=ahora.time()))
        .select_related('medico')
        .order_by('fecha', 'hora')
    )

    if q:
        if NOMBRE_VALIDO.fullmatch(q):
            citas = citas.filter(paciente__icontains=q)
        else:
            messages.error(request, 'El nombre solo puede tener letras y espacios.')
            q = ''

    if fecha_txt:
        try:
            fecha_busqueda = date.fromisoformat(fecha_txt)
            if fecha_busqueda > un_anio_despues(ahora.date()):
                messages.error(request, 'Solo se puede buscar dentro del próximo año.')
                fecha_txt = ''
            else:
                citas = citas.filter(fecha=fecha_busqueda)
        except ValueError:
            fecha_txt = ''

    if especialidad:
        citas = citas.filter(medico__especialidad=especialidad)

    especialidades = Medico.objects.values_list('especialidad', flat=True).distinct().order_by('especialidad')

    return render(request, 'citas/reagendar_lista.html', {
        'citas': citas,
        'q': q,
        'fecha': fecha_txt,
        'especialidad': especialidad,
        'especialidades': especialidades,
    })


@login_required
def reagendar_cita(request, cita_id):
    if request.user.is_superuser:
        return redirect('/admin/')
    if hasattr(request.user, 'medico'):
        cita = Cita.objects.filter(id=cita_id, medico=request.user.medico).first()
        destino = 'mis_citas'
    else:
        cita = Cita.objects.filter(id=cita_id).first()
        destino = 'reagendar_lista'

    if not cita:
        messages.error(request, 'No se encontró la cita.')
        return redirect(destino)

    ahora = timezone.localtime()
    if cita.fecha < ahora.date() or (cita.fecha == ahora.date() and cita.hora <= ahora.time()):
        messages.error(request, 'No se puede reagendar una cita pasada, genere una nueva cita.')
        return redirect(destino)

    if request.method == 'POST':
        try:
            fecha = date.fromisoformat(request.POST.get('fecha', ''))
            hora = time.fromisoformat(request.POST.get('hora', ''))
        except ValueError:
            messages.error(request, 'Fecha u hora no válidas.')
            return redirect('reagendar_cita', cita_id=cita.id)

        ahora = timezone.localtime()
        error = None
        if fecha < ahora.date():
            error = 'No se pueden agendar citas en fechas pasadas.'
        elif fecha == ahora.date() and hora <= ahora.time():
            error = 'La hora seleccionada ya pasó.'
        elif fecha > un_anio_despues(ahora.date()):
            error = 'Solo se pueden agendar citas dentro del próximo año.'
        elif not (HORA_INICIO <= hora <= HORA_FIN):
            error = 'Las citas solo se agendan de 07:00 a 20:00.'
        elif Cita.objects.filter(paciente__iexact=cita.paciente, fecha=fecha, hora=hora).exclude(id=cita.id).exists():
            error = 'El paciente ya tiene una cita en ese horario.'
        elif Cita.objects.filter(medico=cita.medico, fecha=fecha, hora=hora).exclude(id=cita.id).exists():
            error = 'Ese médico ya tiene una cita en ese horario.'

        if error:
            messages.error(request, error)
            return redirect('reagendar_cita', cita_id=cita.id)

        try:
            cita.fecha = fecha
            cita.hora = hora
            cita.atendida = False
            cita.no_asistio = False
            cita.save()
            messages.success(request, 'Cita reagendada correctamente.')
            return redirect(destino)
        except IntegrityError:
            messages.error(request, 'Ese médico ya tiene una cita en ese horario.')
        except DatabaseError:
            messages.error(request, 'No se pudo guardar el cambio. Intenta de nuevo.')
        return redirect('reagendar_cita', cita_id=cita.id)

    return render(request, 'citas/reagendar.html', {'cita': cita, 'horarios': HORARIOS, 'destino': destino})

def registro(request):
    return render(request, 'citas/registro_tipo.html')


def registro_doctor(request):
    if request.method == 'POST':
        form = RegistroDoctorForm(request.POST)
        if form.is_valid():
            try:
                with transaction.atomic():
                    usuario = form.save()
                    Medico.objects.create(
                        nombre=form.cleaned_data['nombre'],
                        especialidad=form.cleaned_data['especialidad'],
                        usuario=usuario,
                    )
                messages.success(request, 'Doctor registrado. Ya puedes iniciar sesión.')
                return redirect('login')
            except DatabaseError:
                messages.error(request, 'No se pudo completar el registro. Intenta de nuevo.')
    else:
        form = RegistroDoctorForm()
    return render(request, 'citas/registro_doctor.html', {'form': form})