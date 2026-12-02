from django import forms
from django.core.exceptions import ValidationError
from django.utils import timezone

from app.models import Appointment, Service


class ServiceForm(forms.ModelForm):
    class Meta:
        model = Service
        fields = ["name", "description", "price", "duration_minutes", "active"]
        labels = {
            "name": "Nome",
            "description": "Descrição",
            "price": "Preço (R$)",
            "duration_minutes": "Duração (minutos)",
            "active": "Ativo",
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

    class Meta:
        model = Appointment
        fields = ["service", "date", "time"]
        labels = {
            "service": "Serviço",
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

    @staticmethod
    def service_label(service):
        price = f"{service.price:.2f}".replace(".", ",")
        return f"{service.name} - R$ {price}"

    def clean_date(self):
        date = self.cleaned_data["date"]
        if date < timezone.localdate():
            raise ValidationError("Selecione uma data futura.")
        return date

    def clean(self):
        cleaned_data = super().clean()
        service = cleaned_data.get("service")
        date = cleaned_data.get("date")
        time = cleaned_data.get("time")

        if service and date and time:
            if date == timezone.localdate() and time <= timezone.localtime().replace(tzinfo=None).time():
                self.add_error("time", "Selecione um horário futuro.")
                return cleaned_data

            reserved = Appointment.objects.filter(
                service=service,
                date=date,
                time=time,
            ).exclude(status=Appointment.STATUS_CANCELLED).exists()
            if reserved:
                self.add_error("time", "Este horário já está reservado para o serviço escolhido.")

        return cleaned_data
