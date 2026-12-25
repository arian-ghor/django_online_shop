from django.views.generic import TemplateView

from products.models import Product
from products.utils import decorate_products, get_category_summary


class HomePageView(TemplateView):
    template_name = 'home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_products = decorate_products(Product.objects.filter(active=True).order_by('-datetime_created'))
        context['featured_products'] = all_products[:8]
        context['new_products'] = all_products[:8]
        context['special_offers'] = sorted(
            [product for product in all_products if product.discount_percent],
            key=lambda item: (-item.discount_percent, item.pk),
        )[:4]
        context['best_sellers'] = sorted(all_products, key=lambda item: (-item.rating_count, item.pk))[:8]
        context['categories'] = get_category_summary(all_products)
        context['hero_product'] = (
            context['special_offers'][0]
            if context['special_offers']
            else (all_products[0] if all_products else None)
        )
        context['total_products'] = len(all_products)
        return context


class AboutUsPageView(TemplateView):
    template_name = 'pages/aboutus.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['total_products'] = Product.objects.filter(active=True).count()
        return context
