from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .forms import CustomUserChangeForm, CustomUserCreationForm
from .models import CustomUser, PhoneOTP


@admin.register(CustomUser)
class CustomUserAdmin(UserAdmin):
    model = CustomUser
    add_form = CustomUserCreationForm
    form = CustomUserChangeForm
    list_display = ('email', 'username', 'phone_number', 'is_staff')
    search_fields = ('email', 'username', 'phone_number')
    fieldsets = UserAdmin.fieldsets + (
        ('اطلاعات تماس', {'fields': ('phone_number',)}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ('اطلاعات تماس', {'fields': ('email', 'phone_number')}),
    )


@admin.register(PhoneOTP)
class PhoneOTPAdmin(admin.ModelAdmin):
    list_display = ('id', 'phone_number', 'purpose', 'created_at', 'expires_at', 'consumed_at', 'attempts')
    list_filter = ('purpose',)
    search_fields = ('phone_number',)
    readonly_fields = (
        'phone_number', 'code_salt', 'code_hash', 'purpose', 'user',
        'ip_address', 'created_at', 'expires_at', 'consumed_at', 'attempts',
    )

    def has_add_permission(self, request):
        return False
