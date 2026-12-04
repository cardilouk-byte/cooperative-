from django.urls import path
from . import views

app_name = 'portal'
urlpatterns = [
    path('connexion/', views.login_view, name='login'),
    path('connexion/2fa/', views.verify_2fa, name='verify_2fa'),
    path('deconnexion/', views.logout_view, name='logout'),
    path('', views.dashboard, name='dashboard'),
    path('transfert/', views.transfer, name='transfer'),
    path('depot/', views.deposit, name='deposit'),
    path('credit/demande/', views.loan_request, name='loan_request'),
    path('releves/', views.statements, name='statements'),
    path('securite/', views.security_center, name='security'),
]
