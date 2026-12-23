function tinhGioKetThucUI() {
  const selDichVu = document.getElementById('cbDichVu');
  const txtBatDau = document.getElementById('txtGioBatDau');
  const txtKetThuc = document.getElementById('txtGioKetThuc');
  if (!selDichVu || !txtBatDau || !txtKetThuc || !txtBatDau.value) {
    return;
  }

  const opt = selDichVu.options[selDichVu.selectedIndex];
  const phut = parseInt(opt?.getAttribute('data-duration') || '0', 10);
  if (!phut) return;

  const [gioStr, phutStr] = txtBatDau.value.split(':');
  const tongPhut = parseInt(gioStr, 10) * 60 + parseInt(phutStr, 10) + phut;
  const gioMoi = String(Math.floor(tongPhut / 60) % 24).padStart(2, '0');
  const phutMoi = String(tongPhut % 60).padStart(2, '0');
  txtKetThuc.value = `${gioMoi}:${phutMoi}`;
}

function chonDichVuDatOnline(maDichVu) {
  const cb = document.getElementById('cbDichVu');
  if (cb) {
    cb.value = maDichVu;
    tinhGioKetThucUI();
  }
  const khuDatLich = document.getElementById('khuDatLichTrucTuyen');
  if (khuDatLich) {
    khuDatLich.scrollIntoView({ behavior: 'smooth' });
  }
}

function chonCheDoDatLich(cheDo) {
  const maLichInput = document.getElementById('txtMaLichHen');
  if (cheDo === 'tai_quay' && maLichInput) {
    maLichInput.value = '';
    const txtHoTen = document.getElementById('txtHoTen');
    const txtSDT = document.getElementById('txtSoDienThoai');
    const txtEmail = document.getElementById('txtEmail');
    if (txtHoTen) txtHoTen.value = '';
    if (txtSDT) txtSDT.value = '';
    if (txtEmail) txtEmail.value = '';
  }
}

function capNhatKtvTheoNgay() {
  const txtNgay = document.getElementById('txtNgayHen');
  const cbKTV = document.getElementById('cbKTV');
  if (!txtNgay || !cbKTV || !txtNgay.value) return;

  const dangChon = cbKTV.value;
  fetch(`/api/ktv-kha-dung?ngay_hen=${encodeURIComponent(txtNgay.value)}`)
    .then(res => res.json())
    .then(ds => {
      if (!Array.isArray(ds)) return;
      cbKTV.innerHTML = '';
      ds.forEach(item => {
        const opt = document.createElement('option');
        opt.value = String(item.ma_ktv);
        const trangThai = item.con_slot ? 'Khả dụng' : `Đã đủ ${item.gioi_han} khách`;
        opt.textContent = `${item.ho_ten} (${item.so_khach}/${item.gioi_han} khách - ${trangThai})`;
        if (String(item.ma_ktv) === String(dangChon)) {
          opt.selected = true;
        }
        cbKTV.appendChild(opt);
      });
    });
}

function nhapLaiFormDatLich() {
  const form = document.getElementById('frmDatLichLeTan');
  if (!form) return;
  form.reset();
  const rdoTaiQuay = document.getElementById('rdoTaiQuay');
  if (rdoTaiQuay) rdoTaiQuay.checked = true;
  chonCheDoDatLich('tai_quay');
  tinhGioKetThucUI();
}

function cbLichHenChange(maLichHen, doiThuCong = false) {
  const txtKhach = document.getElementById('txtHoTenKhach');
  const txtMaDV = document.getElementById('txtMaDichVu');
  const txtTenDV = document.getElementById('txtTenDichVu');
  const txtDonGia = document.getElementById('txtDonGia');
  const txtThoiLuong = document.getElementById('txtThoiLuong');
  if (!maLichHen) {
    if (txtKhach) txtKhach.value = '';
    if (txtMaDV) txtMaDV.value = '';
    if (txtTenDV) txtTenDV.value = '';
    if (txtDonGia) txtDonGia.value = '';
    return;
  }

  fetch(`/api/lich-hen/${maLichHen}`)
    .then(res => res.json())
    .then(data => {
      if (data.error) return;
      if (txtKhach) txtKhach.value = data.ho_ten_khach;
      if (txtMaDV) txtMaDV.value = data.ma_dich_vu;
      if (txtTenDV) txtTenDV.value = data.ten_dich_vu;
      if (txtDonGia) txtDonGia.value = Number(data.don_gia).toLocaleString('vi-VN');
      if (txtThoiLuong && (doiThuCong || !txtThoiLuong.value)) {
        txtThoiLuong.value = data.thoi_luong_mac_dinh;
      }
    });
}

function lamMoiFormPhieu() {
  const txtThoiLuong = document.getElementById('txtThoiLuong');
  const txtGhiChu = document.getElementById('txtGhiChu');
  const txtPhanHoi = document.getElementById('txtPhanHoi');
  if (txtThoiLuong) txtThoiLuong.value = '';
  if (txtGhiChu) txtGhiChu.value = '';
  if (txtPhanHoi) txtPhanHoi.value = '';
}

window.addEventListener('DOMContentLoaded', () => {
  tinhGioKetThucUI();
  const cbLich = document.getElementById('cbLichHen');
  if (cbLich && cbLich.value) {
    cbLichHenChange(cbLich.value, false);
  }
});