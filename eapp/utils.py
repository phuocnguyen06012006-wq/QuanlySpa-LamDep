from functools import wraps
from flask import redirect, render_template_string, url_for
from flask_login import current_user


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