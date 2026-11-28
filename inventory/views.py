from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from django.core.paginator import Paginator
from .models import Stock, StockMovement, Transfer, TransferLine, StockOut
from .forms import TransferForm, StockOutForm
from warehouses.models import Warehouse
from products.models import Product
import datetime


@login_required
def stock_list(request):
    company = request.user.company
    stocks = Stock.objects.filter(
        warehouse__company=company
    ).select_related('product__category', 'warehouse').order_by('product__name')

    warehouse_id = request.GET.get('warehouse', '')
    category_id = request.GET.get('category', '')
    status = request.GET.get('status', '')
    q = request.GET.get('q', '')

    if warehouse_id:
        stocks = stocks.filter(warehouse_id=warehouse_id)
    if category_id:
        stocks = stocks.filter(product__category_id=category_id)
    if q:
        stocks = stocks.filter(product__name__icontains=q)
    if status == 'normal':
        stocks = [s for s in stocks if s.status == 'normal']
    elif status == 'faible':
        stocks = [s for s in stocks if s.status == 'faible']
    elif status == 'rupture':
        stocks = [s for s in stocks if s.status == 'rupture']

    paginator = Paginator(stocks if isinstance(stocks, list) else list(stocks), 25)
    page = paginator.get_page(request.GET.get('page'))

    warehouses = Warehouse.objects.filter(company=company, is_active=True)
    from products.models import Category
    categories = Category.objects.filter(company=company)

    return render(request, 'inventory/stock_list.html', {
        'page_obj': page, 'warehouses': warehouses, 'categories': categories,
        'warehouse_id': warehouse_id, 'category_id': category_id, 'status': status, 'q': q
    })


@login_required
def stock_alerts(request):
    company = request.user.company
    stocks = Stock.objects.filter(warehouse__company=company).select_related('product', 'warehouse')
    alerts = [s for s in stocks if s.status in ('faible', 'rupture')]
    return render(request, 'inventory/stock_alerts.html', {'alerts': alerts})


@login_required
def movement_list(request):
    company = request.user.company
    movements = StockMovement.objects.filter(
        warehouse__company=company
    ).select_related('product', 'warehouse', 'user').order_by('-date')

    mtype = request.GET.get('type', '')
    warehouse_id = request.GET.get('warehouse', '')
    q = request.GET.get('q', '')
    if mtype:
        movements = movements.filter(movement_type=mtype)
    if warehouse_id:
        movements = movements.filter(warehouse_id=warehouse_id)
    if q:
        movements = movements.filter(product__name__icontains=q)

    paginator = Paginator(movements, 30)
    page = paginator.get_page(request.GET.get('page'))
    warehouses = Warehouse.objects.filter(company=company, is_active=True)
    return render(request, 'inventory/movement_list.html', {
        'page_obj': page, 'warehouses': warehouses,
        'mtype': mtype, 'warehouse_id': warehouse_id, 'q': q,
        'type_choices': StockMovement.TYPE_CHOICES
    })


@login_required
def transfer_list(request):
    company = request.user.company
    transfers = Transfer.objects.filter(company=company).select_related(
        'source_warehouse', 'destination_warehouse', 'created_by'
    ).order_by('-created_at')
    return render(request, 'inventory/transfer_list.html', {'transfers': transfers})


@login_required
def transfer_create(request):
    company = request.user.company
    if request.method == 'POST':
        form = TransferForm(request.POST, company=company)
        if form.is_valid():
            transfer = form.save(commit=False)
            transfer.company = company
            transfer.created_by = request.user
            transfer.save()

            # Lignes de transfert
            product_ids = request.POST.getlist('product')
            quantities = request.POST.getlist('quantity')
            for pid, qty in zip(product_ids, quantities):
                try:
                    qty = int(qty)
                    if qty > 0:
                        product = Product.objects.get(pk=pid, company=company)
                        TransferLine.objects.create(transfer=transfer, product=product, quantity=qty)
                except (ValueError, Product.DoesNotExist):
                    pass

            messages.success(request, 'Transfert créé. En attente de validation.')
            return redirect('inventory:transfer_detail', pk=transfer.pk)
    else:
        form = TransferForm(company=company)

    warehouses = Warehouse.objects.filter(company=company, is_active=True)
    products = Product.objects.filter(company=company, is_active=True)
    return render(request, 'inventory/transfer_form.html', {
        'form': form, 'warehouses': warehouses, 'products': products
    })


@login_required
def transfer_detail(request, pk):
    transfer = get_object_or_404(Transfer, pk=pk, company=request.user.company)
    return render(request, 'inventory/transfer_detail.html', {'transfer': transfer})


@login_required
def transfer_validate(request, pk):
    transfer = get_object_or_404(Transfer, pk=pk, company=request.user.company)
    if transfer.status != 'pending':
        messages.error(request, 'Ce transfert a déjà été traité.')
        return redirect('inventory:transfer_detail', pk=pk)

    if request.method == 'POST':
        src = transfer.source_warehouse
        dst = transfer.destination_warehouse
        lines = list(transfer.lines.select_related('product'))

        if src == dst:
            messages.error(request, 'Magasin source et destination identiques.')
            return redirect('inventory:transfer_detail', pk=pk)
        if not lines:
            messages.error(request, 'Ce transfert ne contient aucun produit.')
            return redirect('inventory:transfer_detail', pk=pk)

        with transaction.atomic():
            # Vérifier toutes les lignes avant de modifier le moindre stock
            needed = {}
            for line in lines:
                needed[line.product_id] = needed.get(line.product_id, 0) + line.quantity
            src_stocks = {
                s.product_id: s for s in Stock.objects.select_for_update().filter(
                    warehouse=src, product_id__in=needed.keys()
                )
            }
            for line in lines:
                available = src_stocks[line.product_id].quantity if line.product_id in src_stocks else 0
                if available < needed[line.product_id]:
                    messages.error(request, f'Stock insuffisant pour {line.product.name} dans {src.name} : {available} disponible, {needed[line.product_id]} demandé.')
                    return redirect('inventory:transfer_detail', pk=pk)

            for line in lines:
                src_stock = src_stocks[line.product_id]

                # Décrémenter source
                src_stock.quantity -= line.quantity
                src_stock.save()

                # Incrémenter destination
                dst_stock, _ = Stock.objects.get_or_create(
                    warehouse=dst, product=line.product, defaults={'quantity': 0}
                )
                dst_stock.quantity += line.quantity
                dst_stock.save()

                # Mouvements
                StockMovement.objects.create(
                    product=line.product, warehouse=src,
                    movement_type='transfer_out', quantity=line.quantity,
                    user=request.user, reason=f'Transfert vers {dst.name}',
                    reference=f'TR-{transfer.pk}'
                )
                StockMovement.objects.create(
                    product=line.product, warehouse=dst,
                    movement_type='transfer_in', quantity=line.quantity,
                    user=request.user, reason=f'Transfert depuis {src.name}',
                    reference=f'TR-{transfer.pk}'
                )

            transfer.status = 'validated'
            transfer.save()
            messages.success(request, 'Transfert validé et stocks mis à jour.')

    return redirect('inventory:transfer_detail', pk=pk)


@login_required
def stock_out_list(request):
    company = request.user.company
    outs = StockOut.objects.filter(warehouse__company=company).select_related('product', 'warehouse', 'created_by')
    return render(request, 'inventory/stock_out_list.html', {'outs': outs})


@login_required
def stock_out_create(request):
    company = request.user.company
    if request.method == 'POST':
        form = StockOutForm(request.POST, company=company)
        if form.is_valid():
            with transaction.atomic():
                stock_out = form.save(commit=False)
                stock_out.created_by = request.user
                # Vérification stock
                try:
                    stock = Stock.objects.select_for_update().get(
                        warehouse=stock_out.warehouse, product=stock_out.product
                    )
                except Stock.DoesNotExist:
                    messages.error(request, 'Aucun stock trouvé pour ce produit dans ce magasin.')
                    return redirect('inventory:stock_out_create')

                if stock.quantity < stock_out.quantity:
                    messages.error(request, f'Stock insuffisant: {stock.quantity} disponible, {stock_out.quantity} demandé.')
                    return redirect('inventory:stock_out_create')

                stock.quantity -= stock_out.quantity
                stock.save()
                stock_out.save()

                StockMovement.objects.create(
                    product=stock_out.product, warehouse=stock_out.warehouse,
                    movement_type='out', quantity=stock_out.quantity,
                    user=request.user, reason=stock_out.reason
                )
                messages.success(request, 'Sortie de stock enregistrée.')
                return redirect('inventory:stock_out_list')
    else:
        form = StockOutForm(company=company)
    return render(request, 'inventory/stock_out_form.html', {'form': form})
