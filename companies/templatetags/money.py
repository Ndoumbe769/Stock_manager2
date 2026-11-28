from decimal import Decimal, InvalidOperation

from django import template

register = template.Library()


@register.filter
def fcfa(value):
    """Affiche un montant en francs CFA : 19500 -> « 19 500 FCFA ». Vide -> « — »."""
    if value in (None, ''):
        return '—'
    try:
        amount = Decimal(value).quantize(Decimal('1'))
    except (InvalidOperation, TypeError, ValueError):
        return value
    return f'{int(amount):,}'.replace(',', ' ') + ' FCFA'
