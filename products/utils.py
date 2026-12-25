from collections import Counter

CATEGORIES = [
    ('shoes', 'کفش و کتانی', ('کفش', 'کتانی')),
    ('clothing', 'پوشاک', ('تی‌شرت', 'تی شرت', 'پیراهن', 'شلوار', 'هودی', 'کاپشن', 'کلاه')),
    ('bags', 'کیف و کوله', ('کیف', 'کوله')),
    ('accessories', 'ساعت و اکسسوری', ('ساعت', 'عینک')),
    ('digital', 'لوازم دیجیتال', ('هدفون', 'موس', 'کیبورد')),
    ('home', 'خانه و آشپزخانه', ('لامپ', 'بطری', 'ماگ', 'دفتر')),
]


def get_category(title):
    title = title or ''
    for slug, name, keywords in CATEGORIES:
        if any(keyword in title for keyword in keywords):
            return slug, name
    return 'other', 'سایر'


def decorate_product(product, is_new=False):
    slug, name = get_category(product.title)
    product.category_slug = slug
    product.category_name = name
    product.rating = round(4.2 + ((product.pk * 37) % 8) / 10, 1)
    product.rating_display = f'{product.rating:.1f}'
    product.rating_count = 18 + (product.pk * 13) % 120

    discount = 0
    if product.pk % 4 == 0:
        discount = 20
    elif product.pk % 5 == 0:
        discount = 15
    elif product.pk % 7 == 0:
        discount = 10
    product.discount_percent = discount
    if discount:
        old_price = product.price / (1 - discount / 100)
        product.old_price = int(round(old_price / 1000.0) * 1000)
    else:
        product.old_price = 0
    product.is_new = is_new
    return product


def decorate_products(products):
    products = list(products)
    newest_ids = {
        product.pk
        for product in sorted(products, key=lambda item: item.datetime_created, reverse=True)[:4]
    }
    for product in products:
        decorate_product(product, is_new=product.pk in newest_ids)
    return products


def get_category_summary(products):
    counts = Counter(product.category_slug for product in products if getattr(product, 'category_slug', None))
    summary = [
        {'slug': slug, 'name': name, 'count': counts.get(slug, 0)}
        for slug, name, _ in CATEGORIES
    ]
    other = counts.get('other', 0)
    if other:
        summary.append({'slug': 'other', 'name': 'سایر', 'count': other})
    return summary
