from django import template

register = template.Library()

@register.filter
def translate_number(value):
    value = str(value)
    english_to_persian_table = value.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹')
    return value.translate(english_to_persian_table)


@register.filter
def multiply(value, arg):
    try:
        return int(value) * int(arg)
    except (TypeError, ValueError):
        return 0
