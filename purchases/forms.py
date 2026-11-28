from django import forms
from .models import PurchaseOrder
from suppliers.models import Supplier
from warehouses.models import Warehouse


class PurchaseOrderForm(forms.ModelForm):
    class Meta:
        model = PurchaseOrder
        fields = ('order_number', 'supplier', 'warehouse', 'order_date', 'expected_date', 'notes')
        widgets = {
            'order_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
            'expected_date': forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}),
        }

    def __init__(self, *args, company=None, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            if name not in ('order_date', 'expected_date'):
                field.widget.attrs['class'] = 'form-control'
        if company:
            self.fields['supplier'].queryset = Supplier.objects.filter(company=company, is_active=True)
            self.fields['warehouse'].queryset = Warehouse.objects.filter(company=company, is_active=True)
        self.fields['expected_date'].required = False
        self.fields['notes'].required = False


class ReceptionForm(forms.Form):
    reception_date = forms.DateField(widget=forms.DateInput(attrs={'type': 'date', 'class': 'form-control'}))
    notes = forms.CharField(required=False, widget=forms.Textarea(attrs={'class': 'form-control', 'rows': 2}))
