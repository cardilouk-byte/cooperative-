from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views_api

router = DefaultRouter()
router.register('accounts', views_api.AccountViewSet, basename='account')
router.register('transactions', views_api.TransactionViewSet, basename='transaction')

urlpatterns = router.urls
