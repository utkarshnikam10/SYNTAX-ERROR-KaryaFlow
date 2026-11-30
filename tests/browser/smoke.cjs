const assert = require("node:assert/strict");
const path = require("node:path");
const fs = require("node:fs");
const { chromium } = require(process.env.KARYAFLOW_PLAYWRIGHT || "playwright");
const baseURL = process.env.KARYAFLOW_URL || "http://localhost:3000";
const output =
  process.env.KARYAFLOW_BROWSER_EVIDENCE ||
  path.join(process.env.TEMP || "/tmp", "karyaflow-browser");
fs.mkdirSync(output, { recursive: true });

const phrase =
  "Job number 104 ke 80 pieces ready hain, usme se 5 reject hue hain. Accepted pieces dispatch ke liye ready karo aur invoice draft banao.";
const hindiProduction = [
  "जब नंबर 104 के 80 पीस रेडी है उसमें से 5 रिजेक्ट हुआ है",
  "एक्सेप्टेड पीछे डिस्पैच के लिए रेडी करो और इनवॉइस ड्रॉप बनाओ",
];
const expectText = async (locator, value) =>
  locator.getByText(value, { exact: false }).first().waitFor();
const state = (page) =>
  page.evaluate(() => fetch("/api/state/").then((res) => res.json()));
const submit = async (page, text) => {
  const input = page.locator("#command");
  if (!(await input.isVisible()))
    await page.getByRole("button", { name: "Type command" }).click();
  await input.fill(text);
  await page.getByRole("button", { name: "Review command" }).click();
};
const nav = async (page, label) => {
  const link = page
    .getByRole("navigation", { name: "Main navigation" })
    .getByRole("link", { name: label, exact: true });
  if (!(await link.isVisible()))
    await page.getByRole("button", { name: "Toggle navigation" }).click();
  await link.click();
};

async function browserWorkflow(browser) {
  const context = await browser.newContext({
    baseURL,
    viewport: { width: 1440, height: 1000 },
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  const errors = [];
  page.on("pageerror", (error) => errors.push(error.message));
  page.on("console", (event) => {
    if (event.type() === "error") errors.push(event.text());
  });
  page.on("requestfailed", (request) => {
    const error = request.failure()?.errorText;
    const download = /^\/billing\/drafts\/[a-f0-9-]{36}\/pdf\/$/.test(
      new URL(request.url()).pathname,
    );
    if (error !== "net::ERR_ABORTED" || !download)
      errors.push(request.url() + " " + error);
  });
  page.on("response", (res) => {
    if (res.status() >= 400) errors.push(res.url() + " " + res.status());
  });
  await page.goto("/");
  await expectText(page.locator("#job-context"), "Job 104");
  await page.evaluate(() => document.fonts.ready.then(() => true));
  await page.screenshot({
    path: path.join(output, "desktop.png"),
    fullPage: true,
  });
  await page.keyboard.press("Tab");
  assert.equal(
    await page.evaluate(() => document.activeElement.textContent.trim()),
    "Skip to workspace",
  );
  const mic = page.getByRole("button", { name: "Start speaking" });
  await mic.focus();
  assert.equal(await mic.evaluate((el) => el.matches(":focus-visible")), true);
  await page.getByRole("button", { name: "Voice replies on" }).click();
  await submit(page, "Job 104, 80 ready");
  await expectText(
    page.locator(".live-readout"),
    "How many pieces were rejected",
  );
  await submit(page, phrase);
  await expectText(page.locator("#plan-body"), "₹18,750");
  await page
    .locator("#plan-body summary")
    .getByText("Quality control", { exact: true })
    .click();
  await expectText(page.locator("#plan-body"), "5 are rejected");
  assert.equal((await state(page)).summary.produced, 0);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: path.join(output, "desktop-preview.png"),
    fullPage: true,
  });
  await submit(page, "Five nahi, six reject hue hain");
  await expectText(page.locator("#plan-body"), "₹18,500");
  await submit(page, "Six nahi, five reject hue hain");
  await expectText(page.locator("#plan-body"), "₹18,750");
  await submit(page, "Haan, confirm karo");
  await expectText(
    page.locator(".live-readout"),
    "Invoice draft created for ₹18,750",
  );
  const committed = (await state(page)).summary;
  assert.deepEqual(
    [
      committed.produced,
      committed.accepted,
      committed.rejected,
      committed.reserved,
      committed.invoice_total,
    ],
    [80, 75, 5, 75, "18750.00"],
  );
  await submit(page, "Haan, confirm karo");
  await expectText(
    page.locator(".live-readout"),
    "Invoice draft created for ₹18,750",
  );
  assert.equal((await state(page)).summary.pending_dispatches, 1);
  await page.evaluate(() => window.scrollTo(0, 0));
  await page.screenshot({
    path: path.join(output, "desktop-committed.png"),
    fullPage: true,
  });
  for (const [label, match] of [
    ["Command Centre", "Quality disposition"],
    ["Work Orders", "Job 104"],
    ["Production", "80"],
    ["Quality Control", "93.8%"],
    ["Inventory", "75"],
    ["Dispatch", "Prepared"],
    ["Billing", "₹18,750"],
    ["Customers", "NayaForge Equipments"],
    ["Business Intelligence", "Acceptance rate"],
    ["Audit History", "Completed"],
  ]) {
    await nav(page, label);
    await expectText(page.locator("#module-content"), match);
  }
  await nav(page, "Billing");
  const download = page.waitForEvent("download");
  await page.getByRole("link", { name: "Download Job 104 draft PDF" }).click();
  const pdf = await download;
  await pdf.saveAs(path.join(output, "job-104-draft.pdf"));
  assert.equal(
    fs
      .readFileSync(path.join(output, "job-104-draft.pdf"), "ascii")
      .startsWith("%PDF-"),
    true,
  );
  assert.deepEqual(errors, []);
  await context.close();
  console.log(
    "PASS browser workflow, correction, replay, 10 record screens, invoice PDF, keyboard focus, no unexpected browser/network errors",
  );
}

async function responsive(browser, width, height, name) {
  const context = await browser.newContext({
    baseURL,
    viewport: { width, height },
    reducedMotion: "reduce",
  });
  const page = await context.newPage();
  await page.goto("/");
  await expectText(page.locator("#job-context"), "Job 104");
  await page.evaluate(() => document.fonts.ready.then(() => true));
  assert.equal(
    await page.evaluate(() => document.documentElement.scrollWidth),
    width,
  );
  await page.screenshot({
    path: path.join(output, name + ".png"),
    fullPage: true,
  });
  await page.getByRole("button", { name: "Toggle navigation" }).click();
  await page.getByRole("link", { name: "Work Orders", exact: true }).waitFor();
  await page.keyboard.press("Escape");
  assert.equal(
    await page
      .getByRole("button", { name: "Toggle navigation" })
      .getAttribute("aria-expanded"),
    "false",
  );
  assert.equal(
    await page.evaluate(() => document.activeElement.id),
    "rail-toggle",
  );
  await context.close();
  console.log(
    "PASS " +
      name +
      " layout and drawer keyboard control at " +
      width +
      "x" +
      height,
  );
}

async function speechFixture(
  browser,
  turns,
  { deny = false, viewport = { width: 1100, height: 850 } } = {},
) {
  const context = await browser.newContext({
    baseURL,
    viewport,
  });
  await context.addInitScript(
    ({ turns, deny }) => {
      const state = (window.voiceTest = {
        playback: [],
        locales: [],
        deny,
        stopCount: 0,
        tracksReceived: 0,
        recognizing: false,
        speaking: false,
        holdPlayback: false,
        micRequests: 0,
        overlaps: 0,
      });
      const track = { readyState: "live", stop: () => state.stopCount++ };
      Object.defineProperty(navigator.mediaDevices, "getUserMedia", {
        value: async () => {
          state.micRequests++;
          if (state.deny) throw new DOMException("Denied", "NotAllowedError");
          const stream = new MediaStream();
          stream.getTracks = () => [track];
          stream.getAudioTracks = () => [track];
          return stream;
        },
      });
      class TestRecognition {
        start(input) {
          if (state.speaking) state.overlaps++;
          state.recognizing = true;
          if (input === track) state.tracksReceived++;
          if (!this.continuous) throw new Error("Expected multi-part capture");
          this.onstart?.();
          state.locales.push(this.lang);
          const results = [];
          state.deliverSpeech = (parts) => {
            if (!state.recognizing) throw new Error("The microphone is closed");
            state.deliverSpeech = null;
            parts.forEach((part, index) => {
              setTimeout(() => {
                results.push(Object.assign([{ transcript: part }], { isFinal: true }));
                this.onresult?.({ results, resultIndex: index });
              }, 80 * (index + 1));
            });
          };
          // When turns is null, the operator fixture supplies each utterance
          // only after the application has reopened the microphone itself.
          if (turns !== null) {
            const parts = turns.shift();
            if (!parts) throw new Error("Unexpected recognition turn");
            state.deliverSpeech(parts);
          }
        }
        abort() { state.recognizing = false; }
        stop() {
          state.recognizing = false;
          this.onend?.();
        }
      }
      window.SpeechRecognition = TestRecognition;
      window.SpeechSynthesisUtterance = class {
        constructor(text) {
          this.text = text;
        }
      };
      Object.defineProperty(window.speechSynthesis, "cancel", {
        value: () => { state.speaking = false; },
      });
      Object.defineProperty(window.speechSynthesis, "speak", {
        value: (utterance) => {
          if (state.recognizing) state.overlaps++;
          state.speaking = true;
          state.playback.push({
            text: utterance.text,
            language: utterance.lang,
          });
          if (!state.holdPlayback) {
            setTimeout(() => {
              state.speaking = false;
              utterance.onend?.();
            }, 0);
          }
        },
      });
    },
    { turns, deny },
  );
  const page = await context.newPage();
  const voicePosts = [];
  page.on("request", (request) => {
    const pathname = new URL(request.url()).pathname;
    if (request.method() === "POST" && pathname.startsWith("/api/"))
      voicePosts.push(pathname);
  });
  await page.goto("/");
  await expectText(page.locator("#job-context"), "Job 104");
  return { context, page, voicePosts };
}

async function recognizedTurn(page, parts, trigger = page.locator("#mic")) {
  const response = page.waitForResponse(
    (res) =>
      new URL(res.url()).pathname === "/api/voice/" &&
      res.request().method() === "POST",
  );
  await trigger.click();
  const result = await response;
  assert.equal(result.ok(), true, await result.text());
  const payload = result.request().postDataJSON();
  assert.equal(payload.source, "microphone");
  assert.equal(payload.language, "hi-IN");
  assert.equal(payload.transcript, parts.join(" "));
  return result.json();
}

async function speakWhileListening(page, text) {
  await page.waitForFunction(() =>
    window.voiceTest.recognizing && !window.voiceTest.speaking &&
    typeof window.voiceTest.deliverSpeech === "function",
    null, { timeout: 8000 },
  );
  await page.evaluate(words => window.voiceTest.deliverSpeech([words]), text);
}

async function orderVoiceTurn(page, text) {
  const [response] = await Promise.all([
    page.waitForResponse(res => new URL(res.url()).pathname === "/api/voice/"),
    speakWhileListening(page, text),
  ]);
  assert.equal(response.ok(), true, await response.text());
  const request = response.request().postDataJSON();
  assert.equal(request.source, "microphone");
  assert.equal(request.transcript, text);
  return { reply: await response.json(), request };
}

async function handsFreeOrderIntake(browser) {
  const { context, page } = await speechFixture(browser, null, {
    viewport: { width: 390, height: 844 },
  });
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  try {
    const before = (await state(page)).sections.orders.rows;
    const mic = page.locator("#mic");
    await mic.focus();
    await page.keyboard.press("Enter");
    const first = await orderVoiceTurn(page, "Create one work order");
    assert.equal(first.reply.order_draft?.status, "collecting", first.reply.message);
    const job = await orderVoiceTurn(page, "Job 109");
    assert.equal(job.reply.order_draft.number, 109);
    assert.match(job.reply.message, /customer/i);
    const invalid = await orderVoiceTurn(page, "customer ninety nine");
    assert.equal(invalid.reply.order_draft.status, "collecting");
    assert.match(invalid.reply.message, /customer|choice|option/i);
    await orderVoiceTurn(page, "one");
    await orderVoiceTurn(page, "two");
    await orderVoiceTurn(page, "forty");
    const { reply: preview } = await orderVoiceTurn(page, "125 rupees");
    assert.equal(preview.kind, "order_preview", preview.message);
    const draft = preview.order_draft;
    assert.equal(draft.status, "review");
    assert.equal(draft.number, 109);
    assert.equal(draft.ordered, 40);
    assert.equal(Number(draft.rate), 125);
    for (const value of [draft.customer, draft.product]) {
      assert.equal(typeof value, "string");
      assert.ok(value.trim());
      assert.ok(preview.message.includes(value));
      await expectText(page.locator("#plan-body"), value);
    }
    assert.deepEqual((await state(page)).sections.orders.rows, before);
    assert.equal(await page.locator("#confirm").isVisible(), true);
    for (const [width, height, name] of [[390, 844, "mobile"], [768, 1024, "tablet"], [1440, 1000, "desktop"]]) {
      await page.setViewportSize({ width, height });
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
      assert.equal(await page.locator("#confirm").isVisible(), true);
      await page.screenshot({ path: path.join(output, "voice-order-intake-" + name + ".png"), fullPage: true });
    }

    const confirmed = await orderVoiceTurn(page, "Yes, confirm");
    assert.equal(confirmed.request.order_draft_id, draft.id);
    assert.equal(confirmed.request.order_draft_version, draft.version);
    assert.equal(confirmed.reply.order_draft.status, "completed");
    const lookup = await page.evaluate(async () => (await fetch("/api/work-orders/109/")).json());
    assert.deepEqual(
      [lookup.job.customer, lookup.job.product, lookup.job.ordered, Number(lookup.job.rate)],
      [draft.customer, draft.product, 40, 125],
    );
    assert.equal(lookup.job.produced, 0);
    await expectText(page.locator("#job-context"), "Job 109");
    const after = (await state(page)).sections.orders.rows;
    assert.equal(after.length, before.length + 1);
    assert.deepEqual(after.filter(([label]) => label !== "Job 109"), before);
    assert.equal(await page.evaluate(() => window.voiceTest.overlaps), 0);
    // Replay the original confirmation envelope as a network retry.
    const retried = await page.evaluate(async payload => {
      const res = await fetch("/api/voice/", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value,
        },
        body: JSON.stringify(payload),
      });
      return { ok: res.ok, data: await res.json() };
    }, confirmed.request);
    assert.equal(retried.ok, true, JSON.stringify(retried.data));
    assert.equal(retried.data.order_draft.id, draft.id);
    assert.deepEqual((await state(page)).sections.orders.rows, after);
    const production = await orderVoiceTurn(page, "Job 109, twelve ready, two rejected, production only");
    assert.equal(production.reply.kind, "preview", production.reply.message);
    assert.equal(production.reply.workflow.job, 109);
    assert.equal(production.reply.workflow.accepted, 10);
    assert.equal(production.request.order_draft_id, undefined);
    const posted = await orderVoiceTurn(page, "Yes, confirm");
    assert.equal(posted.reply.workflow.status, "completed");
    const final = await state(page);
    assert.equal(final.sections.orders.rows.find(([label]) => label === "Job 109")[4], 12);
    assert.equal(final.summary.accepted, 10);
    const stock = await orderVoiceTurn(page, "Check finished stock");
    assert.equal(stock.reply.kind, "answer");
    assert.deepEqual(final.sections.orders.rows.filter(([label]) => label !== "Job 109"), before);
    assert.equal(await page.evaluate(() => window.voiceTest.overlaps), 0);
    assert.deepEqual(errors, []);
    console.log("PASS one microphone activation creates Job 109 and records production by voice, with a recoverable invalid choice, separate previews, explicit confirmations and a safe retry");
  } finally {
    await context.close();
  }
}

async function cancelOrderByVoice(browser) {
  const { context, page } = await speechFixture(browser, null);
  try {
    const before = (await state(page)).sections.orders.rows;
    await page.locator("#mic").click();
    const started = await orderVoiceTurn(page, "Create Job 110");
    assert.equal(started.reply.order_draft?.number, 110, started.reply.message);
    const cancelled = await orderVoiceTurn(page, "Cancel");
    assert.equal(cancelled.reply.order_draft.status, "cancelled");
    assert.equal((await orderVoiceTurn(page, "Check finished stock")).reply.kind, "answer");
    assert.equal(await page.locator("#confirm").isVisible(), false);
    assert.deepEqual((await state(page)).sections.orders.rows, before);
    assert.equal(await page.evaluate(() => window.voiceTest.overlaps), 0);
    console.log("PASS cancelling an incomplete spoken order preserves the workshop's order register");
  } finally {
    await context.close();
  }
}

async function spokenNavigation(browser) {
  const { context, page, voicePosts } = await speechFixture(browser, null);
  try {
    const before = (await state(page)).summary;
    await page.locator("#mic").click();
    await speakWhileListening(page, "Open work orders");
    await page.waitForURL("**/orders/");
    await expectText(page.locator("#module-content"), "Job 218");
    await speakWhileListening(page, "Open voice workspace");
    await page.waitForURL(url => url.pathname === "/");
    await expectText(page.locator("#job-context"), "Job 104");
    await speakWhileListening(page, "Stop listening");
    await page.waitForFunction(() => !window.voiceTest.recognizing && !window.voiceTest.speaking);
    assert.equal(await page.locator("#pause-voice").isVisible(), false);
    assert.equal(await page.evaluate(() => window.voiceTest.micRequests), 3);
    assert.deepEqual(voicePosts, []);
    assert.deepEqual((await state(page)).summary, before);
    console.log("PASS one microphone activation navigates to Work Orders and back, then stops listening without posting a business command");
  } finally {
    await context.close();
  }
}

async function continuousVoiceCommands(browser) {
  const { context, page, voicePosts } = await speechFixture(browser, null);
  try {
    const initial = (await state(page)).summary;
    assert.equal(await page.evaluate(() => window.voiceTest.micRequests), 0);
    await page.locator("#mic").click();
    assert.equal((await orderVoiceTurn(page, "Check finished stock")).reply.kind, "answer");
    await orderVoiceTurn(page, "How do I use KaryaFlow?");
    assert.equal((await orderVoiceTurn(page, "Please interpret my scrambled words")).reply.kind, "clarification");
    await speakWhileListening(page, "Switch to Hindi");
    await page.waitForFunction(() => document.getElementById("language").value === "hi-IN" && window.voiceTest.recognizing);
    const stock = await orderVoiceTurn(page, "चेक फिनिश स्टॉक");
    assert.equal(stock.request.language, "hi-IN");
    assert.equal(stock.reply.kind, "answer");
    await speakWhileListening(page, "अंग्रेज़ी में बोलो");
    await page.waitForFunction(() => document.getElementById("language").value === "en-IN" && window.voiceTest.recognizing);
    await speakWhileListening(page, "Play the guide");
    await page.waitForFunction(() => document.getElementById("voice-guide").hidden && window.voiceTest.recognizing);
    await speakWhileListening(page, "Stop listening");
    await page.waitForFunction(() => document.getElementById("pause-voice").hidden);
    const { recognizing, overlaps, locales } = await page.evaluate(() => window.voiceTest);
    assert.equal(recognizing, false);
    assert.equal(overlaps, 0);
    assert.deepEqual(locales, ["en-IN", "en-IN", "en-IN", "en-IN", "hi-IN", "hi-IN", "en-IN", "en-IN"]);
    assert.equal(voicePosts.length, 4);
    assert.deepEqual((await state(page)).summary, initial);
    console.log("PASS one mic activation spans stock, help, unclear speech, spoken language changes and explicit stop");
  } finally {
    await context.close();
  }
}

async function namedWorkOrder(browser) {
  const spoken = ["Job 731, 19 ready, two rejected, invoice draft only"];
  const confirm = ["हाँ कन्फर्म करो"];
  const { context, page, voicePosts } = await speechFixture(browser, [spoken, confirm]);
  try {
    // Create a non-demo identifier through the same intake form as a supervisor.
    await page.goto("/orders/manage/");
    await page.getByLabel("Job number").fill("731");
    await page.getByLabel("Customer").selectOption({ index: 1 });
    await page.getByLabel("Product").selectOption({ index: 1 });
    await page.getByLabel("Ordered units").fill("65");
    await page.getByLabel("Agreed rate").fill("38.25");
    await page.getByRole("button", { name: "Create work order" }).click();
    await expectText(page.locator("#module-content"), "Job 731");
    await nav(page, "Voice Workspace");
    const initial = await state(page);
    const beforeRows = initial.sections.orders.rows;
    assert.ok(beforeRows.some(([label]) => label === "Job 218"));
    const chooser = page.locator("#order-number");
    await chooser.fill("218");
    await chooser.press("Enter");
    await expectText(page.locator("#job-context"), "Job 218");
    const example = page.locator("#examples button").filter({ hasText: "218" }).first();
    await example.click();
    assert.match(await page.locator("#command").inputValue(), /218/);
    assert.deepEqual(voicePosts, []);
    await page.locator("#language").selectOption("hi-IN");
    await page.getByRole("button", { name: "Voice replies on" }).click();
    await page.evaluate(() => { window.voiceTest.holdPlayback = true; });
    await page.locator("#guide-play").click();
    await page.waitForFunction(() => window.voiceTest.speaking);
    const { kind, workflow } = await recognizedTurn(page, spoken);
    assert.equal(kind, "preview");
    assert.deepEqual(
      [workflow.job, workflow.produced, workflow.accepted, workflow.reserved, workflow.invoice_total],
      [731, 19, 17, 0, "650.25"],
    );
    await expectText(page.locator("#job-context"), "Job 731");
    assert.equal(await chooser.isDisabled(), true);
    assert.equal(await page.locator("#confirm").isVisible(), true);
    assert.deepEqual((await state(page)).sections.orders.rows, beforeRows);
    const execution = await recognizedTurn(page, confirm);
    assert.equal(execution.workflow.status, "completed");
    const after = await state(page);
    assert.equal(await chooser.isEnabled(), true);
    const otherJobs = (rows) => rows.filter(([label]) => label !== "Job 731");
    assert.deepEqual(otherJobs(after.sections.orders.rows), otherJobs(beforeRows));
    assert.equal(after.sections.orders.rows.find(([label]) => label === "Job 731")[4], 19);
    assert.deepEqual([after.summary.available, after.summary.reserved, after.summary.invoice_total], [17, 0, "650.25"]);
    assert.equal(await page.evaluate(() => window.voiceTest.overlaps), 0);
    console.log("PASS order lookup and examples are read-only, and speaking a different custom order changes only that order after confirmation");
  } finally {
    await context.close();
  }
}

async function optionalVoiceGuide(browser) {
  const { context, page, voicePosts } = await speechFixture(browser, [], {
    viewport: { width: 390, height: 844 },
  });
  try {
    const guide = page.locator("#voice-guide");
    const opener = page.locator("#guide-open");
    const play = page.locator("#guide-play");
    const initial = (await state(page)).summary;
    assert.equal(await guide.isVisible(), true);
    assert.equal(await page.evaluate(() => window.voiceTest.playback.length), 0);
    await page.evaluate(() => { window.voiceTest.holdPlayback = true; });
    await play.focus();
    await page.keyboard.press("Enter");
    await page.waitForFunction(() => window.voiceTest.speaking);
    assert.equal(await page.evaluate(() => window.voiceTest.playback[0].language), "en-IN");
    await page.locator("#guide-skip").focus();
    await page.keyboard.press("Enter");
    await opener.waitFor();
    assert.equal(await guide.isVisible(), false);
    assert.equal(await page.evaluate(() => document.activeElement.id), "guide-open");
    assert.equal(await page.evaluate(() => window.voiceTest.speaking), false);
    assert.equal(await page.evaluate(() => window.voiceTest.micRequests), 0);
    await page.reload();
    await opener.waitFor();
    assert.equal(await guide.isVisible(), false);
    await page.locator("#language").selectOption("hi-IN");
    await opener.click();
    await play.waitFor();
    assert.match(await guide.innerText(), /[\u0900-\u097f]/u);
    await play.press("Enter");
    await page.waitForFunction(() => window.voiceTest.playback.length >= 2);
    await opener.waitFor();
    const voice = await page.evaluate(() => window.voiceTest);
    assert.ok(voice.playback.every(({ language, text }) =>
      language === "hi-IN" && /[\u0900-\u097f]/u.test(text)));
    assert.equal(voice.micRequests, 0);
    assert.deepEqual(voice.locales, []);
    assert.deepEqual(voicePosts, []);
    assert.deepEqual((await state(page)).summary, initial);
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), 390);
    await opener.click();
    await page.locator("#guide-steps summary").click();
    await page.screenshot({ path: path.join(output, "guide-mobile-hi.png"), fullPage: true });
    await page.evaluate(() => { window.SpeechSynthesisUtterance = undefined; });
    await play.click();
    assert.ok((await page.locator("#guide-status").textContent()).trim());
    assert.equal(await page.locator("#guide-steps li").first().isVisible(), true);
    assert.equal(await page.evaluate(() => window.voiceTest.micRequests), 0);
    assert.deepEqual(voicePosts, []);
    console.log("PASS optional voice guide supports keyboard skip during narration, remembered dismissal, Hindi replay, and zero microphone access or business commands");
  } finally {
    await context.close();
  }
}

async function voiceBrowserEvents(browser) {
  const confirmation = "हाँ, कन्फर्म करो।";
  const misheard = ["Work order number 104 racket production of a d units"];
  const { context, page } = await speechFixture(
    browser,
    null,
    { deny: true },
  );
  await page.locator("#language").selectOption("hi-IN");
  await page.getByRole("button", { name: "Start speaking" }).click();
  await expectText(
    page.locator("#voice-notice"),
    "Microphone permission was denied",
  );
  await page.screenshot({
    path: path.join(output, "microphone-denied.png"),
    fullPage: true,
  });
  await page.evaluate(() => {
    window.voiceTest.deny = false;
  });
  await page.getByRole("button", { name: "Try speaking again" }).click();
  await page.waitForFunction(() => window.voiceTest.recognizing);
  await page.evaluate(parts => window.voiceTest.deliverSpeech(parts), hindiProduction);
  await expectText(page.locator("#plan-body"), "₹18,750");
  assert.equal(
    await page.locator("#latest-transcript").textContent(),
    hindiProduction.join(" "),
  );
  await page.waitForFunction(() => window.voiceTest.playback.length === 1);
  await orderVoiceTurn(page, confirmation);
  await expectText(
    page.locator(".live-readout"),
    "Invoice draft created for ₹18,750",
  );
  const result = await page.evaluate(() => window.voiceTest);
  assert.equal(result.playback.length, 2);
  assert.equal(result.overlaps, 0);
  for (const spoken of result.playback) {
    assert.equal(spoken.language, "hi-IN");
    assert.match(spoken.text, /[\u0900-\u097f]/u);
  }
  assert.ok(result.stopCount >= 2);
  assert.ok(result.tracksReceived >= 2);
  assert.ok(result.locales.every(locale => locale === "hi-IN"));
  const { reply: recovery } = await orderVoiceTurn(page, misheard[0]);
  assert.equal(recovery.kind, "clarification");
  await expectText(page.locator(".live-readout"), recovery.message);
  await page.getByRole("button", { name: "Edit transcript" }).click();
  assert.equal(await page.locator("#command").inputValue(), misheard.join(" "));
  assert.equal(await page.evaluate(() => document.activeElement.id), "command");
  assert.equal((await state(page)).summary.produced, 80);
  await context.close();
  console.log(
    "PASS microphone denial, hi-IN multi-part simulated recognition, Hindi synthesis events, and transcript correction",
  );
}

async function voiceDialogue(browser) {
  const start = ["रिकॉर्ड जब 104"];
  const produced = ["८०।"];
  const rejected = ["५।"];
  const chooseBoth = ["हाँ, दोनों बना दो।"];
  const confirm = ["हाँ, कन्फर्म करो।"];
  const stockQuestion = ["चेक फिनिश स्टॉक"];
  const { context, page } = await speechFixture(browser, [
    start,
    produced,
    rejected,
    chooseBoth,
    confirm,
    stockQuestion,
  ]);
  try {
    await page.locator("#language").selectOption("hi-IN");
    await page.getByRole("button", { name: "Voice replies on" }).click();
    const initial = (await state(page)).summary;
    for (const part of [start, produced, rejected]) {
      const reply = await recognizedTurn(page, part);
      assert.equal(reply.kind, "clarification");
      assert.equal(reply.workflow, undefined);
      await expectText(page.locator(".live-readout"), reply.message);
      assert.deepEqual((await state(page)).summary, initial);
    }
    const preview = await recognizedTurn(page, chooseBoth);
    assert.equal(preview.kind, "preview");
    assert.deepEqual(
      [
        preview.workflow.produced,
        preview.workflow.rejected,
        preview.workflow.accepted,
        preview.workflow.reserved,
        preview.workflow.invoice_total,
      ],
      [80, 5, 75, 75, "18750.00"],
    );
    await expectText(page.locator("#plan-body"), "₹18,750");
    assert.deepEqual((await state(page)).summary, initial);
    const execution = await recognizedTurn(page, confirm);
    assert.equal(execution.kind, "result");
    assert.equal(execution.workflow.id, preview.workflow.id);
    const committed = (await state(page)).summary;
    assert.equal(committed.pending_dispatches, 1);
    assert.equal(committed.reserved, 75);
    assert.equal(committed.invoice_total, "18750.00");

    const stock = await recognizedTurn(page, stockQuestion);
    assert.equal(stock.kind, "answer");
    assert.match(
      [stock.message, stock.speech, JSON.stringify(stock)].join(" "),
      /(?:75|७५)/u,
    );
    assert.deepEqual((await state(page)).summary, committed);
    console.log(
      "PASS Devanagari speech dialogue, read-only finished stock, and execution gated on explicit confirmation",
    );
  } finally {
    await context.close();
  }
}

async function retryUnclearSpeech(browser) {
  const unclear = ["Please interpret my scrambled words"];
  const stockQuestion = ["चेक फिनिश स्टॉक"];
  const { context, page } = await speechFixture(
    browser,
    [unclear, stockQuestion],
    { viewport: { width: 390, height: 844 } },
  );
  try {
    await page.locator("#language").selectOption("hi-IN");
    await page.getByRole("button", { name: "Voice replies on" }).click();
    const initial = (await state(page)).summary;
    const clarification = await recognizedTurn(page, unclear);
    assert.equal(clarification.kind, "clarification");
    await expectText(page.locator(".live-readout"), clarification.message);
    const retry = page.getByRole("button", { name: "Try speaking again" });
    await retry.waitFor();
    const suggestions = page.getByRole("group", { name: "Suggested commands" });
    await suggestions.waitFor();
    assert.equal(
      await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth),
      true,
    );
    await page.screenshot({
      path: path.join(output, "mobile-voice-retry.png"),
      fullPage: true,
    });
    await suggestions.getByRole("button", { name: "Check stock" }).click();
    assert.equal(await page.locator("#command").inputValue(), "चेक फिनिश स्टॉक");
    assert.equal(await page.locator("#latest-response").textContent(), clarification.message);
    await page.getByRole("button", { name: "Edit transcript" }).click();
    assert.equal(await page.locator("#command").inputValue(), unclear.join(" "));
    await retry.waitFor();
    const answer = await recognizedTurn(page, stockQuestion, retry);
    assert.equal(answer.kind, "answer");
    await expectText(page.locator(".live-readout"), answer.message);
    assert.equal(await suggestions.isVisible(), false);
    assert.deepEqual((await state(page)).summary, initial);
    console.log("PASS unclear speech offers a retry and preserves the editable transcript");
  } finally {
    await context.close();
  }
}

async function previewLanguageAndFailedAction(browser) {
  const { context, page } = await speechFixture(browser, []);
  try {
    const initial = (await state(page)).summary;
    const firstTurn = page.waitForResponse(res => new URL(res.url()).pathname === "/api/voice/");
    await submit(page, "Job 104, 17 ready, 2 rejected, production only");
    const { workflow } = await (await firstTurn).json();
    await page.locator("#confirm").waitFor();
    await page.locator("#language").selectOption("hi-IN");
    const title = await page.locator("#console-title").textContent();
    assert.equal(await page.locator("#confirm").isVisible(), true);
    assert.equal(await page.locator("#undo").isVisible(), false);

    // Revise the same session's proposal through its API, as a second tab can.
    // The original tab still holds the first version when the user confirms.
    const revision = await page.evaluate(async ({ id, version }) => {
      const result = await fetch("/api/voice/", {
        method: "POST",
        headers: { "Content-Type": "application/json", "X-CSRFToken": document.querySelector("[name=csrfmiddlewaretoken]").value },
        body: JSON.stringify({ transcript: "Change rejects to three", source: "manual", language: "en-IN", workflow_id: id, version }),
      });
      return result.json();
    }, { id: workflow.id, version: workflow.version });
    assert.equal(revision.kind, "preview");
    await page.locator("#confirm").click();
    await expectText(page.locator(".live-readout"), "outdated");
    const spoken = await page.evaluate(() => window.voiceTest.playback.at(-1));
    const localized = page.locator("#latest-localized-response");
    const feedback = {
      title,
      replyLanguage: await localized.getAttribute("lang"),
      visibleHindi: /[\u0900-\u097f]/u.test(await localized.textContent()),
      matchesPlayback: (await localized.textContent()) === spoken.text,
      spokenLanguage: spoken.language,
    };
    assert.deepEqual(feedback, {
      title: "अपना प्लान जाँचें।", replyLanguage: "hi-IN", visibleHindi: true,
      matchesPlayback: true, spokenLanguage: "hi-IN",
    });
    assert.deepEqual((await state(page)).summary, initial);
    console.log("PASS switching to Hindi preserves preview controls and stale confirmation gives visible and spoken Hindi recovery");
  } finally {
    await context.close();
  }
}

async function recoverMissingQuantity(browser) {
  const misheard = [
    "Work order number 104 racket production of a d units 5 rejected",
    "Prepare dispatch and make an invoice draft",
  ];
  const { context, page } = await speechFixture(browser, [misheard, ["८०"]]);
  try {
    await page.locator("#language").selectOption("hi-IN");
    const initial = (await state(page)).summary;
    const clarification = await recognizedTurn(page, misheard);
    assert.equal(clarification.kind, "clarification");
    assert.equal(clarification.continue_listening, true);
    assert.match(clarification.message, /produced quantity was unclear/);
    await expectText(page.locator("#plan-body"), "₹18,750");
    assert.equal(await page.locator("#latest-transcript").textContent(), "८०");
    assert.deepEqual((await state(page)).summary, initial);
    console.log("PASS simulated speech recovered the missing count and awaited confirmation");
  } finally {
    await context.close();
  }
}

(async () => {
  const browser = await chromium.launch({
    channel: "chrome",
    headless: true,
    chromiumSandbox: true,
  });
  try {
    await continuousVoiceCommands(browser);
    await handsFreeOrderIntake(browser);
    await cancelOrderByVoice(browser);
    await spokenNavigation(browser);
    await optionalVoiceGuide(browser);
    await namedWorkOrder(browser);
    await previewLanguageAndFailedAction(browser);
    await browserWorkflow(browser);
    await responsive(browser, 768, 1024, "tablet");
    await responsive(browser, 390, 844, "mobile");
    await voiceBrowserEvents(browser);
    await voiceDialogue(browser);
    await retryUnclearSpeech(browser);
    await recoverMissingQuantity(browser);
    console.log("Evidence: " + output);
  } finally {
    await browser.close();
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
