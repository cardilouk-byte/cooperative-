from django.contrib import admin
from .models import Notification, NotificationPreference
admin.site.register(Notification, list_display=('user', 'channel', 'title', 'is_read', 'sent_at'))
admin.site.register(NotificationPreference)
