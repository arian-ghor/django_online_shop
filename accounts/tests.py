import re
from datetime import timedelta
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from orders.models import Order

from .auth_views import OTP_DEV_CODE_KEY, OTP_SESSION_KEY
from .models import PhoneOTP
from .otp import (
    OTPVerificationError,
    normalize_phone,
    verify_otp,
)

User = get_user_model()

OTP_TEST_SETTINGS = dict(
    DEBUG=True,
    SMS_API_KEY='',
    OTP_HASH_SECRET='test-otp-hash-secret',
    OTP_CODE_TTL_SECONDS=120,
    OTP_RESEND_COOLDOWN_SECONDS=60,
    OTP_RATE_WINDOW_SECONDS=900,
    OTP_MAX_REQUESTS_PER_PHONE=5,
    OTP_MAX_REQUESTS_PER_IP=15,
    OTP_MAX_VERIFY_ATTEMPTS=5,
)


@override_settings(**OTP_TEST_SETTINGS)
class PhoneAuthTestCase(TestCase):
    phone = '09123456789'

    def request_otp(self, client=None, phone=None, next_url=''):
        client = client or self.client
        phone = phone or self.phone
        response = client.post(
            reverse('phone_login'),
            {'phone_number': phone, 'next': next_url},
        )
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('phone_verify'))
        code = client.session.get(OTP_DEV_CODE_KEY)
        self.assertIsNotNone(code)
        return code

    def verify_code(self, code, client=None):
        client = client or self.client
        return client.post(reverse('phone_verify'), {'code': code})


class PhoneLoginPageTests(PhoneAuthTestCase):
    def test_login_page_only_has_phone_field_and_country_code(self):
        for name in ('account_login', 'account_signup'):
            response = self.client.get(reverse(name))
            self.assertEqual(response.status_code, 200)
            self.assertEqual(list(response.context['form'].fields.keys()), ['phone_number'])
            self.assertContains(response, 'name="phone_number"')
            self.assertContains(response, 'type="tel"')
            self.assertContains(response, '+98')
            self.assertContains(response, 'دریافت کد تأیید')
            self.assertNotContains(response, 'name="password"')
            self.assertNotContains(response, 'name="email"')
            self.assertNotContains(response, 'name="login"')

    def test_invalid_phone_numbers_are_rejected(self):
        for bad_phone in ('12345', '0812345678', '0912345678', 'abc', ''):
            response = self.client.post(reverse('phone_login'), {'phone_number': bad_phone})
            self.assertEqual(response.status_code, 200)
            self.assertFalse(response.context['form'].is_valid())
        self.assertEqual(PhoneOTP.objects.count(), 0)

    def test_phone_normalization_accepts_common_formats(self):
        for raw in (
            '09123456789',
            '+989123456789',
            '989123456789',
            '00989123456789',
            '9123456789',
            '۰۹۱۲۳۴۵۶۷۸۹',
            '0912 345 6789',
        ):
            self.assertEqual(normalize_phone(raw), '+989123456789')
        with self.assertRaises(ValueError):
            normalize_phone('0912345678')

    def test_otp_is_stored_hashed_and_not_plaintext(self):
        code = self.request_otp()
        otp = PhoneOTP.objects.get()
        self.assertEqual(len(code), 6)
        self.assertNotEqual(otp.code_hash, code)
        self.assertNotIn(code, otp.code_hash)
        self.assertEqual(len(otp.code_salt), 32)
        self.assertEqual(len(otp.code_hash), 64)
        self.assertNotIn(code, str(otp))

    def test_authenticated_user_visiting_login_is_redirected(self):
        user = User.objects.create_user(username='existing', password='StrongPass123!')
        self.client.force_login(user)
        response = self.client.get(reverse('account_login'))
        self.assertEqual(response.status_code, 302)

    def test_verify_without_pending_request_redirects_to_login(self):
        response = self.client.get(reverse('phone_verify'))
        self.assertRedirects(response, reverse('phone_login'))


class PhoneVerifyTests(PhoneAuthTestCase):
    def test_new_phone_creates_account_and_logs_in(self):
        code = self.request_otp()
        response = self.verify_code(code)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('home'))

        user = User.objects.get(phone_number='+989123456789')
        self.assertEqual(user.phone_display, '09123456789')
        self.assertFalse(user.has_usable_password())
        self.assertEqual(str(self.client.session['_auth_user_id']), str(user.pk))
        self.assertEqual(self.client.get(reverse('user_dashboard')).status_code, 200)
        self.assertNotIn(OTP_SESSION_KEY, self.client.session)
        self.assertNotIn(OTP_DEV_CODE_KEY, self.client.session)

    def test_existing_phone_logs_into_same_account(self):
        existing = User.objects.create_user(
            username='existing_phone_user',
            phone_number='+989123456789',
        )
        existing_orders = Order.objects.create(
            user=existing,
            first_name='تست',
            last_name='کاربر',
            phone_number='09123456789',
            address='تهران',
        )
        code = self.request_otp()
        response = self.verify_code(code)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(User.objects.filter(phone_number='+989123456789').count(), 1)
        user = User.objects.get(pk=existing.pk)
        self.assertEqual(str(self.client.session['_auth_user_id']), str(user.pk))
        self.assertTrue(Order.objects.filter(pk=existing_orders.pk, user=user).exists())

    def test_verify_page_shows_timer_resend_and_change_phone(self):
        self.request_otp()
        response = self.client.get(reverse('phone_verify'))
        self.assertEqual(response.status_code, 200)
        self.assertGreater(response.context['resend_remaining'], 0)
        self.assertContains(response, 'data-otp-resend-wait')
        self.assertContains(response, 'data-otp-resend-label')
        self.assertContains(response, reverse('phone_resend'))
        self.assertContains(response, reverse('phone_change'))
        self.assertContains(response, '09123456789')
        self.assertContains(response, 'تغییر شماره موبایل')

    def test_verify_page_renders_six_otp_boxes_and_animation_hooks(self):
        self.request_otp()
        response = self.client.get(reverse('phone_verify'))
        self.assertEqual(response.status_code, 200)
        html = response.content.decode()
        self.assertEqual(html.count('data-otp-box'), 6)
        self.assertContains(response, 'data-otp-form')
        self.assertContains(response, 'data-otp-stage')
        self.assertContains(response, 'data-otp-digits')
        self.assertContains(response, 'otp-submit-content')
        self.assertContains(response, 'data-otp-success')
        self.assertContains(response, 'data-otp-error')
        self.assertContains(response, 'data-otp-submit')
        self.assertContains(response, 'data-otp-timer')
        self.assertContains(response, 'data-otp-timer-fill')
        self.assertContains(response, 'data-otp-countdown')
        self.assertContains(response, 'name="code"')
        self.assertEqual(html.count('class="otp-box"'), 6)

    def test_ajax_verify_wrong_code_returns_errors_without_logging_in(self):
        code = self.request_otp()
        wrong = '000000' if code != '000000' else '111111'
        response = self.client.post(
            reverse('phone_verify'),
            {'code': wrong},
            HTTP_X_OTP_AJAX='1',
        )
        self.assertEqual(response.status_code, 400)
        payload = response.json()
        self.assertFalse(payload['ok'])
        self.assertTrue(any('کد تأیید نادرست است' in error for error in payload['errors']))
        self.assertEqual(PhoneOTP.objects.get().attempts, 1)
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertFalse(User.objects.filter(phone_number='+989123456789').exists())

    def test_ajax_verify_correct_code_returns_redirect_and_logs_in(self):
        code = self.request_otp()
        response = self.client.post(
            reverse('phone_verify'),
            {'code': code},
            HTTP_X_OTP_AJAX='1',
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['redirect'], reverse('home'))
        user = User.objects.get(phone_number='+989123456789')
        self.assertEqual(str(self.client.session['_auth_user_id']), str(user.pk))
        self.assertNotIn(OTP_SESSION_KEY, self.client.session)

    def test_ajax_verify_respects_attempt_limit(self):
        code = self.request_otp()
        wrong = '000000' if code != '000000' else '111111'
        PhoneOTP.objects.update(attempts=4)
        response = self.client.post(
            reverse('phone_verify'),
            {'code': wrong},
            HTTP_X_OTP_AJAX='1',
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(response.json()['ok'])
        self.assertEqual(PhoneOTP.objects.get().attempts, 5)
        response = self.client.post(
            reverse('phone_verify'),
            {'code': code},
            HTTP_X_OTP_AJAX='1',
        )
        self.assertEqual(response.status_code, 400)
        payload = response.json()
        self.assertTrue(any('تعداد تلاش‌های ناموفق بیش از حد مجاز است' in error for error in payload['errors']))
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_change_phone_clears_pending_flow(self):
        self.request_otp()
        response = self.client.post(reverse('phone_change'))
        self.assertRedirects(response, reverse('phone_login'))
        self.assertNotIn(OTP_SESSION_KEY, self.client.session)
        response = self.client.get(reverse('phone_verify'))
        self.assertRedirects(response, reverse('phone_login'))

    def test_next_redirect_is_preserved_and_external_next_is_ignored(self):
        code = self.request_otp(next_url='/cart/')
        response = self.verify_code(code)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, '/cart/')

        client = Client()
        PhoneOTP.objects.all().delete()
        code = self.request_otp(client=client, phone='09121112233', next_url='https://evil.example/')
        response = self.verify_code(code, client=client)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.url, reverse('home'))

    def test_wrong_code_increments_attempts_and_respects_limit(self):
        code = self.request_otp()
        wrong = '000000' if code != '000000' else '111111'
        for attempt in range(1, 5):
            response = self.verify_code(wrong)
            self.assertEqual(response.status_code, 200)
            self.assertContains(response, 'کد تأیید نادرست است')
            self.assertEqual(PhoneOTP.objects.get().attempts, attempt)

        self.verify_code(wrong)
        self.assertEqual(PhoneOTP.objects.get().attempts, 5)
        response = self.verify_code(code)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'تعداد تلاش‌های ناموفق بیش از حد مجاز است')
        self.assertNotIn('_auth_user_id', self.client.session)
        self.assertFalse(User.objects.filter(phone_number='+989123456789').exists())

    def test_expired_code_is_rejected(self):
        code = self.request_otp()
        PhoneOTP.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        response = self.verify_code(code)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'کد تأیید منقضی شده است')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_code_cannot_be_used_twice(self):
        code = self.request_otp()
        otp = PhoneOTP.objects.get()
        verify_otp(
            otp_id=otp.pk,
            phone_number=otp.phone_number,
            purpose=otp.purpose,
            code=code,
        )
        with self.assertRaises(OTPVerificationError) as ctx:
            verify_otp(
                otp_id=otp.pk,
                phone_number=otp.phone_number,
                purpose=otp.purpose,
                code=code,
            )
        self.assertEqual(ctx.exception.kind, 'used')

        other_client = Client()
        session = other_client.session
        session[OTP_SESSION_KEY] = {
            'phone': otp.phone_number,
            'otp_id': otp.pk,
            'purpose': otp.purpose,
            'next_url': '',
            'user_id': None,
        }
        session.save()
        response = self.verify_code(code, client=other_client)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'قبلاً استفاده شده است')
        self.assertNotIn('_auth_user_id', other_client.session)


class OTPRateLimitAndResendTests(PhoneAuthTestCase):
    def test_resend_respects_cooldown_then_issues_new_code(self):
        first_code = self.request_otp()
        first_otp = PhoneOTP.objects.get()

        response = self.client.post(reverse('phone_resend'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ثانیه دیگر برای دریافت کد جدید تلاش کنید')
        self.assertEqual(PhoneOTP.objects.count(), 1)

        PhoneOTP.objects.filter(pk=first_otp.pk).update(
            created_at=timezone.now() - timedelta(seconds=61)
        )
        response = self.client.post(reverse('phone_resend'))
        self.assertRedirects(response, reverse('phone_verify'))
        self.assertEqual(PhoneOTP.objects.count(), 2)
        second_otp = PhoneOTP.objects.order_by('-created_at').first()
        self.assertEqual(self.client.session[OTP_SESSION_KEY]['otp_id'], second_otp.pk)
        second_code = self.client.session.get(OTP_DEV_CODE_KEY)
        self.assertNotEqual(second_code, first_code)

        first_otp.refresh_from_db()
        self.assertIsNotNone(first_otp.consumed_at)

        # Old code is no longer valid because older OTPs are invalidated.
        response = self.verify_code(first_code)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)

        response = self.verify_code(second_code)
        self.assertEqual(response.status_code, 302)
        self.assertIn('_auth_user_id', self.client.session)

    @override_settings(
        OTP_RESEND_COOLDOWN_SECONDS=0,
        OTP_MAX_REQUESTS_PER_PHONE=2,
        OTP_MAX_REQUESTS_PER_IP=100,
    )
    def test_phone_request_rate_limit(self):
        self.request_otp()
        client = Client()
        code = self.request_otp(client=client)
        self.assertTrue(code)
        client2 = Client()
        response = client2.post(reverse('phone_login'), {'phone_number': self.phone})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'بیش از حد مجاز')
        self.assertEqual(PhoneOTP.objects.filter(phone_number='+989123456789').count(), 2)

    @override_settings(
        OTP_RESEND_COOLDOWN_SECONDS=0,
        OTP_MAX_REQUESTS_PER_PHONE=100,
        OTP_MAX_REQUESTS_PER_IP=2,
    )
    def test_ip_request_rate_limit(self):
        self.request_otp(phone='09120000001')
        second = Client()
        self.request_otp(client=second, phone='09120000002')
        third = Client()
        response = third.post(reverse('phone_login'), {'phone_number': '09120000003'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'از این دستگاه بیش از حد مجاز')
        self.assertEqual(PhoneOTP.objects.count(), 2)


class SMSServiceTests(TestCase):
    @override_settings(DEBUG=False, SMS_API_KEY='', SMS_OTP_TEMPLATE='')
    def test_dev_fallback_disabled_when_debug_false(self):
        response = self.client.post(reverse('phone_login'), {'phone_number': '09123456789'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'سرویس پیامک پیکربندی نشده است')
        self.assertNotContains(response, 'data-otp-dev')
        self.assertNotIn(OTP_SESSION_KEY, self.client.session)
        self.assertEqual(PhoneOTP.objects.count(), 1)
        self.assertIsNotNone(PhoneOTP.objects.get().consumed_at)

    @override_settings(
        DEBUG=False,
        SMS_API_KEY='test-api-key',
        SMS_OTP_TEMPLATE='kodiar-otp',
        SMS_API_BASE_URL='https://sms.example/v1',
    )
    @patch('accounts.sms.requests.post')
    def test_real_sms_api_is_called_with_code(self, mock_post):
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {'return': {'status': 200}}

        response = self.client.post(reverse('phone_login'), {'phone_number': '09123456789'})
        self.assertRedirects(response, reverse('phone_verify'))
        self.assertEqual(mock_post.call_count, 1)
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], 'https://sms.example/v1/test-api-key/verify/lookup.json')
        payload = kwargs['data']
        self.assertEqual(payload['receptor'], '09123456789')
        self.assertEqual(payload['template'], 'kodiar-otp')
        self.assertEqual(len(payload['token']), 6)
        self.assertNotIn(OTP_DEV_CODE_KEY, self.client.session)

        otp = PhoneOTP.objects.get()
        self.assertNotEqual(otp.code_hash, payload['token'])
        self.assertNotIn(payload['token'], otp.code_hash)

    @override_settings(
        DEBUG=False,
        SMS_API_KEY='test-api-key',
        SMS_SENDER='10004346',
        SMS_OTP_TEMPLATE='',
    )
    @patch('accounts.sms.requests.post')
    def test_sms_gateway_failure_shows_error_and_invalidates_otp(self, mock_post):
        mock_post.return_value.status_code = 200
        mock_post.return_value.json.return_value = {'return': {'status': 418}}

        response = self.client.post(reverse('phone_login'), {'phone_number': '09123456789'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ارسال پیامک ناموفق بود')
        self.assertNotIn(OTP_SESSION_KEY, self.client.session)
        self.assertIsNotNone(PhoneOTP.objects.get().consumed_at)


class LegacyUserLinkTests(PhoneAuthTestCase):
    def create_legacy_user(self):
        user = User.objects.create_user(
            username='legacy_user',
            email='legacy@example.com',
            password='LegacyPass123!',
            first_name='کاربر',
            last_name='قدیمی',
        )
        order = Order.objects.create(
            user=user,
            first_name='کاربر',
            last_name='قدیمی',
            phone_number='09120000000',
            address='تهران، خیابان آزادی',
        )
        return user, order

    def test_legacy_login_page_and_wrong_credentials(self):
        response = self.client.get(reverse('legacy_login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ورود با ایمیل و گذرواژه')

        self.create_legacy_user()
        response = self.client.post(
            reverse('legacy_login'),
            {'identifier': 'legacy@example.com', 'password': 'wrong-password'},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'نادرست است')
        self.assertNotIn('_auth_user_id', self.client.session)

    def test_legacy_login_then_attach_phone_preserves_account_and_orders(self):
        user, order = self.create_legacy_user()
        legacy_pk = user.pk
        response = self.client.post(
            reverse('legacy_login'),
            {'identifier': 'legacy@example.com', 'password': 'LegacyPass123!'},
        )
        self.assertRedirects(response, reverse('phone_link'))
        self.assertEqual(str(self.client.session['_auth_user_id']), str(user.pk))

        response = self.client.get(reverse('phone_link'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'اتصال شماره موبایل')

        response = self.client.post(reverse('phone_link'), {'phone_number': '09125556677'})
        self.assertRedirects(response, reverse('phone_verify'))
        code = self.client.session.get(OTP_DEV_CODE_KEY)
        self.assertIsNotNone(code)

        response = self.verify_code(code)
        self.assertRedirects(response, reverse('user_profile'))

        user.refresh_from_db()
        self.assertEqual(user.pk, legacy_pk)
        self.assertEqual(user.phone_number, '+989125556677')
        self.assertEqual(user.email, 'legacy@example.com')
        self.assertTrue(user.check_password('LegacyPass123!'))
        self.assertTrue(Order.objects.filter(pk=order.pk, user=user).exists())

        # The same legacy user can now log in by phone without losing the account.
        self.client.post(reverse('account_logout'))
        PhoneOTP.objects.all().delete()
        code = self.request_otp(phone='09125556677')
        response = self.verify_code(code)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(str(self.client.session['_auth_user_id']), str(user.pk))
        self.assertEqual(User.objects.filter(phone_number='+989125556677').count(), 1)

    def test_ajax_link_phone_returns_profile_redirect_and_preserves_account(self):
        user, order = self.create_legacy_user()
        self.client.force_login(user)
        response = self.client.post(reverse('phone_link'), {'phone_number': '09125556688'})
        self.assertRedirects(response, reverse('phone_verify'))
        code = self.client.session.get(OTP_DEV_CODE_KEY)

        response = self.client.post(
            reverse('phone_verify'),
            {'code': code},
            HTTP_X_OTP_AJAX='1',
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload['ok'])
        self.assertEqual(payload['redirect'], reverse('user_profile'))
        user.refresh_from_db()
        self.assertEqual(user.phone_number, '+989125556688')
        self.assertTrue(Order.objects.filter(pk=order.pk, user=user).exists())

    def test_link_phone_rejects_number_owned_by_another_account(self):
        User.objects.create_user(username='owner', phone_number='+989121112233')
        self.client.force_login(User.objects.create_user(username='linker', email='linker@example.com'))
        response = self.client.post(reverse('phone_link'), {'phone_number': '09121112233'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'قبلاً به حساب دیگری متصل شده است')
        self.assertEqual(PhoneOTP.objects.count(), 0)

    def test_link_phone_requires_authentication(self):
        response = self.client.get(reverse('phone_link'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('account_login'), response.url)


class AccountRecoveryTests(PhoneAuthTestCase):
    def test_password_reset_flow_remains_available(self):
        user = User.objects.create_user(
            username='recovery_user',
            email='recovery@example.com',
            password='OldPass123!',
        )
        response = self.client.get(reverse('account_reset_password'))
        self.assertEqual(response.status_code, 200)

        response = self.client.post(
            reverse('account_reset_password'),
            {'email': 'recovery@example.com'},
        )
        self.assertRedirects(response, reverse('account_reset_password_done'))
        self.assertEqual(len(mail.outbox), 1)
        reset_url = re.search(r'(/accounts/password/reset/key/[^\s]+)', mail.outbox[0].body).group(1)
        reset_url = reset_url.rstrip('.')

        response = self.client.get(reset_url)
        self.assertEqual(response.status_code, 302)
        reset_step_url = response.url
        response = self.client.get(reset_step_url)
        self.assertEqual(response.status_code, 200)
        response = self.client.post(
            reset_step_url,
            {'password1': 'NewPass123!', 'password2': 'NewPass123!'},
        )
        self.assertEqual(response.status_code, 302)
        user.refresh_from_db()
        self.assertTrue(user.check_password('NewPass123!'))

    def test_change_password_page_available_for_logged_in_user(self):
        user = User.objects.create_user(
            username='change_pw_user',
            email='change@example.com',
            password='OldPass123!',
        )
        self.client.force_login(user)
        response = self.client.get(reverse('account_change_password'))
        self.assertEqual(response.status_code, 200)


class LogoutAndSessionManagementTests(PhoneAuthTestCase):
    def test_logout_get_confirmation_and_post_clears_session(self):
        code = self.request_otp()
        self.verify_code(code)
        self.assertIn('_auth_user_id', self.client.session)

        response = self.client.get(reverse('account_logout'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'خروج از حساب')

        response = self.client.post(reverse('account_logout'), follow=True)
        self.assertEqual(response.status_code, 200)
        self.assertNotIn('_auth_user_id', self.client.session)
        response = self.client.get(reverse('user_dashboard'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('account_login'), response.url)

    @override_settings(
        OTP_RESEND_COOLDOWN_SECONDS=0,
        OTP_MAX_REQUESTS_PER_PHONE=100,
        OTP_MAX_REQUESTS_PER_IP=100,
    )
    def test_active_sessions_list_and_logout_other_devices(self):
        client_a = Client()
        code_a = self.request_otp(client=client_a)
        self.verify_code(code_a, client=client_a)

        client_b = Client()
        code_b = self.request_otp(client=client_b)
        self.verify_code(code_b, client=client_b)

        response = client_a.get(reverse('user_sessions'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.context['sessions']), 2)
        current_sessions = [s for s in response.context['sessions'] if s['is_current']]
        self.assertEqual(len(current_sessions), 1)
        self.assertContains(response, 'نشست فعلی')

        response = client_a.post(reverse('user_sessions'), {'action': 'logout_others'})
        self.assertRedirects(response, reverse('user_sessions'))

        self.assertIn('_auth_user_id', client_a.session)
        response = client_b.get(reverse('user_dashboard'))
        self.assertEqual(response.status_code, 302)

        # Now log out from all devices.
        client_c = Client()
        PhoneOTP.objects.all().delete()
        code_c = self.request_otp(client=client_c)
        self.verify_code(code_c, client=client_c)
        response = client_a.post(reverse('user_sessions'), {'action': 'logout_all'})
        self.assertRedirects(response, reverse('home'))
        self.assertNotIn('_auth_user_id', client_a.session)
        response = client_c.get(reverse('user_dashboard'))
        self.assertEqual(response.status_code, 302)

    def test_sessions_page_requires_login(self):
        response = self.client.get(reverse('user_sessions'))
        self.assertEqual(response.status_code, 302)
        self.assertIn(reverse('account_login'), response.url)
