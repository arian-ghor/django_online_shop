import math
import secrets
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib import messages
from django.contrib.auth import login as auth_login
from django.contrib.auth import logout as auth_logout
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_POST

from .forms import LegacyLoginForm, OTPVerifyForm, PhoneNumberForm
from .models import PhoneOTP
from .otp import (
    OTPDeliveryFailed,
    OTPRateLimited,
    OTPVerificationError,
    issue_otp,
    mask_phone,
    to_local_phone,
    verify_otp,
)
from .session_utils import (
    delete_all_user_sessions,
    delete_other_user_sessions,
    get_active_user_sessions,
    record_login_meta,
)
from .sms import is_dev_sms_mode

OTP_SESSION_KEY = 'phone_otp_state'
OTP_DEV_CODE_KEY = 'phone_otp_dev_code'
MODEL_BACKEND = 'django.contrib.auth.backends.ModelBackend'


def _wants_otp_json(request):
    return request.headers.get('X-OTP-Ajax') == '1'


def _safe_next(request, value):
    if value and url_has_allowed_host_and_scheme(
        value,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return value
    return ''


def _get_state(request):
    state = request.session.get(OTP_SESSION_KEY)
    if not isinstance(state, dict):
        return None
    if not state.get('phone') or not state.get('otp_id'):
        return None
    if state.get('purpose') not in (PhoneOTP.PURPOSE_LOGIN, PhoneOTP.PURPOSE_LINK):
        return None
    return state


def _set_state(request, *, phone, otp_id, purpose, next_url='', user_id=None):
    request.session[OTP_SESSION_KEY] = {
        'phone': phone,
        'otp_id': otp_id,
        'purpose': purpose,
        'next_url': next_url or '',
        'user_id': user_id,
    }
    request.session.modified = True


def _clear_state(request):
    request.session.pop(OTP_SESSION_KEY, None)
    request.session.pop(OTP_DEV_CODE_KEY, None)


def _remember_dev_code(request, code, is_dev):
    if is_dev:
        request.session[OTP_DEV_CODE_KEY] = code
    else:
        request.session.pop(OTP_DEV_CODE_KEY, None)


def _generate_username(phone_number):
    User = get_user_model()
    base = f'user_{phone_number[-10:]}'
    candidate = base
    while User.objects.filter(username__iexact=candidate).exists():
        candidate = f'{base}_{secrets.token_hex(2)}'
    return candidate


def _complete_login(request, phone_number, next_url):
    User = get_user_model()
    created = False
    try:
        with transaction.atomic():
            user = User.objects.select_for_update().filter(phone_number=phone_number).first()
            if user is None:
                user = User.objects.create_user(
                    username=_generate_username(phone_number),
                    phone_number=phone_number,
                )
                created = True
            if not user.is_active:
                _clear_state(request)
                messages.error(request, 'حساب کاربری شما غیرفعال است. لطفاً با پشتیبانی تماس بگیرید.')
                return redirect('phone_login')
    except IntegrityError:
        user = User.objects.filter(phone_number=phone_number).first()
        if user is None or not user.is_active:
            _clear_state(request)
            messages.error(request, 'امکان ورود به حساب وجود ندارد.')
            return redirect('phone_login')

    auth_login(request, user, backend=MODEL_BACKEND)
    _clear_state(request)
    record_login_meta(request, 'otp')

    if created:
        messages.success(request, 'حساب کاربری شما ساخته شد و به کدیار شاپ خوش آمدید.')
    else:
        messages.success(request, 'با موفقیت وارد حساب خود شدید.')
    return redirect(_safe_next(request, next_url) or settings.LOGIN_REDIRECT_URL)


def _complete_link(request, phone_number):
    User = get_user_model()
    if User.objects.filter(phone_number=phone_number).exclude(pk=request.user.pk).exists():
        _clear_state(request)
        messages.error(request, 'این شماره موبایل قبلاً به حساب دیگری متصل شده است.')
        return redirect('phone_link')
    try:
        request.user.phone_number = phone_number
        request.user.save(update_fields=['phone_number'])
    except IntegrityError:
        _clear_state(request)
        messages.error(request, 'این شماره موبایل قبلاً به حساب دیگری متصل شده است.')
        return redirect('phone_link')
    _clear_state(request)
    messages.success(request, 'شماره موبایل با موفقیت به حساب شما متصل شد.')
    return redirect('user_profile')


@never_cache
def phone_login_view(request):
    next_url = _safe_next(request, request.POST.get('next') or request.GET.get('next'))
    if request.user.is_authenticated:
        return redirect(next_url or settings.LOGIN_REDIRECT_URL)

    form = PhoneNumberForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        phone_number = form.cleaned_data['phone_number']
        User = get_user_model()
        inactive_user = User.objects.filter(phone_number=phone_number, is_active=False).exists()
        if inactive_user:
            form.add_error('phone_number', 'این حساب کاربری غیرفعال است. لطفاً با پشتیبانی تماس بگیرید.')
        else:
            try:
                otp, code, is_dev = issue_otp(
                    phone_number=phone_number,
                    purpose=PhoneOTP.PURPOSE_LOGIN,
                    request=request,
                )
            except OTPRateLimited as exc:
                form.add_error('phone_number', exc.message)
            except OTPDeliveryFailed as exc:
                form.add_error(None, exc.message)
            else:
                _set_state(
                    request,
                    phone=phone_number,
                    otp_id=otp.pk,
                    purpose=PhoneOTP.PURPOSE_LOGIN,
                    next_url=next_url,
                )
                _remember_dev_code(request, code, is_dev)
                messages.success(request, f'کد تأیید به شماره {mask_phone(phone_number)} ارسال شد.')
                return redirect('phone_verify')

    return render(
        request,
        'account/phone_login.html',
        {
            'form': form,
            'next': next_url,
            'sms_dev_mode': is_dev_sms_mode(),
        },
    )


@never_cache
def phone_verify_view(request):
    state = _get_state(request)
    if state is None:
        messages.info(request, 'ابتدا شماره موبایل خود را وارد کنید.')
        return redirect('phone_login')

    purpose = state['purpose']
    if purpose == PhoneOTP.PURPOSE_LINK:
        if not request.user.is_authenticated or str(request.user.pk) != str(state.get('user_id')):
            _clear_state(request)
            return redirect('phone_login')
    elif request.user.is_authenticated:
        _clear_state(request)
        return redirect(settings.LOGIN_REDIRECT_URL)

    otp = PhoneOTP.objects.filter(
        pk=state['otp_id'], phone_number=state['phone'], purpose=purpose
    ).first()
    if otp is None:
        _clear_state(request)
        messages.warning(request, 'درخواست کد تأیید معتبر نیست. لطفاً شماره موبایل را دوباره وارد کنید.')
        return redirect('phone_link' if purpose == PhoneOTP.PURPOSE_LINK else 'phone_login')

    form = OTPVerifyForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            try:
                verify_otp(
                    otp_id=state['otp_id'],
                    phone_number=state['phone'],
                    purpose=purpose,
                    code=form.cleaned_data['code'],
                )
            except OTPVerificationError as exc:
                form.add_error('code', exc.message)
            else:
                if purpose == PhoneOTP.PURPOSE_LINK:
                    response = _complete_link(request, state['phone'])
                else:
                    response = _complete_login(request, state['phone'], state.get('next_url', ''))
                if _wants_otp_json(request):
                    return JsonResponse({'ok': True, 'redirect': response.url})
                return response

        if _wants_otp_json(request):
            errors = [str(error) for error in form.errors.get('code', [])]
            errors.extend(str(error) for error in form.non_field_errors())
            if not errors:
                errors = ['کد تأیید معتبر نیست.']
            return JsonResponse({'ok': False, 'errors': errors}, status=400)

    now = timezone.now()
    cooldown = int(getattr(settings, 'OTP_RESEND_COOLDOWN_SECONDS', 60))
    resend_remaining = max(
        0, math.ceil((otp.created_at + timedelta(seconds=cooldown) - now).total_seconds())
    )
    resend_progress = (
        max(0, min(100, round((resend_remaining / cooldown) * 100))) if cooldown > 0 else 0
    )
    resend_clock = f'{resend_remaining // 60:02d}:{resend_remaining % 60:02d}'
    dev_otp_code = request.session.get(OTP_DEV_CODE_KEY) if is_dev_sms_mode() else None

    return render(
        request,
        'account/phone_verify.html',
        {
            'form': form,
            'purpose': purpose,
            'phone_display': to_local_phone(state['phone']),
            'phone_masked': mask_phone(state['phone']),
            'resend_remaining': resend_remaining,
            'resend_cooldown': cooldown,
            'resend_progress': resend_progress,
            'resend_clock': resend_clock,
            'code_ttl_seconds': int(getattr(settings, 'OTP_CODE_TTL_SECONDS', 120)),
            'dev_otp_code': dev_otp_code,
            'next': state.get('next_url', ''),
        },
    )


@require_POST
@never_cache
def phone_resend_view(request):
    state = _get_state(request)
    if state is None:
        messages.warning(request, 'ابتدا شماره موبایل خود را وارد کنید.')
        return redirect('phone_login')

    purpose = state['purpose']
    phone_number = state['phone']
    User = get_user_model()

    if purpose == PhoneOTP.PURPOSE_LINK:
        if not request.user.is_authenticated or str(request.user.pk) != str(state.get('user_id')):
            _clear_state(request)
            return redirect('phone_login')
        if User.objects.filter(phone_number=phone_number).exclude(pk=request.user.pk).exists():
            _clear_state(request)
            messages.error(request, 'این شماره موبایل قبلاً به حساب دیگری متصل شده است.')
            return redirect('phone_link')

    try:
        otp, code, is_dev = issue_otp(
            phone_number=phone_number,
            purpose=purpose,
            request=request,
            user=request.user if purpose == PhoneOTP.PURPOSE_LINK else None,
        )
    except OTPRateLimited as exc:
        messages.warning(request, exc.message)
        return redirect('phone_verify')
    except OTPDeliveryFailed as exc:
        messages.error(request, exc.message)
        return redirect('phone_verify')

    state['otp_id'] = otp.pk
    request.session[OTP_SESSION_KEY] = state
    request.session.modified = True
    _remember_dev_code(request, code, is_dev)
    messages.success(request, f'کد تأیید جدید به شماره {mask_phone(phone_number)} ارسال شد.')
    return redirect('phone_verify')


@require_POST
@never_cache
def phone_change_view(request):
    state = _get_state(request) or {}
    purpose = state.get('purpose')
    next_url = state.get('next_url') or ''
    _clear_state(request)
    if purpose == PhoneOTP.PURPOSE_LINK and request.user.is_authenticated:
        return redirect('phone_link')
    url = reverse('phone_login')
    if next_url:
        url = f'{url}?{urlencode({"next": next_url})}'
    return redirect(url)


@login_required
@never_cache
def phone_link_view(request):
    user = request.user
    User = get_user_model()
    form = PhoneNumberForm(request.POST or None)

    if request.method == 'POST' and form.is_valid():
        phone_number = form.cleaned_data['phone_number']
        if user.phone_number == phone_number:
            form.add_error('phone_number', 'این شماره موبایل همین حالا به حساب شما متصل است.')
        elif User.objects.filter(phone_number=phone_number).exclude(pk=user.pk).exists():
            form.add_error('phone_number', 'این شماره موبایل قبلاً به حساب دیگری متصل شده است.')
        else:
            try:
                otp, code, is_dev = issue_otp(
                    phone_number=phone_number,
                    purpose=PhoneOTP.PURPOSE_LINK,
                    request=request,
                    user=user,
                )
            except OTPRateLimited as exc:
                form.add_error('phone_number', exc.message)
            except OTPDeliveryFailed as exc:
                form.add_error(None, exc.message)
            else:
                _set_state(
                    request,
                    phone=phone_number,
                    otp_id=otp.pk,
                    purpose=PhoneOTP.PURPOSE_LINK,
                    user_id=user.pk,
                )
                _remember_dev_code(request, code, is_dev)
                messages.success(request, f'کد تأیید به شماره {mask_phone(phone_number)} ارسال شد.')
                return redirect('phone_verify')

    return render(
        request,
        'account/phone_link.html',
        {
            'form': form,
            'sms_dev_mode': is_dev_sms_mode(),
        },
    )


@never_cache
def legacy_login_view(request):
    next_url = _safe_next(request, request.POST.get('next') or request.GET.get('next'))
    if request.user.is_authenticated:
        return redirect(next_url or settings.LOGIN_REDIRECT_URL)

    form = LegacyLoginForm(request.POST or None)
    if request.method == 'POST' and form.is_valid():
        user = form.user
        auth_login(request, user, backend=MODEL_BACKEND)
        record_login_meta(request, 'password')
        if not next_url and not user.phone_number:
            messages.success(
                request,
                'ورود موفق بود. برای ورود سریع‌تر در آینده، شماره موبایل خود را متصل کنید.',
            )
            return redirect('phone_link')
        messages.success(request, 'با موفقیت وارد حساب خود شدید.')
        return redirect(next_url or settings.LOGIN_REDIRECT_URL)

    return render(request, 'account/legacy_login.html', {'form': form, 'next': next_url})


@never_cache
def logout_view(request):
    if request.method == 'POST':
        if request.user.is_authenticated:
            auth_logout(request)
            messages.success(request, 'با موفقیت از حساب خود خارج شدید.')
        return redirect(settings.LOGOUT_REDIRECT_URL)
    if not request.user.is_authenticated:
        return redirect(settings.LOGOUT_REDIRECT_URL)
    return render(request, 'account/logout.html')


@login_required
@never_cache
def sessions_view(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'logout_others':
            removed = delete_other_user_sessions(request.user, request.session.session_key)
            if removed:
                messages.success(request, 'از سایر دستگاه‌ها خارج شدید.')
            else:
                messages.info(request, 'نشست فعال دیگری برای خروج وجود نداشت.')
            return redirect('user_sessions')
        if action == 'logout_all':
            delete_all_user_sessions(request.user)
            auth_logout(request)
            messages.success(request, 'از همه دستگاه‌ها خارج شدید.')
            return redirect(settings.LOGOUT_REDIRECT_URL)
        messages.error(request, 'درخواست نامعتبر است.')
        return redirect('user_sessions')

    return render(
        request,
        'account/sessions.html',
        {'sessions': get_active_user_sessions(request, request.user)},
    )
