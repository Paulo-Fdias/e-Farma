from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from usersApp.models import CustomUser


class Command(BaseCommand):
    help = 'Configura usuários existentes com os novos perfis'

    def handle(self, *args, **options):
        self.stdout.write('Configurando usuários existentes...')
        
        # Obter grupos
        grupo_gerente, _ = Group.objects.get_or_create(name='Gerentes')
        grupo_balconista, _ = Group.objects.get_or_create(name='Balconistas')
        
        # Verificar usuários existentes
        users = CustomUser.objects.all()
        self.stdout.write(f'Encontrados {users.count()} usuários')
        
        for user in users:
            self.stdout.write(f'Usuário: {user.username}, perfil atual: {user.perfil}, is_staff: {user.is_staff}, is_superuser: {user.is_superuser}')
        
        # Configurar superusers como gerentes
        superusers = CustomUser.objects.filter(is_superuser=True)
        for superuser in superusers:
            superuser.perfil = 'GERENTE'
            superuser.save()
            superuser.groups.clear()
            superuser.groups.add(grupo_gerente)
            self.stdout.write(f'Superuser {superuser.username} configurado como GERENTE')
        
        # Configurar staff (não superuser) como balconistas por padrão
        staff_users = CustomUser.objects.filter(is_staff=True, is_superuser=False)
        for staff_user in staff_users:
            if not staff_user.perfil:  # Se não tem perfil definido
                staff_user.perfil = 'BALCONISTA'
                staff_user.save()
                staff_user.groups.clear()
                staff_user.groups.add(grupo_balconista)
                self.stdout.write(f'Staff {staff_user.username} configurado como BALCONISTA')
        
        # Configurar usuários normais como balconistas por padrão
        normal_users = CustomUser.objects.filter(is_staff=False, is_superuser=False)
        for normal_user in normal_users:
            if not normal_user.perfil:  # Se não tem perfil definido
                normal_user.perfil = 'BALCONISTA'
                normal_user.save()
                normal_user.groups.clear()
                normal_user.groups.add(grupo_balconista)
                self.stdout.write(f'Usuário {normal_user.username} configurado como BALCONISTA')
        
        self.stdout.write(
            self.style.SUCCESS(
                'Configuração de usuários concluída!'
            )
        )