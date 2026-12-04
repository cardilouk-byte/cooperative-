from django.contrib import admin
from .models import PaymentProvider, Payment, WebhookEvent


@admin.register(PaymentProvider)
class ProviderAdmin(admin.ModelAdmin):
    list_display = ('name', 'code', 'is_enabled', 'supports_deposit',
                    'supports_transfer', 'fee_percent')
    list_editable = ('is_enabled',)


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ('reference', 'provider', 'purpose', 'amount', 'currency',
                    'status', 'created_at')
    list_filter = ('provider', 'status', 'purpose')
    search_fields = ('reference', 'provider_txn_id', 'user__username')
    readonly_fields = ('reference', 'idempotency_key', 'created_at', 'updated_at')


@admin.register(WebhookEvent)
class WebhookAdmin(admin.ModelAdmin):
    list_display = ('provider', 'event_id', 'signature_valid', 'processed', 'received_at')
    list_filter = ('provider', 'signature_valid', 'processed')
    readonly_fields = ('payload', 'received_at')
