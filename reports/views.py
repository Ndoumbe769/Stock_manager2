from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from inventory.models import Stock, StockMovement
from purchases.models import PurchaseOrder
from products.models import Product
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment
import datetime


@login_required
def reports_home(request):
    return render(request, 'reports/home.html')


@login_required
def report_stock(request):
    company = request.user.company
    stocks = Stock.objects.filter(
        warehouse__company=company
    ).select_related('product__category', 'warehouse').order_by('warehouse__name', 'product__name')
    return render(request, 'reports/stock.html', {'stocks': stocks})


@login_required
def report_movements(request):
    company = request.user.company
    movements = StockMovement.objects.filter(
        warehouse__company=company
    ).select_related('product', 'warehouse', 'user').order_by('-date')

    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    if date_from:
        movements = movements.filter(date__date__gte=date_from)
    if date_to:
        movements = movements.filter(date__date__lte=date_to)

    return render(request, 'reports/movements.html', {
        'movements': movements[:200], 'date_from': date_from, 'date_to': date_to
    })


@login_required
def report_orders(request):
    company = request.user.company
    orders = PurchaseOrder.objects.filter(company=company).select_related('supplier', 'warehouse')
    return render(request, 'reports/orders.html', {'orders': orders})


@login_required
def export_stock_excel(request):
    company = request.user.company
    stocks = Stock.objects.filter(warehouse__company=company).select_related('product__category', 'warehouse')

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'État des Stocks'

    # Styles
    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill(fill_type='solid', fgColor='1B3A6B')

    headers = ['Produit', 'Référence', 'Catégorie', 'Magasin', 'Quantité', 'Seuil Min', 'Statut']
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal='center')

    for row, stock in enumerate(stocks, 2):
        ws.cell(row=row, column=1, value=stock.product.name)
        ws.cell(row=row, column=2, value=stock.product.reference)
        ws.cell(row=row, column=3, value=stock.product.category.name if stock.product.category else '')
        ws.cell(row=row, column=4, value=stock.warehouse.name)
        ws.cell(row=row, column=5, value=stock.quantity)
        ws.cell(row=row, column=6, value=stock.product.min_stock)
        ws.cell(row=row, column=7, value=stock.status_display)

    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 20

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=stocks_{datetime.date.today()}.xlsx'
    wb.save(response)
    return response


@login_required
def export_movements_excel(request):
    company = request.user.company
    movements = StockMovement.objects.filter(
        warehouse__company=company
    ).select_related('product', 'warehouse', 'user').order_by('-date')[:1000]

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = 'Mouvements de Stock'

    header_font = Font(bold=True, color='FFFFFF')
    header_fill = PatternFill(fill_type='solid', fgColor='1B3A6B')

    headers = ['Date', 'Produit', 'Magasin', 'Type', 'Quantité', 'Utilisateur', 'Motif', 'Référence']
    for col, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col, value=h)
        cell.font = header_font
        cell.fill = header_fill

    for row, m in enumerate(movements, 2):
        ws.cell(row=row, column=1, value=m.date.strftime('%d/%m/%Y %H:%M'))
        ws.cell(row=row, column=2, value=m.product.name)
        ws.cell(row=row, column=3, value=m.warehouse.name)
        ws.cell(row=row, column=4, value=m.get_movement_type_display())
        ws.cell(row=row, column=5, value=m.quantity)
        ws.cell(row=row, column=6, value=str(m.user) if m.user else '')
        ws.cell(row=row, column=7, value=m.reason)
        ws.cell(row=row, column=8, value=m.reference)

    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = 18

    response = HttpResponse(
        content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
    )
    response['Content-Disposition'] = f'attachment; filename=mouvements_{datetime.date.today()}.xlsx'
    wb.save(response)
    return response
