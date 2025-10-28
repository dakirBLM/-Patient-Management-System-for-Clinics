from django import forms
from .models import Client, Analysis

class ClientForm(forms.ModelForm):
    analyses = forms.ModelMultipleChoiceField(
        queryset=Analysis.objects.all(),
        widget=forms.CheckboxSelectMultiple,
        required=True
    )
    
    class Meta:
        model = Client
        fields = '__all__'
        widgets = {
            'description': forms.Textarea(attrs={'rows': 3}),
            'notes': forms.Textarea(attrs={'rows': 3}),
            'total_price': forms.NumberInput(attrs={'readonly': True}),
            'amount_remaining': forms.NumberInput(attrs={'readonly': True}),
        }
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Make date field read-only after creation
        if 'unique_code' in self.fields and self.instance.pk:
            self.fields['unique_code'].widget.attrs['readonly'] = True
        if 'date' in self.fields and self.instance.pk:
            self.fields['date'].widget.attrs['readonly'] = True
        else:
            # Initialize new client with empty values
            self.fields['total_price'].initial = 0
            self.fields['amount_paid'].initial = 0
            self.fields['amount_remaining'].initial = 0
            
        # Set payment status choices
        self.fields['payment_status'].choices = [
            ('FULL', 'Fully Paid'),
            ('PART', 'Partially Paid'),
            ('NONE', 'Not Paid'),
        ]
    
    def clean(self):
        cleaned_data = super().clean()
        # Calculate total price based on selected analyses
        selected_analyses = cleaned_data.get('analyses')
        if selected_analyses:
            total_price = sum(analysis.price for analysis in selected_analyses)
            cleaned_data['total_price'] = total_price
            
            # Calculate remaining amount
            amount_paid = cleaned_data.get('amount_paid', 0)
            amount_remaining = total_price - amount_paid
            cleaned_data['amount_remaining'] = amount_remaining
            
            # Update payment status
            if amount_remaining <= 0:
                cleaned_data['payment_status'] = 'FULL'
            elif amount_paid > 0:
                cleaned_data['payment_status'] = 'PART'
            else:
                cleaned_data['payment_status'] = 'NONE'
                
        return cleaned_data
    
    def save(self, commit=True):
        instance = super().save(commit=False)
        
        # Ensure calculations are done
        selected_analyses = self.cleaned_data.get('analyses')
        if selected_analyses:
            instance.total_price = sum(a.price for a in selected_analyses)
            instance.amount_remaining = instance.total_price - instance.amount_paid
            
            # Update payment status
            if instance.amount_remaining <= 0:
                instance.payment_status = 'FULL'
            elif instance.amount_paid > 0:
                instance.payment_status = 'PART'
            else:
                instance.payment_status = 'NONE'
        
        if commit:
            instance.save()
            self.save_m2m()  # Save many-to-many relationships
            
        return instance