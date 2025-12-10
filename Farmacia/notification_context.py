from .notification_services import NotificationContext


def notifications_context(request):
    """
    Context processor para adicionar notificações em todos os templates
    """
    if not request.user.is_authenticated:
        return {
            'user_notifications': {
                'notifications': [],
                'unread_count': 0,
                'critical_count': 0,
                'has_notifications': False,
                'latest_notifications': []
            }
        }
    
    return {
        'user_notifications': NotificationContext.get_context(request.user)
    }