const KHOA = 'nhap:' + location.pathname;

if ((new URLSearchParams(location.search).get('msg') || '').includes('thành công'))
    sessionStorage.removeItem(KHOA);

const nhap = JSON.parse(sessionStorage.getItem(KHOA) || '{}');

function khoaCua(o) {
        if (o.name === 'ghiChu') return o.name;
        return null;
}

document.addEventListener('input', e => {
    const o = e.target, k = khoaCua(o);
    if (!k) return;
    if (o.type === 'checkbox') nhap[k] = o.checked;
    else nhap[k] = o.value;
    sessionStorage.setItem(KHOA, JSON.stringify(nhap));
});

function khoiPhuc() {
    for (const o of document.querySelectorAll('input, textarea')) {
        const k = khoaCua(o);
        if (!k || !(k in nhap)) continue;
        o.value = nhap[k];
    }
}

khoiPhuc();

new MutationObserver(khoiPhuc).observe(document.body, {childList: true, subtree: true});

document.addEventListener('click', e => {
    if (e.target.closest('a[href="/logout"]')) sessionStorage.clear();
});