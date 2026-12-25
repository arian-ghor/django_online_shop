from collections import Counter

from .models import Product
from .utils import CATEGORIES, get_category


def nav_categories(request):
    counts = Counter()
    titles = Product.objects.filter(active=True).values_list('title', flat=True)
    for title in titles:
        slug, _ = get_category(title)
        counts[slug] += 1
    categories = [
        {'slug': slug, 'name': name, 'count': counts.get(slug, 0)}
        for slug, name, _ in CATEGORIES
    ]
    return {'nav_categories': categories}
