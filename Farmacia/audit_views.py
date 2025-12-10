from django.shortcuts import render, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.generic import ListView, DetailView
from django.db.models import Q, Count
from django.utils import timezone
from django.http import JsonResponse, HttpResponse
from django.core.paginator import Paginator
from datetime import datetime, timedelta
import csv
import json

from .audit_models import AuditLog
from .decorators import gerente_required, GerenteRequiredMixin
from .audit_decorators import audit_view


class AuditLogListView(GerenteRequiredMixin, ListView):
    """
    View para listar logs de auditoria (apenas gerentes)
    """
    model = AuditLog
    template_name = 'farmacia/audit_logs.html'
    context_object_name = 'logs'
    paginate_by = 50
    
    def get_queryset(self):
        queryset = AuditLog.objects.select_related('user').all()
        
        # Filtros baseados nos parâmetros GET
        date_from = self.request.GET.get('date_from')
        date_to = self.request.GET.get('date_to')
        user_id = self.request.GET.get('user')
        action = self.request.GET.get('action')
        entity = self.request.GET.get('entity')
        criticality = self.request.GET.get('criticality')
        search = self.request.GET.get('search')
        
        if date_from:
            try:
                date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
                queryset = queryset.filter(timestamp__date__gte=date_from_obj)
            except ValueError:
                pass
        
        if date_to:
            try:
                date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
                queryset = queryset.filter(timestamp__date__lte=date_to_obj)
            except ValueError:
                pass
        
        if user_id:
            queryset = queryset.filter(user_id=user_id)
        
        if action:
            queryset = queryset.filter(action=action)
        
        if entity:
            queryset = queryset.filter(entity=entity)
        
        if criticality:
            queryset = queryset.filter(criticality=criticality)
        
        if search:
            queryset = queryset.filter(
                Q(description__icontains=search) |
                Q(entity_name__icontains=search) |
                Q(user__username__icontains=search)
            )
        
        return queryset.order_by('-timestamp')
    
    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        
        # Estatísticas para o dashboard
        today = timezone.now().date()
        week_ago = today - timedelta(days=7)
        
        context.update({
            'total_logs': AuditLog.objects.count(),
            'logs_today': AuditLog.objects.filter(timestamp__date=today).count(),
            'logs_this_week': AuditLog.objects.filter(timestamp__date__gte=week_ago).count(),
            'critical_logs': AuditLog.objects.filter(criticality='CRITICAL').count(),
            
            # Opções para filtros
            'action_choices': AuditLog.ACTION_CHOICES,
            'entity_choices': AuditLog.ENTITY_CHOICES,
            'criticality_choices': AuditLog.CRITICALITY_CHOICES,
            
            # Valores atuais dos filtros
            'current_filters': {
                'date_from': self.request.GET.get('date_from', ''),
                'date_to': self.request.GET.get('date_to', ''),
                'user': self.request.GET.get('user', ''),
                'action': self.request.GET.get('action', ''),
                'entity': self.request.GET.get('entity', ''),
                'criticality': self.request.GET.get('criticality', ''),
                'search': self.request.GET.get('search', ''),
            }
        })
        
        return context


class AuditLogDetailView(GerenteRequiredMixin, DetailView):
    """
    View para ver detalhes de um log específico
    """
    model = AuditLog
    template_name = 'farmacia/audit_log_detail.html'
    context_object_name = 'log'


@gerente_required
@audit_view('RELATORIO', 'LOW')
def audit_dashboard(request):
    """
    Dashboard principal de auditoria para gerentes
    """
    # Estatísticas gerais
    today = timezone.now().date()
    week_ago = today - timedelta(days=7)
    month_ago = today - timedelta(days=30)
    
    stats = {
        'total_logs': AuditLog.objects.count(),
        'logs_today': AuditLog.objects.filter(timestamp__date=today).count(),
        'logs_this_week': AuditLog.objects.filter(timestamp__date__gte=week_ago).count(),
        'logs_this_month': AuditLog.objects.filter(timestamp__date__gte=month_ago).count(),
        'critical_logs': AuditLog.objects.filter(criticality='CRITICAL').count(),
        'failed_operations': AuditLog.objects.filter(success=False).count(),
    }
    
    # Operações por tipo
    operations_by_action = AuditLog.objects.filter(
        timestamp__date__gte=week_ago
    ).values('action').annotate(count=Count('action')).order_by('-count')
    
    # Operações por entidade
    operations_by_entity = AuditLog.objects.filter(
        timestamp__date__gte=week_ago
    ).values('entity').annotate(count=Count('entity')).order_by('-count')
    
    # Usuários mais ativos
    most_active_users = AuditLog.objects.filter(
        timestamp__date__gte=week_ago,
        user__isnull=False
    ).values('user__username').annotate(count=Count('user')).order_by('-count')[:10]
    
    # Logs críticos recentes
    critical_logs = AuditLog.objects.filter(
        criticality__in=['HIGH', 'CRITICAL']
    ).select_related('user').order_by('-timestamp')[:10]
    
    # Logs de falha recentes
    failed_logs = AuditLog.objects.filter(
        success=False
    ).select_related('user').order_by('-timestamp')[:10]
    
    context = {
        'stats': stats,
        'operations_by_action': operations_by_action,
        'operations_by_entity': operations_by_entity,
        'most_active_users': most_active_users,
        'critical_logs': critical_logs,
        'failed_logs': failed_logs,
    }
    
    return render(request, 'farmacia/audit_dashboard.html', context)


@gerente_required
def audit_export_csv(request):
    """
    Exportar logs de auditoria para CSV
    """
    # Aplicar os mesmos filtros da listagem
    queryset = AuditLog.objects.select_related('user').all()
    
    # Aplicar filtros se existirem
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    action = request.GET.get('action')
    entity = request.GET.get('entity')
    
    if date_from:
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d').date()
            queryset = queryset.filter(timestamp__date__gte=date_from_obj)
        except ValueError:
            pass
    
    if date_to:
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d').date()
            queryset = queryset.filter(timestamp__date__lte=date_to_obj)
        except ValueError:
            pass
    
    if action:
        queryset = queryset.filter(action=action)
    
    if entity:
        queryset = queryset.filter(entity=entity)
    
    # Limitar a 10000 registros para evitar problemas de memória
    queryset = queryset.order_by('-timestamp')[:10000]
    
    # Criar resposta CSV
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="audit_logs_{today.strftime("%Y%m%d")}.csv"'
    
    # Adicionar BOM para UTF-8 (para abrir corretamente no Excel)
    response.write('\ufeff')
    
    writer = csv.writer(response)
    
    # Cabeçalho
    writer.writerow([
        'Data/Hora',
        'Usuário',
        'Ação',
        'Entidade',
        'ID da Entidade',
        'Descrição',
        'Criticidade',
        'Sucesso',
        'IP',
        'Erro'
    ])
    
    # Dados
    for log in queryset:
        writer.writerow([
            log.timestamp.strftime('%d/%m/%Y %H:%M:%S'),
            log.user.username if log.user else 'Sistema',
            log.get_action_display(),
            log.get_entity_display(),
            log.entity_id or '',
            log.description,
            log.get_criticality_display(),
            'Sim' if log.success else 'Não',
            log.ip_address or '',
            log.error_message or ''
        ])
    
    # Registrar a exportação
    AuditLog.log_operation(
        user=request.user,
        action='VIEW',
        entity='RELATORIO',
        description=f"Exportação de logs de auditoria (CSV) - {queryset.count()} registros",
        criticality='MEDIUM'
    )
    
    return response


@gerente_required
def audit_stats_api(request):
    """
    API para estatísticas de auditoria (para gráficos)
    """
    days = int(request.GET.get('days', 30))
    start_date = timezone.now().date() - timedelta(days=days)
    
    # Operações por dia
    daily_stats = []
    current_date = start_date
    today = timezone.now().date()
    
    while current_date <= today:
        count = AuditLog.objects.filter(timestamp__date=current_date).count()
        daily_stats.append({
            'date': current_date.strftime('%Y-%m-%d'),
            'count': count
        })
        current_date += timedelta(days=1)
    
    # Operações por tipo
    action_stats = list(AuditLog.objects.filter(
        timestamp__date__gte=start_date
    ).values('action').annotate(count=Count('action')))
    
    # Operações por entidade
    entity_stats = list(AuditLog.objects.filter(
        timestamp__date__gte=start_date
    ).values('entity').annotate(count=Count('entity')))
    
    return JsonResponse({
        'daily_stats': daily_stats,
        'action_stats': action_stats,
        'entity_stats': entity_stats,
    })


@gerente_required
def audit_user_activity(request, user_id):
    """
    Atividade específica de um usuário
    """
    from django.contrib.auth import get_user_model
    User = get_user_model()
    
    user = get_object_or_404(User, id=user_id)
    logs = AuditLog.objects.filter(user=user).order_by('-timestamp')[:100]
    
    context = {
        'target_user': user,
        'logs': logs,
        'total_operations': AuditLog.objects.filter(user=user).count(),
        'recent_operations': logs[:10],
    }
    
    return render(request, 'farmacia/audit_user_activity.html', context)