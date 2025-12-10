from django.core.management.base import BaseCommand
from django.utils import timezone
from Farmacia.notification_services import NotificationService


class Command(BaseCommand):
    help = 'Executa verificações automáticas de notificações (estoque, vencimentos, etc.)'

    def add_arguments(self, parser):
        parser.add_argument(
            '--stock-threshold',
            type=int,
            default=10,
            help='Limite mínimo de estoque para alertas'
        )
        parser.add_argument(
            '--verbose',
            action='store_true',
            help='Exibe informações detalhadas'
        )

    def handle(self, *args, **options):
        start_time = timezone.now()
        
        if options['verbose']:
            self.stdout.write("Iniciando verificações automáticas de notificações...")
        
        try:
            # Executa todas as verificações
            results = NotificationService.run_daily_checks()
            
            # Calcula totais
            total_alerts = sum([v for k, v in results.items() if k != 'cleanup_count'])
            
            # Exibe resultados
            if options['verbose']:
                self.stdout.write(f"• Alertas de estoque baixo: {results['stock_alerts']}")
                self.stdout.write(f"• Alertas de falta de estoque: {results['out_of_stock_alerts']}")
                self.stdout.write(f"• Alertas de vencimento: {results['expiry_alerts']}")
                self.stdout.write(f"• Alertas de medicamentos vencidos: {results['expired_alerts']}")
                self.stdout.write(f"• Notificações expiradas removidas: {results['cleanup_count']}")
                self.stdout.write("")
            
            if total_alerts > 0:
                self.stdout.write(
                    self.style.SUCCESS(f'✓ Verificação concluída: {total_alerts} novos alertas criados')
                )
            else:
                self.stdout.write(
                    self.style.SUCCESS('✓ Verificação concluída: nenhum novo alerta necessário')
                )
            
            end_time = timezone.now()
            duration = (end_time - start_time).total_seconds()
            
            if options['verbose']:
                self.stdout.write(f"Tempo de execução: {duration:.2f} segundos")
            
        except Exception as e:
            self.stdout.write(
                self.style.ERROR(f'✗ Erro durante verificação: {str(e)}')
            )
            raise e