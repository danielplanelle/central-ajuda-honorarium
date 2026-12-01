import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand
from django.db import transaction


class Command(BaseCommand):
    help = "Cria o acesso administrativo da demonstração e desativa contas não autorizadas."

    usuario_do_projeto = "daniel.planelles"

    def handle(self, *args, **options):
        username = os.environ.get("DJANGO_SUPERUSER_USERNAME")
        email = os.environ.get("DJANGO_SUPERUSER_EMAIL")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD")

        if not all((username, email, password)):
            self.stdout.write(
                self.style.WARNING(
                    "Acesso de produção não configurado: defina as três variáveis "
                    "DJANGO_SUPERUSER_* no Render."
                )
            )
            return

        User = get_user_model()
        with transaction.atomic():
            usuario, criado = User.objects.get_or_create(
                username=username,
                defaults={"email": email},
            )
            usuario.email = email
            usuario.is_active = True
            usuario.is_staff = True
            usuario.is_superuser = True
            if criado:
                usuario.set_password(password)
            usuario.save()

            autorizados = {self.usuario_do_projeto, username}
            User.objects.filter(username=self.usuario_do_projeto).update(
                is_active=True,
                is_staff=True,
                is_superuser=True,
            )
            desativados = User.objects.exclude(username__in=autorizados).filter(
                is_active=True
            ).update(is_active=False)

        mensagem = "criado" if criado else "mantido"
        self.stdout.write(
            self.style.SUCCESS(
                f"Acesso de {username} {mensagem}; {desativados} conta(s) desativada(s)."
            )
        )
