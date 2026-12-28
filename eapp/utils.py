from functools import wraps
from flask import redirect, render_template_string, url_for, current_app
from flask_login import current_user
import json
from urllib import error, request

def role_required(*ds_vai_tro):
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login_view'))
            if current_user.vai_tro.ten_vai_tro not in ds_vai_tro:
                html_403 = (
                    '<h3>403 - Không có quyền truy cập</h3>'
                    '<p>Tài khoản của bạn thuộc vai trò '
                    f'<strong>{current_user.vai_tro.ten_vai_tro}</strong>, '
                    'không được phép thao tác chức năng này.</p>'
                    '<p><a href="/">Về trang chủ</a> | <a href="/logout">Đăng xuất</a></p>'
                )
                return render_template_string(html_403), 403
            return func(*args, **kwargs)
        return wrapper
    return decorator


def dinh_dang_tien(gia_tri):
    if gia_tri is None:
        return '0'
    so = int(round(float(gia_tri)))
    return f'{so:,}'.replace(',', '.')


def dieu_huong_mac_dinh(vai_tro_code):
    ban_do = {
        'LE_TAN': '/le-tan/dat-lich',
        'KY_THUAT_VIEN': '/ktv/phieu-dich-vu',
        'THU_NGAN': '/thu-ngan/hoa-don',
        'QUAN_TRI_VIEN': '/admin/statsview/',
        'KHACH_HANG': '/',
    }
    return ban_do.get(vai_tro_code, '/')

class CongSendGrid:
    lich_su_gui = []
    gia_lap_loi = False

    @classmethod
    def gui_email_xac_nhan(cls, email, thong_tin_lich):
        if not email or not str(email).strip():
            return False, 'Không có địa chỉ email.'
        if cls.gia_lap_loi:
            return False, 'Không thể kết nối cổng SendGrid.'

        noi_dung = (
            f"Xác nhận lịch hẹn #{thong_tin_lich.get('ma_lich_hen', '')}: "
            f"{thong_tin_lich.get('ten_dich_vu', '')} ngày "
            f"{thong_tin_lich.get('ngay_hen', '')} lúc {thong_tin_lich.get('gio_bat_dau', '')}."
        )
        api_key = current_app.config.get('SENDGRID_API_KEY', '') if current_app else ''
        if not api_key:
            cls.lich_su_gui.append({'email': email.strip(), 'noi_dung': noi_dung, 'che_do': 'local'})
            return True, f'Đã gửi email xác nhận tới {email.strip()}.'

        payload = json.dumps({
            'personalizations': [{'to': [{'email': email.strip()}]}],
            'from': {'email': current_app.config.get('SENDGRID_FROM_EMAIL', 'noreply@quanlyspa.local')},
            'subject': 'Xác nhận lịch hẹn Spa – Làm đẹp',
            'content': [{'type': 'text/plain', 'value': noi_dung}],
        }).encode('utf-8')
        req = request.Request(
            'https://api.sendgrid.com/v3/mail/send',
            data=payload,
            headers={'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'},
            method='POST',
        )
        try:
            with request.urlopen(req, timeout=5):
                cls.lich_su_gui.append({'email': email.strip(), 'noi_dung': noi_dung, 'che_do': 'sendgrid'})
                return True, f'Đã gửi email xác nhận qua SendGrid tới {email.strip()}.'
        except (error.URLError, TimeoutError, OSError) as ex:
            return False, f'Lỗi cổng SendGrid: {ex}'