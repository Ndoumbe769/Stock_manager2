from django import forms
from .models import Transfer, StockOut
from warehouses.models import Warehouse
from products.models import Product
import datetime


class TransferForm(forms.ModelForm):
    class Meta:
        model = Transfer
        fields = ('source_warehouse', 'destination_warehouse', 'transfer_date', 'notes')
        widgets = {
            'transfer_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'notes': forms.Textarea(attrs={'class': 'form-control', 'rows': 2}),
        }

    def __init__(self, *args, company=None, **kwargs):
        super().__init__(*args, **kwargs)
        for name, f in self.fields.items():
            if name not in ('transfer_date', 'notes'):
                f.widget.attrs['class'] = 'form-control'
        if company:
            qs = Warehouse.objects.filter(company=company, is_active=True)
            self.fields['source_warehouse'].queryset = qs
            self.fields['destination_warehouse'].queryset = qs
        self.fields['notes'].required = False

    def clean(self):
        data = super().clean()
        src = data.get('source_warehouse')
        dst = data.get('destination_warehouse')
        if src and dst and src == dst:
            raise forms.ValidationError('Le magasin source et de destination doivent être différents.')
        return data


class StockOutForm(forms.ModelForm):
    class Meta:
        model = StockOut
        fields = ('warehouse', 'product', 'quantity', 'reason', 'date')
        widgets = {
            'date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'reason': forms.TextInput(attrs={'class': 'form-control'}),
        }

    def __init__(self, *args, company=None, **kwargs):
        super().__init__(*args, **kwargs)
        for name, f in self.fields.items():
            if name not in ('date', 'reason'):
                f.widget.attrs['class'] = 'form-control'
        if company:
            self.fields['warehouse'].queryset = Warehouse.objects.filter(company=company, is_active=True)
            self.fields['product'].queryset = Product.objects.filter(company=company, is_active=True)
