function goiApi(url, method = 'get', body = null) {
    const options = {method: method};
    if (body) {
        options.body = JSON.stringify(body);
        options.headers = {'Content-Type': 'application/json'};
    }
    fetch(url, options).then(async res => {
        const data = await res.json().catch(() => ({}));
        if (!res.ok) throw new Error(data.error || 'Có lỗi xảy ra, vui lòng thử lại!');
        return data;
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
    const bang = document.getElementById('thuocDaChon');
    const dongCu = {}; // giữ lại số lượng, cách dùng đã nhập
    for (const tr of bang.querySelectorAll('tr[data-id]'))
        dongCu[tr.dataset.id] = tr;

    bang.innerHTML = '';
    for (const t of data.thuocs) {
        if (dongCu[t.id]) {
            bang.append(dongCu[t.id]);
            continue;
        }
        const tr = themDong(bang, [t.ten]);
        tr.dataset.id = t.id;
        tr.style.cursor = 'pointer';
        tr.onclick = e => {
            if (e.target.tagName !== 'INPUT')
                tr.classList.toggle('table-active');
        };
        tr.cells[0].insertAdjacentHTML('beforeend',
            `<input type="hidden" name="thuocId" value="${t.id}" form="formThuoc">`);
        const oNhap = ten => `<input type="number" min="1" value="1" name="${ten}" form="formThuoc" class="form-control">`;
        tr.insertCell().innerHTML = oNhap('lieuDung');
        tr.insertCell().textContent = `${t.donVi || 'đơn vị'}`;
        tr.insertCell().innerHTML = oNhap('soNgay');
    }
    if (data.thuocs.length === 0)
        dongTrong(bang, 4, 'Chưa chọn thuốc nào.');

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

function themThuoc() {
    const ids = layIdDaTick('selectedThuoc');
    if (ids.length === 0)
        return alert('Vui lòng chọn ít nhất 1 thuốc!');
    goiApi('/api/phieu-t/thuoc', 'post', {ids: ids});
}

function xoaThuoc() {
    const ids = [...document.querySelectorAll('#thuocDaChon tr.table-active')].map(tr => tr.dataset.id);
    if (ids.length === 0)
        return alert('Vui lòng bấm vào thuốc cần xóa!');
    goiApi('/api/phieu-t/thuoc', 'delete', {ids: ids});
}

function chonBenhNhan() {
    const ids = layIdDaTick('selectedPatient');
    if (ids.length === 0)
        return alert('Vui lòng chọn 1 bệnh nhân!');
    goiApi('/api/phieu-t/benh-nhan', 'put', {id: ids[0]});
}

function huyBenhNhan() {
    goiApi('/api/phieu-t/benh-nhan', 'delete');
}

goiApi('/api/phieu-t');