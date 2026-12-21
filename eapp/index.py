from datetime import date
import math
from flask import redirect, render_template, request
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


if __name__ == '__main__':
    app.run(debug=True)