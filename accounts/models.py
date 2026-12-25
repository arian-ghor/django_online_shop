from django.conf import settings
from django.contrib.auth.models import AbstractUser
from django.db import models


class CustomUser(AbstractUser):
    phone_number = models.CharField(
        'شماره موبایل',
        max_length=16,
        unique=True,
        null=True,
        blank=True,
        help_text='شماره موبایل به قالب بین‌المللی +989xxxxxxxxx ذخیره می‌شود.',
    )

    @property
    def phone_display(self):
        if not self.phone_number:
            return ''
        national = self.phone_number
        if national.startswith('+98'):
            national = national[3:]
        return f'0{national}'

    @property
    def display_name(self):
        full_name = self.get_full_name().strip()
        return full_name or self.phone_display or self.email or self.username

    @property
    def avatar_initial(self):
        name = self.first_name.strip() or self.display_name
        return name[:1] if name else 'ک'


class PhoneOTP(models.Model):
    PURPOSE_LOGIN = 'login'
    PURPOSE_LINK = 'link'
    PURPOSE_CHOICES = (
        (PURPOSE_LOGIN, 'ورود یا ثبت‌نام'),
        (PURPOSE_LINK, 'اتصال شماره موبایل'),
    )

    phone_number = models.CharField(max_length=16, db_index=True)
    code_salt = models.CharField(max_length=32)
    code_hash = models.CharField(max_length=64)
    purpose = models.CharField(max_length=16, choices=PURPOSE_CHOICES, default=PURPOSE_LOGIN)
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='phone_otps',
    )
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['phone_number', 'created_at']),
            models.Index(fields=['ip_address', 'created_at']),
        ]

    def __str__(self):
        return f'PhoneOTP #{self.pk} ({self.purpose})'

    @property
    def is_expired(self):
        from django.utils import timezone

        return self.expires_at <= timezone.now()

    @property
    def is_consumed(self):
        return self.consumed_at is not None
