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

document.querySelectorAll('[data-bulk]').forEach(toggle => {
  toggle.addEventListener('change', () => {
    toggle.form.querySelectorAll('input[type=checkbox][name="'+toggle.dataset.bulk+'"]').forEach(box => {
      box.checked = toggle.checked;
    });
    toggle.form.dispatchEvent(new Event('change'));
  });
});

const basket = document.querySelector('form[data-basket]');
if (basket && byId('basket-size')) {
  const key = 'catalog:' + basket.dataset.basket;
  const rows = Array.from(basket.querySelectorAll('input[name=row]'));
  const picked = new Set(JSON.parse(sessionStorage.getItem(key) || '[]'));
  const update = () => {
    rows.forEach(box => box.checked ? picked.add(box.value) : picked.delete(box.value));
    sessionStorage.setItem(key, JSON.stringify([...picked]));
    byId('basket-size').textContent = picked.size + ' selected across groups (max 250)';
    basket.querySelector('button:not([type=button])').disabled = picked.size > 250;
  };
  rows.forEach(box => box.checked = picked.has(box.value));
  update();
  basket.addEventListener('change', update);
  byId('clear-basket').onclick = () => {
    picked.clear();
    rows.forEach(box => box.checked = false);
    update();
  };
  basket.addEventListener('formdata', event => {
    event.formData.delete('row');
    picked.forEach(id => event.formData.append('row', id));
  });
}

const draftForm = byId('draft-form');
if (draftForm && !draftForm.querySelector('fieldset').disabled) {
  const status = byId('save-status');
  const base = draftForm.elements.namedItem('base');
  let timer, dirty = false, saving = false, blocked = false, submit = false;
  const persist = async () => {
    if (!dirty || saving || blocked) return;
    saving = true;
    dirty = false;
    const fields = new URLSearchParams(new FormData(draftForm));
    fields.set('op', 'auto');
    status.textContent = 'Saving…';
    try {
      const response = await fetch(draftForm.action, {method:'POST', body:fields});
      if (!response.ok) {
        blocked = response.status === 409;
        throw new Error(blocked ? 'Conflict. Copy your edits before reloading.' : 'Save failed. Retry or copy your text.');
      }
      const {version, checks} = await response.json();
      if (Number(base.value) !== version) {
        const compare = byId('compare-versions');
        for (const name of ['version','before']) {
          const menu = compare.elements.namedItem(name);
          menu.add(new Option('v'+version+' (autosaved)',version),0);
          menu.value = name === 'version' ? version : base.value;
        }
      }
      base.value = version;
      const download = new URL(byId('draft-download').href);
      download.searchParams.set('version', version);
      byId('draft-download').href = download.href;
      byId('draft-score').textContent = checks.words + ' tokens · ' + checks.covered.length + ' phrases covered';
      byId('draft-ideas').replaceChildren(...checks.ideas.map(text => {
        const li = document.createElement('li');
        li.textContent = text;
        return li;
      }));
      status.textContent = dirty ? 'Unsaved changes' : 'Saved · v' + version;
    } catch (error) {
      status.textContent = error.message;
      dirty = true;
      submit = false;
      saving = false;
      return;
    }
    saving = false;
    if (dirty) return persist();
    if (submit) draftForm.requestSubmit();
  };
  draftForm.addEventListener('input', () => {
    dirty = true;
    if (blocked) return;
    status.textContent = 'Unsaved changes';
    clearTimeout(timer);
    timer = setTimeout(persist, 900);
  });
  draftForm.addEventListener('submit', event => {
    if (saving || blocked || dirty) {
      event.preventDefault();
      submit = true;
      persist();
    }
  });
  window.addEventListener('beforeunload', event => {
    if (dirty || saving) { event.preventDefault(); event.returnValue = true; }
  });
}
