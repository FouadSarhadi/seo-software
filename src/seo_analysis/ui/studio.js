// Progressive enhancement only. The server scopes every submitted row to the pinned view.
const byId = id => document.getElementById(id);
const all = byId('all-page');
if (all) {
  const form = all.form;
  const checks = Array.from(form.querySelectorAll('input[type=checkbox][name=pick]'));
  const sync = () => {
    const ids = new FormData(form).getAll('pick');
    byId('selected-count').textContent = ids.length + ' selected';
    all.checked = checks.length > 0 && checks.every(c => c.checked);
    all.indeterminate = !all.checked && checks.some(c => c.checked);
    for (const link of document.querySelectorAll('[data-metric]')) {
      const url = new URL(link.href);
      url.searchParams.delete('pick');
      ids.forEach(id => url.searchParams.append('pick', id));
      link.href = url;
    }
  };
  all.addEventListener('change', () => checks.forEach(c => c.checked = all.checked));
  form.addEventListener('change', sync);
  window.addEventListener('pageshow', sync);
  sync();
  const cancel = byId('cancel-columns');
  cancel.addEventListener('click', () => {
    const menu = cancel.closest('details');
    menu.querySelectorAll('input').forEach(input => input.checked = input.defaultChecked);
    menu.open = false;
    menu.querySelector('summary').focus();
  });
}
const current = document.querySelector('aside a[aria-current]');
if (current) {
  const sidebar = current.closest('aside');
  const offset = current.getBoundingClientRect().top - sidebar.getBoundingClientRect().top;
  if (offset + current.offsetHeight > sidebar.clientHeight) sidebar.scrollTop += offset - 60;
}

document.getElementById('copy-queries')?.addEventListener('click', async function () {
  const terms = Array.from(this.form.querySelectorAll('input[name=terms]:checked'), el => el.value);
  if (!terms.length) {
    this.textContent = 'Select queries first';
    return;
  }
  try {
    await navigator.clipboard.writeText(terms.join('\n'));
    this.textContent = 'Copied ' + terms.length;
  } catch {
    this.textContent = 'Clipboard unavailable';
  }
});
