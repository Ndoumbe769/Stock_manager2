from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db import transaction
from .models import PurchaseOrder, OrderLine, Reception, ReceptionLine
from .forms import PurchaseOrderForm, ReceptionForm
from inventory.models import Stock, StockMovement
import datetime
from decimal import Decimal, InvalidOperation


@login_required
def order_list(request):
    orders = PurchaseOrder.objects.filter(company=request.user.company).select_related('supplier', 'warehouse')
    status = request.GET.get('status', '')
    q = request.GET.get('q', '')
    if status:
        orders = orders.filter(status=status)
    if q:
        orders = orders.filter(order_number__icontains=q) | orders.filter(supplier__name__icontains=q)
    return render(request, 'purchases/order_list.html', {
        'orders': orders.order_by('-created_at'),
        'status': status, 'q': q,
        'status_choices': PurchaseOrder.STATUS_CHOICES
    })


@login_required
def order_create(request):
    if request.method == 'POST':
        form = PurchaseOrderForm(request.POST, company=request.user.company)
        if form.is_valid():
            order = form.save(commit=False)
            order.company = request.user.company
            order.created_by = request.user
            order.save()
            messages.success(request, f'Commande {order.order_number} créée.')
            return redirect('purchases:order_detail', pk=order.pk)
    else:
        form = PurchaseOrderForm(company=request.user.company)
    return render(request, 'purchases/order_form.html', {'form': form, 'title': 'Nouvelle commande'})


@login_required
def order_detail(request, pk):
    order = get_object_or_404(PurchaseOrder, pk=pk, company=request.user.company)
    lines = order.lines.select_related('product')

    # Ajout de ligne de produit
    if request.method == 'POST' and 'add_line' in request.POST:
        if order.status not in ('draft', 'pending'):
            messages.error(request, 'Impossible de modifier une commande validée.')
            return redirect('purchases:order_detail', pk=pk)
        product_id = request.POST.get('product')
        try:
            qty = int(request.POST.get('quantity', 0))
            price = Decimal(request.POST.get('unit_price', '0').replace(',', '.'))
        except (ValueError, InvalidOperation):
            messages.error(request, 'Quantité ou prix invalide.')
            return redirect('purchases:order_detail', pk=pk)
        from products.models import Product
        product = get_object_or_404(Product, pk=product_id, company=request.user.company)
        if qty > 0:
            OrderLine.objects.create(order=order, product=product, quantity_ordered=qty, unit_price=price)
            messages.success(request, f'Produit {product.name} ajouté.')
        return redirect('purchases:order_detail', pk=pk)

    from products.models import Product
    products = Product.objects.filter(company=request.user.company, is_active=True)
    return render(request, 'purchases/order_detail.html', {
        'order': order, 'lines': lines, 'products': products
    })


@login_required
def order_edit(request, pk):
    order = get_object_or_404(PurchaseOrder, pk=pk, company=request.user.company)
    if order.status not in ('draft', 'pending'):
        messages.error(request, 'Impossible de modifier une commande validée.')
        return redirect('purchases:order_detail', pk=pk)
    if request.method == 'POST':
        form = PurchaseOrderForm(request.POST, instance=order, company=request.user.company)
        if form.is_valid():
            form.save()
            messages.success(request, 'Commande modifiée.')
            return redirect('purchases:order_detail', pk=pk)
    else:
        form = PurchaseOrderForm(instance=order, company=request.user.company)
    return render(request, 'purchases/order_form.html', {'form': form, 'title': 'Modifier commande'})


@login_required
def order_validate(request, pk):
    order = get_object_or_404(PurchaseOrder, pk=pk, company=request.user.company)
    if request.method == 'POST':
        if not order.lines.exists():
            messages.error(request, 'Ajoutez au moins un produit avant de valider la commande.')
        elif order.status == 'draft':
            order.status = 'validated'
            order.save()
            messages.success(request, f'Commande {order.order_number} validée.')
        else:
            messages.error(request, 'Cette commande ne peut pas être validée dans son état actuel.')
    return redirect('purchases:order_detail', pk=pk)


@login_required
def order_cancel(request, pk):
    order = get_object_or_404(PurchaseOrder, pk=pk, company=request.user.company)
    if request.method == 'POST':
        if order.status not in ('received', 'cancelled'):
            order.status = 'cancelled'
            order.save()
            messages.success(request, 'Commande annulée.')
        else:
            messages.error(request, 'Impossible d\'annuler cette commande.')
    return redirect('purchases:order_detail', pk=pk)


@login_required
def order_line_delete(request, pk):
    line = get_object_or_404(OrderLine, pk=pk, order__company=request.user.company)
    order_pk = line.order.pk
    if line.order.status in ('draft', 'pending'):
        line.delete()
        messages.success(request, 'Ligne supprimée.')
    else:
        messages.error(request, 'Impossible de supprimer une ligne sur commande validée.')
    return redirect('purchases:order_detail', pk=order_pk)


@login_required
def reception_create(request, pk):
    order = get_object_or_404(PurchaseOrder, pk=pk, company=request.user.company)
    if order.status not in ('validated', 'partial'):
        messages.error(request, 'Cette commande ne peut pas être réceptionnée.')
        return redirect('purchases:order_detail', pk=pk)

    if request.method == 'POST':
        # Vérifier toutes les quantités avant toute écriture en base
        to_receive = []
        for line in order.lines.select_related('product'):
            try:
                qty = int(request.POST.get(f'qty_{line.pk}', '0') or 0)
            except (ValueError, TypeError):
                qty = 0
            if qty <= 0:
                continue
            if qty > line.quantity_remaining:
                messages.error(request, f'Quantité pour {line.product.name} dépasse le restant ({line.quantity_remaining}).')
                return redirect('purchases:reception_create', pk=pk)
            to_receive.append((line, qty))

        if not to_receive:
            messages.error(request, 'Veuillez saisir au moins une quantité reçue.')
            return redirect('purchases:reception_create', pk=pk)

        with transaction.atomic():
            reception = Reception.objects.create(
                order=order,
                reception_date=request.POST.get('reception_date') or datetime.date.today(),
                received_by=request.user,
                notes=request.POST.get('notes', '')
            )
            warehouse = order.warehouse

            for line, qty in to_receive:
                ReceptionLine.objects.create(reception=reception, order_line=line, quantity_received=qty)

                # Mise à jour de la ligne de commande
                line.quantity_received += qty
                line.save()

                # Mise à jour du stock
                stock, created = Stock.objects.get_or_create(
                    warehouse=warehouse, product=line.product,
                    defaults={'quantity': 0}
                )
                stock.quantity += qty
                stock.save()

                # Mouvement d'entrée
                StockMovement.objects.create(
                    product=line.product,
                    warehouse=warehouse,
                    movement_type='in',
                    quantity=qty,
                    user=request.user,
                    reason=f'Réception commande {order.order_number}',
                    reference=order.order_number
                )

            order.update_status()
            messages.success(request, 'Réception enregistrée et stock mis à jour.')
            return redirect('purchases:order_detail', pk=pk)

    return render(request, 'purchases/reception_form.html', {
        'order': order,
        'lines': order.lines.select_related('product').all(),
        'today': datetime.date.today()
    })


@login_required
def reception_list(request):
    receptions = Reception.objects.filter(
        order__company=request.user.company
    ).select_related('order__supplier', 'received_by').order_by('-reception_date')
    return render(request, 'purchases/reception_list.html', {'receptions': receptions})


@login_required
def reception_detail(request, pk):
    reception = get_object_or_404(Reception, pk=pk, order__company=request.user.company)
    return render(request, 'purchases/reception_detail.html', {'reception': reception})
