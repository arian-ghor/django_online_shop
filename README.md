# 🛍️ کدیار شاپ | Kodyar Shop

<div align="center">

### Modern Persian E-Commerce Platform Built with Django

[🇮🇷 فارسی](#فارسی)　|　[🇬🇧 English](#english)

![Django](https://img.shields.io/badge/Django-5.2-092E20?style=for-the-badge&logo=django&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-Vanilla-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)
![License](https://img.shields.io/badge/Status-Development-blue?style=for-the-badge)

</div>

---

<a id="فارسی"></a>

# 🇮🇷 فارسی

## معرفی پروژه

**کدیار شاپ** یک فروشگاه آنلاین فارسی و راست‌به‌چپ (RTL) است که با فریم‌ورک Django توسعه داده شده است.

این پروژه با تمرکز بر تجربه کاربری نرم و مدرن، طراحی اختصاصی، دسترس‌پذیری و حفظ عملکردهای اصلی فروشگاه طراحی شده است.

## 🎨 طراحی کامل رابط کاربری (Complete UI Design)

طراحی کامل رابط کاربری فروشگاه با سبک **Neumorphism (Soft UI)** و حفظ ساختار بک‌اند و منطق اصلی فروشگاه.

### ✨ ویژگی‌های طراحی

- **Neumorphism (Soft UI):** سایه‌های نرم دوطرفه و ایجاد حس عمق در عناصر رابط کاربری
- **سیستم طراحی توکن‌محور:** مدیریت یکپارچه رنگ‌ها، سایه‌ها، شعاع گوشه‌ها و انیمیشن‌ها
- **Light / Dark Mode:** تم روشن و تاریک با ذخیره انتخاب کاربر در مرورگر
- **RTL کامل:** طراحی راست‌به‌چپ با فونت IRANSansX
- **رنگ سازمانی:** بنفش اختصاصی با کد رنگ `#7866E8`
- **Responsive Design:** سازگار با موبایل، تبلت و دسکتاپ
- **Vanilla JavaScript:** پیاده‌سازی تعاملات بدون وابستگی به کتابخانه‌های JavaScript

## 🖥️ صفحات و امکانات فروشگاه

- **صفحه اصلی:** بخش Hero، تخفیف‌های ویژه با تایمر شمارش معکوس، دسته‌بندی‌ها و محصولات پرفروش
- **فروشگاه:** جستجوی زنده، فیلتر دسته‌بندی، محدوده قیمت، محصولات تخفیف‌دار و مرتب‌سازی بدون رفرش صفحه
- **جزئیات محصول:** گالری تصاویر، توضیحات، ویژگی‌ها، نظرات و محصولات مرتبط
- **سبد خرید:** سبد خرید کامل، Mini Cart و کنترل تعداد محصولات
- **علاقه‌مندی‌ها:** ذخیره محصولات در مرورگر و نمایش تعداد آن‌ها
- **حساب کاربری:** داشبورد، پروفایل، سفارش‌ها و مدیریت اطلاعات حساب
- **ورود و ثبت‌نام:** احراز هویت با شماره موبایل و کد یک‌بارمصرف
- **صفحات تکمیلی:** صفحات خطا و حالت‌های خالی

## 🖼️ تصاویر پروژه (Project Screenshots)

<div align="center">

### 🏠 صفحه اصلی (Homepage)

<img src="docs/images/homepage.png" alt="Kodyar Shop Homepage" width="100%">

---

### 🛍️ صفحه فروشگاه (Shop)

<img src="docs/images/store.png" alt="Kodyar Shop Store" width="100%">

---

### 🔐 صفحه ورود (Login)

<img src="docs/images/login.png" alt="Kodyar Shop Login" width="100%">

---

### 📱 صفحه تأیید کد یک‌بارمصرف (OTP Verification)

<img src="docs/images/otp.png" alt="Kodyar Shop OTP Verification" width="100%">

</div>

## 🔐 ورود با شماره موبایل و کد یک‌بارمصرف (OTP)

- ورود و ثبت‌نام با شماره موبایل و کد تأیید ۶ رقمی
- ذخیره کد تأیید به‌صورت HMAC-SHA256
- ارسال پیامک از طریق سرویس Kavenegar
- تایمر ارسال مجدد کد
- محدودیت تعداد درخواست‌ها (Rate Limiting)
- تأیید کد با AJAX بدون بارگذاری مجدد صفحه
- امکان اتصال شماره موبایل به حساب کاربران قدیمی ایمیل‌محور

## 🎬 انیمیشن‌های صفحه تأیید کد

### کد اشتباه (Invalid OTP)

- افتادن زنجیره‌ای جعبه‌های کد به سبک دومینو
- پرتاب و چرخش ارقام
- درخشش قرمز کارت پس از تکمیل انیمیشن
- نمایش پیام خطا و بازگشت فنری جعبه‌ها

### کد درست (Valid OTP)

- ادغام جعبه‌ها در یک نوار سبز
- اجرای موج سبز از راست به چپ
- نمایش علامت تأیید و پیام «تأیید شد»
- خروج نرم کارت از صفحه

پشتیبانی از `prefers-reduced-motion` برای کاربرانی که انیمیشن کمتر می‌خواهند.

## 🛠️ پشته فنی (Tech Stack)

| بخش | فناوری |
|---|---|
| Backend | Django 5.2 |
| Database | SQLite |
| Authentication | django-allauth + OTP |
| Frontend | HTML5, CSS3, JavaScript |
| JavaScript | Vanilla JavaScript |
| SMS Provider | Kavenegar |
| Payment Gateway | Zarinpal |
| Editor | CKEditor |
| Font | IRANSansX |

### ساختار فایل‌های اصلی

```text
project/
│
├── accounts/
├── cart/
├── config/
├── docs/
│   └── images/
│       ├── homepage.png
│       ├── store.png
│       ├── login.png
│       └── otp.png
│
├── orders/
├── pages/
├── payment/
├── products/
├── static/
│   ├── css/
│   │   └── theme.css
│   └── js/
│       └── site.js
│
├── templates/
├── manage.py
└── README.md
```

### فایل‌های مهم

- `static/css/theme.css` — سیستم طراحی، رنگ‌ها، سایه‌ها و متغیرهای ظاهری
- `static/js/site.js` — تعاملات و امکانات سمت کاربر
- `templates/` — قالب‌های صفحات فروشگاه
- `docs/images/` — تصاویر و اسکرین‌شات‌های پروژه

---

<a id="english"></a>

# 🇬🇧 English

## About the Project

**Kodyar Shop** is a modern Persian e-commerce platform built with Django.

It features a fully right-to-left (RTL) interface, a smooth user experience, custom UI design, accessibility considerations, and a comprehensive set of online shopping features.

## 🎨 Complete User Interface Design

A complete user interface design based on the **Neumorphism (Soft UI)** philosophy, while preserving the existing backend architecture and core shopping logic.

### ✨ Design Features

- **Neumorphism (Soft UI):** Soft dual shadows and realistic depth effects
- **Token-Based Design System:** Consistent colors, shadows, border radii, and animations
- **Light / Dark Mode:** Theme preferences saved in browser storage
- **Full RTL Support:** Persian right-to-left layout with IRANSansX typography
- **Custom Brand Color:** Purple primary color `#7866E8`
- **Responsive Design:** Optimized for mobile, tablet, and desktop
- **Vanilla JavaScript:** Frontend interactions without external JavaScript dependencies

## 🖥️ Store Pages and Features

- **Homepage:** Hero section, special offers with countdown timer, categories, and best-selling products
- **Shop:** Live search, category filters, price range, discount filters, and sorting without page reloads
- **Product Details:** Image gallery, descriptions, specifications, reviews, and related products
- **Shopping Cart:** Full cart functionality, Mini Cart, and quantity controls
- **Wishlist:** Browser-based product storage with a header counter
- **User Account:** Dashboard, profile, orders, and account management
- **Authentication:** Mobile number-based login and registration
- **Additional Pages:** Error pages and empty states

## 🖼️ Project Screenshots

<div align="center">

### 🏠 Homepage

<img src="docs/images/homepage.png" alt="Kodyar Shop Homepage" width="100%">

---

### 🛍️ Shop Page

<img src="docs/images/store.png" alt="Kodyar Shop Store" width="100%">

---

### 🔐 Login Page

<img src="docs/images/login.png" alt="Kodyar Shop Login" width="100%">

---

### 📱 OTP Verification Page

<img src="docs/images/otp.png" alt="Kodyar Shop OTP Verification" width="100%">

</div>

## 🔐 Mobile Number Authentication (OTP)

- Mobile number-based login and registration with 6-digit OTP codes
- OTP storage using HMAC-SHA256
- SMS delivery through Kavenegar
- Resend countdown timer
- Rate limiting for verification requests
- AJAX-based verification without page reloads
- Mobile number linking for existing email-based accounts

## 🎬 OTP Verification Animations

### Invalid OTP

- Domino-style cascading animation of OTP input boxes
- Digit movement and rotation
- Red card glow effect
- Error message with a spring-back animation

### Valid OTP

- Input boxes merge into a green confirmation bar
- Right-to-left green wave animation
- Success indicator and confirmation message
- Smooth card exit animation

Supports `prefers-reduced-motion` for accessibility.

## 🛠️ Technical Stack

| Component | Technology |
|---|---|
| Backend | Django 5.2 |
| Database | SQLite |
| Authentication | django-allauth + OTP |
| Frontend | HTML5, CSS3, JavaScript |
| JavaScript | Vanilla JavaScript |
| SMS Provider | Kavenegar |
| Payment Gateway | Zarinpal |
| Editor | CKEditor |
| Font | IRANSansX |

### Main Project Files

- `static/css/theme.css` — Design system, colors, shadows, and visual tokens
- `static/js/site.js` — Frontend interactions and functionality
- `templates/` — Storefront page templates
- `docs/images/` — Project screenshots and images

---

## 📌 About This Repository

A Persian RTL e-commerce platform built with Django, featuring a complete Neumorphism UI design, Light/Dark themes, IRANSansX typography, mobile OTP authentication, custom verification animations, shopping cart, and Zarinpal payment integration.

## 🏷️ GitHub Topics

`django` `ecommerce` `persian` `rtl` `neumorphism` `otp-authentication` `zarinpal` `javascript`

---

<div align="center">

### Kodyar Shop

**Designed & Developed with Django**

</div>