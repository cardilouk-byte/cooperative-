from django.utils.deprecation import MiddlewareMixin
from .models import AuditLog, LoginHistory

AUDITED_METHODS = ('POST', 'PUT', 'PATCH', 'DELETE')
SKIP_PREFIXES = ('/static/', '/media/', '/healthz')


class AuditMiddleware(MiddlewareMixin):
    """Journalise toute requete qui modifie des donnees (POST/PUT/PATCH/DELETE)."""
    def process_response(self, request, response):
        try:
            if request.method in AUDITED_METHODS and \
               not any(request.path.startswith(p) for p in SKIP_PREFIXES):
                AuditLog.objects.create(
                    user=request.user if getattr(request, 'user', None)
                        and request.user.is_authenticated else None,
                    action=f'{request.method} {request.path}',
                    ip=self.get_ip(request),
                    user_agent=request.META.get('HTTP_USER_AGENT', '')[:500],
                    changes={'status': response.status_code},
                )
        except Exception:
            pass  # l'audit ne doit jamais casser la requete
        return response

    @staticmethod
    def get_ip(request):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        return xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR')


class SuspiciousActivityMiddleware(MiddlewareMixin):
    """Detection d'activite suspecte : echecs de connexion repetes par IP."""
    THRESHOLD = 8
    WINDOW = 300  # secondes

    def process_request(self, request):
        if request.path.startswith('/espace-membre/connexion') and request.method == 'POST':
            from django.utils import timezone
            recent_fail = LoginHistory.objects.filter(
                username_attempted=request.POST.get('username', '')[:150],
                success=False,
                created_at__gte=timezone.now() - timezone.timedelta(seconds=self.WINDOW),
            ).count()
            if recent_fail >= self.THRESHOLD:
                import logging
                logging.getLogger('security').warning(
                    'SUSPICIOUS: %s failed logins on %s',
                    recent_fail, self.get_ip(request))
                request.suspicious_activity = True

    @staticmethod
    def get_ip(request):
        xff = request.META.get('HTTP_X_FORWARDED_FOR')
        return xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR')
