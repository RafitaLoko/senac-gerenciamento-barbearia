from datetime import date

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.auth import update_session_auth_hash
from django.contrib.auth import get_user_model
from django.contrib.auth.views import LoginView
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.contrib.auth.models import Group



from django.contrib.auth.views import LoginView



from django.urls import reverse
from django.db.models import Count, Sum
from django.db.models.functions import TruncMonth
from django.utils import formats, timezone
from django.core.exceptions import ValidationError
from .models import Appointment, Service, Visitor
from app.forms.barbershop_forms import AppointmentForm, ServiceForm
from app.forms.change_password_form import ChangePasswordForm
from app.forms.create_visitor_form import CreateVisitorForm
from app.forms.password_reset_form import PasswordResetForm
from app.forms.user_forms import UserProfileForm
from app.decorators import admin_required, client_required, group_required


from .groups import USER_GROUP, ADMIN_GROUPS, is_admin_user



from uuid import uuid4


class RoleBasedLoginView(LoginView):
    template_name = "login.html"

    def get_success_url(self):
        redirect_url = self.get_redirect_url()
        if redirect_url:
            return redirect_url

        user = self.request.user
        if is_admin_user(user):
            return reverse("admin_painel")
        return reverse("dashboard_cliente")


@login_required
def dashboard(request):
    if is_admin_user(request.user):
        return redirect("admin_painel")
    appointments = Appointment.objects.filter(client=request.user)
    upcoming = appointments.exclude(status=Appointment.STATUS_CANCELLED).filter(
        date__gte=timezone.localdate()
    ).order_by("date", "time").first()
    return render(request, "dashboard.html", {
        "total": appointments.count(),
        "upcoming": upcoming,
    })


@client_required
def agendar(request):
    if request.method == "POST":
        form = AppointmentForm(request.POST)
        if form.is_valid():
            appointment = form.save(commit=False)
            appointment.client = request.user
            appointment.save()
            messages.success(request, "Agendamento confirmado!")
            return redirect("confirmacao", appointment_id=appointment.pk)
    else:
        form = AppointmentForm(initial={"service": request.GET.get("service")})
    return render(request, "agendar.html", {
        "form": form,
    })


@client_required
def servicos(request):
    return render(request, "servico.html", {"services": Service.objects.filter(active=True)})


@client_required
def meus_agendamentos(request):
    appointments = Appointment.objects.filter(client=request.user)
    return render(request, "agendamento.html", {"appointments": appointments})


@client_required
def cancelar_agendamento(request, appointment_id):
    appointment = get_object_or_404(Appointment, pk=appointment_id, client=request.user)
    if request.method == "POST" and appointment.status not in (
        Appointment.STATUS_CANCELLED,
        Appointment.STATUS_COMPLETED,
    ):
        appointment.status = Appointment.STATUS_CANCELLED
        appointment.save(update_fields=["status"])
        messages.success(request, "Agendamento cancelado.")
    return redirect("meus_agendamentos")


@client_required
def perfil(request):
    if request.method == "POST":
        form = UserProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, "Perfil atualizado.")
            return redirect("perfil")
    else:
        form = UserProfileForm(instance=request.user)
    return render(request, "perfil.html", {"form": form})


@client_required
def confirmacao(request, appointment_id):
    appointment = get_object_or_404(Appointment, pk=appointment_id, client=request.user)
    return render(request, "confirmacao.html", {"appointment": appointment})


def register(request):
    if request.method == "POST":
        form = CreateVisitorForm(request.POST)

        if form.is_valid():
            User = get_user_model()

            with transaction.atomic():
                user = User.objects.create_user(
                    username=form.cleaned_data["cpf"],
                    email=form.cleaned_data["email"],
                    password=form.cleaned_data["password"],
                )
                visitor = form.save(commit=False)
                visitor.user = user
                visitor.save()
                group, _ = Group.objects.get_or_create(name=USER_GROUP)
                user.groups.add(group)

            messages.success(request, "Cadastro realizado. Entre com sua conta.")
            return redirect("login")
    else:
        form = CreateVisitorForm()

    return render(request, "cadastro.html", {"form": form})


def reset_password(request):
    if request.method == "POST":
        form = PasswordResetForm(request.POST)
        if form.is_valid():
            user = form.user
            user.set_password(form.cleaned_data["new_password"])
            user.save(update_fields=["password"])
            messages.success(request, "Senha redefinida com sucesso. Entre com sua nova senha.")
            return redirect("login")
    else:
        form = PasswordResetForm()
    return render(request, "recuperar-senha.html", {"form": form})


@admin_required
def create_visitor(request):
    if request.method == 'POST':
        visitor_form = CreateVisitorForm(request.POST)
        
        if visitor_form.is_valid():
            User = get_user_model()

            with transaction.atomic():
                visitor = visitor_form.save(commit=False)
                visitor.ticket_number = str(uuid4())
                visitor.save()

                user = User.objects.create_user(
                    username=visitor.cpf,
                    email=visitor_form.cleaned_data["email"],
                    password=visitor_form.cleaned_data['password'],
                )
                visitor.user = user
                visitor.save(update_fields=['user'])
                group, _ = Group.objects.get_or_create(name=USER_GROUP)
                user.groups.add(group)

                
            return redirect('visitors')
    else:
        visitor_form = CreateVisitorForm()
        
    response = { 
        'form': visitor_form 
    }
        
    return render(request, 'create-visitor.html', response)

@group_required(USER_GROUP)
def change_password(request):
    if request.method == "POST":
        form = ChangePasswordForm(request.POST, user=request.user)

        if form.is_valid():
            request.user.set_password(form.cleaned_data["new_password"])
            request.user.save()
            update_session_auth_hash(request, request.user)
            messages.success(request, "Senha alterada com sucesso.")
            return redirect("perfil")
    else:
        form = ChangePasswordForm(user=request.user)

    return render(request, "change-password.html", {"form": form})





@admin_required
def admin_painel(request):
    visitantes = Visitor.objects.select_related("user").order_by("-id")[:10]

    return render(request, "admin.html", {
        "total_visitantes": Visitor.objects.count(),
        "visitantes": visitantes,
        "total_agendamentos": Appointment.objects.count(),
        "total_servicos": Service.objects.count(),
        "agendamentos_pendentes": Appointment.objects.filter(status=Appointment.STATUS_PENDING).count(),
    })



    return render(request, "admin.html", {"total_visitantes": Visitor.objects.count(), "visitantes": visitantes,
})


class CustomLoginView(LoginView):
    def get_success_url(self):
        redirect_url = self.get_redirect_url()
        if redirect_url:
            return redirect_url
        if is_admin_user(self.request.user):
            return reverse("admin_painel")
        return reverse("dashboard_cliente")




@group_required(*ADMIN_GROUPS)

@admin_required

def admin_agendamentos(request):
    if request.method == "POST":
        appointment = get_object_or_404(Appointment, pk=request.POST.get("appointment_id"))
        status = request.POST.get("status")
        if status in dict(Appointment.STATUS_CHOICES):
            appointment.status = status
            appointment.save(update_fields=["status"])
            messages.success(request, "Status do agendamento atualizado.")
    appointments = Appointment.objects.select_related("client", "service").all()
    return render(request, "admin_agendamentos.html", {
        "appointments": appointments,
        "status_choices": Appointment.STATUS_CHOICES,
    })


@admin_required
def admin_clientes(request):
    clients = get_user_model().objects.filter(groups__name=USER_GROUP).annotate(
        total_appointments=Count("appointments")
    ).distinct()
    return render(request, "cliente.html", {"clients": clients})


@admin_required
def admin_servicos(request):
    if request.method == "POST":
        form = ServiceForm(request.POST)
        if form.is_valid():
            form.save()
            messages.success(request, "Serviço cadastrado.")
            return redirect("admin_servicos")
    else:
        form = ServiceForm()
    return render(request, "admin_servicos.html", {
        "form": form,
        "services": Service.objects.all(),
    })


@admin_required
def admin_editar_servico(request, service_id):
    service = get_object_or_404(Service, pk=service_id)
    if request.method == "POST":
        form = ServiceForm(request.POST, instance=service)
        if form.is_valid():
            form.save()
            messages.success(request, "Serviço atualizado.")
            return redirect("admin_servicos")
    else:
        form = ServiceForm(instance=service)
    return render(request, "admin_servicos.html", {
        "form": form,
        "services": Service.objects.all(),
        "editing": service,
    })


@admin_required
def admin_excluir_servico(request, service_id):
    service = get_object_or_404(Service, pk=service_id)

    if request.method != "POST":
        return redirect("admin_servicos")

    if service.appointments.exists():
        messages.error(request, "Não é possível excluir um serviço com agendamentos.")
        return redirect("admin_servicos")

    try:
        service.delete()
    except ProtectedError:
        messages.error(request, "Não foi possível excluir o serviço. Verifique se existem agendamentos associados.")
        return redirect("admin_servicos")

    messages.success(request, "Serviço excluído.")
    return redirect("admin_servicos")


@admin_required
def admin_relatorios(request):
    by_status = Appointment.objects.values("status").annotate(total=Count("id")).order_by("status")
    completed_appointments = Appointment.objects.filter(
        status=Appointment.STATUS_COMPLETED
    )
    revenue = completed_appointments.aggregate(
        total=Sum("service__price")
    )["total"] or 0

    today = timezone.localdate()
    current_month_index = today.year * 12 + today.month - 1
    months = []
    for offset in range(11, -1, -1):
        year, month_index = divmod(current_month_index - offset, 12)
        months.append(date(year, month_index + 1, 1))

    monthly_totals = {
        (row["month"].year, row["month"].month): row["total"]
        for row in completed_appointments.filter(
            date__gte=months[0],
            date__lte=today,
        ).annotate(
            month=TruncMonth("date")
        ).values("month").annotate(
            total=Sum("service__price")
        )
    }
    monthly_revenue = [
        {
            "month": formats.date_format(month, "F Y"),
            "total": monthly_totals.get((month.year, month.month), 0),
        }
        for month in months
    ]
    return render(request, "relatorios.html", {
        "revenue": revenue,
        "monthly_revenue": monthly_revenue,
        "by_status": by_status,
        "total_agendamentos": Appointment.objects.count(),
    })


