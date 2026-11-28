from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Supplier
from .forms import SupplierForm


@login_required
def supplier_list(request):
    suppliers = Supplier.objects.filter(company=request.user.company, is_active=True)
    q = request.GET.get('q', '')
    if q:
        suppliers = suppliers.filter(name__icontains=q)
    return render(request, 'suppliers/supplier_list.html', {'suppliers': suppliers, 'q': q})


@login_required
def supplier_create(request):
    if request.method == 'POST':
        form = SupplierForm(request.POST)
        if form.is_valid():
            s = form.save(commit=False)
            s.company = request.user.company
            s.save()
            messages.success(request, f'Fournisseur "{s.name}" créé.')
            return redirect('suppliers:supplier_list')
    else:
        form = SupplierForm()
    return render(request, 'suppliers/supplier_form.html', {'form': form, 'title': 'Nouveau fournisseur'})


@login_required
def supplier_detail(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk, company=request.user.company)
    orders = supplier.purchase_orders.filter(company=request.user.company).order_by('-created_at')[:10]
    return render(request, 'suppliers/supplier_detail.html', {'supplier': supplier, 'orders': orders})


@login_required
def supplier_edit(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk, company=request.user.company)
    if request.method == 'POST':
        form = SupplierForm(request.POST, instance=supplier)
        if form.is_valid():
            form.save()
            messages.success(request, 'Fournisseur modifié.')
            return redirect('suppliers:supplier_detail', pk=pk)
    else:
        form = SupplierForm(instance=supplier)
    return render(request, 'suppliers/supplier_form.html', {'form': form, 'title': 'Modifier fournisseur'})


@login_required
def supplier_delete(request, pk):
    supplier = get_object_or_404(Supplier, pk=pk, company=request.user.company)
    if request.method == 'POST':
        supplier.is_active = False
        supplier.save()
        messages.success(request, 'Fournisseur supprimé.')
        return redirect('suppliers:supplier_list')
    return render(request, 'suppliers/supplier_confirm_delete.html', {'object': supplier})
