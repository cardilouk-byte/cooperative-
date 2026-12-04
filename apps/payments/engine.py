"""
Payment Engine : chaque provider est un adaptateur derriere la meme interface.
Pour brancher un nouveau provider : creer un adapter + le registre. Rien d'autre a changer.
Tous les secrets viennent de variables d'environnement - jamais du frontend.
"""
import hmac
import hashlib
import abc
from .models import Payment, WebhookEvent


class ProviderAdapter(abc.ABC):
    """Interface commune. Implemente la vraie API quand credentials/contrat signes."""
    code = 'BASE'

    def __init__(self, payment: Payment):
        self.payment = payment

    @abc.abstractmethod
    def initiate(self) -> dict:
        """Cree la demande de paiement chez le provider. Retourne {'redirect_url': ...}."""

    @abc.abstractmethod
    def check_status(self) -> str:
        """Interroge le provider. Retourne PENDING|SUCCESS|FAILED."""

    @staticmethod
    def verify_signature(raw_body: bytes, signature: str, secret_env: str) -> bool:
        """Webhook signature verification (HMAC-SHA256)."""
        import os
        secret = os.environ.get(secret_env, '')
        if not secret or not signature:
            return False
        expected = hmac.new(secret.encode(), raw_body, hashlib.sha256).hexdigest()
        return hmac.compare_digest(expected, signature)


class MonCashAdapter(ProviderAdapter):
    """A brancher avec les credentials Digicel MonCash (client_id/secret en env)."""
    code = 'MONCASH'

    def initiate(self):
        # TODO: POST https://moncash... (OAuth2 client_credentials -> create payment)
        self.payment.status = 'PENDING'
        self.payment.save(update_fields=['status'])
        return {'redirect_url': None, 'message': 'MonCash adapter: a brancher avec contrat officiel'}

    def check_status(self):
        return 'PENDING'


class NatCashAdapter(ProviderAdapter):
    code = 'NATCASH'

    def initiate(self):
        self.payment.status = 'PENDING'
        self.payment.save(update_fields=['status'])
        return {'redirect_url': None, 'message': 'NatCash adapter: a brancher'}

    def check_status(self):
        return 'PENDING'


class UnitransferAdapter(ProviderAdapter):
    code = 'UNITRANSFER'

    def initiate(self):
        self.payment.status = 'PROCESSING'
        self.payment.save(update_fields=['status'])
        return {'redirect_url': None, 'message': 'Unitransfer adapter: a brancher'}

    def check_status(self):
        return 'PENDING'


class CamTransferAdapter(ProviderAdapter):
    code = 'CAMTRANSFER'

    def initiate(self):
        self.payment.status = 'PROCESSING'
        self.payment.save(update_fields=['status'])
        return {'redirect_url': None, 'message': 'CAM Transfer adapter: a brancher'}

    def check_status(self):
        return 'PENDING'


class SogebankAdapter(ProviderAdapter):
    code = 'SOGEBANK'

    def initiate(self):
        self.payment.status = 'PROCESSING'
        self.payment.save(update_fields=['status'])
        return {'redirect_url': None, 'message': 'Sogebank adapter: a brancher (partenariat bancaire)'}

    def check_status(self):
        return 'PENDING'


ADAPTERS = {
    'MONCASH': MonCashAdapter,
    'NATCASH': NatCashAdapter,
    'UNITRANSFER': UnitransferAdapter,
    'CAMTRANSFER': CamTransferAdapter,
    'SOGEBANK': SogebankAdapter,
}


def process_payment(payment: Payment) -> dict:
    """Point d'entree unique du Payment Engine."""
    adapter_cls = ADAPTERS.get(payment.provider.code)
    if not adapter_cls:
        payment.status, payment.failure_reason = 'FAILED', 'Provider inconnu'
        payment.save(update_fields=['status', 'failure_reason'])
        return {'ok': False}
    result = adapter_cls(payment).initiate()
    return {'ok': payment.status in ('PENDING', 'PROCESSING'), **result}


def settle_payment(payment: Payment, provider_txn_id: str = '') -> Payment:
    """Appele par le webhook ou le polling apres confirmation provider.
    Idempotent : un paiement deja SUCCESS n'est pas re-settle."""
    if payment.status == 'SUCCESS':
        return payment
    payment.status = 'SUCCESS'
    payment.provider_txn_id = provider_txn_id or payment.provider_txn_id
    payment.save(update_fields=['status', 'provider_txn_id'])
    from apps.finance.models import Transaction
    if payment.account:
        txn = Transaction.objects.create(
            account=payment.account, type='DEPOSIT', direction='IN',
            amount=payment.amount, currency=payment.currency,
            payment=payment, initiated_by=payment.user,
            idempotency_key=f'pay-{payment.idempotency_key}',
            description=f'Depot via {payment.provider.name}')
        txn.mark_success(approved_by=payment.user)
    return payment


def handle_webhook(provider_code: str, raw_body: bytes, signature: str, payload: dict) -> WebhookEvent:
    """Verifie la signature, journalise l'event brut, puis settle si valide."""
    from .models import PaymentProvider
    provider = PaymentProvider.objects.get(code=provider_code)
    adapter_cls = ADAPTERS.get(provider.code, ProviderAdapter)
    valid = adapter_cls.verify_signature(raw_body, signature, f'{provider.code}_WEBHOOK_SECRET')
    event = WebhookEvent.objects.create(provider=provider,
                                        event_id=str(payload.get('id', '')),
                                        payload=payload, signature_valid=valid)
    if not valid:
        event.processing_error = 'Signature invalide - event ignore'
        event.save(update_fields=['processing_error'])
        return event
    try:
        ref = payload.get('reference') or payload.get('order_id')
        payment = Payment.objects.get(reference=ref)
        if payload.get('status', '').upper() in ('SUCCESS', 'COMPLETED'):
            settle_payment(payment, payload.get('transaction_id', ''))
        elif payload.get('status', '').upper() in ('FAILED', 'CANCELLED'):
            payment.status = payload['status'].upper()[:10]
            payment.failure_reason = payload.get('reason', '')
            payment.save(update_fields=['status', 'failure_reason'])
        event.processed = True
        event.save(update_fields=['processed'])
    except Payment.DoesNotExist:
        event.processing_error = f'Paiement {ref} introuvable'
        event.save(update_fields=['processing_error'])
    return event
