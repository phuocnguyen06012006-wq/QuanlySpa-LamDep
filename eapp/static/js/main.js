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

window.addEventListener('DOMContentLoaded', () => {
  tinhGioKetThucUI();
});