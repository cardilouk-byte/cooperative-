from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone
import uuid


class Role(models.Model):
    """Roles granulaires : SUPER_ADMIN, DIRECTEUR, FINANCE, COMPTABILITE,
    AGENT, CAISSIER, CREDIT, SUPPORT, MARKETING, CONTENT_MANAGER, MEMBER."""
    name = models.CharField(max_length=50, unique=True)
    description = models.TextField(blank=True)
    permissions = models.ManyToManyField('auth.Permission', blank=True)
    can_access_admin = models.BooleanField(default=False)
    can_approve_transactions = models.BooleanField(default=False)
    can_approve_loans = models.BooleanField(default=False)

    class Meta:
        verbose_name = 'Role'

    def __str__(self):
        return self.name


class UserManager(BaseUserManager):
    use_in_migrations = True

    def create_user(self, username, email=None, password=None, **extra):
        email = self.normalize_email(email)
        user = self.model(username=username, email=email, **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_superuser(self, username, email=None, password=None, **extra):
        extra.setdefault('is_staff', True)
        extra.setdefault('is_superuser', True)
        extra.setdefault('role', Role.objects.get_or_create(name='SUPER_ADMIN')[0])
        return self.create_user(username, email, password, **extra)


class User(AbstractUser):
    role = models.ForeignKey(Role, null=True, blank=True, on_delete=models.SET_NULL,
                             related_name='users')
    phone = models.CharField('Telephone', max_length=20, blank=True, db_index=True)
    must_change_password = models.BooleanField(default=False)
    two_factor_enabled = models.BooleanField(default=False)
    failed_login_count = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)

    objects = UserManager()

    @property
    def is_locked(self):
        return self.locked_until and self.locked_until > timezone.now()


class Device(models.Model):
    """Device management : chaque appareil qui se connecte est trace."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='devices')
    device_id = models.CharField(max_length=64, db_index=True)
    name = models.CharField(max_length=120, blank=True)
    is_trusted = models.BooleanField(default=False)
    last_ip = models.GenericIPAddressField(null=True)
    last_seen = models.DateTimeField(auto_now=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ('user', 'device_id')


class LoginHistory(models.Model):
    user = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='login_history')
    username_attempted = models.CharField(max_length=150)
    ip = models.GenericIPAddressField(null=True)
    user_agent = models.TextField(blank=True)
    success = models.BooleanField(default=False)
    reason = models.CharField(max_length=100, blank=True)  # BAD_PASSWORD, LOCKED, 2FA_FAIL...
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)


class AuditLog(models.Model):
    """Audit trail : chaque action sensible est enregistree, immuable."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name='audit_logs')
    action = models.CharField(max_length=120, db_index=True)
    model_name = models.CharField(max_length=80, blank=True)
    object_id = models.CharField(max_length=80, blank=True)
    changes = models.JSONField(default=dict, blank=True)
    ip = models.GenericIPAddressField(null=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ('-created_at',)


class TransactionPIN(models.Model):
    """PIN de transaction : hashe, jamais en clair, jamais dans le frontend."""
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='transaction_pin')
    pin_hash = models.CharField(max_length=128)   # set via set_pin()
    updated_at = models.DateTimeField(auto_now=True)

    def set_pin(self, raw_pin):
        from django.contrib.auth.hashers import make_password
        self.pin_hash = make_password(raw_pin, hasher='argon2')

    def check_pin(self, raw_pin):
        from django.contrib.auth.hashers import check_password
        return check_password(raw_pin, self.pin_hash)
