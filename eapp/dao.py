from datetime import date, datetime
from decimal import Decimal
import re
from sqlalchemy.exc import SQLAlchemyError
from eapp import app, db
from eapp.models import (
    DichVu, KhachHang, LichHen, NguoiDung, QuyDinh, VaiTro, bam_mat_khau, NhanVien, PhieuDichVu, HoaDon
)
from sqlalchemy import and_, func
from eapp.utils import CongSendGrid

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

def phan_tich_ngay(ngay_str):
    try:
        return datetime.strptime((ngay_str or '').strip(), '%Y-%m-%d').date()
    except ValueError:
        return date.today()


def lay_lich_hen_theo_ma(ma_lich_hen):
    return db.session.get(LichHen, int(ma_lich_hen))


def tai_danh_sach_dat_lich(ngay_loc=None, trang_thai=None):
    query = LichHen.query
    if ngay_loc and ngay_loc.strip():
        try:
            ngay = datetime.strptime(ngay_loc.strip(), '%Y-%m-%d').date()
            query = query.filter(LichHen.ngay_hen == ngay)
        except ValueError:
            pass
    if trang_thai and trang_thai.strip() and trang_thai != 'Tất cả':
        query = query.filter(LichHen.trang_thai == trang_thai.strip())
    return query.order_by(LichHen.ngay_hen.desc(), LichHen.gio_bat_dau.asc()).all()


def lay_danh_sach_ktv_kha_dung(ngay_hen=None):
    ngay = ngay_hen or date.today()
    qd = lay_quy_dinh_hien_hanh()
    rows = (
        db.session.query(NhanVien, func.count(LichHen.ma_lich_hen))
        .join(VaiTro, NhanVien.ma_vai_tro == VaiTro.ma_vai_tro)
        .outerjoin(
            LichHen,
            and_(
                LichHen.ma_ky_thuat_vien == NhanVien.ma_nguoi_dung,
                LichHen.ngay_hen == ngay,
                LichHen.trang_thai.in_(['Đã xác nhận', 'Hoàn thành']),
            ),
        )
        .filter(VaiTro.ten_vai_tro == 'KY_THUAT_VIEN')
        .group_by(NhanVien.ma_nguoi_dung, NguoiDung.ma_nguoi_dung)
        .order_by(NhanVien.ma_nguoi_dung.asc())
        .all()
    )
    return [
        {
            'ktv': ktv,
            'so_khach': int(so_khach),
            'gioi_han': qd.gioi_han_khach_ngay,
            'con_slot': int(so_khach) < qd.gioi_han_khach_ngay,
        }
        for ktv, so_khach in rows
    ]


def _kiem_tra_trung_ky_thuat_vien(ma_ktv, lich_moi, bo_qua_id=None):
    query = db.session.query(LichHen.ma_lich_hen).filter(
        LichHen.ma_ky_thuat_vien == ma_ktv,
        LichHen.ngay_hen == lich_moi.ngay_hen,
        LichHen.trang_thai.in_(['Đã xác nhận', 'Hoàn thành']),
        LichHen.gio_bat_dau < lich_moi.gio_ket_thuc,
        LichHen.gio_ket_thuc > lich_moi.gio_bat_dau,
    )
    if bo_qua_id is not None:
        query = query.filter(LichHen.ma_lich_hen != int(bo_qua_id))
    return query.first() is not None


def _tim_hoac_tao_khach_tai_quay(ho_ten, sdt, email=None):
    kh = KhachHang.query.filter(KhachHang.so_dien_thoai == sdt).first()
    if kh:
        kh.cap_nhat_thong_tin(ho_ten=ho_ten, email=email)
        return kh

    vt_kh = VaiTro.query.filter_by(ten_vai_tro='KHACH_HANG').first()
    kh_moi = KhachHang(
        ho_ten=ho_ten,
        so_dien_thoai=sdt,
        email=email or None,
        ten_dang_nhap=None,
        mat_khau=None,
        ma_vai_tro=vt_kh.ma_vai_tro,
        ngay_dang_ky=date.today(),
        ghi_chu='Khách đặt trực tiếp tại quầy',
    )
    db.session.add(kh_moi)
    db.session.flush()
    return kh_moi


def _validate_du_lieu_dat_lich(thong_tin_lich, ma_ktv_raw):
    ho_ten = (thong_tin_lich.get('ho_ten') or '').strip()
    sdt = (thong_tin_lich.get('so_dien_thoai') or '').strip()
    email = (thong_tin_lich.get('email') or '').strip() or None
    ma_dv = (thong_tin_lich.get('ma_dich_vu') or '').strip()
    ngay, gio = _phan_tich_ngay_gio(
        thong_tin_lich.get('ngay_hen', ''),
        thong_tin_lich.get('gio_bat_dau', ''),
    )
    if not ho_ten or not sdt or not re.fullmatch(r'0\d{9,10}', sdt):
        return False, 'Họ tên không được trống và số điện thoại phải gồm 10–11 chữ số.', None
    if email and not re.fullmatch(EMAIL_REGEX, email):
        return False, 'Địa chỉ email không đúng định dạng.', None
    dv = get_dich_vu_by_id(ma_dv) if ma_dv else None
    if not dv or not ngay or not gio:
        return False, 'Vui lòng chọn dịch vụ, ngày hẹn và giờ bắt đầu hợp lệ.', None
    try:
        ma_ktv = int(ma_ktv_raw)
    except (TypeError, ValueError):
        return False, 'Vui lòng chọn kỹ thuật viên phụ trách.', None
    ktv = db.session.get(NhanVien, ma_ktv)
    if not ktv or ktv.vai_tro.ten_vai_tro != 'KY_THUAT_VIEN':
        return False, 'Kỹ thuật viên được chọn không hợp lệ.', None

    return True, '', {
        'ho_ten': ho_ten, 'sdt': sdt, 'email': email,
        'dv': dv, 'ngay': ngay, 'gio': gio, 'ktv': ktv,
    }


def _gui_email_sau_dat_lich(lh, parsed, kh):
    email_nhan = parsed['email'] or kh.email
    if not email_nhan:
        return f'Đã lưu lịch hẹn #LH-{lh.ma_lich_hen} thành công ở trạng thái "Đã xác nhận".'

    ok_mail, _ = CongSendGrid.gui_email_xac_nhan(email_nhan, {
        'ma_lich_hen': lh.ma_lich_hen,
        'ten_dich_vu': parsed['dv'].ten_dich_vu,
        'ngay_hen': lh.ngay_hen.strftime('%d/%m/%Y'),
        'gio_bat_dau': lh.gio_bat_dau.strftime('%H:%M'),
    })
    if not ok_mail:
        return (
            f'Đã lưu lịch hẹn #LH-{lh.ma_lich_hen} ở trạng thái "Đã xác nhận", '
            'nhưng gửi email qua SendGrid thất bại — Lễ tân vui lòng liên hệ trực tiếp với khách.'
        )
    return f'Đã lưu lịch hẹn #LH-{lh.ma_lich_hen} ("Đã xác nhận") và gửi email xác nhận qua SendGrid.'


def _kiem_tra_rang_buoc_lich(lh, kh, parsed, qd, bo_qua_id):
    with db.session.no_autoflush:
        if _kiem_tra_trung_khach_hang(kh.ma_nguoi_dung, lh, bo_qua_id=bo_qua_id):
            return 'Từ chối lập lịch: Khách hàng bị trùng khung giờ trong ngày.'
        if _kiem_tra_trung_ky_thuat_vien(parsed['ktv'].ma_nguoi_dung, lh, bo_qua_id=bo_qua_id):
            return f"Từ chối lập lịch: Kỹ thuật viên {parsed['ktv'].ho_ten} bị trùng giờ thực hiện."
        if not parsed['ktv'].kiem_tra_gioi_han_ngay(parsed['ngay'], qd.gioi_han_khach_ngay, bo_qua_id=bo_qua_id):
            return f"Từ chối lập lịch: Kỹ thuật viên {parsed['ktv'].ho_ten} đã đạt giới hạn {qd.gioi_han_khach_ngay} khách/ngày."
    return ''


def xu_ly_dat_lich(thong_tin_lich, ma_ktv, ma_le_tan):
    hop_le, err, parsed = _validate_du_lieu_dat_lich(thong_tin_lich, ma_ktv)
    if not hop_le:
        return False, err, None

    try:
        ma_raw = (thong_tin_lich.get('ma_lich_hen') or '').strip()
        lh = lay_lich_hen_theo_ma(int(ma_raw)) if ma_raw.isdigit() else None
        if lh:
            if lh.trang_thai in ('Hoàn thành', 'Đã hủy'):
                return False, 'Lịch hẹn đã kết thúc hoặc đã hủy, không thể duyệt lại.', None
            kh, bo_qua_id = lh.khach_hang, lh.ma_lich_hen
            kh.cap_nhat_thong_tin(ho_ten=parsed['ho_ten'], so_dien_thoai=parsed['sdt'], email=parsed['email'])
        else:
            kh = _tim_hoac_tao_khach_tai_quay(parsed['ho_ten'], parsed['sdt'], parsed['email'])
            lh, bo_qua_id = LichHen(ma_khach_hang=kh.ma_nguoi_dung, kenh_dat='Tại quầy'), None

        lh.ma_dich_vu, lh.ngay_hen, lh.gio_bat_dau = parsed['dv'].ma_dich_vu, parsed['ngay'], parsed['gio']
        lh.tinh_gio_ket_thuc(parsed['dv'].thoi_luong_mac_dinh)

        loi_rb = _kiem_tra_rang_buoc_lich(lh, kh, parsed, lay_quy_dinh_hien_hanh(), bo_qua_id)
        if loi_rb:
            db.session.rollback()
            return False, loi_rb, None

        if bo_qua_id is None:
            db.session.add(lh)
        lh.ma_le_tan, lh.ma_ky_thuat_vien = int(ma_le_tan), parsed['ktv'].ma_nguoi_dung
        lh.cap_nhat_trang_thai('Đã xác nhận')
        db.session.commit()
    except SQLAlchemyError:
        db.session.rollback()
        return False, 'Lỗi kết nối cơ sở dữ liệu, đã hủy thao tác đặt lịch.', None

    return True, _gui_email_sau_dat_lich(lh, parsed, kh), lh

def tai_danh_sach_lich_phan_cong(ma_ktv):
    return (
        LichHen.query.filter(
            LichHen.ma_ky_thuat_vien == int(ma_ktv),
            LichHen.trang_thai == 'Đã xác nhận',
        )
        .order_by(LichHen.ngay_hen.asc(), LichHen.gio_bat_dau.asc())
        .all()
    )


def lay_chi_tiet_lich_hen(ma_lich_hen):
    lh = db.session.get(LichHen, int(ma_lich_hen))
    if not lh:
        return None
    return {
        'ma_lich_hen': lh.ma_lich_hen,
        'ho_ten_khach': lh.khach_hang.ho_ten,
        'ma_dich_vu': lh.ma_dich_vu,
        'ten_dich_vu': lh.dich_vu.ten_dich_vu,
        'don_gia': float(lh.dich_vu.don_gia),
        'thoi_luong_mac_dinh': lh.dich_vu.thoi_luong_mac_dinh,
    }


def tai_danh_sach_phieu_da_lap(ma_ktv=None):
    query = PhieuDichVu.query.join(LichHen, PhieuDichVu.ma_lich_hen == LichHen.ma_lich_hen)
    if ma_ktv is not None:
        query = query.filter(LichHen.ma_ky_thuat_vien == int(ma_ktv))
    return query.order_by(PhieuDichVu.ma_phieu.desc()).all()


def xu_ly_lap_phieu(du_lieu_phieu, ma_ktv):
    ma_lich_raw = (du_lieu_phieu.get('ma_lich_hen') or '').strip()
    if not ma_lich_raw.isdigit():
        return False, 'Vui lòng chọn lịch hẹn đã hoàn tất.', None

    tl_raw = (du_lieu_phieu.get('thoi_luong_thuc_te') or '').strip()
    try:
        thoi_luong = int(tl_raw)
    except ValueError:
        return False, 'Thời lượng thực tế không được để trống và phải là số nguyên (phút).', None

    ghi_chu = (du_lieu_phieu.get('ghi_chu_chuyen_mon') or '').strip() or None
    phan_hoi = (du_lieu_phieu.get('phan_hoi_khach_hang') or '').strip() or None

    try:
        lh = db.session.get(LichHen, int(ma_lich_raw))
        if not lh or lh.ma_ky_thuat_vien != int(ma_ktv):
            return False, 'Lịch hẹn không tồn tại hoặc không thuộc phân công của bạn.', None
        if lh.trang_thai != 'Đã xác nhận' or lh.phieu_dich_vu is not None:
            return False, 'Lịch hẹn này đã được lập phiếu dịch vụ hoặc chưa ở trạng thái "Đã xác nhận".', None

        qd = lay_quy_dinh_hien_hanh()
        phieu = PhieuDichVu(
            ma_lich_hen=lh.ma_lich_hen,
            thoi_luong_thuc_te=thoi_luong,
            don_gia=lh.dich_vu.don_gia,
            ghi_chu_chuyen_mon=ghi_chu,
            phan_hoi_khach_hang=phan_hoi,
            trang_thai_thanh_toan='Chưa thanh toán',
        )
        if not phieu.kiem_tra_thoi_luong(qd.thoi_luong_toi_thieu, qd.thoi_luong_toi_da):
            return (
                False,
                f'Thời lượng thực tế phải nằm trong khoảng quy định '
                f'{qd.thoi_luong_toi_thieu} đến {qd.thoi_luong_toi_da} phút.',
                None,
            )

        db.session.add(phieu)
        lh.cap_nhat_trang_thai('Hoàn thành')
        db.session.commit()
        return (
            True,
            f'Đã lưu phiếu dịch vụ PDV-{phieu.ma_phieu:03d} ("Chưa thanh toán") '
            f'và chuyển #LH-{lh.ma_lich_hen} sang "Hoàn thành".',
            phieu,
        )
    except SQLAlchemyError:
        db.session.rollback()
        return False, 'Lỗi kết nối cơ sở dữ liệu, đã hủy thao tác lưu phiếu dịch vụ.', None

def lay_danh_sach_chua_thanh_toan():
    return (
        PhieuDichVu.query.filter_by(trang_thai_thanh_toan='Chưa thanh toán')
        .order_by(PhieuDichVu.ma_phieu.asc())
        .all()
    )


def lay_thong_tin_phieu(ma_phieu):
    return db.session.get(PhieuDichVu, int(ma_phieu))


def lay_hoa_don_theo_ma(ma_hoa_don):
    return db.session.get(HoaDon, int(ma_hoa_don))


def kiem_tra_va_tinh_tien(ma_phieu, phan_tram_giam_raw):
    phieu = lay_thong_tin_phieu(ma_phieu) if ma_phieu else None
    if not phieu:
        return False, 'Không tìm thấy phiếu dịch vụ để tính tiền.', None

    qd = lay_quy_dinh_hien_hanh()
    try:
        phan_tram_giam = float(0 if phan_tram_giam_raw in (None, '') else phan_tram_giam_raw)
    except (TypeError, ValueError):
        return False, f'Mức giảm giá phải là số hợp lệ từ 0% đến {float(qd.giam_gia_toi_da):.0f}%.', None

    hd = HoaDon(
        gia_dich_vu=phieu.don_gia,
        phan_tram_giam=Decimal(str(phan_tram_giam)),
        phan_tram_vat=qd.muc_vat,
    )
    if not hd.kiem_tra_giam_gia_toi_da(qd.giam_gia_toi_da):
        return (
            False,
            f'Mức giảm giá {phan_tram_giam:g}% vượt quá quy định cho phép '
            f'(0% – {float(qd.giam_gia_toi_da):g}%).',
            None,
        )

    tong = hd.tinh_tong_tien()
    return True, 'Mức giảm giá hợp lệ.', {
        'gia_dich_vu': float(phieu.don_gia),
        'phan_tram_giam': phan_tram_giam,
        'phan_tram_vat': float(qd.muc_vat),
        'tien_giam_gia': float(hd.tien_giam_gia),
        'tien_vat': float(hd.tien_vat),
        'tong_tien': tong,
    }


def _validate_xuat_hoa_don(du_lieu_hd):
    ma_raw = (du_lieu_hd.get('ma_phieu') or '').strip()
    phieu = lay_thong_tin_phieu(int(ma_raw)) if ma_raw.isdigit() else None
    if not phieu:
        return False, 'Vui lòng chọn một phiếu dịch vụ chưa thanh toán.', None, None
    if phieu.trang_thai_thanh_toan == 'Đã thanh toán' or phieu.hoa_don is not None:
        return False, 'Phiếu dịch vụ này đã được xuất hóa đơn trước đó.', None, None
    if du_lieu_hd.get('xac_nhan_thu_tien') not in ('on', 'true', 'True', '1', True):
        return False, 'Vui lòng tích xác nhận đã thu đủ tiền của khách hàng trước khi xuất hóa đơn.', None, None

    hinh_thuc = (du_lieu_hd.get('hinh_thuc_thanh_toan') or 'Tiền mặt').strip()
    if hinh_thuc not in {'Tiền mặt', 'Chuyển khoản', 'Thẻ'}:
        return False, 'Hình thức thanh toán không hợp lệ.', None, None

    ok_tinh, msg_tinh, _ = kiem_tra_va_tinh_tien(phieu.ma_phieu, du_lieu_hd.get('phan_tram_giam', 0))
    if not ok_tinh:
        return False, msg_tinh, None, None
    return True, '', phieu, hinh_thuc


def xu_ly_xuat_hoa_don(du_lieu_hd, ma_thu_ngan):
    try:
        hop_le, msg, phieu, hinh_thuc = _validate_xuat_hoa_don(du_lieu_hd)
        if not hop_le:
            return False, msg, None

        qd = lay_quy_dinh_hien_hanh()
        hd = HoaDon(
            ma_phieu=phieu.ma_phieu,
            ma_thu_ngan=int(ma_thu_ngan),
            ngay_lap=datetime.now(),
            gia_dich_vu=phieu.don_gia,
            phan_tram_giam=Decimal(str(du_lieu_hd.get('phan_tram_giam') or 0)),
            phan_tram_vat=qd.muc_vat,
            hinh_thuc_thanh_toan=hinh_thuc,
        )
        hd.tinh_tong_tien()
        db.session.add(hd)
        phieu.danh_dau_da_thanh_toan()
        db.session.commit()
        return (
            True,
            f'Đã xuất hóa đơn #HD-{hd.ma_hoa_don:03d} và cập nhật phiếu PDV-{phieu.ma_phieu:03d} sang "Đã thanh toán".',
            hd,
        )
    except SQLAlchemyError:
        db.session.rollback()
        return False, 'Lỗi kết nối cơ sở dữ liệu, đã hủy giao dịch xuất hóa đơn.', None

if __name__ == '__main__':
 with app.app_context():
    print('So dich vu:', count_dich_vu())
    print('Dang nhap admin:', authorize('admin', '123456'))
    print('Dang nhap sai:', authorize('admin', 'sai'))