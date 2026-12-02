from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError


class PasswordResetForm(forms.Form):
    cpf = forms.CharField(
        label="CPF",
        max_length=11,
        widget=forms.TextInput(attrs={"inputmode": "numeric"}),
    )
    email = forms.EmailField(label="E-mail")
    new_password = forms.CharField(label="Nova senha", strip=False)
    confirm_new_password = forms.CharField(label="Confirmar nova senha", strip=False)

    def clean_cpf(self):
        cpf = self.cleaned_data["cpf"].strip()
        if not cpf.isdigit() or len(cpf) != 11:
            raise ValidationError("Informe um CPF com 11 números.")
        return cpf

    def clean(self):
        cleaned_data = super().clean()
        cpf = cleaned_data.get("cpf")
        email = cleaned_data.get("email")
        new_password = cleaned_data.get("new_password")
        confirm_new_password = cleaned_data.get("confirm_new_password")

        if cpf and email:
            user = get_user_model().objects.filter(
                username=cpf,
                email__iexact=email.strip(),
            ).first()
            if not user:
                self.add_error(None, "CPF e e-mail não correspondem a uma conta cadastrada.")
                return cleaned_data
            self.user = user

        if new_password and confirm_new_password:
            if new_password != confirm_new_password:
                self.add_error("confirm_new_password", "As novas senhas não coincidem.")
            elif hasattr(self, "user"):
                try:
                    validate_password(new_password, self.user)
                except ValidationError as error:
                    self.add_error("new_password", error)

        return cleaned_data
