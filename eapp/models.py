from datetime import date, datetime, time, timedelta
from decimal import Decimal
import hashlib
from flask_login import UserMixin
from sqlalchemy import (
    CheckConstraint, Column, Date, DateTime, ForeignKey,
    Index, Integer, Numeric, String, Text, Time
)
from sqlalchemy.orm import relationship
from eapp import app, db


def bam_mat_khau(mat_khau):
    return str(hashlib.md5(mat_khau.strip().encode('utf-8')).hexdigest())

class VaiTro(db.Model):
    __tablename__ ='vai_tro'

    ma_vai_tro = Column(Integer, primary_key=True, autoincrement=True)
    ten_vai_tro = Column(String(50), nullable=False, unique=True)
    mo_ta = Column(String(255),nullable=True)

    nguoi_dung = relationship('NguoiDung', backref='vai_tro', lazy=True)

    def __str__(self):
        return self.ten_vai_tro

class NguoiDung(db.Model, UserMixin):
    __tablename__ = 'nguoi_dung'
    __table_args__ = (
        CheckConstraint(
            '(ten_dang_nhap IS NULL AND mat_khau IS NULL) OR '
            '(ten_dang_nhap IS NOT NULL AND mat_khau IS NOT NULL)',
            name='chk_nguoi_dung_tai_khoan',
        ),
    )

    ma_nguoi_dung = Column(Integer, primary_key=True, autoincrement=True)
    ho_ten = Column(String(100), nullable=False)
    so_dien_thoai = Column(String(15), nullable=False)
    email = Column(String(120), nullable=True)
    ten_dang_nhap = Column(String(50), nullable=True, unique=True)
    mat_khau = Column(String(255), nullable=True)
    ma_vai_tro = Column(Integer, ForeignKey('vai_tro.ma_vai_tro'), nullable=False)

    def get_id(self):
        return str(self.ma_nguoi_dung)

    def kiem_tra_mat_khau(self, mat_khau):
        if not self.mat_khau or not mat_khau:
            return False
        return self.mat_khau == bam_mat_khau(mat_khau)

    def __str__(self):
        return self.ho_ten

class KhachHang(NguoiDung):
    __tablename__ = 'khach_hang'

    ma_nguoi_dung = Column(Integer, ForeignKey('nguoi_dung.ma_nguoi_dung'), primary_key=True)
    ngay_dang_ky = Column(Date, nullable=False, default=date.today)
    ghi_chu = Column(Text, nullable=True)
    lich_hens = relationship('LichHen', backref='khach_hang', lazy=True)

    def cap_nhat_thong_tin(self, ho_ten=None, so_dien_thoai=None, email=None, ghi_chu=None):
        if ho_ten:
            self.ho_ten = ho_ten.strip()
        if so_dien_thoai:
            self.so_dien_thoai = so_dien_thoai.strip()
        if email is not None:
            self.email = email.strip() or None
        if ghi_chu is not None:
            self.ghi_chu = ghi_chu.strip() or None

class NhanVien(NguoiDung):
    __tablename__ = 'nhan_vien'

    ma_nguoi_dung = Column(Integer, ForeignKey('nguoi_dung.ma_nguoi_dung'), primary_key=True)
    ngay_vao_lam = Column(Date, nullable=False, default=date.today)
    trang_thai_lam_viec = Column(String(30), nullable=False, default='Đang làm việc')
    quy_dinhs = relationship('QuyDinh', backref='quan_tri_vien', lazy=True)
    hoa_dons = relationship('HoaDon', backref='thu_ngan', lazy=True)

    def dem_so_khach_trong_ngay(self, ngay, bo_qua_id=None):
        query = LichHen.query.filter(
            LichHen.ma_ky_thuat_vien == self.ma_nguoi_dung,
            LichHen.ngay_hen == ngay,
            LichHen.trang_thai.in_(['Đã xác nhận', 'Hoàn thành']),
        )
        if bo_qua_id is not None:
            query = query.filter(LichHen.ma_lich_hen != int(bo_qua_id))
        return query.count()

    def kiem_tra_gioi_han_ngay(self, ngay, gioi_han, bo_qua_id=None):
        return self.dem_so_khach_trong_ngay(ngay, bo_qua_id=bo_qua_id) < int(gioi_han)



class QuyDinh(db.Model):
    __tablename__ = 'quy_dinh'
    __table_args__ = (
        CheckConstraint('muc_vat >= 0 AND muc_vat <= 100', name='chk_quy_dinh_vat'),
        CheckConstraint('gioi_han_khach_ngay > 0', name='chk_quy_dinh_gioi_han'),
        CheckConstraint('giam_gia_toi_da >= 0 AND giam_gia_toi_da <= 100', name='chk_quy_dinh_giam_gia'),
        CheckConstraint(
            'thoi_luong_toi_thieu > 0 AND thoi_luong_toi_da >= thoi_luong_toi_thieu',
            name='chk_quy_dinh_thoi_luong',
        ),
    )

    ma_quy_dinh = Column(Integer, primary_key=True, autoincrement=True)
    muc_vat = Column(Numeric(5, 2), nullable=False, default=Decimal('10.00'))
    gioi_han_khach_ngay = Column(Integer, nullable=False, default=5)
    giam_gia_toi_da = Column(Numeric(5, 2), nullable=False, default=Decimal('20.00'))
    thoi_luong_toi_thieu = Column(Integer, nullable=False, default=15)
    thoi_luong_toi_da = Column(Integer, nullable=False, default=120)
    chinh_sach_giam = Column(Text, nullable=True)
    ngay_cap_nhat = Column(DateTime, nullable=False, default=datetime.now)
    ma_quan_tri_vien = Column(Integer, ForeignKey('nhan_vien.ma_nguoi_dung'), nullable=True)

    def cap_nhat_quy_dinh(self, du_lieu, ma_quan_tri_vien=None):
        self.muc_vat = Decimal(str(du_lieu.get('muc_vat', self.muc_vat)))
        self.gioi_han_khach_ngay = int(du_lieu.get('gioi_han_khach_ngay', self.gioi_han_khach_ngay))
        self.giam_gia_toi_da = Decimal(str(du_lieu.get('giam_gia_toi_da', self.giam_gia_toi_da)))
        self.thoi_luong_toi_thieu = int(du_lieu.get('thoi_luong_toi_thieu', self.thoi_luong_toi_thieu))
        self.thoi_luong_toi_da = int(du_lieu.get('thoi_luong_toi_da', self.thoi_luong_toi_da))
        if 'chinh_sach_giam' in du_lieu:
            self.chinh_sach_giam = (du_lieu.get('chinh_sach_giam') or '').strip() or None
        self.ngay_cap_nhat = datetime.now()
        if ma_quan_tri_vien is not None:
            self.ma_quan_tri_vien = ma_quan_tri_vien



class DichVu(db.Model):
    __tablename__ = 'dich_vu'
    __table_args__ = (
        CheckConstraint('thoi_luong_mac_dinh BETWEEN 15 AND 120', name='chk_dich_vu_thoi_luong'),
        CheckConstraint('don_gia > 0', name='chk_dich_vu_don_gia'),
    )

    ma_dich_vu = Column(String(20), primary_key=True)
    ten_dich_vu = Column(String(150), nullable=False)
    thoi_luong_mac_dinh = Column(Integer, nullable=False)
    don_gia = Column(Numeric(12, 2), nullable=False)
    mo_ta = Column(Text, nullable=True)
    hinh_anh = Column(String(255), nullable=True)

    lich_hens = relationship('LichHen', backref='dich_vu', lazy=True)

    def cap_nhat_gia(self, gia_moi):
        gia = Decimal(str(gia_moi))
        if gia <= 0:
            raise ValueError('Đơn giá dịch vụ phải lớn hơn 0.')
        self.don_gia = gia

    def __str__(self):
        return f'{self.ma_dich_vu} - {self.ten_dich_vu}'

class LichHen(db.Model):
    __tablename__ = 'lich_hen'
    __table_args__ = (
        CheckConstraint("kenh_dat IN ('Trực tuyến', 'Tại quầy')", name='chk_lich_hen_kenh'),
        CheckConstraint(
            "trang_thai IN ('Chờ xác nhận', 'Đã xác nhận', 'Hoàn thành', 'Đã hủy')",
            name='chk_lich_hen_trang_thai',
        ),
        CheckConstraint('gio_ket_thuc > gio_bat_dau', name='chk_lich_hen_gio'),
        Index('idx_lich_hen_ktv_ngay', 'ma_ky_thuat_vien', 'ngay_hen'),
        Index('idx_lich_hen_kh_ngay', 'ma_khach_hang', 'ngay_hen'),
    )

    ma_lich_hen = Column(Integer, primary_key=True, autoincrement=True)
    ma_khach_hang = Column(Integer, ForeignKey('khach_hang.ma_nguoi_dung'), nullable=False)
    ma_dich_vu = Column(String(20), ForeignKey('dich_vu.ma_dich_vu'), nullable=False)
    ma_le_tan = Column(Integer, ForeignKey('nhan_vien.ma_nguoi_dung'), nullable=True)
    ma_ky_thuat_vien = Column(Integer, ForeignKey('nhan_vien.ma_nguoi_dung'), nullable=True)
    ngay_hen = Column(Date, nullable=False)
    gio_bat_dau = Column(Time, nullable=False)
    gio_ket_thuc = Column(Time, nullable=False)
    kenh_dat = Column(String(20), nullable=False)
    trang_thai = Column(String(30), nullable=False, default='Chờ xác nhận')
    ngay_tao = Column(DateTime, nullable=False, default=datetime.now)

    le_tan = relationship('NhanVien', foreign_keys=[ma_le_tan], lazy=True)
    ky_thuat_vien = relationship('NhanVien', foreign_keys=[ma_ky_thuat_vien], lazy=True)
    phieu_dich_vu = relationship('PhieuDichVu', backref='lich_hen', uselist=False, lazy=True)

    def tinh_gio_ket_thuc(self, thoi_luong):
        moc_bat_dau = datetime.combine(self.ngay_hen or date.today(), self.gio_bat_dau)
        moc_ket_thuc = moc_bat_dau + timedelta(minutes=int(thoi_luong))
        self.gio_ket_thuc = moc_ket_thuc.time()
        return self.gio_ket_thuc

    def kiem_tra_trung_gio(self, lich_khac):
        if not lich_khac or self.ngay_hen != lich_khac.ngay_hen:
            return False
        if lich_khac.trang_thai == 'Đã hủy':
            return False
        return self.gio_bat_dau < lich_khac.gio_ket_thuc and self.gio_ket_thuc > lich_khac.gio_bat_dau

    def cap_nhat_trang_thai(self, trang_thai_moi):
        ds_hop_le = {'Chờ xác nhận', 'Đã xác nhận', 'Hoàn thành', 'Đã hủy'}
        if trang_thai_moi not in ds_hop_le:
            raise ValueError('Trạng thái lịch hẹn không hợp lệ.')
        self.trang_thai = trang_thai_moi


class PhieuDichVu(db.Model):
    __tablename__ = 'phieu_dich_vu'
    __table_args__ = (
        CheckConstraint('thoi_luong_thuc_te BETWEEN 15 AND 120', name='chk_phieu_thoi_luong'),
        CheckConstraint('don_gia > 0', name='chk_phieu_don_gia'),
        CheckConstraint(
            "trang_thai_thanh_toan IN ('Chưa thanh toán', 'Đã thanh toán')",
            name='chk_phieu_trang_thai',
        ),
    )

    ma_phieu = Column(Integer, primary_key=True, autoincrement=True)
    ma_lich_hen = Column(Integer, ForeignKey('lich_hen.ma_lich_hen'), nullable=False, unique=True)
    thoi_luong_thuc_te = Column(Integer, nullable=False)
    don_gia = Column(Numeric(12, 2), nullable=False)
    ghi_chu_chuyen_mon = Column(Text, nullable=True)
    phan_hoi_khach_hang = Column(Text, nullable=True)
    trang_thai_thanh_toan = Column(String(30), nullable=False, default='Chưa thanh toán')
    thoi_gian_lap = Column(DateTime, nullable=False, default=datetime.now)

    hoa_don = relationship('HoaDon', backref='phieu_dich_vu', uselist=False, lazy=True)

    def kiem_tra_thoi_luong(self, min_phut=15, max_phut=120):
        if self.thoi_luong_thuc_te is None:
            return False
        return int(min_phut) <= int(self.thoi_luong_thuc_te) <= int(max_phut)

    def danh_dau_da_thanh_toan(self):
        self.trang_thai_thanh_toan = 'Đã thanh toán'


class HoaDon(db.Model):
    __tablename__ = 'hoa_don'
    __table_args__ = (
        CheckConstraint('gia_dich_vu > 0', name='chk_hoa_don_gia'),
        CheckConstraint('phan_tram_giam >= 0 AND phan_tram_giam <= 100', name='chk_hoa_don_phan_tram_giam'),
        CheckConstraint('phan_tram_vat >= 0 AND phan_tram_vat <= 100', name='chk_hoa_don_phan_tram_vat'),
        CheckConstraint('tien_giam_gia >= 0 AND tien_vat >= 0 AND tong_tien >= 0', name='chk_hoa_don_tien'),
        CheckConstraint(
            "hinh_thuc_thanh_toan IN ('Tiền mặt', 'Chuyển khoản', 'Thẻ')",
            name='chk_hoa_don_hinh_thuc',
        ),
        Index('idx_hoa_don_ngay_lap', 'ngay_lap'),
    )

    ma_hoa_don = Column(Integer, primary_key=True, autoincrement=True)
    ma_phieu = Column(Integer, ForeignKey('phieu_dich_vu.ma_phieu'), nullable=False, unique=True)
    ma_thu_ngan = Column(Integer, ForeignKey('nhan_vien.ma_nguoi_dung'), nullable=False)
    ngay_lap = Column(DateTime, nullable=False, default=datetime.now)
    gia_dich_vu = Column(Numeric(12, 2), nullable=False)
    phan_tram_giam = Column(Numeric(5, 2), nullable=False, default=Decimal('0.00'))
    phan_tram_vat = Column(Numeric(5, 2), nullable=False, default=Decimal('10.00'))
    tien_giam_gia = Column(Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    tien_vat = Column(Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    tong_tien = Column(Numeric(12, 2), nullable=False, default=Decimal('0.00'))
    hinh_thuc_thanh_toan = Column(String(30), nullable=False, default='Tiền mặt')

    def kiem_tra_giam_gia_toi_da(self, giam_gia_toi_da):
        if self.phan_tram_giam is None:
            return False
        return 0 <= float(self.phan_tram_giam) <= float(giam_gia_toi_da)

    def tinh_tien_giam_gia(self):
        gia = Decimal(str(self.gia_dich_vu))
        giam = Decimal(str(self.phan_tram_giam or 0))
        self.tien_giam_gia = (gia * giam / Decimal('100')).quantize(Decimal('1'))
        return float(self.tien_giam_gia)

    def tinh_tien_vat(self):
        gia_sau_giam = Decimal(str(self.gia_dich_vu)) - Decimal(str(self.tien_giam_gia or 0))
        vat = Decimal(str(self.phan_tram_vat or 0))
        self.tien_vat = (gia_sau_giam * vat / Decimal('100')).quantize(Decimal('1'))
        return float(self.tien_vat)

    def tinh_tong_tien(self):
        self.tinh_tien_giam_gia()
        self.tinh_tien_vat()
        self.tong_tien = Decimal(str(self.gia_dich_vu)) - Decimal(str(self.tien_giam_gia)) + Decimal(str(self.tien_vat))
        return float(self.tong_tien)

if __name__ == '__main__':
    with app.app_context():
        db.drop_all()
        db.create_all()

        # 1. Nạp 5 vai trò
        vt_kh = VaiTro(ten_vai_tro='KHACH_HANG', mo_ta='Khách hàng đặt lịch và sử dụng dịch vụ Spa')
        vt_lt = VaiTro(ten_vai_tro='LE_TAN', mo_ta='Lễ tân tiếp nhận đặt lịch và phân công KTV')
        vt_ktv = VaiTro(ten_vai_tro='KY_THUAT_VIEN', mo_ta='Kỹ thuật viên thực hiện liệu trình và lập phiếu')
        vt_tn = VaiTro(ten_vai_tro='THU_NGAN', mo_ta='Thu ngân lập hóa đơn và thanh toán')
        vt_qtv = VaiTro(ten_vai_tro='QUAN_TRI_VIEN', mo_ta='Quản trị viên xem thống kê và quản lý quy định')
        db.session.add_all([vt_kh, vt_lt, vt_ktv, vt_tn, vt_qtv])
        db.session.commit()

        # 2. Nạp 5 nhân viên và 4 khách hàng mẫu (mật khẩu chung: 123456)
        mk = bam_mat_khau('123456')

        admin_nv = NhanVien(
            ho_ten='Phạm Minh Quân', so_dien_thoai='0901000001', email='quan.admin@spa.local',
            ten_dang_nhap='admin', mat_khau=mk, ma_vai_tro=vt_qtv.ma_vai_tro,
            ngay_vao_lam=date(2024, 1, 10)
        )
        le_tan = NhanVien(
            ho_ten='Lê Ngọc Mai', so_dien_thoai='0901000002', email='mai.letan@spa.local',
            ten_dang_nhap='letan1', mat_khau=mk, ma_vai_tro=vt_lt.ma_vai_tro,
            ngay_vao_lam=date(2024, 3, 15)
        )
        ktv1 = NhanVien(
            ho_ten='Nguyễn Hồng', so_dien_thoai='0901000003', email='hong.ktv@spa.local',
            ten_dang_nhap='ktv1', mat_khau=mk, ma_vai_tro=vt_ktv.ma_vai_tro,
            ngay_vao_lam=date(2024, 5, 1)
        )
        ktv2 = NhanVien(
            ho_ten='Trần Thảo Vy', so_dien_thoai='0901000005', email='vy.ktv@spa.local',
            ten_dang_nhap='ktv2', mat_khau=mk, ma_vai_tro=vt_ktv.ma_vai_tro,
            ngay_vao_lam=date(2024, 7, 12)
        )
        thu_ngan = NhanVien(
            ho_ten='Trần Bảo Châu', so_dien_thoai='0901000004', email='chau.thungan@spa.local',
            ten_dang_nhap='thungan1', mat_khau=mk, ma_vai_tro=vt_tn.ma_vai_tro,
            ngay_vao_lam=date(2024, 6, 20)
        )

        kh1 = KhachHang(
            ho_ten='Trần Thu Hằng', so_dien_thoai='0909123456', email='thuhang@gmail.com',
            ten_dang_nhap='thuhang', mat_khau=mk, ma_vai_tro=vt_kh.ma_vai_tro,
            ghi_chu='Ưu tiên da nhạy cảm'
        )
        kh2 = KhachHang(
            ho_ten='Nguyễn Minh Thư', so_dien_thoai='0909222333', email='minhthu@gmail.com',
            ten_dang_nhap='minhthu', mat_khau=mk, ma_vai_tro=vt_kh.ma_vai_tro,
            ghi_chu='Khách đặt trực tuyến'
        )
        kh3 = KhachHang(
            ho_ten='Võ Thị Lan', so_dien_thoai='0909888777', email=None,
            ten_dang_nhap=None, mat_khau=None, ma_vai_tro=vt_kh.ma_vai_tro,
            ghi_chu='Khách vãng lai đặt tại quầy'
        )
        kh4 = KhachHang(
            ho_ten='Lê Thanh Tâm', so_dien_thoai='0909555666', email=None,
            ten_dang_nhap=None, mat_khau=None, ma_vai_tro=vt_kh.ma_vai_tro,
            ghi_chu='Khách vãng lai đặt tại quầy'
        )
        db.session.add_all([admin_nv, le_tan, ktv1, ktv2, thu_ngan, kh1, kh2, kh3, kh4])
        db.session.commit()

        # 3. Nạp quy định hiện hành và 6 dịch vụ
        qd = QuyDinh(
            muc_vat=Decimal('10.00'), gioi_han_khach_ngay=5, giam_gia_toi_da=Decimal('20.00'),
            thoi_luong_toi_thieu=15, thoi_luong_toi_da=120, ma_quan_tri_vien=admin_nv.ma_nguoi_dung,
            chinh_sach_giam='Giảm tối đa 20%/dịch vụ theo chương trình ưu đãi do quản trị viên phê duyệt'
        )
        db.session.add(qd)

        dich_vus = [
            {'ma_dich_vu': 'DV01', 'ten_dich_vu': 'Massage mặt', 'thoi_luong_mac_dinh': 45, 'don_gia': 300000,
             'mo_ta': 'Massage thư giãn kết hợp dưỡng ẩm phục hồi da mặt chuyên sâu'},
            {'ma_dich_vu': 'DV02', 'ten_dich_vu': 'Massage Body', 'thoi_luong_mac_dinh': 60, 'don_gia': 450000,
             'mo_ta': 'Liệu trình massage toàn thân tinh dầu thảo mộc giải tỏa căng thẳng'},
            {'ma_dich_vu': 'DV03', 'ten_dich_vu': 'Chăm sóc da chuyên sâu', 'thoi_luong_mac_dinh': 75, 'don_gia': 550000,
             'mo_ta': 'Làm sạch sâu, cấp ẩm điện di và đắp mặt nạ sinh học tái tạo da'},
            {'ma_dich_vu': 'DV04', 'ten_dich_vu': 'Gội đầu dưỡng sinh', 'thoi_luong_mac_dinh': 45, 'don_gia': 250000,
             'mo_ta': 'Gội đầu thảo dược kết hợp bấm huyệt vùng đầu cổ vai gáy'},
            {'ma_dich_vu': 'DV05', 'ten_dich_vu': 'Tẩy tế bào chết toàn thân', 'thoi_luong_mac_dinh': 50, 'don_gia': 380000,
             'mo_ta': 'Tẩy tế bào chết muối khoáng thiên nhiên giúp sáng mịn làn da'},
            {'ma_dich_vu': 'DV06', 'ten_dich_vu': 'Trị liệu cổ vai gáy', 'thoi_luong_mac_dinh': 60, 'don_gia': 420000,
             'mo_ta': 'Chườm đá nóng thảo mộc và ấn huyệt chuyên sâu vùng cổ vai gáy'},
        ]
        for dv in dich_vus:
            db.session.add(DichVu(**dv))
        db.session.commit()

        # 4. Nạp lịch hẹn, phiếu dịch vụ và hóa đơn mẫu để kiểm thử đầy đủ 4 luồng nghiệp vụ
        hom_nay = date.today()
        hom_qua = date.today() - timedelta(days=1)

        lh1 = LichHen(ma_khach_hang=kh1.ma_nguoi_dung, ma_dich_vu='DV01', ma_le_tan=le_tan.ma_nguoi_dung,
                      ma_ky_thuat_vien=ktv1.ma_nguoi_dung, ngay_hen=hom_qua, gio_bat_dau=time(9, 0),
                      gio_ket_thuc=time(9, 45), kenh_dat='Trực tuyến', trang_thai='Hoàn thành')
        lh2 = LichHen(ma_khach_hang=kh1.ma_nguoi_dung, ma_dich_vu='DV02', ma_le_tan=None,
                      ma_ky_thuat_vien=None, ngay_hen=hom_nay, gio_bat_dau=time(14, 0),
                      gio_ket_thuc=time(15, 0), kenh_dat='Trực tuyến', trang_thai='Chờ xác nhận')
        lh3 = LichHen(ma_khach_hang=kh2.ma_nguoi_dung, ma_dich_vu='DV01', ma_le_tan=le_tan.ma_nguoi_dung,
                      ma_ky_thuat_vien=ktv1.ma_nguoi_dung, ngay_hen=hom_nay, gio_bat_dau=time(9, 0),
                      gio_ket_thuc=time(9, 45), kenh_dat='Trực tuyến', trang_thai='Đã xác nhận')
        lh4 = LichHen(ma_khach_hang=kh3.ma_nguoi_dung, ma_dich_vu='DV03', ma_le_tan=le_tan.ma_nguoi_dung,
                      ma_ky_thuat_vien=ktv1.ma_nguoi_dung, ngay_hen=hom_nay, gio_bat_dau=time(15, 30),
                      gio_ket_thuc=time(16, 45), kenh_dat='Tại quầy', trang_thai='Đã xác nhận')
        lh5 = LichHen(ma_khach_hang=kh4.ma_nguoi_dung, ma_dich_vu='DV01', ma_le_tan=le_tan.ma_nguoi_dung,
                      ma_ky_thuat_vien=ktv2.ma_nguoi_dung, ngay_hen=hom_qua, gio_bat_dau=time(10, 0),
                      gio_ket_thuc=time(10, 45), kenh_dat='Tại quầy', trang_thai='Hoàn thành')
        lh6 = LichHen(ma_khach_hang=kh2.ma_nguoi_dung, ma_dich_vu='DV02', ma_le_tan=le_tan.ma_nguoi_dung,
                      ma_ky_thuat_vien=ktv1.ma_nguoi_dung, ngay_hen=hom_qua, gio_bat_dau=time(13, 30),
                      gio_ket_thuc=time(14, 30), kenh_dat='Trực tuyến', trang_thai='Hoàn thành')
        lh7 = LichHen(ma_khach_hang=kh3.ma_nguoi_dung, ma_dich_vu='DV03', ma_le_tan=le_tan.ma_nguoi_dung,
                      ma_ky_thuat_vien=ktv2.ma_nguoi_dung, ngay_hen=hom_qua, gio_bat_dau=time(15, 0),
                      gio_ket_thuc=time(16, 15), kenh_dat='Tại quầy', trang_thai='Hoàn thành')
        db.session.add_all([lh1, lh2, lh3, lh4, lh5, lh6, lh7])
        db.session.commit()

        p1 = PhieuDichVu(ma_lich_hen=lh1.ma_lich_hen, thoi_luong_thuc_te=45, don_gia=Decimal('300000'),
                         ghi_chu_chuyen_mon='Da nhạy cảm', phan_hoi_khach_hang='Khách hài lòng với liệu trình',
                         trang_thai_thanh_toan='Chưa thanh toán')
        p2 = PhieuDichVu(ma_lich_hen=lh5.ma_lich_hen, thoi_luong_thuc_te=45, don_gia=Decimal('300000'),
                         trang_thai_thanh_toan='Đã thanh toán')
        p3 = PhieuDichVu(ma_lich_hen=lh6.ma_lich_hen, thoi_luong_thuc_te=60, don_gia=Decimal('450000'),
                         ghi_chu_chuyen_mon='Thư giãn cơ vai', phan_hoi_khach_hang='Rất thoải mái',
                         trang_thai_thanh_toan='Đã thanh toán')
        p4 = PhieuDichVu(ma_lich_hen=lh7.ma_lich_hen, thoi_luong_thuc_te=75, don_gia=Decimal('550000'),
                         ghi_chu_chuyen_mon='Cấp ẩm chuyên sâu', phan_hoi_khach_hang='Da sáng mịn hơn',
                         trang_thai_thanh_toan='Đã thanh toán')
        db.session.add_all([p1, p2, p3, p4])
        db.session.commit()

        hd1 = HoaDon(ma_phieu=p2.ma_phieu, ma_thu_ngan=thu_ngan.ma_nguoi_dung, gia_dich_vu=Decimal('300000'),
                     phan_tram_giam=Decimal('0'), phan_tram_vat=Decimal('10'), hinh_thuc_thanh_toan='Tiền mặt')
        hd2 = HoaDon(ma_phieu=p3.ma_phieu, ma_thu_ngan=thu_ngan.ma_nguoi_dung, gia_dich_vu=Decimal('450000'),
                     phan_tram_giam=Decimal('10'), phan_tram_vat=Decimal('10'), hinh_thuc_thanh_toan='Chuyển khoản')
        hd3 = HoaDon(ma_phieu=p4.ma_phieu, ma_thu_ngan=thu_ngan.ma_nguoi_dung, gia_dich_vu=Decimal('550000'),
                     phan_tram_giam=Decimal('0'), phan_tram_vat=Decimal('10'), hinh_thuc_thanh_toan='Thẻ')
        for hd in [hd1, hd2, hd3]:
            hd.tinh_tong_tien()
            db.session.add(hd)
        db.session.commit()

        print('Khoi tao CSDL va du lieu mau spadb thanh cong!')