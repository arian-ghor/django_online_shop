from django.urls import path

from .views import ProductListView, ProductDetailView, CommentCreateView, WishlistView

urlpatterns = [
    path('', ProductListView.as_view(), name='product_list'),
    path('wishlist/', WishlistView.as_view(), name='wishlist'),
    path('<int:pk>/', ProductDetailView.as_view(), name='product_detail'),
    path('comment/<int:product_id>/', CommentCreateView.as_view(), name='comment_create'),
]
