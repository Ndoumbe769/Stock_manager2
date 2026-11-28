from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import Warehouse
from .forms import WarehouseForm
from inventory.models import Stock
from django.db.models import Sum


@login_required
def warehouse_list(request):
    warehouses = Warehouse.objects.filter(company=request.user.company, is_active=True).select_related('manager')
    return render(request, 'warehouses/warehouse_list.html', {'warehouses': warehouses})


@login_required
def warehouse_create(request):
    if not request.user.is_admin:
        messages.error(request, 'Accès refusé.')
        return redirect('warehouses:warehouse_list')
    if request.method == 'POST':
        form = WarehouseForm(request.POST, company=request.user.company)
        if form.is_valid():
            w = form.save(commit=False)
            w.company = request.user.company
            w.save()
            messages.success(request, f'Magasin "{w.name}" créé.')
            return redirect('warehouses:warehouse_list')
    else:
        form = WarehouseForm(company=request.user.company)
    return render(request, 'warehouses/warehouse_form.html', {'form': form, 'title': 'Nouveau magasin'})


@login_required
def warehouse_detail(request, pk):
    warehouse = get_object_or_404(Warehouse, pk=pk, company=request.user.company)
    stocks = Stock.objects.filter(warehouse=warehouse).select_related('product__category').order_by('product__name')
    total_qty = stocks.aggregate(t=Sum('quantity'))['t'] or 0
    return render(request, 'warehouses/warehouse_detail.html', {
        'warehouse': warehouse, 'stocks': stocks, 'total_qty': total_qty
    })


@login_required
def warehouse_edit(request, pk):
    if not request.user.is_admin:
        messages.error(request, 'Accès refusé.')
        return redirect('warehouses:warehouse_list')
    warehouse = get_object_or_404(Warehouse, pk=pk, company=request.user.company)
    if request.method == 'POST':
        form = WarehouseForm(request.POST, instance=warehouse, company=request.user.company)
        if form.is_valid():
            form.save()
            messages.success(request, 'Magasin modifié.')
            return redirect('warehouses:warehouse_detail', pk=pk)
    else:
        form = WarehouseForm(instance=warehouse, company=request.user.company)
    return render(request, 'warehouses/warehouse_form.html', {'form': form, 'title': 'Modifier magasin'})


@login_required
def warehouse_delete(request, pk):
    if not request.user.is_admin:
        messages.error(request, 'Accès refusé.')
        return redirect('warehouses:warehouse_list')
    warehouse = get_object_or_404(Warehouse, pk=pk, company=request.user.company)
    if request.method == 'POST':
        warehouse.is_active = False
        warehouse.save()
        messages.success(request, 'Magasin désactivé.')
        return redirect('warehouses:warehouse_list')
    return render(request, 'warehouses/warehouse_confirm_delete.html', {'object': warehouse})
