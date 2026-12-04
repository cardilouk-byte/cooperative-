from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

admin.site.site_header = 'Saint-Louis du Nord - Administration'
admin.site.site_title = 'Administration'
admin.site.index_title = 'Panneau de contrôle'

urlpatterns = [
    path('admin/', admin.site.urls),
    path('api/auth/', include('apps.accounts.urls_api')),
    path('api/finance/', include('apps.finance.urls_api')),
    path('api/payments/', include('apps.payments.urls_api')),
    path('espace-membre/', include('apps.portal.urls')),
    path('', include('apps.website.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
