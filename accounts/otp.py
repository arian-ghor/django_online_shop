import hashlib
import hmac
import ipaddress
import math
import re
import secrets
from datetime import timedelta

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from .models import PhoneOTP
from .sms import SMSConfigurationError, SMSDeliveryError, send_otp_sms

PERSIAN_DIGITS = '۰۱۲۳۴۵۶۷۸۹'
ARABIC_DIGITS = '٠١٢٣٤٥٦٧٨٩'


class OTPError(Exception):
    def __init__(self, message, retry_after=0):
        super().__init__(message)
        self.message = message
        self.retry_after = retry_after


class OTPRateLimited(OTPError):
    pass


class OTPDeliveryFailed(OTPError):
    pass


class OTPVerificationError(OTPError):
    def __init__(self, message, kind='invalid'):
        super().__init__(message)
        self.kind = kind


def translate_digits(value):
    text = str(value or '')
    table = str.maketrans(PERSIAN_DIGITS + ARABIC_DIGITS, '0123456789' * 2)
    return text.translate(table)


def normalize_phone(value):
    text = translate_digits(value).strip()
    cleaned = re.sub(r'[\s\-_()]', '', text)
    if cleaned.startswith('+'):
        cleaned = '+' + re.sub(r'\D', '', cleaned[1:])
    else:
        cleaned = re.sub(r'\D', '', cleaned)

    if cleaned.startswith('+98'):
        national = cleaned[3:]
    elif cleaned.startswith('0098'):
        national = cleaned[4:]
    elif cleaned.startswith('98') and len(cleaned) == 12:
        national = cleaned[2:]
    elif cleaned.startswith('0') and len(cleaned) == 11:
        national = cleaned[1:]
    elif len(cleaned) == 10:
        national = cleaned
    else:
        raise ValueError('شماره موبایل معتبر نیست.')

    if not re.fullmatch(r'9\d{9}', national):
        raise ValueError('شماره موبایل معتبر نیست. نمونه صحیح: 09123456789')

    return f'+98{national}'


def to_local_phone(normalized):
    if normalized.startswith('+98'):
        return f'0{normalized[3:]}'
    return normalized


def mask_phone(normalized):
    local = to_local_phone(normalized)
    if len(local) < 8:
        return local
    return f'{local[:4]}***{local[-4:]}'


def normalize_otp_code(value):
    code = re.sub(r'[\s\-]', '', translate_digits(value).strip())
    if not re.fullmatch(r'\d{6}', code):
        raise ValueError('کد تأیید باید ۶ رقم باشد.')
    return code


def _hash_code(code, salt):
    key = settings.OTP_HASH_SECRET.encode('utf-8')
    message = f'{salt}:{code}'.encode('utf-8')
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def generate_otp_code():
    return ''.join(secrets.choice('0123456789') for _ in range(6))


def get_client_ip(request):
    raw = request.META.get('REMOTE_ADDR')
    if not raw:
        return None
    try:
        return str(ipaddress.ip_address(raw))
    except ValueError:
        return None


def _retry_after_until(target_time, now):
    return max(1, math.ceil((target_time - now).total_seconds()))


def issue_otp(*, phone_number, purpose, request, user=None):
    now = timezone.now()
    cooldown = int(getattr(settings, 'OTP_RESEND_COOLDOWN_SECONDS', 60))
    window_seconds = int(getattr(settings, 'OTP_RATE_WINDOW_SECONDS', 900))
    max_per_phone = int(getattr(settings, 'OTP_MAX_REQUESTS_PER_PHONE', 5))
    max_per_ip = int(getattr(settings, 'OTP_MAX_REQUESTS_PER_IP', 15))
    ttl = int(getattr(settings, 'OTP_CODE_TTL_SECONDS', 120))
    ip = get_client_ip(request)

    with transaction.atomic():
        latest = PhoneOTP.objects.filter(phone_number=phone_number).order_by('-created_at').first()
        if latest:
            elapsed = (now - latest.created_at).total_seconds()
            if elapsed < cooldown:
                retry_after = _retry_after_until(
                    latest.created_at + timedelta(seconds=cooldown), now
                )
                raise OTPRateLimited(
                    f'لطفاً {retry_after} ثانیه دیگر برای دریافت کد جدید تلاش کنید.',
                    retry_after=retry_after,
                )

        window_start = now - timedelta(seconds=window_seconds)
        recent_for_phone = PhoneOTP.objects.filter(
            phone_number=phone_number, created_at__gte=window_start
        )
        if recent_for_phone.count() >= max_per_phone:
            oldest = recent_for_phone.order_by('created_at').first()
            retry_after = _retry_after_until(
                oldest.created_at + timedelta(seconds=window_seconds), now
            ) if oldest else window_seconds
            raise OTPRateLimited(
                'تعداد درخواست کد برای این شماره بیش از حد مجاز است. لطفاً بعداً تلاش کنید.',
                retry_after=retry_after,
            )

        if ip:
            recent_for_ip = PhoneOTP.objects.filter(
                ip_address=ip, created_at__gte=window_start
            )
            if recent_for_ip.count() >= max_per_ip:
                oldest = recent_for_ip.order_by('created_at').first()
                retry_after = _retry_after_until(
                    oldest.created_at + timedelta(seconds=window_seconds), now
                ) if oldest else window_seconds
                raise OTPRateLimited(
                    'تعداد درخواست کد از این دستگاه بیش از حد مجاز است. لطفاً بعداً تلاش کنید.',
                    retry_after=retry_after,
                )

        PhoneOTP.objects.filter(
            phone_number=phone_number, consumed_at__isnull=True
        ).update(consumed_at=now)

        code = generate_otp_code()
        salt = secrets.token_hex(16)
        otp = PhoneOTP.objects.create(
            phone_number=phone_number,
            code_salt=salt,
            code_hash=_hash_code(code, salt),
            purpose=purpose,
            user=user if purpose == PhoneOTP.PURPOSE_LINK else None,
            ip_address=ip,
            expires_at=now + timedelta(seconds=ttl),
        )

    try:
        delivery_mode = send_otp_sms(phone_number, code)
    except (SMSDeliveryError, SMSConfigurationError) as exc:
        PhoneOTP.objects.filter(pk=otp.pk).update(consumed_at=timezone.now())
        message = str(exc) if isinstance(exc, SMSConfigurationError) else 'ارسال پیامک ناموفق بود. لطفاً دوباره تلاش کنید.'
        raise OTPDeliveryFailed(message)

    return otp, code, delivery_mode == 'dev'


def verify_otp(*, otp_id, phone_number, purpose, code):
    now = timezone.now()
    max_attempts = int(getattr(settings, 'OTP_MAX_VERIFY_ATTEMPTS', 5))
    error = None

    with transaction.atomic():
        otp = (
            PhoneOTP.objects.select_for_update()
            .filter(pk=otp_id, phone_number=phone_number, purpose=purpose)
            .first()
        )

        if otp is None:
            error = OTPVerificationError(
                'کد تأیید نامعتبر است. لطفاً کد جدید دریافت کنید.', kind='invalid'
            )
        elif otp.consumed_at is not None:
            error = OTPVerificationError(
                'این کد قبلاً استفاده شده است. لطفاً کد جدید دریافت کنید.', kind='used'
            )
        elif otp.expires_at <= now:
            error = OTPVerificationError(
                'کد تأیید منقضی شده است. لطفاً کد جدید دریافت کنید.', kind='expired'
            )
        elif otp.attempts >= max_attempts:
            error = OTPVerificationError(
                'تعداد تلاش‌های ناموفق بیش از حد مجاز است. لطفاً کد جدید دریافت کنید.',
                kind='attempts',
            )
        else:
            candidate = _hash_code(code, otp.code_salt)
            if not hmac.compare_digest(candidate, otp.code_hash):
                otp.attempts += 1
                otp.save(update_fields=['attempts'])
                remaining = max(0, max_attempts - otp.attempts)
                if remaining == 0:
                    error = OTPVerificationError(
                        'کد تأیید نادرست است و تعداد تلاش‌ها به پایان رسید. لطفاً کد جدید دریافت کنید.',
                        kind='attempts',
                    )
                else:
                    error = OTPVerificationError(
                        f'کد تأیید نادرست است. {remaining} تلاش دیگر باقی مانده است.',
                        kind='invalid',
                    )
            else:
                updated = PhoneOTP.objects.filter(
                    pk=otp.pk, consumed_at__isnull=True
                ).update(consumed_at=now)
                if updated:
                    otp.consumed_at = now
                else:
                    error = OTPVerificationError(
                        'این کد قبلاً استفاده شده است. لطفاً کد جدید دریافت کنید.',
                        kind='used',
                    )

    if error is not None:
        raise error
    return otp
