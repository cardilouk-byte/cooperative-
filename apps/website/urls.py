from django.urls import path
from . import views

urlpatterns = [
    path('', views.page_view, {'slug': 'accueil'}, name='home'),
    path('contact/envoyer/', views.contact_submit, name='contact_submit'),
    path('actualites/<slug:slug>/', views.news_detail, name='news_detail'),
    path('<slug:slug>/', views.page_view, name='page'),
]
