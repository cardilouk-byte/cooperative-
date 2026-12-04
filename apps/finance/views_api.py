from rest_framework import viewsets, serializers
from rest_framework.permissions import IsAuthenticated
from .models import Account, Transaction


class AccountSerializer(serializers.ModelSerializer):
    class Meta:
        model = Account
        fields = ('number', 'account_type', 'balance', 'currency', 'status')


class TransactionSerializer(serializers.ModelSerializer):
    class Meta:
        model = Transaction
        fields = ('reference', 'type', 'direction', 'amount', 'currency',
                  'status', 'balance_after', 'description', 'created_at')


class AccountViewSet(viewsets.ReadOnlyModelViewSet):
    """Un membre ne voit QUE ses propres comptes (securite par queryset)."""
    serializer_class = AccountSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Account.objects.filter(member__user=self.request.user, status='ACTIVE')


class TransactionViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = TransactionSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return Transaction.objects.filter(account__member__user=self.request.user)
