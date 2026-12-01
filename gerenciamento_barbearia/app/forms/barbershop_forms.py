from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.contrib.auth import get_user_model

from app.models import Appointment, Service


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ["name", "description", "price", "duration_minutes", "professionals", "active"]
        labels = {
            "name": "Nome",
            "description": "Descrição",
            "price": "Preço (R$)",
            "duration_minutes": "Duração (minutos)",
            "professionals": "Profissionais responsáveis",
            "active": "Ativo",
        }
        widgets = {
            "professionals": forms.SelectMultiple(attrs={"size": "6"}),
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        if not name:
            raise ValidationError("Informe o nome do serviço.")
        return name

    def clean_price(self):
        price = self.cleaned_data["price"]
        if price <= 0:
            raise ValidationError("O preço deve ser maior que zero.")
        return price

    def clean_duration_minutes(self):
        duration = self.cleaned_data["duration_minutes"]
        if duration <= 0:
            raise ValidationError("A duração deve ser maior que zero.")
        return duration


class AppointmentForm(forms.ModelForm):
    service = forms.ModelChoiceField(
        queryset=Service.objects.none(),
        label="Serviço",
        empty_label="Selecione um serviço",
    )
    professional = forms.ModelChoiceField(
        queryset=get_user_model().objects.none(),
        label="Profissional",
        empty_label="Selecione um profissional",
        required=False,
    )

    class Meta:
        model = Appointment
        fields = ["service", "professional", "date", "time"]
        labels = {
            "service": "Serviço",
            "professional": "Profissional",
            "date": "Data",
            "time": "Horário",
        }
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "time": forms.TimeInput(attrs={"type": "time"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["service"].queryset = Service.objects.filter(active=True)
        self.fields["service"].label_from_instance = self.service_label
        selected_service = None
        if self.is_bound:
            selected_service = self.data.get("service")
        else:
            selected_service = self.initial.get("service")
        if selected_service:
            try:
                self.fields["professional"].queryset = get_user_model().objects.filter(
                    services__pk=int(selected_service)
                ).distinct()
            except (TypeError, ValueError):
                self.fields["professional"].queryset = get_user_model().objects.none()
        else:
            self.fields["professional"].queryset = get_user_model().objects.filter(
                services__isnull=False
            ).distinct()
        self.fields["professional"].label_from_instance = self.professional_label

    @staticmethod
    def service_label(service):
        price = f"{service.price:.2f}".replace(".", ",")
        return f"{service.name} - R$ {price}"

    @staticmethod
    def professional_label(professional):
        name = professional.get_full_name().strip()
        return name or professional.username

    def clean(self):
        cleaned_data = super().clean()
        service = cleaned_data.get("service")
        professional = cleaned_data.get("professional")
        if service and service.professionals.exists() and not professional:
            raise ValidationError(
                "Selecione o profissional responsável por este serviço."
            )
        if professional and service and not service.professionals.filter(pk=professional.pk).exists():
            raise ValidationError(
                "Selecione um profissional responsável por este serviço."
            )
        return cleaned_data

    def clean_date(self):
        date = self.cleaned_data["date"]
        if date < timezone.localdate():
            raise ValidationError("Selecione uma data futura.")
        return date
