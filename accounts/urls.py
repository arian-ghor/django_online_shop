from django.urls import path

from . import auth_views, views

urlpatterns = [
    path('dashboard/', views.dashboard_view, name='user_dashboard'),
    path('profile/', views.profile_view, name='user_profile'),
    path('phone/', auth_views.phone_link_view, name='phone_link'),
    path('sessions/', auth_views.sessions_view, name='user_sessions'),
]
