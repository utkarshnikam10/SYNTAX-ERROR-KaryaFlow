// The API supplies tenant-scoped, ordered rows. Insert record values as text.
function el(tag, className, ...children) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  node.append(...children);
  return node;
}

function link(path, label, css = "ops-link") {
  const anchor = el("a", css, label);
  anchor.href = path;
  return anchor;
}

function glyph(id) {
  const ns = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(ns, "svg");
  svg.setAttribute("class", "icon");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(ns, "use");
  use.setAttribute("href", "/static/icons/instruments.svg#" + id);
  svg.append(use);
  return svg;
}

function sectionHead(title, control) {
  const head = el("header", "ops-heading", el("h2", "", title));
  if (control) head.append(control);
  return head;
}

function statusChip(label) {
  const chip = el("span", "ops-status", label);
  if (["Complete", "Completed", "Recorded", "Available", "Prepared"].includes(label)) chip.classList.add("positive");
  if (["Awaiting confirmation", "Draft", "In production", "Low stock"].includes(label)) chip.classList.add("pending");
  return chip;
}

function ratio(part, total) {
  return total ? Math.min(100, Math.max(0, 100 * part / total)) : 0;
}

function meter(part, total, name) {
  const bar = el("meter", "ops-meter");
  bar.setAttribute("aria-label", name);
  bar.max = total || 1;
  bar.value = part;
  return bar;
}

function metric(label, value) {
  return el("div", "ops-figure", el("dt", "", label), el("dd", "", value));
}

function progressSummary(summary, number) {
  const label = "Order completion";
  const remaining = number.format(summary.open_units);
  const percent = ratio(summary.produced, summary.ordered);
  const open = number.format(summary.active_orders) + " open work " + (summary.active_orders === 1 ? "order" : "orders");
  const body = el("section", "ops-book",
    sectionHead(label, link("/orders/", open)),
    el("div", "ops-book-count", el("strong", "", number.format(summary.produced)),
      el("span", "", "of " + number.format(summary.ordered) + " ordered units produced")),
  );
  body.append(meter(summary.produced, summary.ordered, label));
  body.append(el("div", "ops-axis", el("span", "", percent.toFixed(1) + "% complete"),
    el("span", "", remaining + " units remaining")));
  return body;
}

function disposition(summary, number, stock = false) {
  const { accepted, rejected, available, reserved } = summary;
  const total = stock ? available + reserved : accepted + rejected;
  const first = stock ? available : accepted;
  const second = stock ? reserved : rejected;
  const title = stock ? "Finished stock" : "Quality disposition";
  const captions = stock ? ["Available", "Reserved"] : ["Accepted", "Rejected"];
  const panel = el("section", "ops-split" + (stock ? " stock" : ""),
    sectionHead(title), el("div", "ops-split-value",
      el("strong", "", stock ? number.format(total) : total ? ratio(accepted, total).toFixed(1) + "%" : "—"),
      el("small", "", stock ? "units on hand" : total ? "quality yield" : "awaiting inspection")),
  );
  const bar = el("div", "ops-share");
  bar.setAttribute("aria-hidden", "true");
  if (total) {
    const portion = el("i", "");
    portion.style.width = ratio(first, total) + "%";
    bar.classList.add("has-data");
    bar.append(portion);
  }
  panel.append(bar, el("dl", "ops-pair", metric(captions[0], number.format(first)), metric(captions[1], number.format(second))));
  return panel;
}

function lifecycle(summary, format) {
  const panel = el("section", "ops-flow", sectionHead("Production lifecycle"));
  const list = el("ol", "ops-flow-list");
  const stages = [
    ["factory", "Production", "/production/", format.number.format(summary.produced), "units made"],
    ["quality", "Quality control", "/quality/", format.number.format(summary.accepted), "units accepted"],
    ["truck", "Dispatch", "/dispatch/", format.number.format(summary.pending_dispatches),
      summary.pending_dispatches === 1 ? "prepared dispatch" : "prepared dispatches"],
    ["invoice", "Billing", "/billing/", format.rupee.format(summary.invoice_total), "in draft invoices"],
  ];
  for (const [icon, name, path, amount, context] of stages) {
    const anchor = link(path, "", "ops-stage");
    anchor.append(el("span", "ops-stage-name", glyph(icon), name),
      el("strong", "", amount), el("small", "", context));
    list.append(el("li", "", anchor));
  }
  panel.append(list);
  return panel;
}

const emptyCopy = {
  orders: ["No work orders", "Add an order to set the production limit and agreed selling rate."],
  quality: ["No inspections yet", "Confirm a production update to record its accepted and rejected pieces."],
  production: ["No batches recorded", "Report a produced quantity and its rejected count in the voice workspace."],
  inventory: ["No finished stock balances", "A confirmed production batch adds accepted pieces to its product balance."],
  dispatch: ["No dispatch reservations", "Ask to prepare dispatch when recording production, then confirm the plan."],
  billing: ["No draft invoices", "Include an invoice draft in a production update to bill accepted pieces at the order rate."],
  audit: ["No workflow events", "Review a production instruction to see its original wording, plan and decisions here."],
  customers: ["No customer records", "Work orders and invoice drafts use the workshop’s customer catalogue."],
};

function emptyState(screen) {
  const [heading, detail] = emptyCopy[screen] || ["No records", "Recorded activity will appear here."];
  const empty = el("div", "ops-empty", el("h3", "", heading), el("p", "", detail));
  if (["production","quality","inventory","dispatch","billing","audit"].includes(screen))
    empty.append(link("/", "Open voice workspace"));
  return empty;
}

function eventDetail(kind, detail) {
  if (kind === "Action Completed") {
    const labels = {
      RECORD_PRODUCTION: "Production batch recorded",
      RECORD_QUALITY: "Quality inspection recorded",
      UPDATE_INVENTORY: "Finished stock updated",
      RESERVE_DISPATCH: "Accepted pieces reserved for dispatch",
      CREATE_INVOICE_DRAFT: "Invoice draft created",
    };
    return labels[detail] || detail;
  }
  return detail;
}

function recentActivity(section) {
  const panel = el("section", "ops-panel ops-activity",
    sectionHead("Recent operational events", link("/audit/", "Audit history")));
  if (!section.rows.length) {
    panel.append(emptyState("audit"));
    return panel;
  }
  const list = el("ol", "ops-event-list");
  for (const [time, job, , event, detail] of section.rows.slice(0, 5)) {
    list.append(el("li", "", el("div", "", el("strong", "", event), el("span", "", job)),
      el("p", "", eventDetail(event, detail)), el("small", "", time)));
  }
  panel.append(list);
  return panel;
}

function recentWorkflows(flows) {
  const panel = el("section", "ops-panel ops-recent", sectionHead("Recent workflows"));
  if (!flows.length) {
    panel.append(el("p", "ops-caption", "A reviewed instruction appears here with its current status."));
    return panel;
  }
  const list = el("ul", "");
  for (const flow of flows) {
    list.append(el("li", "", el("div", "", el("strong", "", "Job " + flow.job),
      el("small", "", flow.id.split("-")[0] + " · " + flow.created_at)), statusChip(flow.status)));
  }
  panel.append(list);
  return panel;
}

function orderSummary(s, format) {
  return el("dl", "ops-summary", metric("Open work orders", format.number.format(s.active_orders)),
    metric("Ordered units", format.number.format(s.ordered)), metric("Remaining to make", format.number.format(s.open_units)));
}

function documentSummary(s, format) {
  return el("section", "ops-invoice-total",
    el("div", "", el("h2", "", "Draft subtotal"), el("strong", "", format.rupee.format(s.invoice_total))),
    el("dl", "", metric("Active drafts", format.number.format(s.draft_count))));
}

function auditTrail(section) {
  const panel = el("section", "ops-panel ops-audit",
    sectionHead("Workflow history"), el("p", "ops-caption", "Most recent 50 events, grouped by instruction."));
  if (!section.rows.length) {
    panel.append(emptyState("audit"));
    return panel;
  }
  const groups = new Map();
  section.rows.forEach((row, index) => {
    const id = section.group_ids[index];
    if (!groups.has(id)) groups.set(id, []);
    groups.get(id).push(row);
  });
  let first = true;
  for (const [id, rows] of groups) {
    const latest = rows[0];
    const details = el("details", "ops-case");
    details.open = first;
    first = false;
    details.append(el("summary", "", el("span", "", el("b", "", latest[1]),
      el("small", "", "Workflow " + latest[2] + " · " + latest[0])), statusChip(latest[3])));
    const transcript = section.instructions[id];
    if (transcript) details.append(el("blockquote", "", el("small", "", "Original instruction"), transcript));
    const list = el("ol", "ops-timeline");
    for (const [time, , , kind, detail] of [...rows].reverse()) {
      list.append(el("li", "", el("div", "", el("strong", "", kind), el("small", "", time)), el("p", "", eventDetail(kind, detail))));
    }
    details.append(list);
    panel.append(details);
  }
  return panel;
}

const ledgerNames = {
  orders: "Work order register", quality: "Batch inspections", inventory: "Product balances",
  billing: "Invoice register", production: "Production batches", dispatch: "Dispatch reservations",
  customers: "Customer accounts", analytics: "Operating indicators",
};

function recordCell(screen, row, column, header, format) {
  const value = row[column];
  if (["Status", "Outcome", "Availability"].includes(header)) return el("td", "", statusChip(value));
  if (screen === "orders" && header === "Made") {
    const label = format.number.format(value) + " / " + format.number.format(row[3]);
    return el("td", "ops-progress-cell", label, meter(value, row[3], row[0] + " progress"));
  }
  if (column === 0) {
    const th = el("th", "", value);
    th.scope = "row";
    return th;
  }
  return el("td", header === "Subtotal" ? "ops-money" : "", String(value));
}

function ledger(screen, state, format) {
  const section = state.sections[screen];
  const canManage = screen === "orders" && ["Owner","Supervisor"].includes(state.role);
  const panel = el("section", "ops-panel ops-ledger",
    sectionHead(ledgerNames[screen] || section.title, canManage ? link("/orders/manage/", "Manage orders", "secondary compact") : null));
  if (!section.rows.length) {
    panel.append(emptyState(screen));
    return panel;
  }
  const billing = screen === "billing";
  const headings = billing ? [...section.columns, "Document"] : section.columns;
  const wrapper = el("div", "table-wrap");
  wrapper.tabIndex = 0;
  wrapper.setAttribute("role", "region");
  wrapper.setAttribute("aria-label", section.title + " records");
  const table = el("table", "records ops-table");
  const titleRow = el("tr", "");
  for (const column of headings) {
    const th = el("th", "", column);
    th.scope = "col";
    titleRow.append(th);
  }
  table.append(el("thead", "", titleRow));
  const body = el("tbody", "");
  section.rows.forEach((row, index) => {
    const tr = el("tr", "");
    row.forEach((_, i) => tr.append(recordCell(screen, row, i, section.columns[i], format)));
    if (billing) {
      const attachment = section.links?.[index];
      const cell = el("td", "");
      if (attachment && /^\/billing\/drafts\/[a-f0-9-]{36}\/pdf\/$/.test(attachment.url)) {
        const pdf = link(attachment.url, "Download PDF", "ops-link ops-document");
        pdf.setAttribute("aria-label", attachment.label);
        cell.append(pdf);
      }
      tr.append(cell);
    }
    body.append(tr);
  });
  table.append(body);
  wrapper.append(table);
  panel.append(wrapper);
  return panel;
}

export function renderOperations(screen, state, format) {
  const body = el("div", "ops-page");
  const s = state.summary;
  if (screen === "overview") {
    body.append(progressSummary(s, format.number), lifecycle(s, format),
      el("div", "ops-comparison", disposition(s, format.number), disposition(s, format.number, true)),
      el("div", "ops-history-pair", recentActivity(state.sections.audit), recentWorkflows(state.recent)));
  } else if (screen === "audit") {
    body.append(auditTrail(state.sections.audit));
  } else {
    if (screen === "orders") body.append(orderSummary(s, format));
    if (screen === "billing") body.append(documentSummary(s, format));
    if (screen === "quality") body.append(disposition(s, format.number));
    if (screen === "inventory") body.append(disposition(s, format.number, true));
    body.append(ledger(screen, state, format));
  }
  return body;
}
