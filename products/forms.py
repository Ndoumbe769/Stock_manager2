from django import forms
from .models import Product, Category


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ('name', 'description')

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs['class'] = 'form-control'


class ProductForm(forms.ModelForm):
    class Meta:
        model = Product
        fields = ('reference', 'name', 'description', 'category', 'unit', 'purchase_price', 'sale_price', 'min_stock')

    def __init__(self, *args, company=None, **kwargs):
        super().__init__(*args, **kwargs)
        for f in self.fields.values():
            f.widget.attrs['class'] = 'form-control'
        if company:
            self.fields['category'].queryset = Category.objects.filter(company=company)
        self.fields['sale_price'].required = False
        self.fields['description'].required = False
