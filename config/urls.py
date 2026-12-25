"""config URL Configuration

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.0/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.contrib import admin
from django.urls import path, include
from django.views.generic import RedirectView
from django.templatetags.static import static

from django.conf import settings
from django.conf.urls.static import static as static_serve

from accounts import auth_views as phone_auth_views

urlpatterns = [
    path('favicon.ico', RedirectView.as_view(url=static('img/favicon.ico'), permanent=True)),
    path('admin/', admin.site.urls),
    path('', include('pages.urls')),
    # Phone OTP authentication overrides for allauth login/signup/logout paths
    path('accounts/login/', phone_auth_views.phone_login_view, name='phone_login'),
    path('accounts/login/verify/', phone_auth_views.phone_verify_view, name='phone_verify'),
    path('accounts/login/resend/', phone_auth_views.phone_resend_view, name='phone_resend'),
    path('accounts/login/change/', phone_auth_views.phone_change_view, name='phone_change'),
    path('accounts/signup/', phone_auth_views.phone_login_view, name='phone_signup'),
    path('accounts/logout/', phone_auth_views.logout_view, name='phone_logout'),
    path('accounts/legacy-login/', phone_auth_views.legacy_login_view, name='legacy_login'),
    path('accounts/', include('allauth.urls')),
    path('account/', include('accounts.urls')),
    path('products/', include('products.urls')),
    path('cart/', include('cart.urls')),
    path('order/', include('orders.urls')),
    path('payment/', include('payment.urls')),

    # Rosetta (i18n)
    path('rosetta/', include('rosetta.urls')),
] + static_serve(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
