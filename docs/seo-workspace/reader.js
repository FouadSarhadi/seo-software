/* Offline documentation reader. All report content comes from the frozen inventory. */
"use strict";

const spec = SEO_INVENTORY;
const main = document.querySelector("#content");
const sidebar = document.querySelector("#sidebar");
const familyById = new Map(spec.families.map(f => [f.id, f]));
const screenById = new Map(spec.screens.map(s => [s.id, s]));
const actions = new Map(spec.actions.map(a => [a.id, a]));
let menuVersion = 0;

function node(tag, text, className) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (className) el.className = className;
  return el;
}

function link(label, href, current = false) {
  const a = node("a", label);
  a.href = href;
  if (current) a.setAttribute("aria-current", "page");
  return a;
}

function table(headers, rows) {
  const box = node("div", undefined, "tablewrap");
  const t = node("table");
  const header = t.createTHead().insertRow();
  headers.forEach(h => header.append(node("th", h)));
  const body = t.createTBody();
  for (const values of rows) {
    const row = body.insertRow();
    for (const value of values) {
      const cell = row.insertCell();
      if (value instanceof Node) cell.append(value);
      else cell.textContent = value;
    }
  }
  box.append(t);
  return box;
}

function fold(title, child) {
  const details = node("details");
  details.append(node("summary", title), child);
  return details;
}

function fields(entries) {
  const dl = node("dl");
  for (const [title, value] of entries) dl.append(node("dt", title), node("dd", value));
  return dl;
}

function renderMenu(selected) {
  sidebar.replaceChildren();
  const label = node("label", "Reference sidebar ");
  const select = node("select");
  spec.navVariants.forEach((_, i) => select.add(new Option("Variant " + (i + 1), i)));
  select.value = menuVersion;
  select.addEventListener("change", () => {
    menuVersion = Number(select.value);
    renderMenu(selected);
    sidebar.querySelector("select").focus();
  });
  label.append(select);
  sidebar.append(label);
  for (const [group, items] of spec.navVariants[menuVersion]) {
    sidebar.append(node("b", group));
    for (const name of items) {
      const id = spec.familyByMenu[name];
      sidebar.append(link(name, "#" + id, selected === id));
    }
  }
}

function wire(screen) {
  const board = node("div", undefined, "board");
  const sample = spec.wires[String(screen.id)];
  if (sample) {
    board.append(node("strong", sample.caption), node("section", sample.head));
    const cards = node("div", undefined, "cards");
    for (const [label, value] of sample.cards) {
      const card = node("div", label);
      card.append(node("strong", value));
      cards.append(card);
    }
    board.append(cards, table(sample.headers, sample.rows), node("p", sample.note));
  }
  for (const [i, zone] of screen.zones.entries()) {
    const area = node("section");
    area.append(node("small", ["Header and scope", "Summary and controls", "Detail and drill-down"][i]), node("div", zone));
    board.append(area);
  }
  return board;
}

function renderFamily(family, screen) {
  const tabs = node("nav", undefined, "tabs");
  for (const id of family.screens) {
    tabs.append(link(screenById.get(id).title, "#screen-" + id, screen?.id === id));
  }
  main.append(node("small", family.scope + " scope · reference specification"),
    node("h1", family.label), tabs);
  if (screen) {
    main.append(node("p", screen.grade + " · sidebar variant " + screen.navVariant, "meta"),
      node("h2", "Annotated layout"), wire(screen), node("h2", "Report contract"),
      fields([["Analyst task", screen.job], ["Inputs still needed", screen.data], ["Proposed acceptance", screen.test]]));
    if (screen.columns.length) {
      const columns = node("div", undefined, "tags");
      screen.columns.forEach(c => columns.append(node("span", c)));
      main.append(fold("Captured table headings across report widgets", columns));
    }
    main.append(fold("Named controls and candidate operations (" + screen.controls.length + ")",
      table(["Captured or normalized label", "Proposed binding"], screen.controls.map(([label, id]) =>
        [label, link(actions.get(id).label, "#action-" + id)]))),
      fold("Find the original capture", fields([["Archive-relative path", screen.capture],
        ["Searchable text", screen.witness], ["SHA-256", screen.sha256]])));
  }
  main.append(node("h2", "Workspace behavior"),
    fields([["Layout and local tabs", family.layout], ["Action or acceptance", family.action], ["Owning backend work", family.operation]]));
  const contracts = node("div", undefined, "tabs");
  family.actions.forEach(id => contracts.append(link(actions.get(id).label, "#action-" + id)));
  main.append(contracts);
  const sources = node("ul");
  family.sources.forEach(path => {
    const li = node("li");
    li.append(link(path, "../../" + path));
    sources.append(li);
  });
  family.manuals.forEach(([label, url]) => {
    const li = node("li");
    li.append(link(label, url));
    sources.append(li);
  });
  if (sources.childElementCount) main.append(node("h2", "DS code and reference manuals"), sources);
}

function destination(id, label) {
  if (familyById.has(id)) return link(label || familyById.get(id).label, "#" + id);
  return link(label || spec.details[id], "#detail-" + id);
}

function renderJourneys() {
  main.append(node("h1", "Analyst journeys"), node("p", "Each step specifies a source, an operation and a result. Open an operation for the input identities, return context and failure case."));
  for (const flow of spec.journeys) {
    main.append(node("h2", flow.title), table(["From", "Action", "To", "Expected result"],
      flow.steps.map(([from, action, to, check]) => [destination(from), link(actions.get(action).label, "#action-" + action), destination(to), check])));
  }
}

function renderAction(action) {
  main.append(link("All action contracts", "#contracts"), node("h1", action.label),
    node("p", "Proposed DS contract. Existing implementation anchors are identified in the owner field."),
    fields([["Trigger", action.trigger], ["Required inputs", action.inputs], ["Owner", action.owner],
      ["Result and return context", action.output], ["Acceptance or unresolved detail", action.check]]));
}

function contracts() {
  main.append(node("h1", "Action contracts"), table(["Action", "Input identities", "Operation owner"], spec.actions.map(a =>
    [link(a.label, "#action-" + a.id), a.inputs, a.owner])), node("h2", "Metric contracts"),
    table(["Metric", "Grain", "Source", "Method", "Acceptance"], spec.metrics.map(m => [m.metric,m.grain,m.source,m.method,m.acceptance])));
}

function baseline() {
  const controls = spec.screens.flatMap(s => s.controls);
  const count = controls.filter(([, id]) => id === "inspect-control").length;
  let nav = new Set();
  spec.navVariants.forEach(groups => groups.forEach(([, names]) => names.forEach(name => nav.add(name))));
  main.append(node("h1", "Coverage and evidence"),
    node("p", "Frozen from the December 2026 SEO archive and DS commit " + spec.baseline + ". The reference counts below measure specification coverage. Implementation tests begin in Phase 2."),
    table(["Measure", "Frozen units", "Acceptance in implementation"], [
      ["Navigation", nav.size + " distinct sidebar destinations; " + spec.navVariants.length + " observed variants", "Label, order, grouping, active state, destination and return context agree with the chosen reference."],
      ["Layout", spec.screens.length + " captured states", "Compare rendered reference and DS at the same viewport, zoom and data state. Classify deliberate differences and unobserved controls."],
      ["Named control inventory", controls.length + " per-state normalized labels; " + count + " need control-specific evidence", "Every named control gets an evidence-backed outcome. Proposed bindings and named controls in static HTML do not count as working interactions."],
      ["Core workflows", spec.journeys.length + " journeys / " + spec.journeys.reduce((n, j) => n + j.steps.length, 0) + " transitions", "Carry data, projects and filters across every step. Repeat with a second compatible input; reconcile UI and export."],
      ["Metric contracts", spec.metrics.length + " metric definitions", "Measure each calculation on known inputs. Track population, source, date, location and depth separately."]]),
    node("h2", "Evidence grades"), node("p", "A capture establishes markup and displayed values at save time. A manual establishes documented behavior. Wireframes, routes and action bindings are DS proposals. Gated, unavailable or unobserved states remain explicit."),
    node("h2", "Scope of the control count"), node("p", "Counts cover named form controls and role-based buttons, tabs, menus and checkboxes in the parsed report body. Repeat row controls and dynamic topic labels are grouped. Hidden dialogs, script-only actions, unnamed icons and navigation links outside that extraction need visual review. Screen zones and local tab specifications supplement the extracted list."),
    node("h2", "Unresolved checks"), table(["Area", "Unknown", "Next observation"], spec.openQuestions),
    node("h2", "Reference sidebar differences"),
    table(["Variant", "Captured views", "Navigation differences"], spec.navVariants.map((groups,i) => [i+1,spec.screens.filter(s=>s.navVariant===i+1).length,groups.filter(([k])=>["Off-Page Optimization","Link Building","Content Ideas","Other"].includes(k)).map(([k,n])=>k+" → "+n.join(", ")).join(" · ")])));
}

function render() {
  const route = location.hash.slice(1) || "screen-40";
  let screen = route.startsWith("screen-") ? screenById.get(Number(route.slice(7))) : null;
  const family = screen ? spec.families.find(f => f.screens.includes(screen.id)) : familyById.get(route);
  main.replaceChildren();
  if (family) {
    screen ??= screenById.get(family.screens[0]);
    renderFamily(family, screen);
  } else if (route === "baseline") baseline();
  else if (route === "contracts") contracts();
  else if (route === "journeys") renderJourneys();
  else if (route.startsWith("action-") && actions.has(route.slice(7))) renderAction(actions.get(route.slice(7)));
  else if (route.startsWith("detail-") && spec.details[route.slice(7)]) {
    const id = route.slice(7);
    main.append(node("h1", spec.details[id]), node("p", "Proposed DS detail state · analyst journey handoff"));
    for (const flow of spec.journeys) for (const [from, action, to, check] of flow.steps) {
      if (from === id || to === id) main.append(node("p", check), link(actions.get(action).label, "#action-" + action));
    }
    main.append(node("p"), link("Back to journey specification", "#journeys"));
  } else {
    main.append(node("h1", "Unknown reference"), link("Open the screen inventory", "#screen-40"));
  }
  renderMenu(family?.id);
  document.title = main.querySelector("h1").textContent + " · SEO workspace specification";
}

window.addEventListener("hashchange", () => { render(); main.focus({preventScroll:true}); window.scrollTo(0,0); });
render();
