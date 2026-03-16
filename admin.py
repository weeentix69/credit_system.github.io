from django.contrib import admin
from .models import Client, CreditApplication, CreditAssessment, PaymentHistory, CreditProduct


@admin.register(Client)
class ClientAdmin(admin.ModelAdmin):
    list_display = ['id', 'full_name', 'iin', 'phone', 'monthly_income', 'employment_type', 'created_at']
    list_filter = ['employment_type', 'education', 'marital_status', 'has_property', 'has_vehicle', 'created_at']
    search_fields = ['first_name', 'last_name', 'iin', 'phone', 'email']
    readonly_fields = ['created_at', 'updated_at']
    fieldsets = (
        ('Жеке ақпарат', {
            'fields': ('first_name', 'last_name', 'middle_name', 'iin', 'birth_date')
        }),
        ('Байланыс', {
            'fields': ('phone', 'email', 'city', 'address')
        }),
        ('Отбасы және білім', {
            'fields': ('marital_status', 'education', 'dependents_count')
        }),
        ('Жұмыс және табыс', {
            'fields': ('employment_type', 'workplace', 'position', 'work_experience_years', 'monthly_income')
        }),
        ('Мүлік', {
            'fields': ('has_property', 'has_vehicle')
        }),
        ('Қызметтік ақпарат', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(CreditApplication)
class CreditApplicationAdmin(admin.ModelAdmin):
    list_display = ['id', 'client', 'credit_type', 'amount', 'term_months', 'status', 'created_at']
    list_filter = ['credit_type', 'status', 'created_at']
    search_fields = ['client__first_name', 'client__last_name', 'client__iin', 'purpose']
    readonly_fields = ['created_at', 'updated_at']
    raw_id_fields = ['client', 'reviewed_by']
    
    fieldsets = (
        ('Негізгі ақпарат', {
            'fields': ('client', 'credit_type', 'amount', 'term_months', 'purpose')
        }),
        ('Мәртебе', {
            'fields': ('status', 'reviewed_by', 'reviewed_at', 'notes')
        }),
        ('Қызметтік ақпарат', {
            'fields': ('created_at', 'updated_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(CreditAssessment)
class CreditAssessmentAdmin(admin.ModelAdmin):
    list_display = ['id', 'credit_application', 'credit_score', 'risk_level', 'decision', 'created_at']
    list_filter = ['risk_level', 'decision', 'created_at']
    search_fields = ['credit_application__client__first_name', 'credit_application__client__last_name']
    readonly_fields = ['created_at']
    
    fieldsets = (
        ('Негізгі нәтиже', {
            'fields': ('credit_application', 'credit_score', 'risk_level', 'decision')
        }),
        ('Ұпайлар бөлінісі', {
            'fields': ('income_score', 'employment_score', 'credit_history_score', 'property_score', 'age_score'),
            'classes': ('collapse',)
        }),
        ('Қосымша көрсеткіштер', {
            'fields': ('debt_to_income_ratio', 'max_credit_amount', 'recommended_rate'),
            'classes': ('collapse',)
        }),
        ('Түсіндірме', {
            'fields': ('explanation', 'recommendations')
        }),
        ('Қызметтік ақпарат', {
            'fields': ('calculated_by', 'created_at'),
            'classes': ('collapse',)
        }),
    )


@admin.register(PaymentHistory)
class PaymentHistoryAdmin(admin.ModelAdmin):
    list_display = ['client', 'creditor_name', 'amount', 'payment_status', 'delays_count', 'is_active', 'created_at']
    list_filter = ['payment_status', 'is_active', 'created_at']
    search_fields = ['client__first_name', 'client__last_name', 'creditor_name', 'credit_type']
    readonly_fields = ['created_at']


@admin.register(CreditProduct)
class CreditProductAdmin(admin.ModelAdmin):
    list_display = ['name', 'credit_type', 'min_amount', 'max_amount', 'base_rate', 'is_active']
    list_filter = ['credit_type', 'is_active']
    search_fields = ['name', 'description']
