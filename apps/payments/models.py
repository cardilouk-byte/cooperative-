from django.conf import settings
from django.db import models
import uuid


class PaymentProvider(models.Model):
    """Payment Gateway Manager : chaque provider est une ligne activable/desactivable."""
    name = models.CharField(max_length=40, unique=True)   # MonCash, NatCash...
    slug = models.SlugField(unique=True)
    code = models.CharField(max_length=20, unique=True)   # MONCASH, NATCASH...
    is_enabled = models.BooleanField(default=False)
    supports_deposit = models.BooleanField(default=True)
    supports_transfer = models.BooleanField(default=False)
    fee_percent = models.DecimalField(max_digits=5, decimal_places=3, default=0)
    fee_flat = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    config_note = models.CharField(max_length=250, blank=True,
        help_text="Les secrets (cles API) vivent dans les variables d'environnement uniquement.")
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name


class Payment(models.Model):
    STATUSES = [('PENDING', 'En attente'), ('PROCESSING', 'En cours'),
                ('SUCCESS', 'Reussi'), ('FAILED', 'Echoue'),
                ('CANCELLED', 'Annule'), ('REFUNDED', 'Rembourse')]
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=40, unique=True, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL,
                             related_name='payments')
    provider = models.ForeignKey(PaymentProvider, on_delete=models.PROTECT,
                                 related_name='payments')
    purpose = models.CharField(max_length=20, choices=[
        ('DEPOSIT', 'Depot de compte'), ('LOAN_REPAYMENT', 'Remboursement'),
        ('FEE', 'Frais'), ('TRANSFER', 'Transfert'), ('OTHER', 'Autre')])
    account = models.ForeignKey('finance.Account', null=True, blank=True,
                                on_delete=models.SET_NULL, related_name='payments')
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    currency = models.CharField(max_length=3, default='HTG')
    status = models.CharField(max_length=12, choices=STATUSES, default='PENDING', db_index=True)
    provider_txn_id = models.CharField(max_length=80, blank=True, db_index=True)
    idempotency_key = models.CharField(max_length=64, unique=True, editable=False)
    failure_reason = models.CharField(max_length=250, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-created_at',)

    def save(self, *args, **kwargs):
        import time
        if not self.reference:
            self.reference = f'PAY{time.time_ns()}'
        if not self.idempotency_key:
            self.idempotency_key = uuid.uuid4().hex
        super().save(*args, **kwargs)


class WebhookEvent(models.Model):
    """Chaque webhook provider est journalise brut + verifie par signature."""
    provider = models.ForeignKey(PaymentProvider, on_delete=models.PROTECT,
                                 related_name='webhook_events')
    event_id = models.CharField(max_length=80, blank=True)
    payload = models.JSONField()
    signature_valid = models.BooleanField(default=False)
    processed = models.BooleanField(default=False)
    processing_error = models.TextField(blank=True)
    received_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        indexes = [models.Index(fields=['provider', 'event_id'])]
