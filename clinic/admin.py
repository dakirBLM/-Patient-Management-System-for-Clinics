from django.contrib import admin
from django.db.models import Sum
from django.utils import timezone
from datetime import timedelta
from .models import Analysis, Client


class AnalysisAdmin(admin.ModelAdmin):
    list_display = ('name', 'price')
    search_fields = ('name',)
    actions = ['delete_selected']


class ClientAdmin(admin.ModelAdmin):
    list_display = (
        'unique_code',
        'first_name',
        'last_name',
        'phone',
        'total_price',
        'payment_status',
        'date'
    )
    list_filter = ('payment_status', 'date')
    search_fields = ('first_name', 'last_name', 'unique_code', 'phone')
    filter_horizontal = ('analyses',)
    actions = ['delete_selected']
    
    def changelist_view(self, request, extra_context=None):
        response = super().changelist_view(request, extra_context)
        
        # Calculate revenue for the current filtered queryset
        queryset = response.context_data['cl'].queryset if hasattr(response, 'context_data') and 'cl' in response.context_data else self.get_queryset(request)
        revenue_total = queryset.aggregate(total=Sum('total_price'))['total'] or 0
        
        # Update template context
        if not hasattr(response, 'context_data'):
            response.context_data = {}
        
        response.context_data.update({
            'revenue_total': revenue_total,
        })
        
        return response

    def save_model(self, request, obj, form, change):
        # Save the object first to ensure M2M relationships are available
        super().save_model(request, obj, form, change)
        
        # Calculate total price from selected analyses
        obj.total_price = sum(analysis.price for analysis in obj.analyses.all())
        
        # Update payment status based on amounts
        if obj.amount_paid >= obj.total_price:
            obj.payment_status = 'FULL'
        elif obj.amount_paid > 0:
            obj.payment_status = 'PART'
        else:
            obj.payment_status = 'NONE'
        
        # Save again to update the calculated fields
        obj.save()


admin.site.register(Analysis, AnalysisAdmin)
admin.site.register(Client, ClientAdmin)