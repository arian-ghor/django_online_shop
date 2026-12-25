from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.db.models import Q

from .otp import normalize_otp_code, normalize_phone


class PhoneNumberInput(forms.TextInput):
    input_type = 'tel'


class OTPCodeInput(forms.TextInput):
    input_type = 'text'


class CustomUserCreationForm(UserCreationForm):
    class Meta:
        model = get_user_model()
        fields = ('email', 'username', 'phone_number')


class CustomUserChangeForm(UserChangeForm):
    class Meta:
        model = get_user_model()
        fields = ('email', 'username', 'phone_number')


class PhoneNumberForm(forms.Form):
    phone_number = forms.CharField(
        label='شماره موبایل',
        max_length=20,
        error_messages={'required': 'شماره موبایل را وارد کنید.'},
        widget=PhoneNumberInput(
            attrs={
                'class': 'form-input phone-number-input',
                'placeholder': '9123456789',
                'inputmode': 'numeric',
                'autocomplete': 'tel-national',
                'dir': 'ltr',
                'autofocus': True,
            }
        ),
    )

    def clean_phone_number(self):
        raw = self.cleaned_data['phone_number']
        try:
            return normalize_phone(raw)
        except ValueError as exc:
            raise forms.ValidationError(str(exc))


class OTPVerifyForm(forms.Form):
    code = forms.CharField(
        label='کد تأیید',
        max_length=6,
        error_messages={'required': 'کد تأیید را وارد کنید.'},
        widget=OTPCodeInput(
            attrs={
                'class': 'form-input otp-code-input',
                'placeholder': '------',
                'inputmode': 'numeric',
                'autocomplete': 'one-time-code',
                'maxlength': '6',
                'dir': 'ltr',
                'autofocus': True,
            }
        ),
    )

    def clean_code(self):
        try:
            return normalize_otp_code(self.cleaned_data['code'])
        except ValueError as exc:
            raise forms.ValidationError(str(exc))


class LegacyLoginForm(forms.Form):
    identifier = forms.CharField(
        label='ایمیل یا نام کاربری',
        max_length=254,
        error_messages={'required': 'ایمیل یا نام کاربری را وارد کنید.'},
        widget=forms.TextInput(
            attrs={
                'class': 'form-input',
                'placeholder': 'example@mail.com',
                'autocomplete': 'username',
                'dir': 'ltr',
            }
        ),
    )
    password = forms.CharField(
        label='گذرواژه',
        error_messages={'required': 'گذرواژه را وارد کنید.'},
        widget=forms.PasswordInput(
            attrs={
                'class': 'form-input',
                'placeholder': 'گذرواژه خود را وارد کنید',
                'autocomplete': 'current-password',
            }
        ),
    )

    def clean(self):
        cleaned_data = super().clean()
        identifier = (cleaned_data.get('identifier') or '').strip()
        password = cleaned_data.get('password') or ''
        if not identifier or not password:
            return cleaned_data

        User = get_user_model()
        user = User.objects.filter(
            Q(email__iexact=identifier) | Q(username__iexact=identifier)
        ).first()
        if user is None:
            User().set_password(password)
            raise forms.ValidationError('ایمیل/نام کاربری یا گذرواژه نادرست است.')
        if not user.is_active or not user.check_password(password):
            raise forms.ValidationError('ایمیل/نام کاربری یا گذرواژه نادرست است.')

        self.user = user
        return cleaned_data


class ProfileForm(forms.ModelForm):
    class Meta:
        model = get_user_model()
        fields = ['first_name', 'last_name', 'username', 'email']
        labels = {
            'first_name': 'نام',
            'last_name': 'نام خانوادگی',
            'username': 'نام کاربری',
            'email': 'ایمیل',
        }
        widgets = {
            'first_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'نام شما'}),
            'last_name': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'نام خانوادگی شما'}),
            'username': forms.TextInput(attrs={'class': 'form-input', 'placeholder': 'نام کاربری'}),
            'email': forms.EmailInput(attrs={'class': 'form-input', 'placeholder': 'example@mail.com'}),
        }
