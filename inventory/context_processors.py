from django.db.models import F

from .models import Stock


def alert_count(company):
    if not company:
        return 0
    return Stock.objects.filter(
        warehouse__company=company, quantity__lte=F('product__min_stock')
    ).count()


def stock_alerts(request):
    user = getattr(request, 'user', None)
    if not user or not user.is_authenticated:
        return {}
    return {'stock_alert_count': alert_count(user.company)}
