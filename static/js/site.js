(function () {
    'use strict';

    var doc = document;
    var root = doc.documentElement;
    var PERSIAN_DIGITS = '۰۱۲۳۴۵۶۷۸۹';

    function toPersian(value) {
        return String(value).replace(/\d/g, function (d) {
            return PERSIAN_DIGITS[Number(d)];
        });
    }

    function fromPersian(value) {
        return String(value).replace(/[۰-۹]/g, function (d) {
            return String(PERSIAN_DIGITS.indexOf(d));
        });
    }

    function normalizeOtpDigits(value) {
        var arabicDigits = '٠١٢٣٤٥٦٧٨٩';
        return String(value == null ? '' : value)
            .replace(/[۰-۹]/g, function (d) {
                return String(PERSIAN_DIGITS.indexOf(d));
            })
            .replace(/[٠-٩]/g, function (d) {
                return String(arabicDigits.indexOf(d));
            })
            .replace(/[^\d]/g, '');
    }

    function formatPrice(value) {
        var number = Math.round(Number(value) || 0);
        return toPersian(String(number).replace(/\B(?=(\d{3})+(?!\d))/g, ','));
    }

    var store = {
        get: function (key, fallback) {
            try {
                var raw = localStorage.getItem(key);
                if (raw === null) return fallback;
                return JSON.parse(raw);
            } catch (error) {
                return fallback;
            }
        },
        set: function (key, value) {
            try {
                localStorage.setItem(key, JSON.stringify(value));
            } catch (error) {
                /* storage unavailable */
            }
        }
    };

    /* -----------------------------------------------------
       Toasts & notifications
       ----------------------------------------------------- */
    var TOAST_ICONS = { success: '✓', danger: '!', error: '!', warning: '!', info: 'i' };
    var NOTIFICATIONS_KEY = 'kodiar-notifications';

    function normalizeType(type) {
        var value = String(type || 'info').toLowerCase();
        if (value === 'error') return 'danger';
        if (value === 'debug') return 'info';
        if (['success', 'danger', 'warning', 'info'].indexOf(value) === -1) return 'info';
        return value;
    }

    function dismissToast(toast) {
        if (!toast || toast.classList.contains('is-leaving')) return;
        toast.classList.add('is-leaving');
        window.setTimeout(function () {
            if (toast.parentNode) toast.parentNode.removeChild(toast);
        }, 320);
    }

    function buildToast(message, type) {
        var safeType = normalizeType(type);
        var toast = doc.createElement('div');
        toast.className = 'toast toast-' + safeType;
        toast.setAttribute('role', 'status');
        toast.setAttribute('data-toast', '');
        toast.setAttribute('data-toast-type', safeType);

        var icon = doc.createElement('span');
        icon.className = 'toast-icon';
        icon.setAttribute('aria-hidden', 'true');
        icon.textContent = TOAST_ICONS[safeType] || 'i';

        var body = doc.createElement('div');
        body.className = 'toast-body';
        body.textContent = message;

        var close = doc.createElement('button');
        close.type = 'button';
        close.className = 'toast-close';
        close.setAttribute('data-toast-close', '');
        close.setAttribute('aria-label', 'بستن اعلان');
        close.textContent = '×';

        var progress = doc.createElement('span');
        progress.className = 'toast-progress';
        progress.setAttribute('aria-hidden', 'true');

        toast.appendChild(icon);
        toast.appendChild(body);
        toast.appendChild(close);
        toast.appendChild(progress);
        return toast;
    }

    function bindToast(toast, duration) {
        var closeBtn = toast.querySelector('[data-toast-close]');
        if (closeBtn) {
            closeBtn.addEventListener('click', function () {
                dismissToast(toast);
            });
        }
        if (duration > 0) {
            var timer = window.setTimeout(function () {
                dismissToast(toast);
            }, duration);
            toast.addEventListener('mouseenter', function () {
                window.clearTimeout(timer);
            });
            toast.addEventListener('mouseleave', function () {
                timer = window.setTimeout(function () {
                    dismissToast(toast);
                }, 1800);
            });
        }
    }

    function showToast(message, type, options) {
        var container = doc.getElementById('toastContainer');
        if (!container) return;
        var opts = options || {};
        var duration = typeof opts.duration === 'number' ? opts.duration : 4800;
        var toast = buildToast(message, type || 'success');
        container.appendChild(toast);
        bindToast(toast, duration);
    }

    function getNotifications() {
        var list = store.get(NOTIFICATIONS_KEY, []);
        return Array.isArray(list) ? list : [];
    }

    function persistNotification(text, type) {
        if (!text) return;
        var list = getNotifications();
        list.unshift({
            id: String(Date.now()) + Math.random().toString(16).slice(2, 6),
            text: text,
            type: normalizeType(type),
            time: Date.now()
        });
        store.set(NOTIFICATIONS_KEY, list.slice(0, 15));
        renderNotifications();
    }

    function formatNotificationTime(timestamp) {
        try {
            var date = new Date(timestamp);
            var hours = String(date.getHours()).padStart(2, '0');
            var minutes = String(date.getMinutes()).padStart(2, '0');
            return toPersian(hours + ':' + minutes);
        } catch (error) {
            return '';
        }
    }

    function renderNotifications() {
        var listEl = doc.querySelector('[data-notifications-list]');
        var emptyEl = doc.querySelector('[data-notifications-empty]');
        var dotEl = doc.querySelector('[data-notifications-dot]');
        var clearBtn = doc.querySelector('[data-notifications-clear]');
        if (!listEl) return;

        var notifications = getNotifications();
        listEl.textContent = '';

        notifications.forEach(function (item) {
            var type = normalizeType(item.type);
            var row = doc.createElement('div');
            row.className = 'notification-item';

            var icon = doc.createElement('span');
            icon.className = 'notification-item-icon';
            icon.setAttribute('aria-hidden', 'true');
            icon.textContent = TOAST_ICONS[type] || 'i';

            var body = doc.createElement('div');
            body.className = 'notification-item-body';

            var title = doc.createElement('strong');
            title.textContent = type === 'success' ? 'عملیات موفق' : type === 'danger' ? 'خطا' : type === 'warning' ? 'هشدار' : 'اطلاع‌رسانی';

            var text = doc.createElement('span');
            text.textContent = item.text;

            var time = doc.createElement('small');
            time.textContent = formatNotificationTime(item.time);

            body.appendChild(title);
            body.appendChild(text);
            body.appendChild(time);
            row.appendChild(icon);
            row.appendChild(body);
            listEl.appendChild(row);
        });

        if (emptyEl) emptyEl.hidden = notifications.length > 0;
        if (listEl) listEl.hidden = notifications.length === 0;
        if (dotEl) dotEl.hidden = notifications.length === 0;
        if (clearBtn) clearBtn.hidden = notifications.length === 0;
    }

    function initToasts() {
        var existing = doc.querySelectorAll('[data-toast]');
        existing.forEach(function (toast) {
            bindToast(toast, 5200);
            var body = toast.querySelector('.toast-body');
            var type = toast.getAttribute('data-toast-type') || 'info';
            if (body) persistNotification(body.textContent.trim(), type);
        });

        var clearBtn = doc.querySelector('[data-notifications-clear]');
        if (clearBtn) {
            clearBtn.addEventListener('click', function () {
                store.set(NOTIFICATIONS_KEY, []);
                renderNotifications();
            });
        }
        renderNotifications();
    }

    /* -----------------------------------------------------
       Theme
       ----------------------------------------------------- */
    function initTheme() {
        var meta = doc.querySelector('meta[name="theme-color"]');

        function syncMeta() {
            if (!meta) return;
            meta.setAttribute('content', root.getAttribute('data-theme') === 'dark' ? '#232637' : '#E8ECF3');
        }

        doc.querySelectorAll('[data-theme-toggle]').forEach(function (button) {
            button.addEventListener('click', function () {
                var next = root.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
                root.setAttribute('data-theme', next);
                try {
                    localStorage.setItem('kodiar-theme', next);
                } catch (error) {
                    /* storage unavailable */
                }
                syncMeta();
                showToast(next === 'dark' ? 'حالت تاریک فعال شد.' : 'حالت روشن فعال شد.', 'info', { duration: 2400 });
            });
        });

        syncMeta();
    }

    /* -----------------------------------------------------
       Dropdowns
       ----------------------------------------------------- */
    function closeDropdowns(except) {
        doc.querySelectorAll('[data-dropdown].is-open').forEach(function (dropdown) {
            if (dropdown === except) return;
            dropdown.classList.remove('is-open');
            var toggle = dropdown.querySelector('[data-dropdown-toggle]');
            if (toggle) toggle.setAttribute('aria-expanded', 'false');
        });
    }

    function initDropdowns() {
        doc.querySelectorAll('[data-dropdown]').forEach(function (dropdown) {
            var toggle = dropdown.querySelector('[data-dropdown-toggle]');
            if (!toggle) return;
            toggle.addEventListener('click', function (event) {
                event.preventDefault();
                event.stopPropagation();
                var willOpen = !dropdown.classList.contains('is-open');
                closeDropdowns(dropdown);
                dropdown.classList.toggle('is-open', willOpen);
                toggle.setAttribute('aria-expanded', String(willOpen));
            });
        });

        doc.addEventListener('click', function (event) {
            if (!event.target.closest('[data-dropdown]')) closeDropdowns();
        });
    }

    /* -----------------------------------------------------
       Drawers, filters panel, overlay
       ----------------------------------------------------- */
    var overlay = doc.querySelector('[data-overlay]');

    function syncOverlay() {
        if (!overlay) return;
        var anyOpen = doc.querySelector('.drawer.is-open, .filters-card.is-open, .modal.is-open');
        overlay.classList.toggle('is-active', Boolean(anyOpen));
        doc.body.classList.toggle('no-scroll', Boolean(anyOpen));
    }

    function closeAllPanels() {
        doc.querySelectorAll('.drawer.is-open').forEach(function (drawer) {
            drawer.classList.remove('is-open');
            drawer.setAttribute('aria-hidden', 'true');
        });
        doc.querySelectorAll('.filters-card.is-open').forEach(function (panel) {
            panel.classList.remove('is-open');
        });
        doc.querySelectorAll('.modal.is-open').forEach(function (modal) {
            modal.classList.remove('is-open');
            modal.setAttribute('aria-hidden', 'true');
        });
        syncOverlay();
        var menuBtn = doc.querySelector('[data-menu-toggle]');
        if (menuBtn) menuBtn.setAttribute('aria-expanded', 'false');
    }

    function openPanel(panel) {
        if (!panel) return;
        closeDropdowns();
        closeAllPanels();
        panel.classList.add('is-open');
        if (panel.classList.contains('drawer') || panel.classList.contains('modal')) {
            panel.setAttribute('aria-hidden', 'false');
        }
        syncOverlay();
    }

    function initDrawers() {
        var menuBtn = doc.querySelector('[data-menu-toggle]');
        if (menuBtn) {
            menuBtn.addEventListener('click', function () {
                var menu = doc.getElementById('mobileMenu');
                if (!menu) return;
                if (menu.classList.contains('is-open')) {
                    closeAllPanels();
                } else {
                    openPanel(menu);
                    menuBtn.setAttribute('aria-expanded', 'true');
                }
            });
        }

        doc.querySelectorAll('[data-cart-toggle]').forEach(function (button) {
            button.addEventListener('click', function (event) {
                var drawer = doc.getElementById('miniCart');
                if (!drawer) return;
                event.preventDefault();
                if (drawer.classList.contains('is-open')) {
                    closeAllPanels();
                } else {
                    openPanel(drawer);
                }
            });
        });

        doc.querySelectorAll('[data-drawer-close]').forEach(function (button) {
            button.addEventListener('click', closeAllPanels);
        });

        if (overlay) {
            overlay.addEventListener('click', closeAllPanels);
        }

        doc.addEventListener('keydown', function (event) {
            if (event.key === 'Escape') {
                closeDropdowns();
                closeAllPanels();
            }
        });

        window.addEventListener('resize', function () {
            if (window.innerWidth > 900) {
                var filters = doc.querySelector('.filters-card.is-open');
                if (filters) {
                    filters.classList.remove('is-open');
                    syncOverlay();
                }
            }
        });
    }

    /* -----------------------------------------------------
       Quantity steppers
       ----------------------------------------------------- */
    function initQtySteppers() {
        doc.querySelectorAll('[data-qty]').forEach(function (stepper) {
            var input = stepper.querySelector('input');
            if (!input) return;
            var min = parseInt(input.getAttribute('min'), 10) || 1;
            var max = parseInt(input.getAttribute('max'), 10) || 99;

            function clamp(value) {
                var parsed = parseInt(value, 10);
                if (isNaN(parsed)) parsed = min;
                return Math.min(max, Math.max(min, parsed));
            }

            stepper.querySelectorAll('[data-qty-step]').forEach(function (button) {
                button.addEventListener('click', function () {
                    var step = parseInt(button.getAttribute('data-qty-step'), 10) || 0;
                    input.value = clamp((parseInt(input.value, 10) || min) + step);
                    input.dispatchEvent(new Event('input', { bubbles: true }));
                });
            });

            input.addEventListener('change', function () {
                input.value = clamp(input.value);
            });
        });
    }

    /* -----------------------------------------------------
       Tabs
       ----------------------------------------------------- */
    function initTabs() {
        doc.querySelectorAll('.detail-tabs').forEach(function (tabs) {
            var buttons = tabs.querySelectorAll('[data-tab-target]');
            var panels = tabs.querySelectorAll('[data-tab-panel]');
            buttons.forEach(function (button) {
                button.addEventListener('click', function () {
                    var target = button.getAttribute('data-tab-target');
                    buttons.forEach(function (item) {
                        var isActive = item === button;
                        item.classList.toggle('active', isActive);
                        item.setAttribute('aria-selected', String(isActive));
                    });
                    panels.forEach(function (panel) {
                        panel.classList.toggle('active', panel.getAttribute('data-tab-panel') === target);
                    });
                });
            });
        });
    }

    /* -----------------------------------------------------
       Password visibility toggles
       ----------------------------------------------------- */
    function initPasswordToggles() {
        doc.querySelectorAll('[data-password-toggle]').forEach(function (button) {
            button.addEventListener('click', function () {
                var wrapper = button.closest('.password-field');
                var input = wrapper ? wrapper.querySelector('input') : null;
                if (!input) return;
                var reveal = input.type === 'password';
                input.type = reveal ? 'text' : 'password';
                button.classList.toggle('is-visible', reveal);
                button.setAttribute('aria-label', reveal ? 'مخفی کردن گذرواژه' : 'نمایش گذرواژه');
            });
        });
    }

    /* -----------------------------------------------------
       Countdown
       ----------------------------------------------------- */
    function initCountdown() {
        var countdown = doc.querySelector('[data-countdown]');
        if (!countdown) return;
        var hoursEl = countdown.querySelector('[data-countdown-unit="hours"]');
        var minutesEl = countdown.querySelector('[data-countdown-unit="minutes"]');
        var secondsEl = countdown.querySelector('[data-countdown-unit="seconds"]');
        if (!hoursEl || !minutesEl || !secondsEl) return;

        function pad(number) {
            return toPersian(String(number).padStart(2, '0'));
        }

        function tick() {
            var now = new Date();
            var end = new Date(now.getFullYear(), now.getMonth(), now.getDate() + 1, 0, 0, 0);
            var diff = Math.max(0, Math.floor((end.getTime() - now.getTime()) / 1000));
            var hours = Math.floor(diff / 3600);
            var minutes = Math.floor((diff % 3600) / 60);
            var seconds = diff % 60;
            hoursEl.textContent = pad(hours);
            minutesEl.textContent = pad(minutes);
            secondsEl.textContent = pad(seconds);
        }

        tick();
        window.setInterval(tick, 1000);
    }

    /* -----------------------------------------------------
       OTP resend timers
       ----------------------------------------------------- */
    function initOtpResendTimers() {
        function formatClock(seconds) {
            var minutes = Math.floor(seconds / 60);
            var secs = seconds % 60;
            return String(minutes).padStart(2, '0') + ':' + String(secs).padStart(2, '0');
        }

        doc.querySelectorAll('[data-otp-timer]').forEach(function (timer) {
            var total = parseInt(timer.getAttribute('data-otp-total'), 10);
            var remaining = parseInt(timer.getAttribute('data-otp-remaining'), 10);
            if (isNaN(total) || total < 0) total = 0;
            if (isNaN(remaining) || remaining < 0) remaining = 0;

            var countdown = timer.querySelector('[data-otp-countdown]');
            var fill = timer.querySelector('[data-otp-timer-fill]');
            var timerLabel = timer.querySelector('[data-otp-timer-label]');
            var actions = timer.closest('.otp-actions');
            var form = actions ? actions.querySelector('[data-otp-resend-form]') : null;
            var button = form ? form.querySelector('[data-otp-resend]') : doc.querySelector('[data-otp-resend]');
            var resendLabel = button ? button.querySelector('[data-otp-resend-label]') : null;
            var deadline = Date.now() + remaining * 1000;
            var interval = null;

            function render() {
                remaining = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));

                if (remaining <= 0) {
                    timer.classList.add('is-ready');
                    if (countdown) countdown.textContent = 'آماده';
                    if (timerLabel) timerLabel.textContent = 'امکان دریافت کد جدید فراهم شد';
                    if (fill) fill.style.width = '0%';
                    if (button) {
                        button.disabled = false;
                        button.removeAttribute('data-otp-resend-wait');
                    }
                    if (form) form.classList.add('is-ready');
                    if (resendLabel) resendLabel.textContent = 'ارسال مجدد کد';
                    if (interval) {
                        window.clearInterval(interval);
                        interval = null;
                    }
                    return;
                }

                var clock = formatClock(remaining);
                timer.classList.remove('is-ready');
                if (countdown) countdown.textContent = toPersian(clock);
                if (timerLabel) timerLabel.textContent = 'ارسال مجدد کد تا';
                if (fill) {
                    var progress = total > 0 ? Math.round((remaining / total) * 100) : 0;
                    fill.style.width = Math.max(0, Math.min(100, progress)) + '%';
                }
                if (button) {
                    button.disabled = true;
                    button.setAttribute('data-otp-resend-wait', String(remaining));
                }
                if (form) form.classList.remove('is-ready');
            }

            render();
            if (remaining > 0) {
                interval = window.setInterval(render, 1000);
            }
        });

        doc.querySelectorAll('[data-otp-resend-form]').forEach(function (form) {
            form.addEventListener('submit', function (event) {
                var button = form.querySelector('[data-otp-resend]');
                if (button && button.disabled) {
                    event.preventDefault();
                    return;
                }
                form.classList.add('is-sending');
            });
        });

        // Fallback for standalone resend buttons without the timer component.
        doc.querySelectorAll('[data-otp-resend][data-otp-resend-wait]').forEach(function (button) {
            if (button.closest('[data-otp-resend-form]')) return;
            var remaining = parseInt(button.getAttribute('data-otp-resend-wait'), 10);
            var label = button.querySelector('[data-otp-resend-label]');
            if (!label || isNaN(remaining) || remaining <= 0) return;

            button.disabled = true;
            var deadline = Date.now() + remaining * 1000;
            var interval = window.setInterval(function () {
                var left = Math.max(0, Math.ceil((deadline - Date.now()) / 1000));
                if (left <= 0) {
                    button.disabled = false;
                    button.removeAttribute('data-otp-resend-wait');
                    label.textContent = 'ارسال مجدد کد';
                    window.clearInterval(interval);
                    return;
                }
                label.textContent = 'ارسال مجدد کد تا ' + toPersian(formatClock(left));
            }, 1000);
        });
    }

    /* -----------------------------------------------------
       Phone login micro-interactions
       ----------------------------------------------------- */
    function initPhoneLoginFeedback() {
        var form = doc.querySelector('[data-phone-login-form]');
        if (!form) return;
        var button = form.querySelector('[data-phone-login-submit]');
        var label = form.querySelector('[data-phone-login-label]');
        if (!button) return;
        var defaultLabel = label ? label.textContent : 'دریافت کد تأیید';

        form.addEventListener('submit', function (event) {
            if (button.classList.contains('is-busy')) {
                event.preventDefault();
                return;
            }
            button.classList.add('is-busy');
            button.setAttribute('aria-busy', 'true');
            if (label) label.textContent = 'در حال ارسال کد...';
        });

        window.addEventListener('pageshow', function (event) {
            if (!event.persisted) return;
            button.classList.remove('is-busy');
            button.removeAttribute('aria-busy');
            if (label) label.textContent = defaultLabel;
        });
    }

    /* -----------------------------------------------------
       OTP boxes, domino animation & verified states
       ----------------------------------------------------- */
    function initOtpVerification() {
        var form = doc.querySelector('[data-otp-form]');
        if (!form) return;
        var stage = form.querySelector('[data-otp-stage]');
        var hidden = form.querySelector('#id_code');
        var boxes = Array.prototype.slice.call(form.querySelectorAll('[data-otp-box]'));
        if (!stage || !hidden || !boxes.length) return;

        var errorBox = form.querySelector('[data-otp-error]');
        var errorText = form.querySelector('[data-otp-error-text]');
        var ghostLayer = stage.querySelector('[data-otp-digits]');
        var submitBtn = form.querySelector('[data-otp-submit]');
        var submitLabel = form.querySelector('[data-otp-submit-label]');
        var defaultSubmitLabel = submitLabel ? submitLabel.textContent.trim() : '';
        var card = form.closest('.phone-verify-card');
        var reduceMotion = !!(window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches);

        var busy = false;
        var success = false;
        var errorLocked = false;
        var timers = [];

        function schedule(fn, ms) {
            var id = window.setTimeout(function () {
                var index = timers.indexOf(id);
                if (index !== -1) timers.splice(index, 1);
                fn();
            }, ms);
            timers.push(id);
            return id;
        }

        function clearTimers() {
            timers.forEach(function (id) {
                window.clearTimeout(id);
            });
            timers = [];
        }

        function clearGhosts() {
            if (ghostLayer) ghostLayer.innerHTML = '';
        }

        function hitDelayFor(index) {
            return index * 58;
        }

        function spawnGhostDigits(buttonRect) {
            if (!ghostLayer) return;
            clearGhosts();
            var stageRect = stage.getBoundingClientRect();
            var scatterX = [-26, 18, -12, 24, -18, 14];
            var rotateY = [250, -210, 310, -280, 230, -320];
            var extraDrops = [0, 22, 8, 26, 4, 18];
            var fallEnd = buttonRect
                ? buttonRect.bottom - stageRect.top + 48
                : stageRect.height + 190;
            boxes.forEach(function (box, index) {
                var digit = box.value;
                if (!digit) return;
                var rect = box.getBoundingClientRect();
                if (!rect.width || !rect.height) return;
                var ghost = doc.createElement('span');
                ghost.className = 'otp-digit-ghost';
                ghost.textContent = digit;
                var centerX = rect.left - stageRect.left + rect.width / 2;
                var centerY = rect.top - stageRect.top + rect.height / 2;
                var hitAt = hitDelayFor(index);
                ghost.style.setProperty('--x', centerX.toFixed(1) + 'px');
                ghost.style.setProperty('--y', centerY.toFixed(1) + 'px');
                ghost.style.setProperty('--otp-fly-x', scatterX[index % scatterX.length] + 'px');
                ghost.style.setProperty('--otp-fly-y', Math.max(100, fallEnd - centerY + extraDrops[index % extraDrops.length]).toFixed(1) + 'px');
                ghost.style.setProperty('--otp-fly-rot', rotateY[index % rotateY.length] + 'deg');
                ghost.style.setProperty('--otp-fly-delay', (hitAt + 30) + 'ms');
                ghost.style.setProperty('--otp-fly-dur', (900 + (index % 3) * 70) + 'ms');
                ghost.style.fontSize = window.getComputedStyle(box).fontSize;
                ghostLayer.appendChild(ghost);
            });
        }

        function getCode() {
            return boxes.map(function (box) {
                return box.value || '';
            }).join('');
        }

        function syncHidden() {
            hidden.value = getCode();
        }

        function updateFilled() {
            boxes.forEach(function (box) {
                box.classList.toggle('is-filled', !!box.value);
            });
        }

        function firstEmptyIndex() {
            for (var i = 0; i < boxes.length; i++) {
                if (!boxes[i].value) return i;
            }
            return -1;
        }

        function setBoxesReadOnly(state) {
            boxes.forEach(function (box) {
                box.readOnly = state;
            });
        }

        function clearErrorMessage() {
            if (card) card.classList.remove('has-error');
            if (errorBox) errorBox.classList.remove('is-visible');
            if (errorText) errorText.textContent = '';
        }

        function clearErrorOnEdit() {
            clearTimers();
            errorLocked = false;
            setBoxesReadOnly(false);
            stage.classList.remove('is-error', 'is-incomplete', 'is-domino', 'is-recovering', 'is-restoring', 'is-sliding', 'is-returning');
            boxes.forEach(function (box) {
                box.classList.remove('is-hit');
                box.style.removeProperty('--otp-hit-delay');
                box.style.removeProperty('--otp-rise-delay');
                box.style.removeProperty('--otp-restore-delay');
            });
            clearGhosts();
            clearErrorMessage();
        }

        function showIncompleteError(message) {
            clearTimers();
            errorLocked = false;
            clearGhosts();
            stage.classList.remove('is-domino', 'is-success', 'is-error', 'is-recovering', 'is-restoring');
            boxes.forEach(function (box) {
                box.classList.remove('is-hit');
            });
            if (errorText) errorText.textContent = message || 'لطفاً هر ۶ رقم کد تأیید را وارد کنید.';
            if (errorBox) errorBox.classList.add('is-visible');
            if (card) card.classList.add('has-error');
            stage.classList.remove('is-incomplete');
            void stage.offsetWidth;
            stage.classList.add('is-incomplete');
            var empty = firstEmptyIndex();
            if (empty !== -1) boxes[empty].focus();
        }

        function finishErrorReset() {
            clearTimers();
            errorLocked = false;
            stage.classList.remove('is-error', 'is-recovering', 'is-restoring', 'is-incomplete');
            boxes.forEach(function (box) {
                box.classList.remove('is-hit');
                box.style.removeProperty('--otp-hit-delay');
                box.style.removeProperty('--otp-rise-delay');
            });
            clearGhosts();
            if (card) card.classList.remove('has-error');
            clearErrorMessage();
            setBoxesReadOnly(false);

            var lastIndex = boxes.length - 1;
            boxes.forEach(function (box, index) {
                if (index === lastIndex) box.value = '';
            });
            updateFilled();
            syncHidden();

            stage.classList.add('is-restoring');
            boxes.forEach(function (box, index) {
                box.style.setProperty('--otp-restore-delay', (reduceMotion ? 0 : index * 38) + 'ms');
            });
            schedule(function () {
                stage.classList.remove('is-restoring');
                boxes.forEach(function (box) {
                    box.style.removeProperty('--otp-restore-delay');
                });
            }, reduceMotion ? 40 : 430);

            boxes[lastIndex].focus();
        }

        function showServerError(message) {
            busy = false;
            errorLocked = true;
            clearTimers();
            setBoxesReadOnly(true);
            boxes.forEach(function (box) {
                try { box.blur(); } catch (error) { /* ignore */ }
            });
            if (submitBtn) {
                submitBtn.classList.remove('is-busy', 'is-success', 'is-verified', 'is-content-hidden');
            }
            if (submitLabel) submitLabel.textContent = defaultSubmitLabel;
            stage.classList.remove('is-success', 'is-incomplete', 'is-sliding', 'is-returning', 'is-recovering', 'is-restoring');
            boxes.forEach(function (box) {
                box.classList.remove('is-hit');
                box.style.removeProperty('--otp-rise-delay');
                box.style.removeProperty('--otp-restore-delay');
            });
            clearGhosts();
            if (card) {
                card.classList.remove('is-success', 'is-exiting');
            }
            if (errorText) errorText.textContent = message || 'کد تأیید معتبر نیست.';

            if (reduceMotion) {
                if (card) card.classList.add('has-error');
                stage.classList.add('is-error');
                boxes.forEach(function (box) {
                    box.style.setProperty('--otp-hit-delay', '0ms');
                    box.classList.add('is-hit');
                });
                if (errorBox) errorBox.classList.add('is-visible');
                schedule(finishErrorReset, 1000);
                return;
            }

            var buttonRect = submitBtn ? submitBtn.getBoundingClientRect() : null;
            boxes.forEach(function (box, index) {
                box.style.setProperty('--otp-hit-delay', hitDelayFor(index) + 'ms');
                box.classList.add('is-hit');
            });
            void stage.offsetWidth;
            stage.classList.add('is-error');
            spawnGhostDigits(buttonRect);

            schedule(function () {
                if (!errorLocked || success) return;
                if (card) card.classList.add('has-error');
            }, 360);

            schedule(function () {
                if (!errorLocked || success) return;
                if (errorBox) errorBox.classList.add('is-visible');
            }, 1080);

            schedule(function () {
                if (!errorLocked || success) return;
                stage.classList.add('is-recovering');
                boxes.forEach(function (box, index) {
                    box.style.setProperty('--otp-rise-delay', (index * 24) + 'ms');
                });
            }, 1180);

            schedule(finishErrorReset, 1950);
        }

        function startRequestState() {
            busy = true;
            setBoxesReadOnly(true);
            if (submitBtn) {
                submitBtn.classList.add('is-busy');
                submitBtn.classList.remove('is-success', 'is-verified', 'is-content-hidden');
            }
            if (submitLabel) submitLabel.textContent = 'در حال بررسی کد...';
        }

        function showSuccess(redirectUrl) {
            busy = false;
            success = true;
            errorLocked = false;
            clearTimers();
            setBoxesReadOnly(true);
            boxes.forEach(function (box) {
                box.classList.remove('is-hit');
                box.style.removeProperty('--otp-hit-delay');
                box.style.removeProperty('--otp-rise-delay');
                box.style.removeProperty('--otp-restore-delay');
                try { box.blur(); } catch (error) { /* ignore */ }
            });
            clearGhosts();
            clearErrorMessage();
            stage.classList.remove('is-domino', 'is-error', 'is-incomplete', 'is-recovering', 'is-restoring', 'is-sliding', 'is-returning', 'is-success');
            if (submitBtn) {
                submitBtn.classList.remove('is-busy', 'is-success', 'is-verified', 'is-content-hidden');
                submitBtn.setAttribute('aria-busy', 'false');
            }
            if (submitLabel) submitLabel.textContent = defaultSubmitLabel;
            if (card) card.classList.remove('has-error', 'is-exiting', 'is-success');

            var target = redirectUrl || '/';
            var inputs = stage.querySelector('[data-otp-inputs]') || form.querySelector('.otp-inputs');
            if (inputs && submitBtn) {
                var inputsRect = inputs.getBoundingClientRect();
                var buttonRect = submitBtn.getBoundingClientRect();
                if (inputsRect.width && inputsRect.height && buttonRect.height) {
                    var drop = (buttonRect.top + buttonRect.height / 2) - (inputsRect.top + inputsRect.height / 2);
                    var scale = Math.max(0.56, Math.min(0.86, (buttonRect.width * 0.82) / inputsRect.width));
                    stage.style.setProperty('--otp-drop', Math.round(drop) + 'px');
                    stage.style.setProperty('--otp-scale', scale.toFixed(3));
                }
            }

            void stage.offsetWidth;
            stage.classList.add('is-success');
            if (card) card.classList.add('is-success');

            if (reduceMotion) {
                if (submitBtn) {
                    submitBtn.classList.add('is-success', 'is-verified');
                }
                if (submitLabel) submitLabel.textContent = 'تأیید شد';
                schedule(function () {
                    if (card) card.classList.add('is-exiting');
                }, 360);
                schedule(function () {
                    window.location.assign(target);
                }, 640);
                return;
            }

            schedule(function () {
                stage.classList.add('is-sliding');
            }, 300);

            schedule(function () {
                if (!submitBtn) return;
                submitBtn.classList.add('is-success', 'is-content-hidden');
            }, 520);

            schedule(function () {
                stage.classList.remove('is-sliding');
                stage.classList.add('is-returning');
                if (submitBtn) {
                    submitBtn.classList.remove('is-content-hidden');
                    submitBtn.classList.add('is-verified');
                }
                if (submitLabel) submitLabel.textContent = 'تأیید شد';
            }, 780);

            schedule(function () {
                stage.classList.remove('is-returning');
            }, 1240);

            schedule(function () {
                if (card) card.classList.add('is-exiting');
            }, 1500);

            schedule(function () {
                window.location.assign(target);
            }, 1950);
        }

        function runVerification() {
            if (busy || success || errorLocked) return;
            var code = getCode();
            if (code.length !== 6) {
                showIncompleteError('لطفاً هر ۶ رقم کد تأیید را وارد کنید.');
                return;
            }

            hidden.value = code;
            startRequestState();

            if (!window.fetch || !window.FormData) {
                form.submit();
                return;
            }

            var minWait = reduceMotion ? 120 : 420;
            var started = Date.now();
            var csrfInput = form.querySelector('input[name="csrfmiddlewaretoken"]');
            var headers = { 'X-OTP-Ajax': '1', 'X-Requested-With': 'XMLHttpRequest' };
            if (csrfInput) headers['X-CSRFToken'] = csrfInput.value;

            window.fetch(form.action, {
                method: 'POST',
                body: new FormData(form),
                headers: headers,
                credentials: 'same-origin'
            }).then(function (response) {
                return response.text().then(function (text) {
                    var data = null;
                    try {
                        data = JSON.parse(text);
                    } catch (error) {
                        data = null;
                    }
                    return { response: response, data: data };
                });
            }).then(function (result) {
                var wait = Math.max(0, minWait - (Date.now() - started));
                window.setTimeout(function () {
                    var response = result.response;
                    var data = result.data;

                    if (data && data.ok) {
                        showSuccess(data.redirect);
                        return;
                    }
                    if (data && data.ok === false) {
                        var errors = Array.isArray(data.errors) && data.errors.length
                            ? data.errors
                            : ['کد تأیید معتبر نیست.'];
                        showServerError(errors.join(' '));
                        return;
                    }
                    if (response && response.redirected && response.url) {
                        window.location.assign(response.url);
                        return;
                    }
                    showServerError('ارتباط با سرور برقرار نشد. لطفاً دوباره تلاش کنید.');
                }, wait);
            }).catch(function () {
                var wait = Math.max(0, minWait - (Date.now() - started));
                window.setTimeout(function () {
                    showServerError('ارتباط با سرور برقرار نشد. لطفاً اتصال خود را بررسی و دوباره تلاش کنید.');
                }, wait);
            });
        }

        function handleDigitEntry(box, index, digit) {
            if (busy || success) return;
            clearErrorOnEdit();
            box.value = digit;
            updateFilled();
            syncHidden();

            if (getCode().length === 6) {
                try { box.blur(); } catch (error) { /* ignore */ }
                runVerification();
                return;
            }

            if (index < boxes.length - 1) {
                boxes[index + 1].focus();
                return;
            }

            var empty = firstEmptyIndex();
            if (empty !== -1) {
                boxes[empty].focus();
            } else {
                box.blur();
            }
        }

        function distributeDigits(startIndex, digits) {
            if (busy || success) return;
            clearErrorOnEdit();
            var lastIndex = startIndex;
            for (var offset = 0; offset < digits.length && startIndex + offset < boxes.length; offset++) {
                boxes[startIndex + offset].value = digits.charAt(offset);
                lastIndex = startIndex + offset;
            }
            updateFilled();
            syncHidden();

            if (getCode().length === 6) {
                try { boxes[lastIndex].blur(); } catch (error) { /* ignore */ }
                runVerification();
                return;
            }

            var next = startIndex + digits.length;
            if (next < boxes.length) {
                boxes[next].focus();
                return;
            }

            var empty = firstEmptyIndex();
            if (empty !== -1) {
                boxes[empty].focus();
            } else {
                boxes[Math.min(lastIndex, boxes.length - 1)].focus();
            }
        }

        boxes.forEach(function (box, index) {
            box.addEventListener('focus', function () {
                if (busy || success) return;
                try { box.select(); } catch (error) { /* ignore */ }
            });

            box.addEventListener('keydown', function (event) {
                if (event.ctrlKey || event.metaKey || event.altKey) return;
                var key = event.key;
                if (key === 'Tab') return;
                if (busy || success || errorLocked) {
                    event.preventDefault();
                    return;
                }

                if (key === 'Backspace') {
                    event.preventDefault();
                    clearErrorOnEdit();
                    if (box.value) {
                        box.value = '';
                    } else if (index > 0) {
                        boxes[index - 1].focus();
                        boxes[index - 1].value = '';
                    }
                    updateFilled();
                    syncHidden();
                    return;
                }

                if (key === 'Delete') {
                    event.preventDefault();
                    clearErrorOnEdit();
                    box.value = '';
                    updateFilled();
                    syncHidden();
                    return;
                }

                if (key === 'ArrowLeft') {
                    event.preventDefault();
                    if (index > 0) boxes[index - 1].focus();
                    return;
                }

                if (key === 'ArrowRight') {
                    event.preventDefault();
                    if (index < boxes.length - 1) boxes[index + 1].focus();
                    return;
                }

                if (key === 'Home') {
                    event.preventDefault();
                    boxes[0].focus();
                    return;
                }

                if (key === 'End') {
                    event.preventDefault();
                    boxes[boxes.length - 1].focus();
                    return;
                }

                if (key && key.length === 1) {
                    event.preventDefault();
                    var digit = normalizeOtpDigits(key);
                    if (!digit || errorLocked) return;
                    handleDigitEntry(box, index, digit);
                }
            });

            box.addEventListener('input', function () {
                if (busy || success || errorLocked) return;
                var digits = normalizeOtpDigits(box.value);
                if (!digits) {
                    box.value = '';
                    updateFilled();
                    syncHidden();
                    return;
                }
                if (digits.length > 1) {
                    distributeDigits(index, digits);
                } else {
                    handleDigitEntry(box, index, digits);
                }
            });

            box.addEventListener('paste', function (event) {
                if (busy || success || errorLocked) {
                    event.preventDefault();
                    return;
                }
                var clipboard = event.clipboardData || window.clipboardData;
                var text = clipboard ? clipboard.getData('text') : '';
                var digits = normalizeOtpDigits(text);
                event.preventDefault();
                if (!digits) return;
                distributeDigits(index, digits);
            });
        });

        form.addEventListener('submit', function (event) {
            event.preventDefault();
            if (busy || success || errorLocked) return;
            if (getCode().length !== 6) {
                showIncompleteError('لطفاً هر ۶ رقم کد تأیید را وارد کنید.');
                return;
            }
            runVerification();
        });

        boxes.forEach(function (box) {
            box.value = '';
            box.classList.remove('is-filled');
            box.readOnly = false;
        });
        hidden.value = '';
        if (boxes[0]) boxes[0].focus();
    }

    /* -----------------------------------------------------
       Wishlist (localStorage)
       ----------------------------------------------------- */
    var WISHLIST_KEY = 'kodiar-wishlist';

    function getWishlist() {
        var list = store.get(WISHLIST_KEY, []);
        if (!Array.isArray(list)) return [];
        return list.map(String);
    }

    function updateWishlistUI() {
        var ids = getWishlist();

        function includes(id) {
            return ids.indexOf(String(id)) !== -1;
        }

        doc.querySelectorAll('[data-wishlist-toggle]').forEach(function (button) {
            var active = includes(button.getAttribute('data-wishlist-toggle'));
            button.classList.toggle('is-active', active);
            button.setAttribute('aria-pressed', String(active));
            var label = button.querySelector('[data-wishlist-label]');
            if (label) label.textContent = active ? 'حذف از علاقه‌مندی' : 'علاقه‌مندی';
        });

        doc.querySelectorAll('[data-wishlist-count]').forEach(function (element) {
            if (element.classList.contains('count-badge')) {
                element.textContent = toPersian(ids.length);
                element.hidden = ids.length === 0;
            } else {
                element.textContent = toPersian(ids.length);
            }
        });

        var page = doc.querySelector('[data-wishlist-page]');
        if (page) {
            var grid = page.querySelector('[data-wishlist-grid]');
            var empty = page.querySelector('[data-wishlist-empty]');
            var visible = 0;

            page.querySelectorAll('[data-product-card]').forEach(function (card) {
                var active = includes(card.getAttribute('data-product-id'));
                card.classList.toggle('is-in-wishlist', active);
                if (active) visible += 1;
            });

            if (grid) {
                grid.classList.add('is-ready');
                grid.hidden = visible === 0;
            }
            if (empty) empty.hidden = visible !== 0;
        }
    }

    function initWishlist() {
        doc.addEventListener('click', function (event) {
            var button = event.target.closest('[data-wishlist-toggle]');
            if (!button) return;
            event.preventDefault();
            event.stopPropagation();

            var id = String(button.getAttribute('data-wishlist-toggle'));
            var ids = getWishlist();
            var exists = ids.indexOf(id) !== -1;
            var next = exists ? ids.filter(function (item) { return item !== id; }) : ids.concat(id);
            store.set(WISHLIST_KEY, next);
            updateWishlistUI();
            showToast(
                exists ? 'محصول از علاقه‌مندی‌ها حذف شد.' : 'محصول به علاقه‌مندی‌ها اضافه شد.',
                exists ? 'info' : 'success',
                { duration: 2600 }
            );
        });

        updateWishlistUI();
    }

    /* -----------------------------------------------------
       Quick view modal
       ----------------------------------------------------- */
    function initQuickView() {
        var modal = doc.getElementById('quickViewModal');
        if (!modal) return;

        var image = modal.querySelector('[data-qv-image]');
        var placeholder = modal.querySelector('[data-qv-placeholder]');
        var category = modal.querySelector('[data-qv-category]');
        var title = modal.querySelector('[data-qv-title]');
        var rating = modal.querySelector('[data-qv-rating]');
        var desc = modal.querySelector('[data-qv-desc]');
        var price = modal.querySelector('[data-qv-price]');
        var oldPrice = modal.querySelector('[data-qv-old-price]');
        var form = modal.querySelector('[data-qv-form]');
        var link = modal.querySelector('[data-qv-link]');

        function populate(trigger) {
            var data = trigger.dataset;

            if (title) title.textContent = data.qvTitle || '';
            if (category) {
                category.textContent = data.qvCategory || '';
                category.hidden = !data.qvCategory;
            }
            if (desc) desc.textContent = data.qvDesc || '';
            if (price) price.textContent = data.qvPrice || '';

            if (oldPrice) {
                if (data.qvOldPrice) {
                    oldPrice.textContent = data.qvOldPrice;
                    oldPrice.hidden = false;
                } else {
                    oldPrice.textContent = '';
                    oldPrice.hidden = true;
                }
            }

            if (rating) {
                rating.textContent = '';
                var stars = doc.createElement('span');
                stars.className = 'stars stars--lg';
                stars.setAttribute('aria-hidden', 'true');
                stars.style.setProperty('--rating', fromPersian(data.qvRating || '0') || '0');

                var score = doc.createElement('strong');
                score.textContent = data.qvRating || '';

                var count = doc.createElement('span');
                count.className = 'text-muted';
                count.textContent = '(' + (data.qvRatingCount || '۰') + ' دیدگاه)';

                rating.appendChild(stars);
                rating.appendChild(score);
                rating.appendChild(count);
            }

            if (image && placeholder) {
                if (data.qvImage) {
                    image.onerror = function () {
                        image.hidden = true;
                        placeholder.hidden = false;
                    };
                    image.src = data.qvImage;
                    image.alt = data.qvTitle || '';
                    image.hidden = false;
                    placeholder.hidden = true;
                } else {
                    image.removeAttribute('src');
                    image.hidden = true;
                    placeholder.hidden = false;
                }
            }

            if (form) {
                form.action = data.qvAddUrl || '';
                var qty = form.querySelector('input[name="quantity"]');
                if (qty) qty.value = '1';
            }
            if (link) link.href = data.qvUrl || '#';
        }

        doc.querySelectorAll('[data-quick-view]').forEach(function (trigger) {
            trigger.addEventListener('click', function (event) {
                event.preventDefault();
                populate(trigger);
                openPanel(modal);
            });
        });

        modal.querySelectorAll('[data-modal-close]').forEach(function (button) {
            button.addEventListener('click', closeAllPanels);
        });

        modal.addEventListener('click', function (event) {
            if (event.target === modal) closeAllPanels();
        });
    }

    /* -----------------------------------------------------
       Shop listing: search, category, price, discount, sort
       ----------------------------------------------------- */
    function initShop() {
        var page = doc.querySelector('[data-shop-page]');
        if (!page) return;

        var grid = page.querySelector('[data-shop-grid]');
        var skeleton = page.querySelector('#productsSkeleton');
        var cards = Array.prototype.slice.call(page.querySelectorAll('[data-product-card]'));
        var searchInput = page.querySelector('#productSearch');
        var categoryButtons = Array.prototype.slice.call(page.querySelectorAll('[data-category-filter]'));
        var priceRange = page.querySelector('#priceRange');
        var priceLabel = page.querySelector('#priceRangeLabel');
        var discountOnly = page.querySelector('#discountOnly');
        var sortSelect = page.querySelector('#productSort');
        var resultsCount = page.querySelector('#resultsCount');
        var noResults = page.querySelector('#noResults');
        var clearBtn = page.querySelector('#clearFilters');
        var resetEmptyBtn = page.querySelector('#resetFromEmpty');
        var filtersPanel = doc.getElementById('shopFilters');
        var filtersToggle = page.querySelector('[data-filters-toggle]');
        var filtersClose = page.querySelector('[data-filters-close]');

        var fullPrice = parseFloat(page.getAttribute('data-max-price')) || 0;
        var state = {
            q: (page.getAttribute('data-search-query') || '').trim(),
            category: page.getAttribute('data-active-category') || '',
            maxPrice: fullPrice,
            discount: page.getAttribute('data-discount-only') === '1',
            sort: page.getAttribute('data-sort-mode') || 'newest'
        };

        if (searchInput) searchInput.value = state.q;
        if (priceRange) {
            if (fullPrice > 0) {
                priceRange.max = String(fullPrice);
                priceRange.value = String(fullPrice);
            } else {
                priceRange.disabled = true;
            }
        }
        if (discountOnly) discountOnly.checked = state.discount;
        if (sortSelect) sortSelect.value = state.sort;
        if (priceLabel) priceLabel.textContent = formatPrice(state.maxPrice);

        function syncCategoryButtons() {
            categoryButtons.forEach(function (button) {
                var active = (button.getAttribute('data-category-filter') || '') === state.category;
                button.classList.toggle('is-active', active);
            });
        }

        function comparator(a, b) {
            var da = a.dataset;
            var db = b.dataset;
            switch (state.sort) {
                case 'price-low':
                    return (parseFloat(da.price) || 0) - (parseFloat(db.price) || 0);
                case 'price-high':
                    return (parseFloat(db.price) || 0) - (parseFloat(da.price) || 0);
                case 'rating':
                    return (parseFloat(db.rating) || 0) - (parseFloat(da.rating) || 0);
                case 'discount':
                    return (parseFloat(db.discount) || 0) - (parseFloat(da.discount) || 0) ||
                        (parseFloat(da.price) || 0) - (parseFloat(db.price) || 0);
                case 'name':
                    return String(da.title || '').localeCompare(String(db.title || ''), 'fa');
                case 'newest':
                default:
                    return (parseFloat(db.date) || 0) - (parseFloat(da.date) || 0);
            }
        }

        function syncUrl() {
            if (!window.history || !window.history.replaceState) return;
            var params = new URLSearchParams();
            if (state.q) params.set('q', state.q);
            if (state.category) params.set('category', state.category);
            if (state.discount) params.set('discount', '1');
            if (state.sort && state.sort !== 'newest') params.set('sort', state.sort);
            var query = params.toString();
            window.history.replaceState(null, '', window.location.pathname + (query ? '?' + query : ''));
        }

        function applyFilters() {
            if (!grid) return;
            var tokens = state.q.trim().toLowerCase().split(/\s+/).filter(Boolean);
            var visible = 0;

            cards.forEach(function (card) {
                var searchText = (card.getAttribute('data-search') || '').toLowerCase();
                var matchQuery = tokens.every(function (token) {
                    return searchText.indexOf(token) !== -1;
                });
                var matchCategory = !state.category || card.getAttribute('data-category') === state.category;
                var price = parseFloat(card.getAttribute('data-price')) || 0;
                var matchPrice = !state.maxPrice || price <= state.maxPrice;
                var discount = parseFloat(card.getAttribute('data-discount')) || 0;
                var matchDiscount = !state.discount || discount > 0;

                var show = matchQuery && matchCategory && matchPrice && matchDiscount;
                card.hidden = !show;
                if (show) visible += 1;
            });

            var sorted = cards.slice().sort(comparator);
            sorted.forEach(function (card) {
                grid.appendChild(card);
            });

            if (resultsCount) resultsCount.textContent = toPersian(visible) + ' محصول';
            var shouldShowEmpty = visible === 0;
            if (noResults) noResults.hidden = !shouldShowEmpty;
            grid.hidden = shouldShowEmpty;
            if (shouldShowEmpty && cards.length === 0 && noResults) {
                noResults.hidden = true;
            }

            syncUrl();
        }

        function resetFilters() {
            state.q = '';
            state.category = '';
            state.maxPrice = fullPrice;
            state.discount = false;
            state.sort = 'newest';

            if (searchInput) searchInput.value = '';
            if (priceRange && fullPrice > 0) priceRange.value = String(fullPrice);
            if (priceLabel) priceLabel.textContent = formatPrice(fullPrice);
            if (discountOnly) discountOnly.checked = false;
            if (sortSelect) sortSelect.value = 'newest';
            syncCategoryButtons();
            applyFilters();
        }

        if (searchInput) {
            searchInput.addEventListener('input', function () {
                state.q = searchInput.value;
                applyFilters();
            });
        }

        categoryButtons.forEach(function (button) {
            button.addEventListener('click', function () {
                state.category = button.getAttribute('data-category-filter') || '';
                syncCategoryButtons();
                applyFilters();
            });
        });

        if (priceRange) {
            priceRange.addEventListener('input', function () {
                state.maxPrice = parseFloat(priceRange.value) || 0;
                if (priceLabel) priceLabel.textContent = formatPrice(state.maxPrice);
                applyFilters();
            });
        }

        if (discountOnly) {
            discountOnly.addEventListener('change', function () {
                state.discount = discountOnly.checked;
                applyFilters();
            });
        }

        if (sortSelect) {
            sortSelect.addEventListener('change', function () {
                state.sort = sortSelect.value || 'newest';
                applyFilters();
            });
        }

        if (clearBtn) clearBtn.addEventListener('click', resetFilters);
        if (resetEmptyBtn) resetEmptyBtn.addEventListener('click', resetFilters);

        if (filtersToggle && filtersPanel) {
            filtersToggle.addEventListener('click', function () {
                openPanel(filtersPanel);
            });
        }
        if (filtersClose) filtersClose.addEventListener('click', closeAllPanels);

        var prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

        if (skeleton && grid) {
            skeleton.classList.add('is-visible');
            applyFilters();
            window.setTimeout(function () {
                skeleton.classList.remove('is-visible');
                grid.classList.add('is-ready');
            }, prefersReduced ? 60 : 380);
        } else {
            applyFilters();
        }
    }

    /* -----------------------------------------------------
       Navigation loading feedback
       ----------------------------------------------------- */
    function initLoadingFeedback() {
        var bar = doc.querySelector('[data-loading-bar]');

        function showBar() {
            if (bar) bar.classList.add('is-active');
        }

        function hideBar() {
            if (bar) bar.classList.remove('is-active');
        }

        doc.addEventListener('click', function (event) {
            if (event.defaultPrevented) return;
            if (event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
            var link = event.target.closest('a[href]');
            if (!link) return;
            if (link.target === '_blank' || link.hasAttribute('download')) return;
            var href = link.getAttribute('href') || '';
            if (!href || href.charAt(0) === '#' || /^(javascript|mailto|tel):/i.test(href)) return;
            if (link.hostname && link.hostname !== window.location.hostname) return;
            showBar();
        });

        doc.addEventListener('submit', function (event) {
            var form = event.target;
            if (!form || form.tagName !== 'FORM') return;
            showBar();
            var method = (form.getAttribute('method') || 'get').toLowerCase();
            if (method === 'post') {
                var submitter = event.submitter || form.querySelector('button[type="submit"], input[type="submit"]');
                if (submitter && submitter.classList) submitter.classList.add('is-loading');
            }
        });

        window.addEventListener('pageshow', function () {
            hideBar();
            doc.querySelectorAll('.btn.is-loading').forEach(function (button) {
                button.classList.remove('is-loading');
            });
        });
    }

    /* -----------------------------------------------------
       Reveal on scroll
       ----------------------------------------------------- */
    function initReveal() {
        var elements = doc.querySelectorAll('[data-reveal]');
        if (!elements.length) return;
        var reduce = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
        if (reduce || !('IntersectionObserver' in window)) {
            elements.forEach(function (element) {
                element.classList.add('is-visible');
            });
            return;
        }
        var observer = new IntersectionObserver(function (entries) {
            entries.forEach(function (entry) {
                if (entry.isIntersecting) {
                    entry.target.classList.add('is-visible');
                    observer.unobserve(entry.target);
                }
            });
        }, { threshold: 0.1, rootMargin: '0px 0px -36px 0px' });
        elements.forEach(function (element) {
            observer.observe(element);
        });
    }

    /* -----------------------------------------------------
       Boot
       ----------------------------------------------------- */
    function init() {
        initTheme();
        initDropdowns();
        initDrawers();
        initToasts();
        initQtySteppers();
        initTabs();
        initPasswordToggles();
        initCountdown();
        initOtpResendTimers();
        initPhoneLoginFeedback();
        initOtpVerification();
        initWishlist();
        initQuickView();
        initShop();
        initLoadingFeedback();
        initReveal();
    }

    if (doc.readyState === 'loading') {
        doc.addEventListener('DOMContentLoaded', init);
    } else {
        init();
    }
})();
