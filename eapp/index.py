from datetime import date
import math
from flask import jsonify, redirect, render_template, request
from flask_login import current_user, login_user, logout_user
from eapp import app, dao, login, utils


@app.template_filter('vnd')
def vnd_filter(gia_tri):
    return utils.dinh_dang_tien(gia_tri)


@login.user_loader
def load_user(user_id):
    return dao.get_user_by_id(user_id)


def _render_trang_chu(thong_bao=None, thanh_cong=True):
    kw = request.args.get('kw')
    page = int(request.args.get('page', 1))
    tong = dao.count_dich_vu(kw=kw)
    page_size = app.config.get('PAGE_SIZE', 6)
    lich_cua_toi = []
    if current_user.is_authenticated and current_user.vai_tro.ten_vai_tro == 'KHACH_HANG':
        lich_cua_toi = dao.lay_lich_hen_cua_khach(current_user.ma_nguoi_dung)

    return render_template(
        'index.html',
        dich_vus=dao.load_dich_vu(kw=kw, page=page),
        tat_ca_dich_vu=dao.load_dich_vu(),
        pages=max(math.ceil(tong / page_size), 1),
        current_page=page,
        kw=kw,
        quy_dinh=dao.lay_quy_dinh_hien_hanh(),
        ngay_mac_dinh=date.today().strftime('%Y-%m-%d'),
        lich_cua_toi=lich_cua_toi,
        thong_bao=thong_bao,
        thanh_cong=thanh_cong,
    )


@app.route('/')
def index():
    return _render_trang_chu()


@app.route('/dat-lich-truc-tuyen', methods=['POST'])
@utils.role_required('KHACH_HANG')
def dat_lich_truc_tuyen_view():
    ok, msg, _ = dao.dat_lich_truc_tuyen(
        ma_khach_hang=current_user.ma_nguoi_dung,
        thong_tin_lich=request.form.to_dict(),
    )
    return _render_trang_chu(thong_bao=msg, thanh_cong=ok)


@app.route('/login')
def login_view():
    return render_template('login.html')


@app.route('/login', methods=['POST'])
def login_process():
    username = request.form.get('username', '')
    password = request.form.get('password', '')
    user = dao.authorize(username=username, password=password)
    if not user:
        return render_template('login.html', msg='Tên đăng nhập hoặc mật khẩu không đúng!')

    login_user(user=user)
    next_url = request.args.get('next')
    if next_url and next_url.startswith('/'):
        return redirect(next_url)
    return redirect(utils.dieu_huong_mac_dinh(user.vai_tro.ten_vai_tro))


@app.route('/logout')
def logout_view():
    logout_user()
    return redirect('/login')


@app.route('/register')
def register_view():
    return render_template('register.html')


@app.route('/register', methods=['POST'])
def register_process():
    ok, msg, _ = dao.dang_ky_khach_hang(request.form.to_dict())
    if ok:
        return redirect('/login')
    return render_template('register.html', msg=msg)


def _nap_du_lieu_lich_chon(ma_chon_raw):
    form_data = {'ngay_hen': date.today().strftime('%Y-%m-%d'), 'gio_bat_dau': '14:00'}
    lich_chon = dao.lay_lich_hen_theo_ma(int(ma_chon_raw)) if (ma_chon_raw or '').isdigit() else None
    if lich_chon:
        form_data = {
            'ma_lich_hen': str(lich_chon.ma_lich_hen),
            'ho_ten': lich_chon.khach_hang.ho_ten,
            'so_dien_thoai': lich_chon.khach_hang.so_dien_thoai,
            'email': lich_chon.khach_hang.email or '',
            'ma_dich_vu': lich_chon.ma_dich_vu,
            'ngay_hen': lich_chon.ngay_hen.strftime('%Y-%m-%d'),
            'gio_bat_dau': lich_chon.gio_bat_dau.strftime('%H:%M'),
            'ma_ky_thuat_vien': str(lich_chon.ma_ky_thuat_vien or ''),
        }
    return lich_chon, form_data


@app.route('/api/ktv-kha-dung')
@utils.role_required('LE_TAN', 'QUAN_TRI_VIEN')
def api_ktv_kha_dung():
    ngay = dao.phan_tich_ngay(request.args.get('ngay_hen', ''))
    ds = dao.lay_danh_sach_ktv_kha_dung(ngay_hen=ngay)
    return jsonify([
        {
            'ma_ktv': item['ktv'].ma_nguoi_dung,
            'ho_ten': item['ktv'].ho_ten,
            'so_khach': item['so_khach'],
            'gioi_han': item['gioi_han'],
            'con_slot': item['con_slot'],
        }
        for item in ds
    ])


@app.route('/le-tan/dat-lich', methods=['GET', 'POST'])
@utils.role_required('LE_TAN', 'QUAN_TRI_VIEN')
def le_tan_dat_lich():
    thong_bao, thanh_cong, lich_chon = None, True, None
    if request.method == 'POST':
        form_data = request.form.to_dict()
        thanh_cong, thong_bao, lh = dao.xu_ly_dat_lich(
            thong_tin_lich=form_data,
            ma_ktv=form_data.get('ma_ky_thuat_vien'),
            ma_le_tan=current_user.ma_nguoi_dung,
        )
        if thanh_cong and lh:
            lich_chon, form_data['ma_lich_hen'] = lh, str(lh.ma_lich_hen)
    else:
        lich_chon, form_data = _nap_du_lieu_lich_chon(request.args.get('ma_lich_hen', ''))

    ngay_loc = request.args.get('ngay_loc', '')
    trang_thai = request.args.get('trang_thai', 'Tất cả')
    ngay_dem = dao.phan_tich_ngay(form_data.get('ngay_hen', ''))
    return render_template(
        'dat_lich.html',
        ds_lich_hen=dao.tai_danh_sach_dat_lich(ngay_loc=ngay_loc, trang_thai=trang_thai),
        ds_dich_vu=dao.load_dich_vu(),
        ds_ktv=dao.lay_danh_sach_ktv_kha_dung(ngay_hen=ngay_dem),
        quy_dinh=dao.lay_quy_dinh_hien_hanh(),
        lich_chon=lich_chon,
        form_data=form_data,
        ngay_loc=ngay_loc,
        trang_thai=trang_thai,
        ngay_mac_dinh=date.today().strftime('%Y-%m-%d'),
        thong_bao=thong_bao,
        thanh_cong=thanh_cong,
    )

@app.route('/api/lich-hen/<int:ma_lich_hen>')
@utils.role_required('KY_THUAT_VIEN', 'LE_TAN', 'QUAN_TRI_VIEN')
def api_chi_tiet_lich_hen(ma_lich_hen):
    data = dao.lay_chi_tiet_lich_hen(ma_lich_hen)
    if not data:
        return jsonify({'error': 'Không tìm thấy lịch hẹn.'}), 404
    return jsonify(data)


@app.route('/ktv/phieu-dich-vu', methods=['GET', 'POST'])
@utils.role_required('KY_THUAT_VIEN', 'QUAN_TRI_VIEN')
def ktv_phieu_dich_vu():
    thong_bao = None
    thanh_cong = True
    phieu_moi = None
    form_data = {}

    if request.method == 'POST':
        form_data = request.form.to_dict()
        ok, thong_bao, phieu_moi = dao.xu_ly_lap_phieu(
            du_lieu_phieu=form_data,
            ma_ktv=current_user.ma_nguoi_dung,
        )
        thanh_cong = ok
        if ok:
            form_data = {}

    ds_lich = dao.tai_danh_sach_lich_phan_cong(current_user.ma_nguoi_dung)
    chi_tiet = None
    if ds_lich:
        ma_chon = form_data.get('ma_lich_hen')
        if ma_chon and str(ma_chon).isdigit():
            chi_tiet = dao.lay_chi_tiet_lich_hen(int(ma_chon))
        else:
            chi_tiet = dao.lay_chi_tiet_lich_hen(ds_lich[0].ma_lich_hen)

    return render_template(
        'phieu_dich_vu.html',
        quy_dinh=dao.lay_quy_dinh_hien_hanh(),
        ds_lich_phan_cong=ds_lich,
        chi_tiet=chi_tiet,
        ds_phieu=dao.tai_danh_sach_phieu_da_lap(current_user.ma_nguoi_dung),
        phieu_moi=phieu_moi,
        form_data=form_data,
        thong_bao=thong_bao,
        thanh_cong=thanh_cong,
    )

if __name__ == '__main__':
    app.run(debug=True)