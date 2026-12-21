from datetime import date, datetime
import re
from sqlalchemy.exc import SQLAlchemyError
from eapp import app, db
from eapp.models import (
    DichVu, KhachHang, LichHen, NguoiDung, QuyDinh, VaiTro, bam_mat_khau
)

EMAIL_REGEX = r'[^@\s]+@[^@\s]+\.[^@\s]+'


def authorize(username, password):
    if not username or not password:
        return None
    mat_khau_bam = bam_mat_khau(password)
    return NguoiDung.query.filter(
        NguoiDung.ten_dang_nhap == username.strip(),
        NguoiDung.mat_khau == mat_khau_bam,
    ).first()


def get_user_by_id(user_id):
    return db.session.get(NguoiDung, int(user_id))


def lay_quy_dinh_hien_hanh():
    qd = QuyDinh.query.order_by(QuyDinh.ma_quy_dinh.desc()).first()
    if not qd:
        qd = QuyDinh()
        db.session.add(qd)
        db.session.commit()
    return qd


def load_dich_vu(kw=None, page=None):
    query = DichVu.query.order_by(DichVu.ma_dich_vu.asc())
    if kw and kw.strip():
        query = query.filter(DichVu.ten_dich_vu.contains(kw.strip()))
    if page is not None:
        page_size = app.config.get('PAGE_SIZE', 6)
        start = max(int(page) - 1, 0) * page_size
        query = query.slice(start, start + page_size)
    return query.all()


def count_dich_vu(kw=None):
    query = DichVu.query
    if kw and kw.strip():
        query = query.filter(DichVu.ten_dich_vu.contains(kw.strip()))
    return query.count()


def get_dich_vu_by_id(ma_dv):
    return db.session.get(DichVu, ma_dv)


def dang_ky_khach_hang(du_lieu):
    ho_ten = (du_lieu.get('ho_ten') or '').strip()
    sdt = (du_lieu.get('so_dien_thoai') or '').strip()
    email = (du_lieu.get('email') or '').strip() or None
    username = (du_lieu.get('ten_dang_nhap') or '').strip()
    password = du_lieu.get('mat_khau') or ''
    confirm = du_lieu.get('xac_nhan_mat_khau') or ''

    if not ho_ten or not sdt or not username or not password:
        return False, 'Vui lòng nhập đầy đủ họ tên, số điện thoại, tên đăng nhập và mật khẩu.', None
    if not re.fullmatch(r'0\d{9,10}', sdt):
        return False, 'Số điện thoại phải bắt đầu bằng 0 và gồm 10–11 chữ số.', None
    if email and not re.fullmatch(EMAIL_REGEX, email):
        return False, 'Địa chỉ email không đúng định dạng.', None
    if password != confirm:
        return False, 'Mật khẩu xác nhận không khớp.', None
    if NguoiDung.query.filter_by(ten_dang_nhap=username).first():
        return False, 'Tên đăng nhập đã tồn tại, vui lòng chọn tên khác.', None

    try:
        vt_kh = VaiTro.query.filter_by(ten_vai_tro='KHACH_HANG').first()
        kh = KhachHang(
            ho_ten=ho_ten,
            so_dien_thoai=sdt,
            email=email,
            ten_dang_nhap=username,
            mat_khau=bam_mat_khau(password),
            ma_vai_tro=vt_kh.ma_vai_tro,
            ngay_dang_ky=date.today(),
        )
        db.session.add(kh)
        db.session.commit()
        return True, 'Đăng ký tài khoản khách hàng thành công.', kh
    except SQLAlchemyError:
        db.session.rollback()
        return False, 'Lỗi kết nối cơ sở dữ liệu, không thể đăng ký tài khoản.', None


def _phan_tich_ngay_gio(ngay_str, gio_str):
    try:
        ngay = datetime.strptime(ngay_str.strip(), '%Y-%m-%d').date()
        gio_sach = gio_str.strip()[:5]
        gio = datetime.strptime(gio_sach, '%H:%M').time()
        return ngay, gio
    except (ValueError, AttributeError):
        return None, None


def _kiem_tra_trung_khach_hang(ma_kh, lich_moi, bo_qua_id=None):
    query = db.session.query(LichHen.ma_lich_hen).filter(
        LichHen.ma_khach_hang == ma_kh,
        LichHen.ngay_hen == lich_moi.ngay_hen,
        LichHen.trang_thai != 'Đã hủy',
        LichHen.gio_bat_dau < lich_moi.gio_ket_thuc,
        LichHen.gio_ket_thuc > lich_moi.gio_bat_dau,
    )
    if bo_qua_id is not None:
        query = query.filter(LichHen.ma_lich_hen != int(bo_qua_id))
    return query.first() is not None


def dat_lich_truc_tuyen(ma_khach_hang, thong_tin_lich):
    ma_dv = (thong_tin_lich.get('ma_dich_vu') or '').strip()
    ngay, gio = _phan_tich_ngay_gio(
        thong_tin_lich.get('ngay_hen', ''),
        thong_tin_lich.get('gio_bat_dau', ''),
    )
    dv = get_dich_vu_by_id(ma_dv) if ma_dv else None
    if not dv or not ngay or not gio:
        return False, 'Vui lòng chọn dịch vụ, ngày hẹn và giờ bắt đầu hợp lệ.', None

    try:
        kh = db.session.get(KhachHang, int(ma_khach_hang))
        if not kh:
            return False, 'Không tìm thấy hồ sơ khách hàng.', None

        lh = LichHen(
            ma_khach_hang=kh.ma_nguoi_dung,
            ma_dich_vu=dv.ma_dich_vu,
            ngay_hen=ngay,
            gio_bat_dau=gio,
            kenh_dat='Trực tuyến',
            trang_thai='Chờ xác nhận',
        )
        lh.tinh_gio_ket_thuc(dv.thoi_luong_mac_dinh)

        if _kiem_tra_trung_khach_hang(kh.ma_nguoi_dung, lh):
            return False, 'Bạn đã có một lịch hẹn khác trùng khung giờ này.', None

        db.session.add(lh)
        db.session.commit()
        return True, 'Đặt lịch trực tuyến thành công (Chờ lễ tân xác nhận và gán kỹ thuật viên).', lh
    except SQLAlchemyError:
        db.session.rollback()
        return False, 'Lỗi kết nối cơ sở dữ liệu, đã hủy yêu cầu đặt lịch.', None


def lay_lich_hen_cua_khach(ma_khach_hang):
    return (
        LichHen.query.filter_by(ma_khach_hang=int(ma_khach_hang))
        .order_by(LichHen.ngay_hen.desc(), LichHen.gio_bat_dau.desc())
        .all()
    )


if __name__ == '__main__':
    with app.app_context():
        print('So dich vu:', count_dich_vu())
        print('Dang nhap admin:', authorize('admin', '123456'))
        print('Dang nhap sai:', authorize('admin', 'sai'))