// Progressive enhancement only. The server scopes every submitted row to the pinned view.
const byId = id => document.getElementById(id);
for (const chart of document.querySelectorAll('[data-chart]')) {
  const controls = chart.querySelector('[role=group]');
  if (!controls) continue;
  const buttons = [...controls.querySelectorAll('button')];
  const panels = [...chart.querySelectorAll('[data-measure]')];
  const choose = index => {
    buttons.forEach((button,i) => button.setAttribute('aria-pressed',String(index === i)));
    panels.forEach((panel,i) => {panel.hidden = index !== i;});
  };
  const key = chart.dataset.chart;
  buttons.forEach((button,i) => button.addEventListener('click',() => {
    choose(i);
    const measures = {...history.state?.measures, [key]:panels[i].dataset.measure};
    history.replaceState({...history.state, measures}, '');
  }));
  const saved = history.state?.measures?.[key];
  choose(Math.max(0,panels.findIndex(panel => panel.dataset.measure === saved)));
  controls.hidden = false;
}
const navigationToggle = byId('navigation-toggle');
if (navigationToggle) {
  const layout = document.querySelector('.layout');
  const compact = matchMedia('(max-width:940px)');
  const expand = open => {
    layout.classList.toggle('reading', !open);
    document.body.classList.toggle('read-mode', !open);
    navigationToggle.setAttribute('aria-expanded', String(open));
    navigationToggle.title = navigationToggle.textContent = open ? 'Hide navigation' : 'Show navigation';
  };
  const preference = () => {
    let visible = true;
    try { visible = sessionStorage.getItem('studio-navigation') !== 'hidden'; } catch { /* private mode */ }
    expand(!compact.matches && visible);
  };
  navigationToggle.hidden = false;
  preference();
  compact.addEventListener('change', preference);
  navigationToggle.addEventListener('click', () => {
    const open = layout.classList.contains('reading');
    expand(open);
    if (!compact.matches) {
      try { sessionStorage.setItem('studio-navigation',open ? 'shown' : 'hidden'); } catch { /* private mode */ }
    } else if (open) {
      const current = document.querySelector('#seo-menu a[aria-current]') || document.querySelector('#seo-menu a');
      current?.focus({preventScroll:true});
      current?.scrollIntoView({block:'nearest'});
    }
  });
  document.addEventListener('pointerdown', e=>{
    if (compact.matches && !e.target.closest('#navigation-toggle,#seo-menu,#toolkits')) expand(false);
  });
  document.addEventListener('keydown', e=>{
    if (e.key==='Escape' && compact.matches && !layout.classList.contains('reading') &&
        !document.querySelector('.tool-help[aria-expanded=true]')) {
      expand(false);
      navigationToggle.focus();
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase()==='k') {
      e.preventDefault();
      byId('quick-search')?.select();
    }
  });
}
const createToggle = byId('toggle-create');
if (createToggle) {
  const section = byId('create-project');
  const show = open => {
    section.hidden = !open;
    createToggle.setAttribute('aria-expanded', String(open));
    createToggle.textContent = open ? 'Close setup' : 'Create project';
  };
  createToggle.hidden = false;
  show(location.hash === '#create-project' || !!section.querySelector('[role=alert]'));
  createToggle.addEventListener('click', () => {
    show(section.hidden);
    if (!section.hidden) section.querySelector('input[name=name]').focus();
  });
  window.addEventListener('hashchange', () => {if (location.hash === '#create-project') show(true);});
}
const all = byId('all-page');
if (all) {
  const form = all.form;
  const checks = Array.from(form.querySelectorAll('input[type=checkbox][name=pick]'));
  const sync = () => {
    const ids = new FormData(form).getAll('pick');
    const currentURL = new URL(location.href);
    currentURL.searchParams.delete('pick');
    ids.forEach(id => currentURL.searchParams.append('pick', id));
    history.replaceState(history.state,'',currentURL);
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
  const key = 'catalog:' + document.querySelector('[data-view-key]').dataset.viewKey;
  const rows = Array.from(basket.querySelectorAll('input[name=row]'));
  const picked = new Set(JSON.parse(sessionStorage.getItem(key) || '[]'));
  const update = () => {
    rows.forEach(box => box.checked ? picked.add(box.value) : picked.delete(box.value));
    sessionStorage.setItem(key, JSON.stringify([...picked]));
    byId('basket-size').textContent = picked.size + ' selected across groups (max 250)';
    const save = basket.querySelector('button:not([type=button])');
    if (save) save.disabled = picked.size > 250;
    const toggle = basket.querySelector('[data-bulk]');
    toggle.checked = rows.every(box => box.checked);
    toggle.indeterminate = !toggle.checked && rows.some(box => box.checked);
    document.querySelector('[data-catalog-export] small').textContent =
      'Selected export uses this filtered view. Clear selections from other groups first.';
  };
  rows.forEach(box => box.checked = picked.has(box.value));
  update();
  basket.addEventListener('change', update);
  byId('clear-basket').onclick = () => {
    picked.clear();
    rows.forEach(box => box.checked = false);
    update();
  };
  const download = document.querySelector('[data-catalog-export]');
  download.addEventListener('submit', event => {
    download.querySelectorAll('[name=pick]').forEach(node => node.remove());
    if (download.elements.subset.value !== 'selected') return;
    if (!picked.size || picked.size > 250) {
      event.preventDefault();
      download.querySelector('small').textContent = 'Select between 1 and 250 rows.';
      return;
    }
    for (const id of picked) {
      const field = document.createElement('input');
      field.type = 'hidden';
      field.name = 'pick';
      field.value = id;
      download.append(field);
    }
  });
  basket.addEventListener('formdata', event => {
    event.formData.delete('row');
    picked.forEach(id => event.formData.append('row', id));
  });
}

const draftForm = byId('draft-form');
const writerEntry = byId('writer-entry');
const editableDraft = draftForm && !draftForm.querySelector('fieldset').disabled;
if (writerEntry || editableDraft) {
  const body = (writerEntry || draftForm).elements.namedItem('body');
  const fileInput = byId('draft-file');
  fileInput.addEventListener('change',async () => {
    const file = fileInput.files[0];
    fileInput.value = '';
    if (!file) return;
    fileInput.disabled = true;
    const submitButton = writerEntry?.querySelector('button');
    if (submitButton) submitButton.disabled = true;
    try {
      if (file.size > 600000 || !file.name.toLowerCase().endsWith('.txt')) throw new Error();
      const text = new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer());
      const next = body.value + (body.value ? '\n' : '') + text;
      if (next.length > body.maxLength || text.includes('\0')) throw new Error();
      body.value = next;
      byId('file-note').textContent = writerEntry ? 'Text added below. Review it before continuing.' : 'Text appended. Wait for Saved before leaving.';
      body.dispatchEvent(new Event('input',{bubbles:true}));
    } catch {
      byId('file-note').textContent = 'Choose a UTF-8 .txt file that fits the 150,000 character draft limit.';
    } finally {
      fileInput.disabled = false;
      if (submitButton) submitButton.disabled = false;
    }
  });
}
if (draftForm) {
  byId('export-language').addEventListener('change',event=>{
    const anchor = byId('formatted-download');
    const url = new URL(anchor.href);
    url.searchParams.set('language',event.target.value);
    anchor.href = url.href;
  });
}
if (editableDraft) {
  const body = draftForm.elements.namedItem('body');
  const fileInput = byId('draft-file');
  const review = byId('passage-review');
  const comparison = byId('overlap-form');
  const results = byId('overlap-result');
  for (const button of results.querySelectorAll('[data-match-start]')) {
    button.addEventListener('click', () => {
      body.focus();
      body.setSelectionRange(Number(button.dataset.matchStart),Number(button.dataset.matchEnd));
    });
  }
  const phrases = byId('phrase-review');
  function showPhrases(rows) {
    phrases.replaceChildren();
    if (!rows.length) phrases.textContent = 'Add text to start checking phrases.';
    for (const row of rows) {
      const item = document.createElement('p'), term = document.createElement('bdi');
      term.textContent = row.term;
      item.append(term, ' / ' + row.count + ' in draft / ' + (row.title ? 'In title' : 'Absent from title'));
      if (row.spans.length) {
        const button = document.createElement('button');
        button.type = 'button';
        let index = 0;
        button.textContent = 'Select match';
        button.setAttribute('aria-label','Select match for ' + row.term);
        button.addEventListener('click', () => {
          const [start,end] = row.spans[index];
          body.focus();
          body.setSelectionRange(start,end);
          button.textContent = 'Match ' + (index+1) + ' of ' + row.spans.length;
          index = (index+1) % row.spans.length;
        });
        item.append(' ',button);
      }
      phrases.append(item);
    }
  }
  showPhrases(JSON.parse(phrases.dataset.phrases));
  function linkPassages() {
    let cursor = 0;
    for (const mark of review.querySelectorAll('mark')) {
      const text = mark.textContent;
      const start = body.value.indexOf(text, cursor);
      if (start < 0) break;
      const end = cursor = start + text.length;
      const select = document.createElement('button');
      select.type = 'button';
      select.textContent = 'Select sentence';
      select.addEventListener('click', () => {
        body.focus();
        body.setSelectionRange(start, end);
      });
      mark.after(' ', select);
    }
  }
  linkPassages();
  for (const button of draftForm.querySelectorAll('[data-format]')) {
    button.addEventListener('click', () => {
      const prefix = button.dataset.format;
      const start = body.selectionStart, end = body.selectionEnd;
      const from = prefix === '**' ? start : body.value.lastIndexOf('\n',start-1)+1;
      const text = body.value.slice(from,end);
      const replacement = prefix === '**' ? '**'+text+'**' : text.split('\n').map(line=>prefix+line).join('\n');
      body.setRangeText(replacement,from,end,'end');
      if (prefix === '**' && !text) body.setSelectionRange(start+2,start+2);
      body.focus();
      body.dispatchEvent(new Event('input',{bubbles:true}));
    });
  }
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
      const {version, checks, preview} = await response.json();
      if (Number(base.value) !== version) {
        const compare = byId('compare-versions');
        for (const name of ['version','before']) {
          const menu = compare.elements.namedItem(name);
          menu.add(new Option('v'+version+' (autosaved)',version),0);
          menu.value = name === 'version' ? version : base.value;
        }
      }
      base.value = version;
      if (comparison && !dirty) {
        comparison.elements.namedItem('version').value = version;
        comparison.querySelector('button').disabled = false;
        results.textContent = 'Check again to compare the saved revision.';
      }
      const download = new URL(byId('draft-download').href);
      download.searchParams.set('version', version);
      byId('draft-download').href = download.href;
      download.searchParams.set('format','html');
      download.searchParams.set('language', byId('export-language').value);
      byId('formatted-download').href = download.href;
      byId('formatted-preview').innerHTML = preview;
      if (!dirty) review.replaceChildren(...checks.passages.map(text => {
        const p = document.createElement('p'), mark = document.createElement('mark');
        p.dir = 'auto';
        mark.textContent = text;
        p.append(mark);
        return p;
      }));
      if (!dirty) {
        linkPassages();
        showPhrases(checks.phrases);
      }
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
  draftForm.addEventListener('input', event => {
    if (event.target === fileInput) return;
    review.replaceChildren();
    if (comparison) {
      comparison.querySelector('button').disabled = true;
      results.textContent = 'Save before checking the revised text.';
    }
    phrases.textContent = 'Waiting for saved text';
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

// Center the chosen domain inside the map without moving the page.
const domainMap = document.querySelector('.network-map');
if (domainMap) {
  const box = domainMap.querySelector('[aria-current] rect');
  if (box) {
    const viewport = domainMap.getBoundingClientRect();
    const node = box.getBoundingClientRect();
    domainMap.scrollBy(node.left-viewport.left+(node.width-domainMap.clientWidth)/2,
                       node.top-viewport.top+(node.height-domainMap.clientHeight)/2);
  }
}

// View presets store the applied query only. Never persist tokens or draft fields.
const strip = document.querySelector('[data-view-key]');
if (strip) {
  const key = 'seo-view:' + strip.dataset.viewKey;
  const feedback = strip.querySelector('[data-feedback]');
  const restore = strip.querySelector('[data-restore]');
  const forget = strip.querySelector('[data-forget]');
  const pin = strip.querySelector('[data-pin]');
  const menu = document.querySelector('.column-menu');
  if (menu) {
    const original = [...menu.querySelectorAll('div')];
    const cancel = byId('cancel-columns');
    for (const row of original) {
      row.querySelector('[data-up]').onclick = function () {
        const previous = row.previousElementSibling;
        if (previous?.matches('div')) menu.insertBefore(row, previous);
        this.focus();
      };
    }
    cancel.onclick = () => {
      for (const row of original) {
        const input = row.querySelector('input');
        input.checked = input.defaultChecked;
        menu.insertBefore(row, cancel);
      }
      menu.open = false;
      menu.querySelector('summary').focus();
    };
    menu.closest('form').addEventListener('submit', event => {
      if (!menu.querySelector('input:checked')) {
        event.preventDefault();
        menu.open = true;
        menu.querySelector('input').focus();
        feedback.textContent = 'Keep at least one column visible.';
      }
    });
  }
  strip.querySelector('[data-print]').onclick = () => window.print();
  function showPreset() {
    let preset;
    try { preset=localStorage.getItem(key); }
    catch {
      pin.disabled=true;
      restore.hidden=forget.hidden=true;
      feedback.textContent='Browser storage unavailable. Filters still work.';
      return;
    }
    restore.hidden = forget.hidden = !preset;
    pin.textContent = preset ? 'Update view' : 'Save view';
    if (preset) restore.href = location.pathname + '?' + preset;
  }
  pin.onclick = () => {
    const url = new URL(strip.dataset.applied || location.href,location.href);
    ['pick','export','subset','download'].forEach(k => url.searchParams.delete(k));
    const filters = document.querySelector('[data-filter]');
    if (filters?.elements.catalog && !url.searchParams.has('catalog')) {
      url.searchParams.set('catalog', filters.elements.catalog.defaultValue ||
        filters.querySelector('option[selected]').value);
    }
    try { localStorage.setItem(key,url.searchParams.toString()+url.hash); }
    catch { feedback.textContent='Unable to save this view in browser storage.'; return; }
    showPreset();
    feedback.textContent = strip.dataset.applied
      ? 'Filters saved for this source in this browser. Column settings are saved separately.'
      : 'Applied filters and columns saved in this browser for this snapshot.';
  };
  forget.onclick = () => {
    try { localStorage.removeItem(key); }
    catch { feedback.textContent='Unable to remove this view.'; return; }
    showPreset();
    feedback.textContent = 'Saved view removed.';
  };
  showPreset();
  if (strip.dataset.applied) {
    for (const table of document.querySelectorAll('table[data-layout]')) {
      configureColumns(table,key);
    }
  }
}

// Keep table presentation separate from the evidence used for exports and decisions.
function configureColumns(table,viewKey) {
  const rows = Array.from(table.rows,row=>Array.from(row.cells));
  const headers = rows[0].map(cell=>cell.textContent.trim());
  const data = rows.slice(1).filter(row=>row.length===headers.length);
  if (!data.length || headers.length<2) return;
  const key = viewKey+':columns:'+table.dataset.layout+':'+JSON.stringify(headers);
  const defaults = headers.map((_,i)=>i);
  let current = defaults;
  try {
    const saved = JSON.parse(localStorage.getItem(key));
    if (Array.isArray(saved) && saved[0]===0 && new Set(saved).size===saved.length &&
        saved.every(i=>defaults.includes(i))) current=saved;
  } catch { /* Ignore unavailable settings. */ }

  const menu=document.createElement('details');
  menu.className='layout-menu';
  const summary=document.createElement('summary');
  const hint=document.createElement('small');
  hint.textContent='Applies in this browser. Downloads keep all evidence fields.';
  const choices=document.createElement('section');
  const actions=document.createElement('div');
  const message=document.createElement('small');
  message.setAttribute('role','status');
  menu.append(summary,hint,choices,actions,message);
  table.parentElement.before(menu);
  function button(label,fn) {
    const b=document.createElement('button');
    b.type='button';
    b.textContent=label;
    b.className='quiet';
    b.onclick=fn;
    return b;
  }
  function order() {
    return [...current,...defaults.filter(i=>!current.includes(i))];
  }
  function render() {
    summary.textContent='Manage columns ('+current.length+' of '+headers.length+') / '+data.length+' rows on this page';
    if (current===defaults && !table.hasAttribute('data-custom')) return;
    table.toggleAttribute('data-custom',current!==defaults);
    for (const cells of [rows[0],...data]) {
      const row=cells[0].parentElement;
      for (const i of order()) {
        cells[i].hidden=!current.includes(i);
        if (i) row.append(cells[i]);
      }
    }
  }
  function draft() {
    choices.replaceChildren();
    for (const i of order()) {
      const line=document.createElement('div');
      const label=document.createElement('label');
      const check=document.createElement('input');
      check.type='checkbox';
      check.value=i;
      check.checked=current.includes(i);
      check.disabled=i===0;
      label.append(check,' '+headers[i]);
      line.append(label);
      if (i) {
        const up=button('Move up',()=>{
          const previous=line.previousElementSibling;
          if (previous?.previousElementSibling) choices.insertBefore(line,previous);
          up.focus();
        });
        up.setAttribute('aria-label','Move '+headers[i]+' up');
        line.append(up);
      }
      choices.append(line);
    }
  }
  function apply(indices) {
    current=indices;
    render();
    try {
      localStorage.setItem(key,JSON.stringify(current));
      menu.open=false;
      summary.focus();
    } catch { message.textContent='Applied for this page only. Browser storage is unavailable.'; }
  }
  actions.append(button('Apply columns',()=>apply(Array.from(choices.querySelectorAll(':checked'),c=>Number(c.value)))),
    button('Reset columns',()=>apply(defaults)),
    button('Cancel',()=>{menu.open=false; summary.focus();}));
  // Prepare before native activation. A deferred toggle can erase the first edit.
  summary.onclick=()=>{ if (!menu.open) draft(); };
  render();
}
const chart = document.querySelector('[data-series]');
if (chart) {
  const values = JSON.parse(chart.dataset.series);
  const control = chart.querySelector('input');
  const label = chart.querySelector('output');
  const marker = chart.querySelector('line');
  const show = () => {
    const day = values[control.value];
    label.textContent = day[0] + '  ·  ' + (day[1] == null ? 'Missing' : day[1].toLocaleString(undefined,{maximumFractionDigits:2}));
    control.setAttribute('aria-valuetext',label.textContent);
    const x = values.length === 1 ? 500 : 1000*control.value/(values.length-1);
    marker.setAttribute('x1',x);
    marker.setAttribute('x2',x);
  };
  control.oninput = show;
  chart.querySelector('svg').onpointermove = event => {
    const bounds = event.currentTarget.getBoundingClientRect();
    control.value = Math.round((values.length-1)*(event.clientX-bounds.left)/bounds.width);
    show();
  };
  show();
}

// Keep the explanation outside the sidebar's scroll clipping on narrow screens.
{
  let active, pinned = false, closeTimer;
  const hint = button => byId(button.getAttribute('aria-describedby'));
  function dismiss() {
    clearTimeout(closeTimer);
    if (!active) return;
    hint(active).hidden = true;
    active.setAttribute('aria-expanded', 'false');
    active = null;
    pinned = false;
  }
  function show(button) {
    clearTimeout(closeTimer);
    if (active === button || pinned) return;
    dismiss();
    active = button;
    const box = hint(button);
    box.hidden = false;
    button.setAttribute('aria-expanded', 'true');
    const r = button.getBoundingClientRect();
    const right = r.right + 8 + box.offsetWidth <= innerWidth - 12;
    box.style.left = (right ? r.right + 8 : Math.max(12, innerWidth - box.offsetWidth - 12)) + 'px';
    const y = right ? r.top - 10 : (r.bottom + 8 + box.offsetHeight < innerHeight ?
      r.bottom + 8 : r.top - box.offsetHeight - 8);
    box.style.top = Math.max(12, Math.min(y, innerHeight - box.offsetHeight - 12)) + 'px';
  }
  for (const button of document.querySelectorAll('.tool-help')) {
    const box = hint(button);
    button.addEventListener('focus', () => show(button));
    button.addEventListener('blur', () => { if (active === button) dismiss(); });
    button.addEventListener('click', () => {
      if (pinned && active === button) return dismiss();
      dismiss();
      show(button);
      pinned = true;
    });
    button.addEventListener('mouseenter', () => show(button));
    box.addEventListener('mouseenter', () => clearTimeout(closeTimer));
    for (const node of [button,box]) node.addEventListener('mouseleave', () => {
      if (!pinned && active === button && document.activeElement !== button)
        closeTimer = setTimeout(dismiss, 200);
    });
  }
  document.addEventListener('keydown', e => { if (e.key === 'Escape') dismiss(); });
  document.addEventListener('pointerdown', e => {
    if (active && e.target !== active && !hint(active).contains(e.target)) dismiss();
  });
  window.addEventListener('resize', dismiss);
  document.addEventListener('scroll', e => {
    if (active && e.target !== hint(active)) dismiss();
  }, true);
}

// Keep a native code selector if browser localization is unavailable.
if (typeof Intl.DisplayNames === 'function') {
  document.querySelectorAll('select[data-locale]').forEach((select,index)=>{
    const type=select.name==='market'?'region':'language';
    const en=new Intl.DisplayNames(['en'],{type}), fa=new Intl.DisplayNames(['fa'],{type});
    const options=Array.from(select.options,o=>({
      code:o.value,label:en.of(o.value)+' ('+o.value+')',
      key:[o.value,en.of(o.value),fa.of(o.value),o.value==='fa'?'farsi':''].join(' ').toLowerCase()
    })).sort((a,b)=>a.label.localeCompare(b.label,'en'));
    const field=document.createElement('input'), list=document.createElement('div');
    field.type='search';field.autocomplete='off';field.placeholder='Search '+select.name;
    field.setAttribute('role','combobox');field.setAttribute('aria-autocomplete','list');
    field.setAttribute('aria-label',type==='region'?'Market':'Language');
    list.id='locale-options-'+index; list.setAttribute('role','listbox');
    list.hidden=true;field.setAttribute('aria-controls',list.id);
    select.hidden=true;select.after(field,list);
    let matches=[],active=-1;
    function close(){
      field.value=options.find(o=>o.code===select.value).label;
      list.hidden=true;field.setAttribute('aria-expanded','false');
      field.removeAttribute('aria-activedescendant');
    }
    function choose(item){
      select.value=item.code;close();field.select();
      select.dispatchEvent(new Event('change',{bubbles:true}));
    }
    function highlight(i){
      if(!matches.length)return;
      if(active>=0)list.children[active].setAttribute('aria-selected','false');
      active=(i+matches.length)%matches.length;
      const item=list.children[active];
      item.setAttribute('aria-selected','true');
      field.setAttribute('aria-activedescendant',item.id);
      if(list.scrollHeight>list.clientHeight)list.scrollTop=item.offsetTop-list.clientHeight/3;
    }
    function open(value){
      const q=value.trim().toLowerCase();
      matches=options.filter(o=>o.key.includes(q));
      active=-1;list.replaceChildren();list.hidden=false;
      list.style.left=list.parentElement.getBoundingClientRect().left+list.offsetWidth>innerWidth-10?'auto':'0';
      list.style.right=list.style.left==='auto'?'0':'auto';
      field.setAttribute('aria-expanded','true');
      for(const o of matches){
        const row=document.createElement('div');
        row.id=list.id+'-'+o.code;row.setAttribute('role','option');row.textContent=o.label;
        row.addEventListener('mousedown',e=>e.preventDefault());
        row.addEventListener('click',e=>{e.preventDefault();choose(o)});
        list.append(row);
      }
      if(!matches.length){
        const empty=document.createElement('div');empty.setAttribute('role','status');
        empty.textContent='No matches';list.append(empty);return;
      }
      const exact=matches.findIndex(o=>o.code.toLowerCase()===(q||select.value.toLowerCase()));
      highlight(Math.max(exact,0));
    }
    field.onfocus=()=>{field.select();open('')};
    field.onclick=()=>{if(list.hidden)open('');field.select()};
    field.oninput=()=>open(field.value);
    field.onblur=()=>{
      if(!list.hidden&&field.value.trim()&&active>=0){
        const q=field.value.trim().toLowerCase();
        if(matches.length===1||matches[active].code.toLowerCase()===q){
          select.value=matches[active].code;
        }
      }
      close();
    };
    field.onkeydown=e=>{
      if(e.key==='Escape'){e.preventDefault();close();field.select()}
      if(e.key==='ArrowDown'||e.key==='ArrowUp'){
        e.preventDefault();if(list.hidden)open('');else highlight(active+(e.key==='ArrowDown'?1:-1));
      }
      if(e.key==='Enter'&&!list.hidden){e.preventDefault();if(active>=0)choose(matches[active])}
    };
    close();
  });
}

const intro = byId('google-intro');
if(intro){
  const dismiss = byId('dismiss-google');
  const pref='studio-google-intro';
  dismiss.hidden=false;
  try { intro.hidden=sessionStorage.getItem(pref)==='hide'; } catch { /* optional */ }
  dismiss.addEventListener('click',()=>{
    intro.hidden=true;
    try {sessionStorage.setItem(pref,'hide')} catch { /* optional */ }
  });
}

// A direct source link opens the requested panel and leaves Back navigation intact.
function revealReportPanel() {
  const panel = byId(location.hash.slice(1));
  if (panel && panel.tagName === 'DETAILS' && !panel.open) {
    panel.open = true;
    panel.querySelector('summary')?.focus({preventScroll:true});
  }
}
window.addEventListener('hashchange',revealReportPanel);
revealReportPanel();
for (const link of document.querySelectorAll('a[data-open-details]')) {
  link.addEventListener('click',()=> {if(location.hash===link.hash) revealReportPanel();});
}
for(const form of document.querySelectorAll('form[data-select-submit]')) {
  form.querySelector('button').hidden=true;
  form.addEventListener('change',e=> { if (e.target.matches('select')) form.requestSubmit(); });
}
const dashboardNav = document.querySelector('.dash-nav');
if(dashboardNav){
  const showSection=()=>{
    const hash=location.hash;
    const section=['#search-console','#pages','#trend'].includes(hash) ? '#search-console' : hash==='#performance' || hash==='#gsc-setup' ? hash : '#overview';
    for (const link of dashboardNav.querySelectorAll('a')) {
      if(link.hash===section) link.setAttribute('aria-current','location');
      else link.removeAttribute('aria-current');
    }
  };
  window.addEventListener('hashchange',showSection);
  showSection();
}
const filterMenus = document.querySelectorAll('.magic-menu');
for (const menu of filterMenus) {
  menu.addEventListener('keydown',e=>{
    if(e.key==='Escape') {
      menu.open=false;
      menu.querySelector('summary').focus();
    }
  });
  menu.addEventListener('toggle',()=>{
    if(menu.open) for(const other of filterMenus) if(other!==menu) other.open=false;
  });
  menu.addEventListener('invalid',()=>{menu.open=true;},true);
}
const groupPanel = document.querySelector('.group-layout>details');
if (groupPanel && location.hash!=='#keyword-groups' && matchMedia('(max-width: 700px)').matches) groupPanel.open = false;

// The first Keyword Magic report has its own source chooser and row actions.
if (byId('km-app')) {
  const config = byId('km-app').dataset;
  const one = s => document.querySelector(s);
  const all = s => [...document.querySelectorAll(s)];
  const el = (tag,text) => {
    const node = document.createElement(tag);
    node.textContent = text;
    return node;
  };
  const storeKey = 'km-history:'+config.project;
  const recent = JSON.parse(localStorage.getItem(storeKey)||'[]');
  if(config.seed && basket) {
    const path=location.pathname+location.search;
    localStorage.setItem(storeKey,JSON.stringify([[config.seed,path],...recent.filter(r=>r[1]!==path)].slice(0,20)));
  }
  all('[data-help]').forEach(b=>b.onclick=()=>byId('km-help').showModal());
  if(one('[data-history]')) one('[data-history]').onclick=()=>{
    const box=one('#km-history div');
    box.replaceChildren();
    for(const [label,path] of JSON.parse(localStorage.getItem(storeKey)||'[]')) {
      if(!path.startsWith('/seo/keyword-magic-tool?')) continue;
      const link=el('a',label);
      link.href=path;
      box.append(link);
    }
    if(!box.childElementCount) box.textContent='No previous keyword searches in this browser.';
    byId('km-history').showModal();
  };
  const siteForm=one('.owned-source form');
  const expand=byId('km-expand');
  const ideaList=byId('km-ideas');
  const message=expand.querySelector('output');
  const ideaSeed=expand.elements.seed;
  const sourceLanguage=expand.elements.language;
  if([...sourceLanguage.options].some(o=>o.value===config.language))sourceLanguage.value=config.language;
  function showIdeas(items,note){
    ideaList.replaceChildren();
    const seen=new Set();
    for(const {term,sources} of items){
      const key=term.trim().toLowerCase();
      if(!key || seen.has(key))continue;
      seen.add(key);
      const label=el('label','');
      const check=el('input','');check.type='checkbox';check.value=term;check.checked=true;
      label.append(check,el('bdi',term),el('small',' · '+sources.join(', ')));
      ideaList.append(label);
    }
    message.textContent=seen.size+' distinct suggestions. '+note;
    byId('km-save-ideas').hidden=!seen.size;
  }
  expand.onsubmit=async e=>{
    e.preventDefault();
    message.textContent='Checking public topics…';
    const button=expand.querySelector('button');
    button.disabled=true;
    try{
      const response=await fetch('/seo/discovery/topics',{method:'POST',body:new URLSearchParams(new FormData(expand))});
      if(!response.ok)throw Error();
      const data=await response.json();
      showIdeas(data.items,data.unavailable.length?'Unavailable: '+data.unavailable.join(', '):'Topic suggestions only. Review relevance before saving.');
    }catch{message.textContent='Could not load topic suggestions.';}
    finally{button.disabled=false;}
  };
  byId('km-save-ideas').onclick=async e=>{
    const checked=[...ideaList.querySelectorAll('input:checked')];
    if(!checked.length){message.textContent='Choose at least one suggestion.';return;}
    const provider=[...new Set(checked.flatMap(c=>c.parentElement.querySelector('small').textContent.slice(3).split(', ')))].join(' + ');
    const data=new FormData();
    data.set('token',expand.elements.token.value);
    data.set('project',config.project);
    data.set('provider',provider);
    data.set('report','keyword-magic-tool');
    data.set('observed',new Date().toISOString().slice(0,10));
    data.set('locale','');
    data.set('device','');
    const csv=['Keyword',...checked.map(c=>'"'+c.value.replaceAll('"','""')+'"')].join('\r\n');
    data.set('file',new File([csv],'ideas.csv',{type:'text/csv'}));
    e.target.disabled=true;
    try{
      const reply=await fetch('/seo/discovery/import',{method:'POST',body:data});
      if(!reply.ok || !new URL(reply.url).searchParams.has('catalog'))throw Error();
      location.assign(reply.url);
    }catch{message.textContent='Import failed. Check the selected keywords.';e.target.disabled=false;}
  };
  function googleIdeas(seed,record){
    byId('km-sources').open=true;
    ideaSeed.value=seed;
    showIdeas([...record.questions.map(term=>({term,sources:['Google questions']})),
      ...record.related.map(term=>({term,sources:['Google related searches']}))].filter(x=>x.term.trim().toLowerCase()!==seed.trim().toLowerCase()),
      'From your Google preview on '+record.date.slice(0,10)+'.');
    expand.scrollIntoView({block:'center'});
  }
  const start=byId('km-search');
  all('[data-example]').forEach(b=>b.onclick=()=>{start.elements.seed.value=b.textContent;start.elements.seed.focus();});
  function useSite(domain,seed,rid) {
    const normalize=s=>s.toLowerCase().trim().replace(/^https?:\/\/(www\.)?|^www\./,'').split('/')[0];
    if(!siteForm || (domain && normalize(domain)!==normalize(config.site))) {
      one('[data-domain]').setCustomValidity('Use the connected project domain with saved Search Console data, or leave this field blank.');
      one('[data-domain]').reportValidity();
      return;
    }
    if(rid) siteForm.elements.source.value=rid;
    siteForm.elements.seed.value=seed;
    siteForm.requestSubmit();
  }
  if(one('[data-domain]')) one('[data-domain]').oninput=e=>e.target.setCustomValidity('');
  if(start) start.onsubmit=e=>{
    const source=start.elements.catalog.value;
    const domain=one('[data-domain]').value.trim();
    if(domain || source.startsWith('site:')){
      e.preventDefault();
      useSite(domain,start.elements.seed.value,source.startsWith('site:')?source.slice(5):'');
    } else if(source==='setup'){
      e.preventDefault();
      start.querySelector('output').textContent='Import a keyword catalog below, sync Search Console or add a search observation first.';
      one('.source-import').open=true;
      one('.source-import').scrollIntoView({block:'center'});
    }
  };
  if(one('[data-site-go]')) one('[data-site-go]').onclick=()=>useSite(one('[data-domain]').value,config.seed);
  if(one('[data-dismiss]')) one('[data-dismiss]').onclick=e=>e.currentTarget.parentElement.remove();
  for(const button of all('[data-range]')) button.onclick=()=>{
    const f=button.form;
    [f.elements.min_difficulty.value,f.elements.max_difficulty.value]=button.dataset.range.split(',');
    f.requestSubmit();
  };
  all('.magic-menu').forEach(menu=>menu.addEventListener('toggle',()=>{
    if(!menu.open)return;
    const box=menu.querySelector('div');
    box.style.left='0px';
    const rect=box.getBoundingClientRect();
    box.style.left=Math.min(0,innerWidth-rect.right-12)+'px';
  }));
  document.addEventListener('click',e=>{
    for(const menu of all('.magic-menu[open]')) if(!menu.contains(e.target) && !e.target.closest('[data-language-menu]'))menu.open=false;
  });
  if(one('[data-language-menu]')) one('[data-language-menu]').onclick=()=>{
    one('.magic-menu.source').open=true;
    one('.magic-menu [name=language]').focus();
  };
  if(basket) {
    const mini=byId('km-mini');
    const status=byId('km-status');
    const popup=byId('km-list');
    const quick=byId('km-quick');
    const change=one('[data-change-list]');
    const listKey='km-list:'+JSON.stringify([config.project,config.market]);
    let active=localStorage.getItem(listKey);
    let rowButton;
    if(![...(quick.elements.list?.options||[])].some(o=>o.value===active)) active='';
    function showList(){
      change.hidden=!active;
      if(active) status.textContent='Adding to '+active;
    }
    showList();
    for(const b of all('[data-jump]')) b.onclick=()=>{
      const block=byId(b.dataset.jump);
      block.scrollIntoView({block:'center'});
      block.querySelector('input:not([type=hidden]),select,button').focus({preventScroll:true});
    };
    one('[data-settings]').onclick=()=>{
      const menu=one('.magic-filters .column-menu');
      menu.open=true;
      menu.querySelector('summary').focus();
    };
    one('[data-update]').onclick=()=>{
      byId('km-data').open=true;
      byId('km-data').scrollIntoView({block:'center'});
      status.textContent='Choose a newer saved report or import updated measurements.';
    };
    function choose(b){
      rowButton=b;
      quick.querySelector('output').textContent='';
      popup.querySelector('strong').textContent=quick.elements.list?'Choose or create a list':'Create a first list';
      popup.showModal();
      quick.elements.new_list.focus();
    }
    change.onclick=()=>choose(null);
    async function save(b,name,fresh){
      if(!name){quick.querySelector('output').textContent='Enter a list name.';return;}
      if(!b && !fresh){active=name;localStorage.setItem(listKey,name);showList();popup.close();return;}
      if(!b){quick.querySelector('output').textContent='Choose a saved list here. Use Send keywords to create another.';return;}
      b.disabled=true;
      quick.querySelector('button').disabled=true;
      const form=new URLSearchParams();
      for(const field of ['token','project','catalog']) form.set(field,basket.elements[field].value);
      form.set('row',b.dataset.plus);
      form.set(fresh?'new_list':'list',name);
      if(quick.elements.list_market)form.set('list_market',quick.elements.list_market.value);
      try{
        const reply=await fetch(basket.action,{method:'POST',body:form});
        if(!reply.ok) throw Error((await reply.json().catch(()=>({}))).detail||'Check the list name and market.');
        const url=new URL(reply.url);
        if(url.pathname!=='/seo/saved-keywords')throw Error('Cannot verify save.');
        active=url.searchParams.get('list')||name;
        localStorage.setItem(listKey,active);
        if(fresh){
          let existing=quick.elements.list;
          if(!existing){existing=el('select','');existing.name='list';existing.setAttribute('aria-label','Existing list');quick.prepend(existing);}
          existing.add(new Option(active,active,true,true));
          quick.elements.new_list.value='';
        }
        popup.close();showList();
        b.textContent='✓';
        status.textContent=active+' · '+url.searchParams.get('notice');
      }catch(err){
        active='';localStorage.removeItem(listKey);
        if(!popup.open)choose(b);
        quick.querySelector('output').textContent=err.message;
      }finally{b.disabled=false;quick.querySelector('button').disabled=false;}
    }
    for(const b of all('[data-plus]')) b.onclick=()=>active?save(b,active,false):choose(b);
    quick.onsubmit=e=>{
      e.preventDefault();
      const fresh=quick.elements.new_list.value.trim();
      save(rowButton,fresh||quick.elements.list?.value,Boolean(fresh));
    };
    const number=n=>typeof n==='number'?n.toLocaleString('en-US'):'—';
    function pair(parent,label,value,href){
      const item=el('div','');item.className='km-pair';
      const text=el(href?'a':'bdi',label);
      if(href && /^https?:\/\//i.test(href)){text.href=href;text.rel='noopener noreferrer';text.target='_blank';}
      item.append(text,el('span',value));parent.append(item);
    }
    let currentTerm,requestId=0;
    const result=one('[data-results]');
    const notice=one('[data-google-status]');
    const key=()=> 'km-observation:'+JSON.stringify([config.project,basket.elements.catalog.value,currentTerm]);
    function observation(record){
      result.replaceChildren();
      result.append(el('small','Google · browser observation · '+record.date));
      const ownDomain=config.site?new URL(config.site).hostname.replace(/^www\./,''):'';
      const belongs=url=>ownDomain && (new URL(url).hostname===ownDomain || new URL(url).hostname.endsWith('.'+ownDomain));
      const position=record.organic.findIndex(r=>belongs(r.url));
      if(ownDomain)result.append(el('p',ownDomain+' · '+(position<0?'Not in captured organic links':'Organic link '+(position+1))+' · '+(record.answer?(record.links.some(belongs)?'Cited in AI Overview':'No matching visible AI citation'):'AI citations unknown')));
      if(record.questions.length||record.related.length){
        const open=el('button','Review questions and related searches');
        open.type='button';
        open.onclick=()=>{mini.close();googleIdeas(currentTerm,record);};
        result.append(open);
      }
      if(record.answer){
        result.append(el('p','AI Overview · '+record.links.length+' links'),el('p',record.answer));
        for(const url of record.links)pair(result,new URL(url).hostname,'↗',url);
      } else result.append(el('p','No readable AI Overview detected.'));
      for(const [i,r] of record.organic.entries())pair(result,(i+1)+' · '+r.title,'↗',r.url);
      for(const question of record.questions)pair(result,question,'People also ask');
      for(const term of record.related)pair(result,term,'Related search');
      one('[data-live-sf]').textContent=[record.answer?'AI Overview':'',record.questions.length?'People also ask':'',record.related.length?'Related searches':''].filter(Boolean).join(', ')||'—';
    }
    async function peek(button){
      const id=++requestId;
      const url=new URL(location.href);
      url.searchParams.set('peek',button.dataset.peek);
      status.textContent='Loading overview…';
      try{
        const response=await fetch(url);
        if(!response.ok)throw Error();
        const data=await response.json();
        if(id!==requestId)return;
        status.textContent='';showList();
        const row=data.row;
        currentTerm=row.term;
        one('#km-mini header bdi').textContent=currentTerm;
        one('#km-mini header a').href=button.closest('tr').querySelector('td:nth-child(2) a').href;
        const countries=one('[data-countries]');
        countries.replaceChildren();
        for(const [country,volume] of Object.entries(data.countries))pair(countries,country,number(volume));
        if(!countries.childElementCount)pair(countries,'Catalog volume',number(row.volume));
        const metrics=one('[data-metrics]');
        metrics.replaceChildren();
        const kd=row.difficulty;
        pair(metrics,'KD',kd==null?'—':(kd>=85?'Very hard':kd>=70?'Hard':kd>=50?'Difficult':kd>=30?'Possible':kd>=15?'Easy':'Very easy')+' ('+kd+'%)');
        const capture=data.capture;
        pair(metrics,'SF',capture?.results.filter(r=>r.kind==='feature').map(r=>r.title).join(', ')||'—');
        metrics.lastChild.lastChild.dataset.liveSf='';
        pair(metrics,'Intent',row.intent||'—');
        pair(metrics,'CPC',row.cpc_usd==null?'—':'$'+row.cpc_usd);
        pair(metrics,'Trend',data.trend.length>1?data.trend.map(p=>number(p.volume)).join(' → '):'—');
        metrics.lastChild.title=data.trend.map(p=>p.date+' · '+number(p.volume)).join('\n');
        for(const name of ['questions','related']){
          const panel=one('[data-'+name+']');panel.replaceChildren();
          for(const r of data[name]){
            const next=new URL(location.pathname,location.origin);
            next.search=new URLSearchParams({project:config.project,catalog:basket.elements.catalog.value,seed:r.term,mode:'broad'});
            pair(panel,r.term,number(r.volume),next.href);
          }
          if(!data[name].length)panel.textContent='No matching catalog rows';
        }
        result.replaceChildren();
        notice.textContent='';
        if(capture){
          result.append(el('small',[capture.observed_at,capture.requested_market,capture.device,capture.status].join(' · ')));
          for(const r of capture.results)pair(result,(r.kind==='organic'?r.rank:r.kind)+' · '+(r.title||r.url),'↗',r.url);
        }else result.textContent='No saved Google results in this scope.';
        const last=localStorage.getItem(key());
        if(last)observation(JSON.parse(last));
        result.append(el('small','Page AS · Ref. Domains · Keywords — no comparable source'));
        mini.showModal();
      }catch{status.textContent='Could not load this overview. Reload the catalog and try again.';}
    }
    for(const b of all('[data-peek]'))b.onclick=()=>peek(b);
    const google=one('[data-google]');
    google.onclick=()=>{
      const url=new URL('https://www.google.com/search');
      url.searchParams.set('q',currentTerm);
      if(config.market)url.searchParams.set('gl',config.market.toLowerCase());
      if(config.language)url.searchParams.set('hl',config.language);
      window.open(url.href,'_blank','noopener,noreferrer');
      notice.textContent='With the Sherlock browser helper installed, click its icon in the Google tab to return visible results.';
    };
    document.addEventListener('sherlock-google',e=>{
      if(!mini.open)return;
      try{
        const record=JSON.parse(e.detail);
        if(record.query!==currentTerm)throw Error();
        observation(record);
        localStorage.setItem(key(),JSON.stringify(record));
        notice.textContent='Saved in this browser. Region and device not verified.';
      }catch{notice.textContent='Check that the Google search matches the open keyword.';}
    });
  }
}
