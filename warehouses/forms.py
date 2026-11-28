from django import forms
from .models import Warehouse
from accounts.models import CustomUser


class WarehouseForm(forms.ModelForm):
    class Meta:
        model = Warehouse
        fields = ('name', 'address', 'manager', 'phone')

    def __init__(self, *args, company=None, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs['class'] = 'form-control'
        if company:
            self.fields['manager'].queryset = CustomUser.objects.filter(company=company, is_active=True)
        self.fields['manager'].required = False
