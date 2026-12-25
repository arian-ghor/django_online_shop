from django.contrib.sessions.models import Session
from django.utils import timezone
from django.utils.dateparse import parse_datetime

LOGIN_META_KEY = 'login_meta'


def record_login_meta(request, method):
    request.session[LOGIN_META_KEY] = {
        'ip': request.META.get('REMOTE_ADDR', ''),
        'ua': (request.META.get('HTTP_USER_AGENT') or '')[:300],
        'method': method,
        'at': timezone.now().isoformat(),
    }


def describe_user_agent(user_agent):
    ua = (user_agent or '').lower()
    if not ua:
        return 'دستگاه ناشناس'

    if 'ipad' in ua or 'tablet' in ua or ('android' in ua and 'mobile' not in ua):
        device = 'تبلت'
    elif 'mobile' in ua or 'android' in ua or 'iphone' in ua:
        device = 'موبایل'
    else:
        device = 'دسکتاپ'

    if 'edg' in ua:
        browser = 'Edge'
    elif 'opr/' in ua or 'opera' in ua:
        browser = 'Opera'
    elif 'chrome' in ua or 'crios' in ua:
        browser = 'Chrome'
    elif 'firefox' in ua or 'fxios' in ua:
        browser = 'Firefox'
    elif 'safari' in ua:
        browser = 'Safari'
    else:
        browser = 'مرورگر'

    if 'android' in ua:
        os_name = 'Android'
    elif 'iphone' in ua or 'ipad' in ua:
        os_name = 'iOS'
    elif 'windows' in ua:
        os_name = 'Windows'
    elif 'mac os' in ua or 'macintosh' in ua:
        os_name = 'macOS'
    elif 'linux' in ua:
        os_name = 'Linux'
    else:
        os_name = ''

    parts = [device, browser]
    if os_name:
        parts.append(os_name)
    return ' · '.join(parts)


def _iter_user_sessions(user):
    now = timezone.now()
    for session in Session.objects.filter(expire_date__gt=now).iterator():
        try:
            data = session.get_decoded()
        except Exception:
            continue
        if str(data.get('_auth_user_id')) != str(user.pk):
            continue
        yield session, data


def get_active_user_sessions(request, user):
    current_key = request.session.session_key
    sessions = []
    for session, data in _iter_user_sessions(user):
        meta = data.get(LOGIN_META_KEY) or {}
        logged_in_at = parse_datetime(meta.get('at')) if meta.get('at') else None
        sessions.append(
            {
                'is_current': session.session_key == current_key,
                'ip': meta.get('ip') or 'نامشخص',
                'device': describe_user_agent(meta.get('ua')),
                'method': meta.get('method') or '',
                'logged_in_at': logged_in_at,
                'expires_at': session.expire_date,
            }
        )
    sessions.sort(
        key=lambda item: (
            not item['is_current'],
            -(item['logged_in_at'].timestamp() if item['logged_in_at'] else 0),
        )
    )
    return sessions


def delete_other_user_sessions(user, current_key):
    count = 0
    for session, _data in list(_iter_user_sessions(user)):
        if session.session_key != current_key:
            session.delete()
            count += 1
    return count


def delete_all_user_sessions(user):
    count = 0
    for session, _data in list(_iter_user_sessions(user)):
        session.delete()
        count += 1
    return count
