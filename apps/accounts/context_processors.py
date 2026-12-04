def security_flags(request):
    user = getattr(request, 'user', None)
    if user and user.is_authenticated:
        return {
            'has_2fa': user.two_factor_enabled,
            'has_transaction_pin': hasattr(user, 'transaction_pin'),
            'must_change_password': user.must_change_password,
        }
    return {}
