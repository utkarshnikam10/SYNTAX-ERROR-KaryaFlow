import { renderOperations } from "./operations.js";
import { SignalInstrument } from "./instrument.js";
import { VoiceInput } from "./speech.js";
import { initVoiceGuide } from "./voice-guide.js";

const byId = (id) => document.getElementById(id);
const icons = "/static/icons/instruments.svg";
let screen = document.body.dataset.screen;
const number = new Intl.NumberFormat("en-IN");
const rupee = new Intl.NumberFormat("en-IN", {
  style: "currency",
  currency: "INR",
  maximumFractionDigits: 2,
  minimumFractionDigits: 0,
});
const esc = (value) =>
  String(value ?? "").replace(
    /[&<>"']/g,
    (char) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        char
      ],
  );
const iconNames = {
  dashboard: "grid",
  inventory: "box",
  dispatch: "truck",
  billing: "invoice",
  customers: "people",
};
const icon = (name) =>
  '<svg class="icon" aria-hidden="true"><use href="' +
  icons +
  "#" +
  (iconNames[name] || name) +
  '"></use></svg>';
const screens = [
  ["overview", "Command Centre", "dashboard"],
  ["voice", "Voice Workspace", "wave"],
  ["orders", "Work Orders", "orders"],
  ["production", "Production", "factory"],
  ["quality", "Quality Control", "quality"],
  ["inventory", "Inventory", "inventory"],
  ["dispatch", "Dispatch", "dispatch"],
  ["billing", "Billing", "billing"],
  ["customers", "Customers", "customers"],
  ["analytics", "Business Intelligence", "chart"],
  ["audit", "Audit History", "note"],
];
const steps = [
  ["RECORD_PRODUCTION", "Production", "factory"],
  ["RECORD_QUALITY", "Quality", "quality"],
  ["UPDATE_INVENTORY", "Inventory", "inventory"],
  ["RESERVE_DISPATCH", "Dispatch", "dispatch"],
  ["CREATE_INVOICE_DRAFT", "Billing", "billing"],
];
const heroStates = {
  idle: ["Speak a work update.", "काम का अपडेट बोलें।"],
  waiting: ["Opening the mic.", "माइक खुल रहा है।"],
  listening: ["Listening to you.", "आपकी बात सुन रहे हैं।"],
  processing: ["Checking your update.", "आपका अपडेट जाँच रहे हैं।"],
  clarify: ["One more detail.", "एक जानकारी और चाहिए।"],
  review: ["Review your plan.", "अपना प्लान जाँचें।"],
  success: ["Update received.", "जवाब मिल गया।"],
  error: ["Check your input.", "अपना इनपुट जाँचें।"],
};
const heroPrompts = {
  idle: ["Say the work order number and your update, or ask about stock.", "जॉब नंबर के साथ अपना अपडेट बोलें या स्टॉक के बारे में पूछें।"],
  waiting: ["Allow microphone access in your browser.", "ब्राउज़र में माइक इस्तेमाल करने की अनुमति दें।"],
  listening: ["Speak naturally. Your words will appear below.", "अपना निर्देश बोलें। आपके शब्द नीचे दिखेंगे।"],
  processing: ["Reading your instruction and checking the current work order.", "आपका निर्देश और जॉब की जानकारी जाँची जा रही है।"],
  clarify: ["Answer the question below, or edit your transcript.", "नीचे दिए सवाल का जवाब दें या अपने शब्द ठीक करें।"],
  review: ["Check the quantities and actions, then confirm or correct the plan.", "संख्याएँ और काम जाँचें, फिर प्लान कन्फर्म करें या सुधार बताएं।"],
  success: ["See the result below or start another instruction.", "नीचे नतीजा देखें या अगला निर्देश दें।"],
  error: ["See the message below. You can retry or type your instruction.", "नीचे संदेश देखें। फिर से बोलें या अपना निर्देश लिखें।"],
};
let state;
let workflow = null;
let orderDraft = null;
let voiceTurn = 0;
let voiceSessionStarted = false;
let selectedJob = null;
let lookupRevision = 0;
let busy = false;
let retryVoice = false;
let voice;
let playSpokenGuide;
let lastFeedback = ["idle", "Standby"];

function renderNavigation() {
  const current =
    screens.find(([slug]) => slug === screen)?.[1] ?? "Voice Workspace";
  document.title = "KaryaFlow · " + current;
  byId("crumb-page").textContent = current;
  const groups = [screens.slice(0, 2), screens.slice(2, 9), screens.slice(9)];
  byId("nav-links").innerHTML = groups
    .map(
      (group, i) =>
        '<div class="nav-group"><span class="nav-group-title">' +
        ["Workspace", "Operations", "Insights"][i] +
        "</span>" +
        group
          .map(
            ([slug, label, sign]) =>
              '<a class="nav-link' +
              (screen === slug ? ' active" aria-current="page' : "") +
              '" href="' +
              (slug === "voice" ? "/" : "/" + slug + "/") +
              '" title="' +
              label +
              '" aria-label="' +
              label +
              '">' +
              icon(sign) +
              "<span>" +
              label +
              "</span></a>",
          )
          .join("") +
        "</div>",
    )
    .join("");
}

function navigation() {
  renderNavigation();
  byId("workspace-date").textContent = new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    day: "2-digit",
    month: "short",
    year: "numeric",
  }).format(new Date());
  const small = matchMedia("(max-width: 1000px)");
  const toggle = byId("rail-toggle");
  const rail = byId("nav-rail");
  const page = document.querySelector(".page");
  function closeDrawer(restore = false) {
    const wasOpen = document.body.classList.contains("nav-open");
    document.body.classList.remove("nav-open");
    byId("drawer-backdrop").hidden = true;
    page.inert = false;
    toggle.setAttribute(
      "aria-expanded",
      String(
        !small.matches && !document.body.classList.contains("rail-compact"),
      ),
    );
    if (restore && wasOpen) toggle.focus();
  }
  toggle.addEventListener("click", () => {
    if (!small.matches) {
      const compact = document.body.classList.toggle("rail-compact");
      toggle.setAttribute("aria-expanded", String(!compact));
      return;
    }
    document.body.classList.add("nav-open");
    page.inert = true;
    byId("drawer-backdrop").hidden = false;
    toggle.setAttribute("aria-expanded", "true");
    byId("rail-close").focus();
  });
  byId("drawer-backdrop").addEventListener("click", () => closeDrawer(true));
  byId("rail-close").addEventListener("click", () => closeDrawer(true));
  document.addEventListener("keydown", (event) => {
    if (!document.body.classList.contains("nav-open")) return;
    if (event.key === "Escape") closeDrawer(true);
    if (event.key !== "Tab") return;
    const focusable = [...rail.querySelectorAll("a,button")];
    if (event.shiftKey && document.activeElement === focusable[0]) {
      event.preventDefault();
      focusable.at(-1).focus();
    } else if (!event.shiftKey && document.activeElement === focusable.at(-1)) {
      event.preventDefault();
      focusable[0].focus();
    }
  });
  small.addEventListener("change", () => closeDrawer());
  closeDrawer();
}

function showScreen(slug, push = true) {
  if (!screens.some(([key]) => key === slug)) return;
  if (screen !== slug && push)
    history.pushState(null, "", slug === "voice" ? "/" : "/" + slug + "/");
  screen = document.body.dataset.screen = slug;
  const isVoice = slug === "voice";
  byId("voice-view").hidden = !isVoice;
  byId("module-header").hidden = byId("module-view").hidden = isVoice;
  renderNavigation();
  if (state) renderState();
  byId(isVoice ? "content" : "page-title").focus({preventScroll: true});
  window.scrollTo(0, 0);
}

function setConnected(online) {
  const connection = byId("connection");
  connection.dataset.status = online ? "online" : "offline";
  connection.innerHTML =
    "<i></i> " + (online ? "Connected" : "Connection issue");
}

function csrf() {
  return document.querySelector("[name=csrfmiddlewaretoken]").value;
}

async function request(path, data) {
  const options = { headers: { Accept: "application/json" } };
  if (data !== undefined) {
    options.method = "POST";
    options.headers["Content-Type"] = "application/json";
    options.headers["X-CSRFToken"] = csrf();
    options.body = JSON.stringify(data);
  }
  const response = await fetch(path, options);
  let body;
  try {
    body = await response.json();
  } catch {
    throw new Error(
      "The server sent an unexpected response. Reload and try again.",
    );
  }
  if (!response.ok)
    throw new Error(
      body.message || "The server could not complete this request.",
    );
  return body;
}

async function refreshState() {
  try {
    state = await request("/api/state/");
    setConnected(true);
    byId("global-error").hidden = true;
    renderState();
  } catch (error) {
    setConnected(false);
    const alert = byId("global-error");
    alert.hidden = false;
    alert.textContent = error.message + " ";
    const retry = document.createElement("button");
    retry.className = "secondary";
    retry.type = "button";
    retry.textContent = "Retry";
    retry.onclick = refreshState;
    alert.append(retry);
  }
}

function renderState() {
  byId("org-name").textContent = state.organization;
  byId("profile-name").textContent = state.role;
  if (screen === "voice") {
    const suggestions = state.sections.orders.rows.map(([label, , product]) => {
      const option = document.createElement("option");
      option.value = label.replace(/^Job /, "");
      option.label = product;
      return option;
    });
    byId("order-options").replaceChildren(...suggestions);
    byId("manage-orders").hidden = !["Owner", "Supervisor"].includes(state.role);
    renderJob();
  } else renderModule();
}

function renderJob() {
  const job = selectedJob ?? state?.job;
  renderExamples(job);
  const target = byId("job-context");
  if (activeOrderDraft()) {
    const title = orderDraft.number ? "Job " + orderDraft.number : "Work order";
    target.innerHTML = '<div class="job-top"><strong>' + esc(title) +
      '</strong><span class="status-chip">' + (orderDraft.mode === "edit" ? "Proposed edit" : "New order") +
      '</span></div><p class="job-product">Review the order details in the execution plan.</p>';
    return;
  }
  if (!job) {
    target.innerHTML = '<p class="empty-text">No work orders available.</p>';
    return;
  }
  const percent = Math.max(
    0,
    Math.min(100, job.ordered ? (job.produced * 100) / job.ordered : 0),
  );
  target.innerHTML =
    '<div class="job-top"><strong>Job ' +
    esc(job.number) +
    '</strong><span class="status-chip"><i></i>' +
    esc(job.status) +
    '</span></div><p class="job-product">' +
    esc(job.product) +
    '</p><dl class="job-meta"><div><dt>Customer</dt><dd>' +
    esc(job.customer) +
    '</dd></div><div><dt>Agreed unit rate</dt><dd class="numeric">' +
    esc(rupee.format(job.rate)) +
    '</dd></div><div><dt>Remaining</dt><dd class="numeric">' +
    esc(number.format(job.remaining)) +
    ' units</dd></div></dl><div class="job-progress"><span>Production progress</span><strong>' +
    esc(number.format(job.produced)) +
    " / " +
    esc(number.format(job.ordered)) +
    '</strong></div><div class="progress-track" role="progressbar" aria-label="Production progress" aria-valuemin="0" aria-valuemax="100" aria-valuenow="' +
    Math.round(percent) +
    '"><span style="width:' +
    percent +
    '%"></span></div>';
}

function orderLookupEnabled() {
  return !busy && !activeOrderDraft() && workflow?.status !== "awaiting_confirmation";
}

function activeOrderDraft() {
  return orderDraft && ["collecting", "review"].includes(orderDraft.status);
}

function updateOrderControls() {
  const reviewing = workflow?.status === "awaiting_confirmation";
  byId("order-number").disabled = byId("open-order").disabled = !orderLookupEnabled();
  byId("order-lookup-hint").textContent = activeOrderDraft()
    ? "Finish or cancel the work order instruction before browsing another order."
    : reviewing
    ? `Reviewing Job ${workflow.job}. Confirm or cancel this plan before browsing another order.`
    : "Say the job number in your command, or open an order for examples.";
}

async function openOrder(event) {
  event.preventDefault();
  if (!orderLookupEnabled()) return;
  const input = byId("order-number");
  const jobNumber = input.value.trim();
  if (!/^\d+$/.test(jobNumber) || Number(jobNumber) < 1) {
    input.setCustomValidity("Enter a positive work order number.");
    input.reportValidity();
    return;
  }
  const revision = ++lookupRevision;
  const feedback = byId("order-lookup-status");
  feedback.textContent = `Opening Job ${jobNumber}…`;
  try {
    const { job } = await request(`/api/work-orders/${Number(jobNumber)}/`);
    if (revision !== lookupRevision) return;
    selectedJob = job;
    input.value = "";
    renderJob();
    feedback.textContent = `Opened Job ${job.number}.`;
  } catch (error) {
    if (revision === lookupRevision) feedback.textContent = error.message;
  }
}

function renderModule() {
  byId("voice-view").hidden = true;
  byId("module-view").hidden = false;
  const section = state.sections[screen];
  byId("page-title").textContent = screen === "overview" ? "Command centre" : section.title;
  byId("page-subtitle").textContent = screen === "overview"
    ? "Work in progress, finished goods and billing across your workshop."
    : section.description;
  byId("module-content").replaceChildren(renderOperations(screen, state, { number, rupee }));
}

function note(text, type, language) {
  const list = byId("conversation");
  list.querySelector(".empty-text")?.remove();
  const item = document.createElement("li");
  if (type === "KaryaFlow" || type === "Spoken readback")
    item.className = "reply";
  const label = document.createElement("small");
  label.textContent = type;
  const content = document.createElement("span");
  if (language) content.lang = language;
  content.textContent = text;
  item.append(label, content);
  list.prepend(item);
  if (list.children.length > 12) list.lastElementChild.remove();
}

function status(stateValue, label, detail = "") {
  if (!["listening", "waiting", "processing"].includes(stateValue))
    lastFeedback = [stateValue, label, detail];
  byId("stage").dataset.status = stateValue;
  byId("voice-status").innerHTML = "<i></i>" + esc(label);
  byId("voice-notice").textContent = detail;
  const lang = byId("language").value;
  const key = label === "Clarification needed" ? "clarify" : stateValue;
  const title = byId("console-title");
  title.lang = lang;
  title.textContent = (heroStates[key] || heroStates.idle)[lang === "hi-IN" ? 1 : 0];
  const helper = byId("hero-help");
  helper.lang = lang;
  helper.textContent = (heroPrompts[key] || heroPrompts.idle)[lang === "hi-IN" ? 1 : 0];
  const stop = ["waiting", "listening"].includes(stateValue);
  byId("mic").querySelector("span").textContent = stop
    ? "Cancel listening"
    : retryVoice || (stateValue === "error" && voice?.supported)
      ? "Try speaking again"
      : workflow?.status === "awaiting_confirmation" || activeOrderDraft()
        ? "Speak a response"
        : "Start speaking";
  byId("source-status").textContent =
    stateValue === "listening"
      ? "Live microphone"
      : stateValue === "waiting"
        ? "Requesting microphone access"
        : "Browser speech recognition";
  byId("module-mic").querySelector("span").textContent = stop ? "Cancel listening" : "Start speaking";
  byId("module-voice-status").textContent = detail || (stop ? label : "");
  byId("pause-voice").hidden = !voiceSessionStarted;
}

function renderExamples(job = selectedJob ?? state?.job) {
  byId("examples").closest("section").hidden = !!activeOrderDraft();
  if (activeOrderDraft()) return;
  const lang = byId("language").value;
  const hindi = lang === "hi-IN";
  const choices = [hindi
    ? ["तैयार स्टॉक देखें", "उपलब्ध और रिज़र्व पीस", "चेक फिनिश स्टॉक", "inventory"]
    : ["Check finished stock", "Available and reserved units", "Check finished stock", "inventory"]];
  if (job) {
    choices.push(hindi
      ? [`जॉब ${job.number} की स्थिति`, "कितने पीस बने और कितने बाकी हैं", `जॉब ${job.number} का स्टेटस बताओ`, "orders"]
      : [`Check Job ${job.number} progress`, "Produced and remaining units", `Show the status of Job ${job.number}`, "orders"]);
    if (job.remaining > 0) {
      const quantity = Math.min(job.remaining, 80);
      const rejected = Math.floor(quantity / 16);
      choices.unshift(hindi
        ? [`जॉब ${job.number} दर्ज करें`, "उदाहरण में अपनी सही संख्याएँ भरें", `जॉब ${job.number} के ${quantity} पीस तैयार हैं, ${rejected} रिजेक्ट हुए। डिस्पैच के लिए तैयार करो और इनवॉइस ड्राफ्ट बनाओ।`, "factory"]
        : [`Record Job ${job.number}`, "Edit the sample quantities before review", `Job ${job.number}, ${quantity} pieces ready, ${rejected} rejected. Prepare dispatch and draft an invoice.`, "factory"]);
    }
  }
  if (["Owner", "Supervisor"].includes(state?.role)) {
    choices.push(hindi
      ? ["नया वर्क ऑर्डर बनाएँ", "जॉब, ग्राहक, आइटम, मात्रा और दर बोलें", "नया वर्क ऑर्डर बनाओ", "orders"]
      : ["Create a work order", "Speak the job, customer, product, quantity and rate", "Create one work order", "orders"]);
  }
  byId("commands-title").textContent = hindi ? "एक निर्देश आज़माएँ" : "Try a command";
  byId("commands-title").lang = byId("examples").lang = lang;
  byId("examples").innerHTML = choices
    .map(
      ([title, sub, transcript, name]) =>
        '<button class="example" type="button" data-example="' +
        esc(transcript) +
        '"' + (busy ? " disabled" : "") + '><span class="example-icon">' +
        icon(name) +
        '</span><span class="example-text"><span class="example-label">' +
        esc(title) +
        "</span><small>" +
        esc(sub) +
        "</small></span>" +
        icon("arrow") +
        "</button>",
    )
    .join("");
}

function manual(show) {
  const entry = byId("entry");
  entry.hidden = !show;
  byId("type-command").setAttribute("aria-expanded", String(show));
  if (show) {
    endVoiceTurn();
    if (voice.active) voice.stop();
    voice.stopPlayback();
    byId("command").focus();
  } else {
    byId("type-command").focus();
  }
}

function fillTranscript(text) {
  const field = byId("command");
  field.value = text;
  manual(true);
  field.setSelectionRange(field.value.length, field.value.length);
}

function renderVoiceSuggestions(suggestions = []) {
  const target = byId("voice-suggestions");
  const buttons = suggestions.map(({ label, transcript }) => {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "secondary compact";
    button.textContent = label;
    button.disabled = busy;
    button.addEventListener("click", () => fillTranscript(transcript));
    return button;
  });
  target.replaceChildren(...buttons);
  target.hidden = buttons.length === 0;
}

function describe(step) {
  const p = step.parameters ?? {};
  const amount = number.format(p.quantity ?? 0);
  const texts = {
    RECORD_PRODUCTION: amount + " units are recorded against the work order.",
    RECORD_QUALITY:
      number.format(p.accepted) +
      " accepted units enter finished stock; " +
      number.format(p.rejected) +
      " are rejected.",
    UPDATE_INVENTORY:
      amount + " accepted units are added to the movement ledger.",
    RESERVE_DISPATCH:
      amount + " units are reserved for preparation. Shipping stays separate.",
    CREATE_INVOICE_DRAFT:
      amount +
      " units at " +
      rupee.format(p.rate ?? 0) +
      " create a " +
      rupee.format(p.total ?? 0) +
      " draft.",
  };
  return texts[step.type];
}

function renderPlan() {
  const target = byId("plan-body");
  const flow = workflow;
  const actions = byId("plan-actions");
  const reversal = byId("undo");
  const draft = orderDraft;
  byId("confirm").querySelector("span").textContent = activeOrderDraft() ? "Confirm work order" : "Confirm workflow";
  byId("confirm").hidden = !!activeOrderDraft() && draft.status !== "review";
  if (draft) {
    const labels = {collecting: "Collecting details", review: "Awaiting confirmation", completed: "Saved", cancelled: "Cancelled"};
    byId("plan-status").textContent = labels[draft.status] ?? draft.status;
    const job = draft.number ? "Job " + draft.number : "Work order";
    byId("plan-job").textContent = job;
    actions.hidden = !activeOrderDraft();
    reversal.hidden = true;
    target.dataset.phase = draft.status === "completed" ? "committed" : draft.status;
    const fields = [
      ["Job number", draft.number],
      ["Customer", draft.customer],
      ["Product", draft.product],
      ["Ordered units", draft.ordered],
      ["Agreed unit rate", draft.rate == null ? null : rupee.format(draft.rate)],
    ];
    target.innerHTML = '<p class="voice-order-change"><strong>' +
      esc(draft.mode === "edit" ? "Edit work order" : "Create work order") +
      '</strong></p><dl class="order-draft-fields">' +
      fields.map(([label, value]) => '<div><dt>' + label + '</dt><dd>' +
        esc(value ?? "—") + '</dd></div>').join("") + "</dl>";
    return;
  }
  actions.hidden = !flow || flow.status !== "awaiting_confirmation";
  byId("plan-job").textContent = flow ? `Job ${flow.job}` : "";
  reversal.hidden = flow?.status !== "completed";
  if (!flow) {
    byId("plan-status").textContent = "Awaiting input";
    target.innerHTML =
      '<div class="empty-plan-line" aria-hidden="true">' +
      steps
        .map(
          ([, label, name]) =>
            '<span class="empty-step"><span class="node">' +
            icon(name) +
            "</span>" +
            label +
            "</span>",
        )
        .join('<i class="connector"></i>') +
      '</div><p class="plan-description">Your instruction will appear here for review before any records change.</p>';
    return;
  }
  const labels = {
    awaiting_confirmation: "Awaiting confirmation",
    completed: "Committed",
    cancelled: "Cancelled",
    reversed: "Reversed",
    failed: "Failed",
  };
  target.dataset.phase =
    flow.status === "completed" ? "committed" : flow.status;
  byId("plan-status").textContent = labels[flow.status] ?? flow.status;
  const metrics = {
    RECORD_PRODUCTION: number.format(flow.produced) + " produced",
    RECORD_QUALITY: number.format(flow.accepted) + " accepted · " + number.format(flow.rejected) + " rejected",
    UPDATE_INVENTORY: "+" + number.format(flow.accepted) + " units",
    RESERVE_DISPATCH: number.format(flow.reserved) + " reserved",
    CREATE_INVOICE_DRAFT: rupee.format(flow.invoice_total),
  };
  const job = flow.order_context;
  let change = '<p class="voice-order-change">Job <strong>' + esc(flow.job) + '</strong></p>';
  if (job && flow.status === "awaiting_confirmation") {
    const current = number.format(job.produced);
    const proposed = number.format(job.produced + flow.produced);
    change = '<p class="voice-order-change">Job ' + esc(flow.job) +
      ' · Produced so far <strong>' + esc(current) +
      '</strong> · After confirmation <strong>' + esc(proposed) +
      ' of ' + esc(number.format(job.ordered)) + '</strong></p>';
  }
  const nodes = flow.actions.map((step) => {
    const sign = steps.find(([type]) => type === step.type)?.[2] || "graph";
    const dependencies = step.depends_on.map((kind) =>
      flow.actions.find((other) => other.type === kind)?.label ?? kind,
    );
    const dependencyText = dependencies.length ? " Depends on " + dependencies.join(", ") + "." : "";
    return '<li><details class="workflow-node"><summary><span class="node">' +
      icon(sign) + '</span><strong>' + esc(step.label) + '</strong><b>' +
      esc(metrics[step.type]) + "</b>" + icon("down") + "</summary><p>" +
      esc(describe(step) + dependencyText) + "</p></details></li>";
  });
  target.innerHTML = change + '<ol class="workflow-nodes" aria-label="Workflow actions">' + nodes.join("") + "</ol>";
}

function setBusy(value) {
  busy = value;
  updateOrderControls();
  for (const button of document.querySelectorAll(
    "#confirm,#cancel,#undo,#language,#mic,#module-mic,#guide-play,#edit-transcript,#entry button,#examples button,#voice-suggestions button",
  ))
    button.disabled = value;
  byId("plan-body").setAttribute("aria-busy", String(value));
}

function applyReply(result, source, turn = voiceTurn) {
  if (result.order_draft) {
    orderDraft = result.order_draft;
    workflow = null;
    renderPlan();
    renderJob();
  } else if (result.workflow) {
    workflow = result.workflow;
    orderDraft = null;
    renderPlan();
  }
  const job = result.order_context ?? result.workflow?.order_context;
  if (job && (workflow?.status !== "awaiting_confirmation" || workflow.job === job.number)) {
    selectedJob = job;
    byId("order-number").value = "";
    renderJob();
  }
  const outcome = {
    preview: ["review", "Awaiting confirmation"],
    order_preview: ["review", "Awaiting confirmation"],
    result: ["success", "Response received"],
    clarification: ["review", "Clarification needed"],
    answer: ["idle", "Answer ready"],
    error: ["error", "Action unavailable"],
  };
  const [kind, label] = outcome[result.kind] ?? outcome.answer;
  retryVoice = result.kind === "clarification" || result.kind === "error";
  status(
    kind,
    workflow?.status === "completed" && result.kind === "result"
      ? "Workflow committed"
      : label,
  );
  note(result.message, "KaryaFlow");
  byId("latest-response").textContent = result.message;
  byId("latest-response").closest(".reply-line").hidden = false;
  renderVoiceSuggestions(result.suggestions);
  const spoken = result.speech || result.message;
  const localized = byId("latest-localized-response");
  localized.lang = result.speech_language || "en-IN";
  localized.textContent = spoken !== result.message ? spoken : "";
  if (localized.textContent)
    note(spoken, "Spoken readback", result.speech_language);
  speakReply(spoken, result.speech_language, source, turn, result.kind !== "error");
  if (result.kind === "result") refreshState();
}

async function send(path, payload, text, source) {
  if (busy) return;
  if (source !== "microphone" && voiceSessionStarted) endVoiceTurn();
  const turn = voiceTurn;
  ++lookupRevision;
  byId("order-lookup-status").textContent = "";
  voice.stop({ quiet: true });
  voice.stopPlayback();
  renderVoiceSuggestions();
  if (text)
    note(
      text,
      source === "microphone" ? "Microphone transcript" : "Manual transcript",
    );
  if (text) {
    byId("latest-transcript").textContent = text;
    byId("latest-transcript").lang = byId("language").value;
    byId("latest-transcript").closest(".heard-line").hidden = false;
    byId("transcript-source").textContent = source === "microphone" ? "Microphone transcript" : "Manual transcript";
    byId("edit-transcript").hidden = source !== "microphone";
  }
  setBusy(true);
  status("processing", "Processing");
  try {
    applyReply(await request(path, payload), source, turn);
  } catch (error) {
    const language = byId("language").value;
    applyReply({
      kind: "error",
      message: error.message,
      speech_language: language,
      speech: language === "hi-IN"
        ? "जवाब में समस्या आई। नीचे दिया संदेश देखें। आगे बढ़ने से पहले अपने वर्कफ़्लो की स्थिति जाँचें।"
        : error.message,
    }, source, turn);
    if (
      workflow?.status === "awaiting_confirmation" &&
      /changed after preview|rolled back|invalid actions/.test(error.message)
    ) {
      workflow = { ...workflow, status: "failed" };
      renderPlan();
    }
  } finally {
    setBusy(false);
  }
}

function submit(text, source) {
  if (!text.trim()) return;
  if (workspaceCommand(text, source)) return;
  if (screen !== "voice") showScreen("voice");
  const expected = workflow
    ? { workflow_id: workflow.id, version: workflow.version }
    : {};
  if (activeOrderDraft()) {
    expected.order_draft_id = orderDraft.id;
    expected.order_draft_version = orderDraft.version;
  }
  return send(
    "/api/voice/",
    { transcript: text, language: byId("language").value, source, ...expected },
    text,
    source,
  );
}

function action(which) {
  if (activeOrderDraft() && ["confirm", "cancel"].includes(which))
    return submit(which === "confirm" ? "Yes, confirm" : "Cancel", "manual");
  if (!workflow) return;
  return send(
    "/api/workflows/" + encodeURIComponent(workflow.id) + "/" + which + "/",
    { version: workflow.version, language: byId("language").value },
  );
}

function endVoiceTurn() {
  voiceTurn++;
  voiceSessionStarted = false;
  byId("pause-voice").hidden = true;
}

function resumeListening(turn) {
  if (
    turn === voiceTurn && voiceSessionStarted && !busy && !voice.active &&
    !voice.speaking && document.visibilityState === "visible"
  ) voice.start();
}

function speakReply(message, language, source, turn, continueSession = true) {
  if (source === "microphone" && turn !== voiceTurn) return;
  const audible = byId("sound").getAttribute("aria-pressed") === "true" && document.visibilityState === "visible";
  const followUp = source === "microphone" && continueSession && audible;
  if (source === "microphone" && !followUp) endVoiceTurn();
  voice.speak(message, audible, followUp ? () => resumeListening(turn) : undefined, language, reason => {
    if (followUp && reason === "unavailable" && turn === voiceTurn) endVoiceTurn();
  });
}

function pauseVoice() {
  endVoiceTurn();
  voice.stop();
  voice.stopPlayback();
}

function toggleMicrophone() {
  if (voice.active) {
    pauseVoice();
    return;
  }
  voiceTurn++;
  voiceSessionStarted = true;
  voice.start();
}

const spokenScreens = new Map([
  ...screens.map(([slug, name]) => [name.toLowerCase(), slug]),
  ["command center", "overview"], ["dashboard", "overview"],
  ["orders", "orders"], ["stock", "inventory"], ["invoices", "billing"],
  ["work order list", "orders"], ["voice console", "voice"],
  ["वर्क ऑर्डर्स", "orders"], ["वर्क ऑर्डर", "orders"], ["स्टॉक", "inventory"],
  ["इन्वेंटरी", "inventory"], ["बिलिंग", "billing"], ["ऑडिट हिस्ट्री", "audit"],
  ["क्वालिटी कंट्रोल", "quality"], ["प्रोडक्शन", "production"], ["डिस्पैच", "dispatch"],
  ["कस्टमर्स", "customers"], ["कमांड सेंटर", "overview"], ["वॉइस वर्कस्पेस", "voice"],
  ["बिजनेस इंटेलिजेंस", "analytics"],
]);

const spokenLanguages = new Map([
  ["switch to hindi", "hi-IN"], ["switch to hinglish", "hi-IN"],
  ["speak in hindi", "hi-IN"], ["hindi mein bolo", "hi-IN"], ["हिंदी में बोलो", "hi-IN"], ["हिन्दी में बोलो", "hi-IN"],
  ["switch to english", "en-IN"], ["speak in english", "en-IN"],
  ["english mein bolo", "en-IN"], ["अंग्रेज़ी में बोलो", "en-IN"], ["अंग्रेजी में बोलो", "en-IN"], ["इंग्लिश में बोलो", "en-IN"],
]);

function workspaceCommand(text, source) {
  const phrase = text.normalize("NFKC").trim().toLowerCase().replace(/[.!।]+$/u, "").trim().replace(/\s+/gu, " ");
  if (["stop listening", "pause listening", "pause voice", "सुनना बंद करो", "sunna band karo"].includes(phrase)) {
    pauseVoice();
    return true;
  }
  if (["play guide", "play the guide", "voice guide sunao", "गाइड सुनाओ"].includes(phrase)) {
    if (screen !== "voice") showScreen("voice");
    if (byId("voice-guide").hidden) byId("guide-open").click();
    const turn = voiceTurn;
    playSpokenGuide(source === "microphone" ? () => resumeListening(turn) : undefined);
    return true;
  }
  if (["skip guide", "skip the guide", "guide skip karo", "गाइड छोड़ो"].includes(phrase)) {
    byId("guide-skip").click();
    if (source === "microphone") resumeListening(voiceTurn);
    return true;
  }
  const language = spokenLanguages.get(phrase);
  if (language) {
    const resume = source === "microphone" && voiceSessionStarted;
    const selector = byId("language");
    selector.value = language;
    selector.dispatchEvent(new Event("change"));
    voiceSessionStarted = resume;
    const message = language === "hi-IN" ? "अब मैं हिंदी में सुन रही हूँ।" : "Voice language set to English.";
    byId("voice-notice").textContent = byId("module-voice-status").textContent = message;
    speakReply(message, language, source, voiceTurn);
    return true;
  }
  const destination = /^(?:please )?(?:open|go to|switch to|take me to) (?:the )?(.+)$/.exec(phrase)?.[1]
    ?? /^(.+?) (?:खोलो|खोलिए|kholo)$/.exec(phrase)?.[1];
  const slug = spokenScreens.get(destination);
  if (!slug) return false;
  showScreen(slug);
  const name = screens.find(([key]) => key === slug)[1];
  const lang = byId("language").value;
  const message = lang === "hi-IN" ? `${name} खुल गया।` : `Opened ${name}.`;
  byId("module-voice-status").textContent = message;
  if (source === "microphone") speakReply(message, lang, source, voiceTurn);
  return true;
}

function initVoice() {
  const instrument = new SignalInstrument(byId("instrument"));
  voice = new VoiceInput({
    instrument,
    language: () => byId("language").value,
    onStatus: (stateValue, label, detail) => {
      if (stateValue === "error") endVoiceTurn();
      if (stateValue === "idle") status(...lastFeedback);
      else status(stateValue, label, detail);
    },
    onTranscript: (text) => submit(text, "microphone"),
    onInterim: (text) => {
      const interim = byId("interim");
      interim.hidden = !text;
      interim.textContent = text ? "Recognizing: " + text : "";
    },
    onDuration: (time) => {
      const timer = byId("duration");
      timer.hidden = time === null;
      timer.textContent =
        time === null ? "" : "0:" + String(time).padStart(2, "0");
    },
  });
  playSpokenGuide = initVoiceGuide(voice, byId("language"));
  if (!voice.supported)
    status(
      "error",
      "Speech unavailable",
      "Browser recognition is unavailable. You can type a transcript below.",
    );
  byId("mic").addEventListener("click", toggleMicrophone);
  byId("module-mic").addEventListener("click", toggleMicrophone);
  byId("pause-voice").addEventListener("click", pauseVoice);
  byId("language").addEventListener("change", () => {
    endVoiceTurn();
    voice.stop({ quiet: true });
    voice.stopPlayback();
    status(...lastFeedback);
    renderExamples();
    renderVoiceSuggestions();
  });
  byId("examples").addEventListener("click", (event) => {
    const option = event.target.closest("[data-example]");
    if (option) fillTranscript(option.dataset.example);
  });
  byId("order-lookup").addEventListener("submit", openOrder);
  byId("order-number").addEventListener("input", (event) => {
    event.target.setCustomValidity("");
    ++lookupRevision;
    byId("order-lookup-status").textContent = "";
  });
  byId("type-command").addEventListener("click", () =>
    manual(byId("entry").hidden),
  );
  byId("edit-transcript").addEventListener("click", () =>
    fillTranscript(byId("latest-transcript").textContent),
  );
  byId("entry").addEventListener("submit", (event) => {
    event.preventDefault();
    const field = byId("command");
    if (!field.value.trim() || busy) return;
    submit(field.value, "manual");
  });
  byId("sound").addEventListener("click", (event) => {
    const button = event.currentTarget;
    const enabled = button.getAttribute("aria-pressed") !== "true";
    button.setAttribute("aria-pressed", String(enabled));
    button.querySelector("span").textContent = enabled
      ? "Voice replies on"
      : "Voice replies off";
    if (!enabled) {
      if (voice.speaking) endVoiceTurn();
      voice.stopPlayback();
    }
  });
  byId("confirm").addEventListener("click", () => action("confirm"));
  byId("cancel").addEventListener("click", () => action("cancel"));
  byId("undo").addEventListener("click", () => {
    if (
      window.confirm(
        `Reverse this workflow for Job ${workflow.job} and record the compensating stock movements?`,
      )
    )
      action("undo");
  });
  window.addEventListener("pagehide", () => {
    pauseVoice();
  });
  document.addEventListener("visibilitychange", () => {
    if (document.hidden) pauseVoice();
  });
  window.addEventListener("popstate", () => {
    pauseVoice();
    showScreen(location.pathname.split("/")[1] || "voice", false);
  });
  renderExamples();
  renderPlan();
}

navigation();
const reset = byId("demo-reset");
reset?.addEventListener("submit", (event) => {
  if (
    !window.confirm(
      "Start a fresh demo workshop? The current session will close and its audit history will be preserved.",
    )
  )
    event.preventDefault();
});
initVoice();
byId("module-view").hidden = screen === "voice";
refreshState();
