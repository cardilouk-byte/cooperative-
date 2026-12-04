from decimal import Decimal
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required
from django.db import transaction as db_txn
from django.shortcuts import render, redirect, get_object_or_404
from django_ratelimit.decorators import ratelimit

from apps.accounts.models import LoginHistory, Device, TransactionPIN
from apps.finance.models import Account, Transaction, LoanApplication, LoanProduct, Loan


def _client_ip(request):
    xff = request.META.get('HTTP_X_FORWARDED_FOR')
    return xff.split(',')[0].strip() if xff else request.META.get('REMOTE_ADDR')


@ratelimit(key='ip', rate='5/m', method='POST', block=True)
def login_view(request):
    """Connexion 2 etapes : mot de passe puis OTP si 2FA activee."""
    if request.method == 'POST':
        username = request.POST.get('username', '')
        user = authenticate(request, username=username,
                            password=request.POST.get('password', ''))
        LoginHistory.objects.create(user=user, username_attempted=username[:150],
                                    ip=_client_ip(request),
                                    user_agent=request.META.get('HTTP_USER_AGENT', ''),
                                    success=bool(user), reason='' if user else 'BAD_CREDENTIALS')
        if user is None:
            messages.error(request, 'Identifiants incorrects.')
        elif user.is_locked:
            messages.error(request, 'Compte temporairement verrouille.')
        elif user.two_factor_enabled:
            request.session['pending_2fa_user'] = user.pk
            return redirect('portal:verify_2fa')
        else:
            login(request, user)
            _register_device(request, user)
            return redirect('portal:dashboard')
    return render(request, 'portal/login.html')


def verify_2fa(request):
    user_id = request.session.get('pending_2fa_user')
    if not user_id:
        return redirect('portal:login')
    if request.method == 'POST':
        from django_otp.plugins.otp_totp.models import TOTPDevice
        from django.contrib.auth import get_user_model
        user = get_user_model().objects.get(pk=user_id)
        token = request.POST.get('otp', '').strip()
        if any(d.verify_token(token) for d in TOTPDevice.objects.devices_for_user(user, confirmed=True)):
            del request.session['pending_2fa_user']
            login(request, user)
            _register_device(request, user)
            return redirect('portal:dashboard')
        messages.error(request, 'Code OTP invalide.')
    return render(request, 'portal/verify_2fa.html')


def _register_device(request, user):
    device_id = request.POST.get('device_id') or request.COOKIES.get('device_id') or ''
    if device_id:
        Device.objects.get_or_create(user=user, device_id=device_id[:64],
                                     defaults={'last_ip': _client_ip(request)})


def logout_view(request):
    logout(request)
    return redirect('portal:login')


@login_required
def dashboard(request):
    accounts = Account.objects.filter(member__user=request.user, status='ACTIVE')
    member = getattr(request.user, 'member_profile', None)
    txns = Transaction.objects.filter(account__in=accounts)[:10]
    from apps.notifications.models import Notification
    notifs = Notification.objects.filter(user=request.user, is_read=False)[:5]
    loans = Loan.objects.filter(account__member=member) if member else Loan.objects.none()
    return render(request, 'portal/dashboard.html', {
        'accounts': accounts, 'txns': txns, 'notifs': notifs, 'loans': loans,
        'total_balance': sum(a.balance for a in accounts),
    })


@login_required
@ratelimit(key='user', rate='10/h', method='POST', block=True)
def transfer(request):
    """Transfert interne entre comptes : exige PIN de transaction, atomique."""
    if request.method != 'POST':
        return render(request, 'portal/transfer.html', {'accounts':
            Account.objects.filter(member__user=request.user, status='ACTIVE')})
    try:
        pin = TransactionPIN.objects.get(user=request.user)
    except TransactionPIN.DoesNotExist:
        messages.error(request, "Definissez d'abord votre PIN de transaction.")
        return redirect('portal:security')
    if not pin.check_pin(request.POST.get('pin', '')):
        messages.error(request, 'PIN incorrect.')
        return render(request, 'portal/transfer.html', {})
    src = get_object_or_404(Account, number=request.POST['from_account'],
                            member__user=request.user, status='ACTIVE')
    dst = get_object_or_404(Account, number=request.POST['to_account'], status='ACTIVE')
    amount = Decimal(request.POST['amount'])
    if src == dst or amount <= 0 or not src.can_withdraw(amount):
        messages.error(request, 'Transfert invalide (solde, montant ou compte).')
        return render(request, 'portal/transfer.html', {})
    with db_txn.atomic():
        out = Transaction.objects.create(account=src, type='TRANSFER_OUT', direction='OUT',
            amount=amount, initiated_by=request.user, ip=_client_ip(request),
            description=f'Transfert vers {dst.number}')
        inn = Transaction.objects.create(account=dst, type='TRANSFER_IN', direction='IN',
            amount=amount, initiated_by=request.user, description=f'Transfert de {src.number}')
        out.counterparty_account = inn
        out.save(update_fields=['counterparty_account'])
        out.mark_success(approved_by=request.user)
        inn.mark_success(approved_by=request.user)
    messages.success(request, f'Transfert reussi. Reference: {out.reference}')
    return redirect('portal:dashboard')


@login_required
def deposit(request):
    """Depot via Payment Engine (MonCash, NatCash...)."""
    from apps.payments.models import PaymentProvider, Payment
    from apps.payments.engine import process_payment
    providers = PaymentProvider.objects.filter(is_enabled=True, supports_deposit=True)
    if request.method == 'POST':
        provider = get_object_or_404(PaymentProvider, code=request.POST['provider'],
                                     is_enabled=True)
        account = get_object_or_404(Account, number=request.POST['account'],
                                    member__user=request.user)
        payment = Payment.objects.create(user=request.user, provider=provider,
            purpose='DEPOSIT', account=account,
            amount=Decimal(request.POST['amount']))
        process_payment(payment)
        messages.info(request, f'Paiement {payment.reference} initie.')
        return redirect('portal:dashboard')
    return render(request, 'portal/deposit.html',
                  {'providers': providers,
                   'accounts': Account.objects.filter(member__user=request.user)})


@login_required
def loan_request(request):
    member = getattr(request.user, 'member_profile', None)
    if request.method == 'POST' and member:
        product = get_object_or_404(LoanProduct, pk=request.POST['product'], is_active=True)
        LoanApplication.objects.create(member=member, product=product,
            amount_requested=Decimal(request.POST['amount']),
            term_months=int(request.POST['term']), purpose=request.POST.get('purpose', ''))
        messages.success(request, 'Demande de pret soumise. Nous la traitons sous 48h.')
        return redirect('portal:dashboard')
    return render(request, 'portal/loan_request.html',
                  {'products': LoanProduct.objects.filter(is_active=True)})


@login_required
def statements(request):
    accounts = Account.objects.filter(member__user=request.user)
    txns = Transaction.objects.filter(account__in=accounts).order_by('-created_at')[:200]
    return render(request, 'portal/statements.html', {'accounts': accounts, 'txns': txns})


@login_required
def security_center(request):
    if request.method == 'POST' and request.POST.get('pin'):
        pin, _ = TransactionPIN.objects.get_or_create(user=request.user)
        pin.set_pin(request.POST['pin'])
        pin.save()
        messages.success(request, 'PIN de transaction mis a jour.')
    return render(request, 'portal/security.html', {
        'logins': LoginHistory.objects.filter(user=request.user)[:20],
        'devices': request.user.devices.all(),
    })
