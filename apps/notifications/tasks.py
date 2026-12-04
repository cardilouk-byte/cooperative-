"""Envoi asynchrone via Celery : SMS, Email, WhatsApp, Push."""
from celery import shared_task


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_notification(self, notification_id: int):
    from .models import Notification
    notif = Notification.objects.get(pk=notification_id)
    try:
        if notif.channel == 'EMAIL':
            _send_email(notif)
        elif notif.channel == 'SMS':
            _send_sms(notif)
        elif notif.channel == 'WHATSAPP':
            _send_whatsapp(notif)
        else:
            _send_push(notif)
        from django.utils import timezone
        notif.delivered_at = timezone.now()
        notif.save(update_fields=['delivered_at'])
    except Exception as exc:
        raise self.retry(exc=exc)


def _send_email(notif):
    from django.core.mail import send_mail
    from django.conf import settings
    send_mail(notif.title, notif.body, settings.DEFAULT_FROM_EMAIL, [notif.user.email])


def _send_sms(notif):
    """A brancher sur un agregateur SMS local (Twilio / provider HA) via env vars."""
    import logging
    logging.getLogger('notifications').info('SMS queued to %s', notif.user.phone)


def _send_whatsapp(notif):
    import logging
    logging.getLogger('notifications').info('WhatsApp queued to %s', notif.user.phone)


def _send_push(notif):
    import logging
    logging.getLogger('notifications').info('Push queued for %s', notif.user.username)
