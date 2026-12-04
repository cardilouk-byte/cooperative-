from django.urls import path
from . import views_webhook

urlpatterns = [
    path('webhook/<str:provider_code>/', views_webhook.webhook, name='payment-webhook'),
]
