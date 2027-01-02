function goiApi(url, method = 'get', body = null) {
    const options = {method: method};
    if (body) {
        options.body = JSON.stringify(body);
        options.headers = {'Content-Type': 'application/json'};
    }
    fetch(url, options).then(res => {
        if (!res.ok) throw new Error('Có lỗi xảy ra, vui lòng thử lại!');
        return res.json();
    }).then(hienThiDuLieu).catch(err => alert(err.message));
}

function themDong(tbody, cacO) {
    const tr = tbody.insertRow();
    for (const o of cacO)
        tr.insertCell().textContent = o;
    return tr;
}

function dongTrong(tbody, soCot, noiDung) {
    const td = tbody.insertRow().insertCell();
    td.colSpan = soCot;
    td.className = 'text-center text-muted';
    td.textContent = noiDung;
}

function hienThiDuLieu(data) {
    const dv = document.getElementById('dichVuDaChon');
    dv.innerHTML = '';
    for (const d of data.dichVus) {
        const tr = themDong(dv, [d.ten, d.gia.toLocaleString('en') + ' đ', d.moTa]);
        tr.cells[0].insertAdjacentHTML('beforeend',
            `<input type="hidden" name="dichVuId" value="${d.id}" form="formDieuTri">`);
        tr.dataset.id = d.id;
        tr.style.cursor = 'pointer';
        tr.onclick = () => tr.classList.toggle('table-active');
    }
    if (data.dichVus.length === 0)
        dongTrong(dv, 3, 'Chưa chọn dịch vụ nào.');

    const bn = document.getElementById('benhNhanDaChon');
    bn.innerHTML = '';
    if (data.benhNhan)
        themDong(bn, [data.benhNhan.hoTen, data.benhNhan.sdt]);
    else
        dongTrong(bn, 2, 'Chưa chọn bệnh nhân.');
}

function layIdDaTick(name) {
    return [...document.querySelectorAll(`input[name="${name}"]:checked`)].map(e => e.value);
}

function themDichVu() {
    const ids = layIdDaTick('selectedService');
    if (ids.length === 0)
        return alert('Vui lòng chọn ít nhất 1 dịch vụ!');
    goiApi('/api/phieu-dt/dich-vu', 'post', {ids: ids});
}

function xoaDichVu() {
    const ids = [...document.querySelectorAll('#dichVuDaChon tr.table-active')].map(tr => tr.dataset.id);
    if (ids.length === 0)
        return alert('Vui lòng bấm vào dịch vụ cần xóa!');
    goiApi('/api/phieu-dt/dich-vu', 'delete', {ids: ids});
}

function chonBenhNhan() {
    const ids = layIdDaTick('selectedPatient');
    if (ids.length === 0)
        return alert('Vui lòng chọn 1 bệnh nhân!');
    goiApi('/api/phieu-dt/benh-nhan', 'put', {id: ids[0]});
}

function huyBenhNhan() {
    goiApi('/api/phieu-dt/benh-nhan', 'delete');
}

goiApi('/api/phieu-dt');