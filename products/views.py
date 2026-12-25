from django.views import generic
from django.shortcuts import get_object_or_404
from django.utils.translation import gettext as _
from django.contrib import messages


from .models import Product, Comment
from .forms import CommentForm
from .utils import decorate_product, decorate_products, get_category_summary


class ProductListView(generic.ListView):
    queryset = Product.objects.filter(active=True)
    template_name = 'products/product_list.html'
    context_object_name = 'products'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        products = decorate_products(context['products'])
        context['products'] = products
        context['categories'] = get_category_summary(products)
        context['max_price'] = max((product.price for product in products), default=0)
        context['search_query'] = self.request.GET.get('q', '')
        context['active_category'] = self.request.GET.get('category', '')
        context['sort_mode'] = self.request.GET.get('sort', 'newest')
        context['discount_only'] = self.request.GET.get('discount') == '1'
        return context


class ProductDetailView(generic.DetailView):
    model = Product
    template_name = 'products/product_detail.html'
    context_object_name = 'product'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['comment_form'] = CommentForm()
        product = decorate_product(context['product'])
        context['product'] = product

        others = decorate_products(
            Product.objects.filter(active=True).exclude(pk=product.pk).order_by('-datetime_created')[:10]
        )
        related = [item for item in others if item.category_slug == product.category_slug][:4]
        if len(related) < 4:
            related += [item for item in others if item not in related][: 4 - len(related)]
        context['related_products'] = related
        return context


class WishlistView(generic.ListView):
    template_name = 'products/wishlist.html'
    context_object_name = 'products'

    def get_queryset(self):
        return Product.objects.filter(active=True).order_by('-datetime_created')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['products'] = decorate_products(context['products'])
        return context


class CommentCreateView(generic.CreateView):
    model = Comment
    form_class = CommentForm

    def form_valid(self, form):
        obj = form.save(commit=False)
        obj.author = self.request.user

        product_id = int(self.kwargs['product_id'])
        product = get_object_or_404(Product, id=product_id)
        obj.product = product

        messages.success(self.request, _('Comment successfully created'))

        return super().form_valid(form)
