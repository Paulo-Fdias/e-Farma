"""
Comando de gerenciamento para configurar o sistema de auditoria.
"""

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from Farmacia.audit_models import AuditLog
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    help = 'Configura o sistema de auditoria do SysFarma'

    def add_arguments(self, parser):
        parser.add_argument(
            '--clean',
            action='store_true',
            help='Limpa todos os logs de auditoria existentes',
        )
        parser.add_argument(
            '--demo',
            action='store_true',
            help='Cria logs de demonstração',
        )

    def handle(self, *args, **options):
        if options['clean']:
            self.clean_audit_logs()
        
        if options['demo']:
            self.create_demo_logs()
        
        self.stdout.write(
            self.style.SUCCESS('Sistema de auditoria configurado com sucesso!')
        )

    def clean_audit_logs(self):
        """Remove todos os logs de auditoria"""
        count = AuditLog.objects.count()
        AuditLog.objects.all().delete()
        self.stdout.write(
            self.style.WARNING(f'Removidos {count} logs de auditoria.')
        )

    def create_demo_logs(self):
        """Cria logs de demonstração para teste"""
        self.stdout.write('Criando logs de demonstração...')
        
        # Buscar usuários para usar nos demos
        users = list(User.objects.all()[:3])
        
        if not users:
            self.stdout.write(
                self.style.ERROR('Nenhum usuário encontrado. Execute manage.py configure_users primeiro.')
            )
            return
        
        demo_logs = [
            {
                'user': users[0] if len(users) > 0 else None,
                'action': 'CREATE',
                'entity': 'MEDICAMENTO',
                'description': 'Medicamento Dipirona cadastrado no sistema',
                'criticality': 'HIGH',
                'entity_name': 'Dipirona 500mg',
                'entity_id': '1',
                'success': True
            },
            {
                'user': users[1] if len(users) > 1 else users[0],
                'action': 'UPDATE',
                'entity': 'CLIENTE',
                'description': 'Dados do cliente João Silva atualizados',
                'criticality': 'MEDIUM',
                'entity_name': 'João Silva',
                'entity_id': '1',
                'success': True
            },
            {
                'user': users[0] if len(users) > 0 else None,
                'action': 'DELETE',
                'entity': 'MEDICAMENTO',
                'description': 'Medicamento Aspirina removido do estoque',
                'criticality': 'CRITICAL',
                'entity_name': 'Aspirina 100mg',
                'entity_id': '2',
                'success': True
            },
            {
                'user': users[2] if len(users) > 2 else users[0],
                'action': 'VIEW',
                'entity': 'RELATORIO',
                'description': 'Relatório de clientes e medicamentos acessado',
                'criticality': 'LOW',
                'success': True
            },
            {
                'user': users[1] if len(users) > 1 else users[0],
                'action': 'CREATE',
                'entity': 'PEDIDO',
                'description': 'Novo pedido registrado para cliente Maria Santos',
                'criticality': 'MEDIUM',
                'entity_name': 'Pedido #PED-001',
                'entity_id': 'PED-001',
                'success': True
            },
            {
                'user': None,
                'action': 'ACCESS_DENIED',
                'entity': 'SISTEMA',
                'description': 'Tentativa de acesso negado para área restrita',
                'criticality': 'MEDIUM',
                'success': False,
                'error_message': 'Usuário sem permissão para acessar área de gerenciamento'
            },
            {
                'user': users[0] if len(users) > 0 else None,
                'action': 'CREATE',
                'entity': 'USUARIO',
                'description': 'Novo usuário balconista criado no sistema',
                'criticality': 'CRITICAL',
                'entity_name': 'carlos.silva',
                'entity_id': '4',
                'success': True
            },
            {
                'user': users[1] if len(users) > 1 else users[0],
                'action': 'UPDATE',
                'entity': 'MEDICAMENTO',
                'description': 'Estoque do medicamento Paracetamol atualizado',
                'criticality': 'HIGH',
                'entity_name': 'Paracetamol 750mg',
                'entity_id': '3',
                'success': True
            }
        ]
        
        for i, log_data in enumerate(demo_logs):
            # Criar timestamp variado para simular atividade ao longo do tempo
            timestamp = timezone.now() - timezone.timedelta(
                days=i // 2, 
                hours=i * 2, 
                minutes=i * 15
            )
            
            AuditLog.objects.create(
                timestamp=timestamp,
                ip_address='127.0.0.1',
                user_agent='Mozilla/5.0 (Demo) SysFarma/1.0',
                session_key=f'demo_session_{i}',
                **log_data
            )
        
        self.stdout.write(
            self.style.SUCCESS(f'Criados {len(demo_logs)} logs de demonstração.')
        )

    def show_audit_stats(self):
        """Mostra estatísticas dos logs de auditoria"""
        total_logs = AuditLog.objects.count()
        critical_logs = AuditLog.objects.filter(criticality='CRITICAL').count()
        failed_operations = AuditLog.objects.filter(success=False).count()
        
        self.stdout.write('\n=== ESTATÍSTICAS DE AUDITORIA ===')
        self.stdout.write(f'Total de logs: {total_logs}')
        self.stdout.write(f'Logs críticos: {critical_logs}')
        self.stdout.write(f'Operações falhadas: {failed_operations}')
        
        # Operações por entidade
        from django.db.models import Count
        entity_stats = AuditLog.objects.values('entity').annotate(
            count=Count('entity')
        ).order_by('-count')
        
        self.stdout.write('\nOperações por entidade:')
        for stat in entity_stats:
            self.stdout.write(f"  {stat['entity']}: {stat['count']}")

    def handle(self, *args, **options):
        if options['clean']:
            self.clean_audit_logs()
        
        if options['demo']:
            self.create_demo_logs()
        
        # Sempre mostrar estatísticas no final
        self.show_audit_stats()
        
        self.stdout.write(
            self.style.SUCCESS('\nSistema de auditoria configurado com sucesso!')
        )