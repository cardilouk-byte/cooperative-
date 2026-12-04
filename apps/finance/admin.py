from django.contrib import admin
from .models import (Member, Agency, AccountType, Account, Transaction, LoanProduct,
                     LoanApplication, Loan, Beneficiary, LedgerEntry, ChartOfAccount)


@admin.register(Member)
class MemberAdmin(admin.ModelAdmin):
    list_display = ('member_number', 'first_name', 'last_name', 'national_id',
                    'kyc_status', 'agency')
    list_filter = ('kyc_status', 'agency')
    search_fields = ('member_number', 'first_name', 'last_name', 'national_id')


@admin.register(Account)
class AccountAdmin(admin.ModelAdmin):
    list_display = ('number', 'member', 'account_type', 'balance', 'currency', 'status')
    list_filter = ('status', 'account_type', 'currency')
    search_fields = ('number', 'member__member_number')


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ('reference', 'account', 'type', 'direction', 'amount',
                    'status', 'created_at')
    list_filter = ('status', 'type', 'direction')
    search_fields = ('reference', 'account__number')
    readonly_fields = ('reference', 'created_at', 'completed_at')
    actions = ['approve_transactions']

    @admin.action(permission='change')
    def approve_transactions(self, request, queryset):
        for txn in queryset.filter(status='PENDING'):
            txn.mark_success(approved_by=request.user)


admin.site.register(Agency)
admin.site.register(AccountType)
admin.site.register(LoanProduct)
admin.site.register(LoanApplication, list_display=('member', 'product',
    'amount_requested', 'term_months', 'status'))
admin.site.register(Loan, list_display=('application', 'principal', 'outstanding', 'due_date'))
admin.site.register(Beneficiary)
admin.site.register(ChartOfAccount)
admin.site.register(LedgerEntry, list_display=('transaction', 'account_chart',
    'entry_type', 'amount'))
