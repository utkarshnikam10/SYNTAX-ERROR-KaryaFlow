const assert = require("node:assert/strict");
const { chromium } = require(process.env.KARYAFLOW_PLAYWRIGHT || "playwright");

const baseURL = process.env.KARYAFLOW_URL;
if (!baseURL || !["localhost", "127.0.0.1"].includes(new URL(baseURL).hostname))
  throw new Error("Set KARYAFLOW_URL to the disposable loopback Compose instance");

const phrase = "Job No. 104, 37 ready, 2 rejected, prepare dispatch and make invoice draft";
const denials = [
  "Job 104 80 ready 5 rejected no prepare dispatch",
  "Job 104 80 ready 5 rejected no make invoice draft",
  "Job 104 80 ready 5 rejected no prepare dispatch and no make invoice draft",
];

async function turn(page, text) {
  const input = page.locator("#command");
  if (!await input.isVisible()) await page.locator("#type-command").click();
  await input.fill(text);
  const response = page.waitForResponse(r =>
    new URL(r.url()).pathname === "/api/voice/" && r.request().method() === "POST");
  await page.getByRole("button", {name: "Review command"}).click();
  const reply = await response;
  assert.equal(reply.ok(), true, await reply.text());
  const data = await reply.json();
  await page.waitForFunction(message => document.querySelector("#latest-response").textContent === message, data.message);
  return data;
}
async function getSummary(page) {
  return page.evaluate(async () => (await fetch("/api/state/").then(r => r.json())).summary);
}

async function run(browser, width, height, denial) {
  const ctx = await browser.newContext({ baseURL, viewport: {width,height}, reducedMotion: "reduce" });
  const page = await ctx.newPage();
  const errors = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("console", e => { if(e.type() === "error") errors.push(e.text()); });
  page.on("requestfailed", r => errors.push(r.method() + " " + new URL(r.url()).pathname + " " + r.failure()?.errorText));
  page.on("response", r => { if(r.status() >= 400) errors.push(r.status() + " " + new URL(r.url()).pathname); });
  try {
    await page.goto("/");
    await page.locator("#job-context").getByText("Job 104").first().waitFor();
    await page.locator("#sound").click();
    const initial = await getSummary(page);
    for (let i = 0; i < 10; i++) {
      assert.equal((await turn(page, "Check finished stock")).kind, "answer");
    }
    const preview = await turn(page, phrase);
    assert.equal(preview.kind, "preview");
    assert.deepEqual([preview.workflow.produced,preview.workflow.rejected,preview.workflow.accepted,preview.workflow.reserved,preview.workflow.invoice_total], [37,2,35,35,"8750.00"]);
    await page.locator("#confirm").waitFor();
    await page.locator("#cancel").waitFor();
    assert.equal(await page.locator("#plan-body details").count(), 5);
    const qa = page.locator("#plan-body details").filter({has: page.locator("summary").getByText("Quality control",{exact:true})});
    await qa.locator("summary").focus();
    await page.keyboard.press("Enter");
    assert.equal(await qa.getAttribute("open"), "");
    assert.match(await qa.locator("p").innerText(), /Depends on Production/i);
    const history = page.locator(".voice-history");
    assert.equal(await history.getAttribute("open"), null);
    await history.locator("summary").focus();
    await page.keyboard.press("Space");
    assert.equal(await history.getAttribute("open"), "");
    await page.locator("#conversation").focus();
    const dimensions = await page.locator("#conversation").evaluate(el => {
      return {entries:el.children.length, box:el.clientHeight, content:el.scrollHeight, page:document.documentElement.scrollWidth};
    });
    assert.equal(dimensions.entries, 12);
    assert.ok(dimensions.box <= 310 && dimensions.box > 0);
    assert.ok(dimensions.content > dimensions.box);
    assert.equal(dimensions.page, width);
    const mic = await page.locator("#mic").boundingBox();
    const confirm = await page.locator("#confirm").boundingBox();
    assert.ok(mic.y >= 0 && mic.y+mic.height <= height);
    assert.ok(confirm.y >= 0 && confirm.y+confirm.height <= height);
    assert.deepEqual(await getSummary(page), initial);
    const withdrawn = await turn(page, denial);
    assert.equal(withdrawn.kind, "clarification");
    assert.equal(withdrawn.workflow.id, preview.workflow.id);
    assert.equal(withdrawn.workflow.status,"cancelled");
    assert.equal(await page.locator("#confirm").isVisible(), false);
    assert.equal(await page.locator("#cancel").isVisible(), false);
    assert.equal(await page.locator("#plan-status").textContent(),"Cancelled");
    assert.deepEqual(await getSummary(page), initial);
    assert.deepEqual(errors,[]);
    console.log("PASS "+ width + "x" + height + " / 10 stock queries, 5 workflow nodes, keyboard dependency and history, visible microphone and confirmation, cancelled proposal, unchanged business totals, no browser/network errors. Denial: " + denial);
    console.log("History and viewport dimensions: " + JSON.stringify(dimensions));
  } finally {
    await ctx.close();
  }
}
(async () => {
  const browser = await chromium.launch({channel:"chrome",headless:true,chromiumSandbox:true});
  try {
    console.log("Chromium " + browser.version() + " / typed transcripts on disposable loopback application");
    for (const [i, viewport] of [[1440,1000],[768,1024],[390,844]].entries())
      await run(browser,...viewport,denials[i]);
  } finally {await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
