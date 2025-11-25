from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.core.paginator import Paginator
from django.db.models import Q, Count
from django.utils import timezone
from datetime import datetime, timedelta
from .notification_models import InternalNotification
from .notification_services import NotificationService, NotificationContext
from .decorators import gerente_required
import json


@login_required
def notification_center(request):
    """
    Centro de notificações do usuário
    """
    user = request.user
    
    # Filtros
    show_read = request.GET.get('show_read', 'false') == 'true'
    notification_type = request.GET.get('type', '')
    priority = request.GET.get('priority', '')
    
    # Query base
    notifications = NotificationService.get_user_notifications(user, unread_only=not show_read)
    
    # Aplicar filtros
    if notification_type:
        notifications = notifications.filter(notification_type=notification_type)
    
    if priority:
        notifications = notifications.filter(priority=priority)
    
    # Paginação
    paginator = Paginator(notifications, 20)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    
    # Estatísticas
    stats = {
        'total': NotificationService.get_user_notifications(user, unread_only=False).count(),
        'unread': NotificationService.get_notification_count(user, unread_only=True),
        'critical': NotificationService.get_user_notifications(user, unread_only=True).filter(priority='CRITICAL').count(),
        'today': NotificationService.get_user_notifications(user, unread_only=False).filter(
            created_at__date=timezone.now().date()
        ).count()
    }
    
    # Opções para filtros
    type_choices = InternalNotification.TYPE_CHOICES
    priority_choices = InternalNotification.PRIORITY_CHOICES
    
    context = {
        'page_obj': page_obj,
        'notifications': page_obj.object_list,
        'stats': stats,
        'show_read': show_read,
        'selected_type': notification_type,
        'selected_priority': priority,
        'type_choices': type_choices,
        'priority_choices': priority_choices,
    }
    
    return render(request, 'farmacia/notifications/notification_center.html', context)


@login_required
@require_POST
def mark_notification_read(request, notification_id):
    """
    Marca uma notificação específica como lida
    """
    notification = get_object_or_404(InternalNotification, id=notification_id)
    
    # Verifica se o usuário pode ver esta notificação
    if not notification.can_be_seen_by(request.user):
        return JsonResponse({'error': 'Acesso negado'}, status=403)
    
    if not notification.is_read:
        notification.mark_as_read(request.user)
    
    return JsonResponse({
        'success': True,
        'message': 'Notificação marcada como lida',
        'notification_id': str(notification_id)
    })


@login_required
@require_POST
def mark_all_notifications_read(request):
    """
    Marca todas as notificações do usuário como lidas
    """
    count = NotificationService.mark_all_as_read(request.user)
    
    return JsonResponse({
        'success': True,
        'message': f'{count} notificações marcadas como lidas',
        'count': count
    })


@login_required
def get_notification_count(request):
    """
    Retorna contagem de notificações não lidas (para AJAX)
    """
    count = NotificationService.get_notification_count(request.user, unread_only=True)
    critical_count = NotificationService.get_user_notifications(request.user, unread_only=True).filter(
        priority='CRITICAL'
    ).count()
    
    return JsonResponse({
        'unread_count': count,
        'critical_count': critical_count,
        'has_notifications': count > 0
    })


@login_required
def notification_dropdown(request):
    """
    Retorna as últimas notificações para dropdown (AJAX)
    """
    notifications = NotificationService.get_user_notifications(request.user, unread_only=True)[:5]
    
    notifications_data = []
    for notification in notifications:
        notifications_data.append({
            'id': str(notification.id),
            'title': notification.title,
            'message': notification.message[:100] + '...' if len(notification.message) > 100 else notification.message,
            'type': notification.notification_type,
            'priority': notification.priority,
            'priority_color': notification.get_priority_color(),
            'icon': notification.get_type_icon(),
            'time_ago': notification.get_time_ago(),
            'action_url': notification.action_url,
            'action_label': notification.action_label,
            'created_at': notification.created_at.isoformat()
        })
    
    return JsonResponse({
        'notifications': notifications_data,
        'count': len(notifications_data),
        'has_more': NotificationService.get_notification_count(request.user, unread_only=True) > 5
    })


@gerente_required
def notification_management(request):
    """
    Painel de gerenciamento de notificações (apenas gerentes)
    """
    # Estatísticas gerais
    stats = {
        'total_active': InternalNotification.objects.filter(is_active=True).count(),
        'total_unread': InternalNotification.objects.filter(is_read=False, is_active=True).count(),
        'critical_unread': InternalNotification.objects.filter(
            priority='CRITICAL', 
            is_read=False, 
            is_active=True
        ).count(),
        'today': InternalNotification.objects.filter(
            created_at__date=timezone.now().date()
        ).count()
    }
    
    # Notificações por tipo
    type_stats = InternalNotification.objects.filter(is_active=True).values(
        'notification_type'
    ).annotate(
        total=Count('id'),
        unread=Count('id', filter=Q(is_read=False))
    ).order_by('-total')
    
    # Notificações críticas recentes
    critical_notifications = InternalNotification.objects.filter(
        priority='CRITICAL',
        is_active=True,
        is_read=False
    ).order_by('-created_at')[:10]
    
    # Últimas verificações automáticas
    recent_checks = InternalNotification.objects.filter(
        notification_type__in=['STOCK_LOW', 'EXPIRY_WARNING', 'OUT_OF_STOCK'],
        created_at__gte=timezone.now() - timedelta(hours=24)
    ).values('notification_type').annotate(
        count=Count('id')
    ).order_by('-count')
    
    context = {
        'stats': stats,
        'type_stats': type_stats,
        'critical_notifications': critical_notifications,
        'recent_checks': recent_checks,
    }
    
    return render(request, 'farmacia/notifications/notification_management.html', context)


@gerente_required
@require_POST
def run_manual_checks(request):
    """
    Executa verificações manuais de notificações
    """
    try:
        results = NotificationService.run_daily_checks()
        
        total_alerts = sum([v for k, v in results.items() if k != 'cleanup_count'])
        
        if total_alerts > 0:
            messages.success(
                request, 
                f"Verificação concluída: {total_alerts} novos alertas criados"
            )
        else:
            messages.info(request, "Verificação concluída: nenhum novo alerta necessário")
        
        # Detalhes para o log
        details = []
        if results['stock_alerts'] > 0:
            details.append(f"{results['stock_alerts']} alertas de estoque baixo")
        if results['out_of_stock_alerts'] > 0:
            details.append(f"{results['out_of_stock_alerts']} alertas de falta de estoque")
        if results['expiry_alerts'] > 0:
            details.append(f"{results['expiry_alerts']} alertas de vencimento")
        if results['expired_alerts'] > 0:
            details.append(f"{results['expired_alerts']} alertas de medicamentos vencidos")
        
        if details:
            messages.info(request, "Detalhes: " + ", ".join(details))
        
    except Exception as e:
        messages.error(request, f"Erro ao executar verificações: {str(e)}")
    
    return redirect('notification_management')


@gerente_required
@require_POST
def create_system_notification(request):
    """
    Cria uma notificação manual do sistema
    """
    title = request.POST.get('title', '').strip()
    message = request.POST.get('message', '').strip()
    priority = request.POST.get('priority', 'MEDIUM')
    target_role = request.POST.get('target_role', 'ALL')
    expires_in_hours = request.POST.get('expires_in_hours')
    
    if not title or not message:
        messages.error(request, "Título e mensagem são obrigatórios")
        return redirect('notification_management')
    
    try:
        kwargs = {}
        
        # Define expiração se especificada
        if expires_in_hours:
            try:
                hours = int(expires_in_hours)
                kwargs['expires_at'] = timezone.now() + timedelta(hours=hours)
            except ValueError:
                messages.error(request, "Valor de expiração inválido")
                return redirect('notification_management')
        
        # Cria a notificação
        notification = NotificationService.create_system_alert(
            title=title,
            message=message,
            priority=priority,
            target_role=target_role,
            **kwargs
        )
        
        messages.success(request, f"Notificação '{title}' criada com sucesso")
        
    except Exception as e:
        messages.error(request, f"Erro ao criar notificação: {str(e)}")
    
    return redirect('notification_management')


@login_required
def notification_detail(request, notification_id):
    """
    Exibe detalhes de uma notificação específica
    """
    notification = get_object_or_404(InternalNotification, id=notification_id)
    
    # Verifica se o usuário pode ver esta notificação
    if not notification.can_be_seen_by(request.user):
        messages.error(request, "Você não tem permissão para ver esta notificação")
        return redirect('notification_center')
    
    # Marca como lida se ainda não foi
    if not notification.is_read:
        notification.mark_as_read(request.user)
    
    context = {
        'notification': notification,
    }
    
    return render(request, 'farmacia/notifications/notification_detail.html', context)


@login_required
@require_POST
def dismiss_notification(request, notification_id):
    """
    Dismisses (desativa) uma notificação
    """
    notification = get_object_or_404(InternalNotification, id=notification_id)
    
    # Verifica se o usuário pode ver/gerenciar esta notificação
    if not notification.can_be_seen_by(request.user):
        return JsonResponse({'error': 'Acesso negado'}, status=403)
    
    # Apenas gerentes podem desativar notificações ou o próprio usuário se for direcionada a ele
    if request.user.is_gerente() or notification.target_user == request.user:
        notification.is_active = False
        notification.save(update_fields=['is_active'])
        
        return JsonResponse({
            'success': True,
            'message': 'Notificação removida',
            'notification_id': str(notification_id)
        })
    
    return JsonResponse({'error': 'Permissão insuficiente'}, status=403)