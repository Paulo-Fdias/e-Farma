from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from usersApp.models import CustomUser


class Command(BaseCommand):
    help = 'Configura grupos e permissões baseados nos perfis de acesso'

    def handle(self, *args, **options):
        self.stdout.write('Configurando grupos e permissões...')
        
        # Criar grupos
        grupo_gerente, created = Group.objects.get_or_create(name='Gerentes')
        grupo_balconista, created = Group.objects.get_or_create(name='Balconistas')
        
        if created:
            self.stdout.write(f'Grupo criado: {grupo_gerente.name}')
        
        if created:
            self.stdout.write(f'Grupo criado: {grupo_balconista.name}')

        # Obter permissões customizadas do modelo CustomUser
        content_type = ContentType.objects.get_for_model(CustomUser)
        
        # Permissões para Gerentes
        perm_manage_users = Permission.objects.get(
            codename='can_manage_users',
            content_type=content_type
        )
        perm_view_reports = Permission.objects.get(
            codename='can_view_reports',
            content_type=content_type
        )
        perm_manage_stock = Permission.objects.get(
            codename='can_manage_stock',
            content_type=content_type
        )
        perm_register_deliveries = Permission.objects.get(
            codename='can_register_deliveries',
            content_type=content_type
        )
        perm_consult_data = Permission.objects.get(
            codename='can_consult_data',
            content_type=content_type
        )

        # Atribuir permissões aos grupos
        # Gerentes têm todas as permissões
        grupo_gerente.permissions.set([
            perm_manage_users,
            perm_view_reports,
            perm_manage_stock,
            perm_register_deliveries,
            perm_consult_data
        ])
        
        # Balconistas têm apenas permissões específicas
        grupo_balconista.permissions.set([
            perm_register_deliveries,
            perm_consult_data
        ])

        self.stdout.write('Permissões atribuídas aos grupos.')

        # Atribuir usuários existentes aos grupos baseado no perfil
        gerentes = CustomUser.objects.filter(perfil='GERENTE')
        balconistas = CustomUser.objects.filter(perfil='BALCONISTA')

        for gerente in gerentes:
            gerente.groups.clear()
            gerente.groups.add(grupo_gerente)
            
        for balconista in balconistas:
            balconista.groups.clear()
            balconista.groups.add(grupo_balconista)

        self.stdout.write(
            self.style.SUCCESS(
                f'Configuração concluída! '
                f'{gerentes.count()} gerentes e {balconistas.count()} balconistas atualizados.'
            )
        )