from datetime import datetime
from flask import redirect, request
from flask_admin import Admin, AdminIndexView, BaseView, expose
from flask_admin.contrib.sqla import ModelView
from flask_login import current_user, logout_user
from wtforms import ValidationError
from eapp import app, dao, db
from eapp.models import DichVu, HoaDon, KhachHang, LichHen, NhanVien, PhieuDichVu, QuyDinh


class MyAdminIndexView(AdminIndexView):
    @expose('/')
    def index(self):
        if not current_user.is_authenticated or current_user.vai_tro.ten_vai_tro != 'QUAN_TRI_VIEN':
            return redirect('/login?next=/admin')
        return self.render('admin/index.html', stats=dao.dem_lich_hen_theo_dich_vu())


admin = Admin(
    app=app,
    name='Spa Admin',
    index_view=MyAdminIndexView(name='Trang chủ'),
)


class AuthenticatedView(ModelView):
    def is_accessible(self):
        return current_user.is_authenticated and current_user.vai_tro.ten_vai_tro == 'QUAN_TRI_VIEN'

    def inaccessible_callback(self, name, **kwargs):
        return redirect('/login?next=/admin')


class DichVuView(AuthenticatedView):
    column_list = ['ma_dich_vu', 'ten_dich_vu', 'thoi_luong_mac_dinh', 'don_gia', 'mo_ta']
    column_labels = {
        'ma_dich_vu': 'Mã DV',
        'ten_dich_vu': 'Tên dịch vụ',
        'thoi_luong_mac_dinh': 'Thời lượng (phút)',
        'don_gia': 'Đơn giá (VNĐ)',
        'mo_ta': 'Mô tả',
    }
    column_searchable_list = ['ma_dich_vu', 'ten_dich_vu']
    column_editable_list = ['don_gia']
    column_filters = ['ma_dich_vu', 'ten_dich_vu', 'don_gia']
    form_columns = ['ma_dich_vu', 'ten_dich_vu', 'thoi_luong_mac_dinh', 'don_gia', 'mo_ta']
    can_export = True
    edit_modal = True

    def on_model_change(self, form, model, is_created):
        if model.don_gia is None or float(model.don_gia) <= 0:
            raise ValidationError('Đơn giá dịch vụ phải lớn hơn 0.')
        if model.thoi_luong_mac_dinh is None or int(model.thoi_luong_mac_dinh) <= 0:
            raise ValidationError('Thời lượng mặc định phải lớn hơn 0 phút.')


class QuyDinhView(AuthenticatedView):
    column_list = [
        'ma_quy_dinh', 'muc_vat', 'gioi_han_khach_ngay', 'giam_gia_toi_da',
        'thoi_luong_toi_thieu', 'thoi_luong_toi_da', 'chinh_sach_giam', 'ngay_cap_nhat',
    ]
    column_labels = {
        'ma_quy_dinh': 'Mã QĐ',
        'muc_vat': 'VAT (%)',
        'gioi_han_khach_ngay': 'Khách/ngày/KTV',
        'giam_gia_toi_da': 'Giảm tối đa (%)',
        'thoi_luong_toi_thieu': 'TL tối thiểu',
        'thoi_luong_toi_da': 'TL tối đa',
        'chinh_sach_giam': 'Chính sách giảm giá',
        'ngay_cap_nhat': 'Cập nhật lúc',
    }
    form_columns = [
        'muc_vat', 'gioi_han_khach_ngay', 'giam_gia_toi_da',
        'thoi_luong_toi_thieu', 'thoi_luong_toi_da', 'chinh_sach_giam',
    ]
    can_export = True

    def on_model_change(self, form, model, is_created):
        muc_vat = float(model.muc_vat) if model.muc_vat is not None else -1
        gioi_han = int(model.gioi_han_khach_ngay) if model.gioi_han_khach_ngay is not None else 0
        giam_max = float(model.giam_gia_toi_da) if model.giam_gia_toi_da is not None else -1
        tl_min = int(model.thoi_luong_toi_thieu) if model.thoi_luong_toi_thieu is not None else 0
        tl_max = int(model.thoi_luong_toi_da) if model.thoi_luong_toi_da is not None else 0

        if not (0 <= muc_vat <= 100):
            raise ValidationError('Mức VAT phải nằm trong khoảng 0% đến 100%.')
        if gioi_han < 1:
            raise ValidationError('Giới hạn khách/ngày/nhân viên phải lớn hơn hoặc bằng 1.')
        if not (0 <= giam_max <= 100):
            raise ValidationError('Mức giảm giá tối đa phải nằm trong khoảng 0% đến 100%.')
        if not (1 <= tl_min < tl_max):
            raise ValidationError('Thời lượng tối thiểu phải >= 1 và nhỏ hơn thời lượng tối đa.')

        if current_user.is_authenticated:
            model.ma_quan_tri_vien = current_user.ma_nguoi_dung
        model.ngay_cap_nhat = datetime.now()


class BaseAuthenticatedView(BaseView):
    def is_accessible(self):
        return current_user.is_authenticated and current_user.vai_tro.ten_vai_tro == 'QUAN_TRI_VIEN'

    def inaccessible_callback(self, name, **kwargs):
        return redirect('/login?next=/admin')


class StatsView(BaseAuthenticatedView):
    @expose('/')
    def index(self):
        tk = dao.xu_ly_thong_ke(
            loai_bao_cao=request.args.get('loai_bao_cao', 'doanh_thu'),
            thang_raw=request.args.get('thang'),
            nam_raw=request.args.get('nam'),
        )
        return self.render('admin/stats.html', thong_ke=tk)


class LogoutView(BaseView):
    @expose('/')
    def index(self):
        logout_user()
        return redirect('/login')

    def is_accessible(self):
        return current_user.is_authenticated


admin.add_view(DichVuView(DichVu, db.session, name='Dịch vụ'))
admin.add_view(QuyDinhView(QuyDinh, db.session, name='Quy định'))
admin.add_view(AuthenticatedView(NhanVien, db.session, name='Nhân viên'))
admin.add_view(AuthenticatedView(KhachHang, db.session, name='Khách hàng'))
admin.add_view(AuthenticatedView(LichHen, db.session, name='Lịch hẹn'))
admin.add_view(AuthenticatedView(PhieuDichVu, db.session, name='Phiếu DV'))
admin.add_view(AuthenticatedView(HoaDon, db.session, name='Hóa đơn'))
admin.add_view(StatsView(name='Thống kê'))
admin.add_view(LogoutView(name='Đăng xuất'))