from decimal import Decimal
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models, transaction as db_transaction
from django.utils import timezone
import uuid


class Member(models.Model):
    """Profil membre (KYC) rattache a un utilisateur du systeme."""
    KYC_STATUS = [('PENDING', 'En attente'), ('APPROVED', 'Approuve'),
                  ('REJECTED', 'Rejete'), ('REVIEW', 'A revoir')]
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE,
                                related_name='member_profile')
    member_number = models.CharField(max_length=20, unique=True, editable=False)
    first_name = models.CharField(max_length=80)
    last_name = models.CharField(max_length=80)
    national_id = models.CharField('NIF / CIN', max_length=30, unique=True)
    date_of_birth = models.DateField(null=True, blank=True)
    address = models.TextField(blank=True)
    agency = models.ForeignKey('Agency', null=True, on_delete=models.SET_NULL,
                               related_name='members')
    photo_id = models.ImageField(upload_to='kyc/', blank=True)
    kyc_status = models.CharField(max_length=10, choices=KYC_STATUS, default='PENDING')
    kyc_reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                        on_delete=models.SET_NULL,
                                        related_name='kyc_reviews')
    joined_at = models.DateField(default=timezone.localdate)

    class Meta:
        verbose_name = 'Membre'

    def save(self, *args, **kwargs):
        if not self.member_number:
            year = timezone.localdate().year
            last = Member.objects.filter(
                member_number__startswith=f'M{year}').order_by('-member_number').first()
            seq = int(last.member_number[5:]) + 1 if last else 1
            self.member_number = f'M{year}{seq:05d}'
        super().save(*args, **kwargs)

    def __str__(self):
        return f'{self.member_number} - {self.first_name} {self.last_name}'


class Agency(models.Model):
    name = models.CharField(max_length=120)
    code = models.CharField(max_length=10, unique=True)
    address = models.CharField(max_length=250, blank=True)
    phone = models.CharField(max_length=20, blank=True)

    def __str__(self):
        return self.name


class AccountType(models.Model):
    name = models.CharField(max_length=80)              # Epargne, Cheque, Tontine...
    code = models.CharField(max_length=10, unique=True)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2, default=0,
                                        help_text='% annuel')
    min_balance = models.DecimalField(max_digits=14, decimal_places=2, default=0)
    allows_withdrawal = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)

    def __str__(self):
        return self.name


class Account(models.Model):
    STATUS = [('ACTIVE', 'Actif'), ('FROZEN', 'Bloque'), ('CLOSED', 'Firme')]
    number = models.CharField(max_length=24, unique=True, editable=False)
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name='accounts')
    account_type = models.ForeignKey(AccountType, on_delete=models.PROTECT,
                                     related_name='accounts')
    currency = models.CharField(max_length=3, default='HTG')
    balance = models.DecimalField(max_digits=16, decimal_places=2, default=Decimal('0'))
    status = models.CharField(max_length=10, choices=STATUS, default='ACTIVE')
    opened_at = models.DateTimeField(auto_now_add=True)
    closed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        indexes = [models.Index(fields=['member', 'status'])]

    def save(self, *args, **kwargs):
        if not self.number:
            self.number = f"{self.account_type.code}{self.member.member_number}" \
                          f"{self.member.accounts.count() + 1:02d}"
        super().save(*args, **kwargs)

    def can_withdraw(self, amount: Decimal) -> bool:
        return (self.status == 'ACTIVE' and self.account_type.allows_withdrawal
                and self.balance - amount >= self.account_type.min_balance)


class Transaction(models.Model):
    """Transaction engine : une ligne = un mouvement de fonds signe et traçable."""
    TYPES = [('DEPOSIT', 'Depot'), ('WITHDRAWAL', 'Retrait'),
             ('TRANSFER_IN', 'Transfert entrant'), ('TRANSFER_OUT', 'Transfert sortant'),
             ('LOAN_DISBURSEMENT', 'Deboursement pret'),
             ('LOAN_REPAYMENT', 'Remboursement pret'),
             ('FEE', 'Frais'), ('INTEREST', 'Interet'), ('REFUND', 'Remboursement client')]
    STATUSES = [('PENDING', 'En attente'), ('PROCESSING', 'En cours'),
                ('SUCCESS', 'Reussie'), ('FAILED', 'Echouee'),
                ('CANCELLED', 'Annulee'), ('REFUNDED', 'Remboursee')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reference = models.CharField(max_length=40, unique=True, editable=False)
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='transactions')
    counterparty_account = models.ForeignKey('self', null=True, blank=True,
                                             on_delete=models.SET_NULL,
                                             related_name='counterparty_transactions')
    type = models.CharField(max_length=20, choices=TYPES)
    status = models.CharField(max_length=12, choices=STATUSES, default='PENDING', db_index=True)
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    currency = models.CharField(max_length=3, default='HTG')
    direction = models.CharField(max_length=4, choices=[('IN', 'Credit'), ('OUT', 'Debit')])
    balance_after = models.DecimalField(max_digits=16, decimal_places=2, null=True)
    initiated_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True,
                                     on_delete=models.SET_NULL, related_name='initiated_transactions')
    approved_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='approved_transactions')
    payment = models.ForeignKey('payments.Payment', null=True, blank=True,
                                on_delete=models.SET_NULL, related_name='transactions')
    description = models.CharField(max_length=250, blank=True)
    idempotency_key = models.CharField(max_length=64, unique=True, blank=True, null=True)
    ip = models.GenericIPAddressField(null=True, blank=True)
    device = models.CharField(max_length=120, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ('-created_at',)
        indexes = [models.Index(fields=['account', 'created_at'])]

    def save(self, *args, **kwargs):
        if not self.reference:
            self.reference = f"TXN{timezone.now():%Y%m%d%H%M%S}{uuid.uuid4().hex[:6].upper()}"
        super().save(*args, **kwargs)

    def mark_success(self, approved_by=None):
        """Applique le solde de facon atomique + idempotente."""
        with db_transaction.atomic():
            acct = Account.objects.select_for_update().get(pk=self.account_id)
            if self.status == 'SUCCESS':
                return self  # idempotent
            delta = self.amount if self.direction == 'IN' else -self.amount
            if delta < 0 and not acct.can_withdraw(-delta):
                self.status, self.completed_at = 'FAILED', timezone.now()
                self.save(update_fields=['status', 'completed_at'])
                raise ValidationError('Solde insuffisant ou compte bloque.')
            acct.balance += delta
            acct.save(update_fields=['balance'])
            self.balance_after = acct.balance
            self.status = 'SUCCESS'
            self.completed_at = timezone.now()
            if approved_by:
                self.approved_by = approved_by
            self.save(update_fields=['balance_after', 'status', 'completed_at', 'approved_by'])
            self._notify()
        return self

    def _notify(self):
        from apps.notifications.models import Notification
        sign = '+' if self.direction == 'IN' else '-'
        Notification.objects.create(
            user=self.account.member.user,
            channel='PUSH',
            title=f'{self.get_type_display()} - {self.reference}',
            body=f'{sign}{self.amount} {self.currency} ({self.balance_after} HTG)')


class LoanProduct(models.Model):
    name = models.CharField(max_length=120)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2,
                                        help_text='% annuel')
    min_amount = models.DecimalField(max_digits=14, decimal_places=2)
    max_amount = models.DecimalField(max_digits=14, decimal_places=2)
    min_term_months = models.PositiveSmallIntegerField(default=3)
    max_term_months = models.PositiveSmallIntegerField(default=36)
    requires_guarantor = models.BooleanField(default=True)
    is_active = models.BooleanField(default=True)


class LoanApplication(models.Model):
    STATUS = [('DRAFT', 'Brouillon'), ('SUBMITTED', 'Soumise'), ('REVIEW', 'En analyse'),
              ('APPROVED', 'Approuvee'), ('REJECTED', 'Rejetee'), ('DISBURSED', 'Deboursee')]
    member = models.ForeignKey(Member, on_delete=models.PROTECT, related_name='loan_applications')
    product = models.ForeignKey(LoanProduct, on_delete=models.PROTECT)
    amount_requested = models.DecimalField(max_digits=14, decimal_places=2)
    term_months = models.PositiveSmallIntegerField()
    purpose = models.TextField()
    guarantor = models.ForeignKey(Member, null=True, blank=True, on_delete=models.SET_NULL,
                                  related_name='guaranteed_loans')
    status = models.CharField(max_length=10, choices=STATUS, default='SUBMITTED')
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True,
                                    on_delete=models.SET_NULL, related_name='loan_reviews')
    review_note = models.TextField(blank=True)
    decided_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class Loan(models.Model):
    application = models.OneToOneField(LoanApplication, on_delete=models.PROTECT,
                                       related_name='loan')
    account = models.ForeignKey(Account, on_delete=models.PROTECT, related_name='loans')
    principal = models.DecimalField(max_digits=14, decimal_places=2)
    interest_rate = models.DecimalField(max_digits=5, decimal_places=2)
    term_months = models.PositiveSmallIntegerField()
    outstanding = models.DecimalField(max_digits=14, decimal_places=2)
    disbursed_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateField()

    @property
    def monthly_payment(self) -> Decimal:
        r = self.interest_rate / Decimal('100') / Decimal('12')
        n = self.term_months
        if r == 0:
            return (self.principal / n).quantize(Decimal('0.01'))
        f = (1 + r) ** n
        return (self.principal * r * f / (f - 1)).quantize(Decimal('0.01'))


class Beneficiary(models.Model):
    member = models.ForeignKey(Member, on_delete=models.CASCADE, related_name='beneficiaries')
    name = models.CharField(max_length=120)
    account_number = models.CharField(max_length=24, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    bank_or_provider = models.CharField(max_length=60, blank=True)  # MonCash, NatCash, coop...
    is_verified = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('member', 'account_number', 'phone')


class LedgerEntry(models.Model):
    """Double ecriture comptable rattachee a chaque transaction reussie."""
    DEBIT, CREDIT = 'DEBIT', 'CREDIT'
    transaction = models.ForeignKey(Transaction, on_delete=models.PROTECT,
                                    related_name='ledger_entries')
    account_chart = models.ForeignKey('ChartOfAccount', on_delete=models.PROTECT)
    entry_type = models.CharField(max_length=6, choices=[(DEBIT, 'Debit'), (CREDIT, 'Credit')])
    amount = models.DecimalField(max_digits=16, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)


class ChartOfAccount(models.Model):
    code = models.CharField(max_length=10, unique=True)
    name = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=[
        ('ASSET', 'Actif'), ('LIABILITY', 'Passif'), ('EQUITY', 'Capital'),
        ('INCOME', 'Revenu'), ('EXPENSE', 'Depense')])

    def __str__(self):
        return f'{self.code} - {self.name}'
