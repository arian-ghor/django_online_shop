import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class SMSConfigurationError(Exception):
    pass


class SMSDeliveryError(Exception):
    pass


def sms_is_configured():
    return bool(getattr(settings, 'SMS_API_KEY', '').strip())


def is_dev_sms_mode():
    return bool(settings.DEBUG) and not sms_is_configured()


def _to_local_number(phone_number):
    if phone_number.startswith('+98'):
        return f"0{phone_number[3:]}"
    return phone_number


def _send_via_kavenegar(phone_number, code):
    api_key = settings.SMS_API_KEY
    base_url = settings.SMS_API_BASE_URL.rstrip('/')
    receptor = _to_local_number(phone_number)
    template = settings.SMS_OTP_TEMPLATE

    if template:
        url = f'{base_url}/{api_key}/verify/lookup.json'
        payload = {
            'receptor': receptor,
            'token': code,
            'template': template,
        }
    else:
        sender = settings.SMS_SENDER
        if not sender:
            raise SMSConfigurationError('SMS_SENDER یا SMS_OTP_TEMPLATE تنظیم نشده است.')
        url = f'{base_url}/{api_key}/sms/send.json'
        payload = {
            'receptor': receptor,
            'sender': sender,
            'message': f'کد تایید کدیار شاپ: {code}',
        }

    try:
        response = requests.post(url, data=payload, timeout=settings.SMS_TIMEOUT_SECONDS)
    except requests.RequestException:
        logger.error('SMS gateway request failed')
        raise SMSDeliveryError('ارتباط با سرویس پیامک برقرار نشد.')

    if response.status_code not in (200, 201):
        logger.error('SMS gateway HTTP error: %s', response.status_code)
        raise SMSDeliveryError('ارسال پیامک ناموفق بود.')

    try:
        result = response.json()
    except ValueError:
        logger.error('SMS gateway returned an invalid response')
        raise SMSDeliveryError('پاسخ نامعتبر از سرویس پیامک دریافت شد.')

    status = result.get('return', {}).get('status')
    if status not in (200, 201):
        logger.error('SMS gateway rejected request with status: %s', status)
        raise SMSDeliveryError('ارسال پیامک ناموفق بود.')


def send_otp_sms(phone_number, code):
    """Send the OTP by SMS. Returns 'sms' or 'dev' (development fallback only)."""
    if not sms_is_configured():
        if settings.DEBUG:
            return 'dev'
        raise SMSConfigurationError('سرویس پیامک پیکربندی نشده است.')

    provider = getattr(settings, 'SMS_PROVIDER', 'kavenegar')
    if provider != 'kavenegar':
        raise SMSConfigurationError('سرویس پیامک انتخاب‌شده پشتیبانی نمی‌شود.')

    _send_via_kavenegar(phone_number, code)
    return 'sms'
