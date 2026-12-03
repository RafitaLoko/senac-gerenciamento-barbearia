from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from datetime import date, timedelta, time
from decimal import Decimal

from app.forms.authentication_form import CpfAuthenticationForm
from app.forms.change_password_form import ChangePasswordForm
from app.forms.create_visitor_form import CreateVisitorForm
from app.groups import ADMIN_GROUP, ADMIN_GROUPS, USER_GROUP
from app.models import Appointment, Service, Visitor


class UserTypesTests(TestCase):
    def test_required_groups_exist(self):
        self.assertTrue(Group.objects.filter(name=ADMIN_GROUP).exists())
        self.assertTrue(Group.objects.filter(name=USER_GROUP).exists())

    def test_users_can_belong_to_each_type(self):
        user = get_user_model().objects.create_user(
            username='testecpf',
            password='senhaSegura123',
        )

        admin = get_user_model().objects.create_user(
            username='admincpf',
            password='senhaSegura123',
        )

        user.groups.add(Group.objects.get(name=USER_GROUP))
        admin.groups.add(Group.objects.get(name=ADMIN_GROUP))

        self.assertTrue(user.groups.filter(name=USER_GROUP).exists())
        self.assertTrue(admin.groups.filter(name=ADMIN_GROUP).exists())


class DashboardTests(TestCase):
    def test_home_shows_login_to_anonymous_users(self):
        response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h1>Entrar</h1>")

    def test_login_page_uses_base_template(self):
        response = self.client.get("/login/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "<h1>Entrar</h1>")
        self.assertContains(response, 'href="/static/visitors/css/style.css"')
        self.assertContains(response, 'href="/cadastro/">Cadastrar-se</a>')
        self.assert_guest_client_navigation(response)

    def test_registration_page_shows_public_header_navigation(self):
        response = self.client.get("/cadastro/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'href="/login/">Entrar</a>')
        self.assertContains(response, 'href="/cadastro/">Cadastrar-se</a>')
        self.assert_guest_client_navigation(response)

    def assert_guest_client_navigation(self, response):
        for href, label in (
            ("/dashboard/", "Início"),
            ("/servicos/", "Serviços"),
            ("/agendar/", "Agendar"),
            ("/meus-agendamentos/", "Meus Agendamentos"),
            ("/perfil/", "Perfil"),
            ("/logout/", "Sair"),
        ):
            with self.subTest(label=label):
                self.assertContains(response, f'href="{href}">{label}')


    def test_authenticated_user_can_open_dashboard(self):
        user = get_user_model().objects.create_user(
            username="cliente",
            password="senhaSegura123",
        )
        self.client.force_login(user)

        response = self.client.get("/dashboard/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bem-vindo, cliente!")
        self.assertContains(response, 'href="/static/visitors/css/style.css"')

    def test_authenticated_client_can_open_booking_page(self):
        user = get_user_model().objects.create_user(
            username="cliente",
            password="senhaSegura123",
        )
        self.client.force_login(user)

        response = self.client.get("/agendar/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Agende seu horário")
        for service_option in (
            "Corte - R$ 30,00",
            "Barba - R$ 20,00",
            "Sobrancelha - R$ 10,00",
            "Conjunto (corte, barba e sobrancelha) - R$ 60,00",
            "Limpeza de pele - R$ 25,00",
            "Platinado/Luzes - R$ 150,00",
        ):
            with self.subTest(service=service_option):
                self.assertContains(response, service_option)


class PasswordInputTests(TestCase):
    def test_login_password_uses_masked_input(self):
        password_field = CpfAuthenticationForm().fields["password"]

        self.assertEqual(password_field.widget.input_type, "password")
        self.assertEqual(
            password_field.widget.attrs["autocomplete"],
            "off",
        )

    def test_change_password_fields_use_masked_inputs_without_autofill(self):
        form = ChangePasswordForm()

        for field_name in (
            "current_password",
            "new_password",
            "confirm_new_password",
        ):
            with self.subTest(field=field_name):
                field = form.fields[field_name]
                self.assertEqual(field.widget.input_type, "password")
                self.assertEqual(field.widget.attrs["autocomplete"], "off")

    def test_registration_passwords_use_masked_inputs(self):
        form = CreateVisitorForm()

        for field_name in ("password", "confirm_password"):
            with self.subTest(field=field_name):
                self.assertEqual(form.fields[field_name].widget.input_type, "password")


class RoleLoginTests(TestCase):
    def test_client_login_redirects_to_dashboard(self):
        user = get_user_model().objects.create_user(
            username="clientecpf",
            password="senhaSegura123",
        )
        user.groups.add(Group.objects.get(name=USER_GROUP))

        response = self.client.post(
            "/login/",
            {"username": "clientecpf", "password": "senhaSegura123"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/dashboard/")

    def test_admin_login_redirects_to_admin_panel(self):
        admin = get_user_model().objects.create_user(
            username="admincpf",
            password="senhaSegura123",
        )
        admin.groups.add(Group.objects.get(name=ADMIN_GROUP))

        response = self.client.post(
            "/login/",
            {"username": "admincpf", "password": "senhaSegura123"},
        )

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, "/admin-painel/")

    def test_client_can_log_in_using_email(self):
        user = get_user_model().objects.create_user(
            username="12345678901",
            email="cliente@example.com",
            password="senhaSegura123",
        )
        user.groups.add(Group.objects.get(name=USER_GROUP))

        response = self.client.post(
            "/login/",
            {"username": "CLIENTE@example.com", "password": "senhaSegura123"},
        )

        self.assertRedirects(response, "/dashboard/", fetch_redirect_response=False)


class RegistrationTests(TestCase):
    def test_client_registration_persists_account_and_visitor_then_redirects_to_login(self):
        response = self.client.post(
            "/cadastro/",
            {
                "cpf": "12345678901",
                "email": "cliente@example.com",
                "password": "Corte!Seguro2026",
                "confirm_password": "Corte!Seguro2026",
            },
        )

        self.assertRedirects(response, "/login/", fetch_redirect_response=False)
        user = get_user_model().objects.get(username="12345678901")
        visitor = Visitor.objects.get(cpf="12345678901")
        self.assertEqual(visitor.user, user)
        self.assertEqual(user.email, "cliente@example.com")
        self.assertTrue(user.groups.filter(name=USER_GROUP).exists())
        self.assertTrue(user.check_password("Corte!Seguro2026"))

        login_response = self.client.post(
            "/login/",
            {"username": "12345678901", "password": "Corte!Seguro2026"},
        )
        self.assertRedirects(
            login_response,
            "/dashboard/",
            fetch_redirect_response=False,
        )

    def test_registration_rejects_an_existing_account_cpf(self):
        get_user_model().objects.create_user(
            username="12345678901",
            password="Corte!Seguro2026",
        )

        response = self.client.post(
            "/cadastro/",
            {
                "cpf": "12345678901",
                "email": "cliente@example.com",
                "password": "Outro!Seguro2026",
                "confirm_password": "Outro!Seguro2026",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Já existe uma conta cadastrada com esse CPF.")
        self.assertEqual(get_user_model().objects.filter(username="12345678901").count(), 1)

    def test_registration_rejects_invalid_cpf_and_duplicate_email(self):
        get_user_model().objects.create_user(
            username="11111111111",
            email="existente@example.com",
            password="SenhaSegura123",
        )

        invalid_cpf_response = self.client.post(
            "/cadastro/",
            {
                "cpf": "123",
                "email": "novo@example.com",
                "password": "Corte!Seguro2026",
                "confirm_password": "Corte!Seguro2026",
            },
        )
        self.assertContains(invalid_cpf_response, "Informe um CPF com 11 números.")

        duplicate_email_response = self.client.post(
            "/cadastro/",
            {
                "cpf": "22222222222",
                "email": "EXISTENTE@example.com",
                "password": "Corte!Seguro2026",
                "confirm_password": "Corte!Seguro2026",
            },
        )
        self.assertContains(
            duplicate_email_response,
            "Já existe uma conta cadastrada com esse e-mail.",
        )


class PasswordRecoveryTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="12345678901",
            email="cliente@example.com",
            password="SenhaAntiga!2026",
        )

    def test_login_shows_password_label_and_recovery_link(self):
        response = self.client.get("/login/")
        self.assertContains(response, "Senha:")
        self.assertContains(response, "Esqueci minha senha")
        self.assertContains(response, "/recuperar-senha/")

    def test_password_can_be_reset_with_matching_cpf_and_email(self):
        response = self.client.post(
            "/recuperar-senha/",
            {
                "cpf": "12345678901",
                "email": "cliente@example.com",
                "new_password": "NovaSenha!2026",
                "confirm_new_password": "NovaSenha!2026",
            },
        )
        self.assertRedirects(response, "/login/", fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NovaSenha!2026"))

    def test_password_recovery_rejects_mismatched_identity(self):
        response = self.client.post(
            "/recuperar-senha/",
            {
                "cpf": "12345678901",
                "email": "outro@example.com",
                "new_password": "NovaSenha!2026",
                "confirm_new_password": "NovaSenha!2026",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "CPF e e-mail não correspondem a uma conta cadastrada.",
        )

    def test_password_recovery_rejects_different_confirm_password(self):
        response = self.client.post(
            "/recuperar-senha/",
            {
                "cpf": "12345678901",
                "email": "cliente@example.com",
                "new_password": "NovaSenha!2026",
                "confirm_new_password": "SenhaDiferente!2026",
            },
        )
        self.assertContains(response, "As novas senhas não coincidem.")


class AppointmentConflictTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="cliente",
            password="senhaSegura123",
        )
        self.user.groups.add(Group.objects.get(name=USER_GROUP))
        self.client.force_login(self.user)
        self.service = Service.objects.filter(active=True).first()

    def test_booking_preselects_service_from_query_parameter(self):
        response = self.client.get(
            "/agendar/",
            {"service": str(self.service.pk)},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            f'<option value="{self.service.pk}" selected>',
            html=False,
        )

    def test_service_card_links_to_booking_with_selected_service(self):
        response = self.client.get("/servicos/")

        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            f'href="/agendar/?service={self.service.pk}"',
        )

    def test_duplicate_service_slot_is_rejected(self):
        booking_date = date.today() + timedelta(days=3)
        booking_time = time(hour=14, minute=30)
        Appointment.objects.create(
            client=self.user,
            service=self.service,
            date=booking_date,
            time=booking_time,
        )

        response = self.client.post(
            "/agendar/",
            {
                "service": str(self.service.pk),
                "date": booking_date.isoformat(),
                "time": booking_time.strftime("%H:%M"),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Este horário já está reservado para o serviço escolhido.",
        )


class ProfileValidationTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="cliente",
            email="cliente@example.com",
            password="senhaSegura123",
        )
        self.client.force_login(self.user)

    def test_profile_update_saves_validated_name_and_email(self):
        response = self.client.post(
            "/perfil/",
            {"first_name": "Lucas", "email": "lucas@example.com"},
        )

        self.assertRedirects(response, "/perfil/", fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Lucas")
        self.assertEqual(self.user.email, "lucas@example.com")

    def test_profile_rejects_email_used_by_another_user(self):
        get_user_model().objects.create_user(
            username="outro",
            email="outro@example.com",
            password="senhaSegura123",
        )

        response = self.client.post(
            "/perfil/",
            {"first_name": "Lucas", "email": "OUTRO@example.com"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Este e-mail já está sendo usado por outra conta.")
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "cliente@example.com")


class ServiceCrudTests(TestCase):
    def setUp(self):
        admin = get_user_model().objects.create_user(
            username="admin",
            password="senhaSegura123",
        )
        admin.groups.add(Group.objects.get(name=ADMIN_GROUP))
        self.client.force_login(admin)

    def test_admin_can_create_read_update_and_delete_service(self):
        create_response = self.client.post(
            "/admin/servicos/",
            {
                "name": "Serviço de teste",
                "description": "Corte tradicional",
                "price": "35.00",
                "duration_minutes": "30",
                "active": "on",
            },
        )
        self.assertRedirects(
            create_response,
            "/admin/servicos/",
            fetch_redirect_response=False,
        )
        service = Service.objects.get(name="Serviço de teste")

        read_response = self.client.get("/admin/servicos/")
        self.assertContains(read_response, "Serviço de teste")
        self.assertContains(
            read_response,
            "Tem certeza de que deseja excluir permanentemente este serviço?",
        )

        update_response = self.client.post(
            f"/admin/servicos/{service.pk}/editar/",
            {
                "name": "Corte premium",
                "description": "Corte atualizado",
                "price": "45.00",
                "duration_minutes": "45",
                "active": "on",
            },
        )
        self.assertRedirects(
            update_response,
            "/admin/servicos/",
            fetch_redirect_response=False,
        )
        service.refresh_from_db()
        self.assertEqual(service.name, "Corte premium")
        self.assertEqual(service.price, 45)

        delete_response = self.client.post(
            f"/admin/servicos/{service.pk}/excluir/"
        )
        self.assertRedirects(
            delete_response,
            "/admin/servicos/",
            fetch_redirect_response=False,
        )
        self.assertFalse(Service.objects.filter(pk=service.pk).exists())

    def test_admin_cannot_create_service_with_nonpositive_price_or_duration(self):
        existing_service_count = Service.objects.count()
        response = self.client.post(
            "/admin/servicos/",
            {
                "name": "Serviço inválido",
                "description": "",
                "price": "0",
                "duration_minutes": "0",
                "active": "on",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "O preço deve ser maior que zero.")
        self.assertContains(response, "A duração deve ser maior que zero.")
        self.assertEqual(Service.objects.count(), existing_service_count)
        self.assertFalse(Service.objects.filter(name="Serviço inválido").exists())


class AdminPanelTests(TestCase):
    def test_admin_group_names_can_open_admin_panel(self):
        for index, group_name in enumerate(ADMIN_GROUPS):
            with self.subTest(group_name=group_name):
                admin = get_user_model().objects.create_user(
                    username=f"admin{index}",
                    password="senhaSegura123",
                )
                admin.groups.add(Group.objects.get(name=group_name))
                self.client.force_login(admin)

                response = self.client.get("/admin-painel/")

                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'class="visitor-table"')

    def test_admin_panel_remains_restricted_to_admin_groups(self):
        user = get_user_model().objects.create_user(
            username="cliente",
            password="senhaSegura123",
        )
        user.groups.add(Group.objects.get(name=USER_GROUP))
        self.client.force_login(user)

        response = self.client.get("/admin-painel/")

        self.assertEqual(response.status_code, 403)


class ChangePasswordTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="cliente-senha",
            password="SenhaAntiga!2026",
        )
        self.user.groups.add(Group.objects.get(name=USER_GROUP))
        self.client.force_login(self.user)

    def test_password_change_saves_a_hashed_password(self):
        response = self.client.post(
            "/alterar-senha/",
            {
                "current_password": "SenhaAntiga!2026",
                "new_password": "SenhaNova!2026",
                "confirm_new_password": "SenhaNova!2026",
            },
        )

        self.assertRedirects(response, "/perfil/", fetch_redirect_response=False)
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("SenhaNova!2026"))
        self.assertNotEqual(self.user.password, "SenhaNova!2026")


class AdminReportTests(TestCase):
    def setUp(self):
        self.admin = get_user_model().objects.create_superuser(
            username="admin-relatorios",
            password="SenhaAdmin!2026",
        )
        self.client.force_login(self.admin)
        self.service = Service.objects.create(
            name="Serviço para relatório",
            price="35.00",
        )

    def test_report_sums_completed_appointments_by_month(self):
        today = date.today()
        current_month = today.replace(day=1)
        previous_month_index = today.year * 12 + today.month - 2
        previous_year, previous_month_index = divmod(previous_month_index, 12)
        previous_month = date(previous_year, previous_month_index + 1, 1)

        def create_appointment(appointment_date, status):
            Appointment.objects.create(
                client=self.admin,
                service=self.service,
                date=appointment_date,
                time=time(hour=10),
                status=status,
            )

        create_appointment(current_month, Appointment.STATUS_COMPLETED)
        create_appointment(current_month, Appointment.STATUS_COMPLETED)
        create_appointment(previous_month, Appointment.STATUS_COMPLETED)
        create_appointment(current_month, Appointment.STATUS_CANCELLED)

        response = self.client.get("/admin/relatorios/")

        self.assertEqual(response.status_code, 200)
        monthly_revenue = response.context["monthly_revenue"]
        self.assertEqual(monthly_revenue[-1]["total"], Decimal("70.00"))
        self.assertEqual(monthly_revenue[-2]["total"], Decimal("35.00"))
        self.assertEqual(response.context["revenue"], Decimal("105.00"))
        self.assertContains(response, "Ganhos por mês (últimos 12 meses)")
