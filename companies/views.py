from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum
from django.http import JsonResponse
from .models import Company
from .forms import CompanyForm
from inventory.models import Stock, StockMovement
from products.models import Product
from warehouses.models import Warehouse
from suppliers.models import Supplier
from purchases.models import PurchaseOrder
from django.utils import timezone
from datetime import timedelta
import json


def _dashboard_stats(company):
    stocks = list(Stock.objects.filter(warehouse__company=company).select_related('product', 'warehouse'))
    status_counts = {'normal': 0, 'faible': 0, 'rupture': 0}
    for s in stocks:
        status_counts[s.status] += 1

    # Entrées / sorties des 7 derniers jours (transferts inclus)
    today = timezone.localdate()
    days = [today - timedelta(days=i) for i in range(6, -1, -1)]
    entries, exits = [], []
    for d in days:
        qs = StockMovement.objects.filter(warehouse__company=company, date__date=d)
        entries.append(qs.filter(movement_type__in=('in', 'transfer_in')).aggregate(t=Sum('quantity'))['t'] or 0)
        exits.append(qs.filter(movement_type__in=('out', 'transfer_out')).aggregate(t=Sum('quantity'))['t'] or 0)

    return {
        'kpis': {
            'total_products': Product.objects.filter(company=company, is_active=True).count(),
            'total_quantity': sum(s.quantity for s in stocks),
            'total_alerts': status_counts['faible'] + status_counts['rupture'],
            'pending_orders': PurchaseOrder.objects.filter(
                company=company, status__in=('pending', 'validated', 'partial')).count(),
            'total_warehouses': Warehouse.objects.filter(company=company, is_active=True).count(),
            'total_suppliers': Supplier.objects.filter(company=company, is_active=True).count(),
            'received_orders': PurchaseOrder.objects.filter(company=company, status='received').count(),
        },
        'chart': {
            'labels': [d.strftime('%d/%m') for d in days],
            'entries': entries,
            'exits': exits,
        },
        'status': [status_counts['normal'], status_counts['faible'], status_counts['rupture']],
        'alert_stocks': [s for s in stocks if s.status != 'normal'],
    }


@login_required
def dashboard(request):
    company = request.user.company
    if not company:
        return render(request, 'companies/no_company.html')

    stats = _dashboard_stats(company)
    context = {
        **stats['kpis'],
        'alert_stocks': sorted(stats['alert_stocks'], key=lambda s: s.quantity)[:6],
        'chart_json': json.dumps(stats['chart']),
        'status_json': json.dumps(stats['status']),
        'recent_movements': StockMovement.objects.filter(
            warehouse__company=company
        ).select_related('product', 'warehouse', 'user').order_by('-date')[:8],
        'recent_orders': PurchaseOrder.objects.filter(company=company).select_related('supplier').order_by('-created_at')[:5],
    }
    return render(request, 'companies/dashboard.html', context)


@login_required
def dashboard_stats(request):
    company = request.user.company
    if not company:
        return JsonResponse({'error': 'no_company'}, status=404)
    stats = _dashboard_stats(company)
    return JsonResponse({
        'kpis': stats['kpis'],
        'chart': stats['chart'],
        'status': stats['status'],
        'updated_at': timezone.localtime().strftime('%H:%M:%S'),
    })


@login_required
def company_list(request):
    if not request.user.is_admin:
        return redirect('companies:dashboard')
    companies = Company.objects.all().order_by('name')
    return render(request, 'companies/company_list.html', {'companies': companies})


@login_required
def company_create(request):
    if not request.user.is_admin:
        return redirect('companies:dashboard')
    if request.method == 'POST':
        form = CompanyForm(request.POST)
        if form.is_valid():
            company = form.save()
            messages.success(request, f'Entreprise "{company.name}" créée.')
            return redirect('companies:company_list')
    else:
        form = CompanyForm()
    return render(request, 'companies/company_form.html', {'form': form, 'title': 'Nouvelle entreprise'})


@login_required
def company_detail(request, pk):
    company = get_object_or_404(Company, pk=pk)
    return render(request, 'companies/company_detail.html', {'company': company})


@login_required
def company_edit(request, pk):
    company = get_object_or_404(Company, pk=pk)
    if request.method == 'POST':
        form = CompanyForm(request.POST, instance=company)
        if form.is_valid():
            form.save()
            messages.success(request, 'Entreprise modifiée.')
            return redirect('companies:company_detail', pk=pk)
    else:
        form = CompanyForm(instance=company)
    return render(request, 'companies/company_form.html', {'form': form, 'title': 'Modifier entreprise'})
