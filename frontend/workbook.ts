import { chapterTwo, chapterThree, chapterFour, chapterFive, chapterSix, type Step } from "./chapters.js";

const chapterOne: Step[] = [
  {
    kind: "START", title: "Open your first record.",
    content: `<ol><li>Choose <strong>Use Alice</strong>.</li><li>In the workspace, open record <strong>101</strong>.</li><li>Press <strong>F12</strong> or Ctrl+Shift+I, select <strong>Network</strong>, and reload.</li><li>Select the document request. Find the method, path, and status.</li></ol><p><code>GET /records/101</code> asks for record 101. A <strong>200</strong> status means the request succeeded.</p>`,
    hints: ["The document request is the page itself. In Network, look for type 'document'."]
  },
  {
    kind: "UNDERSTAND", title: "Who should get access?",
    content: `<p>Alice is signed in. Record 101 belongs to her.</p><p>Before continuing, think about what should happen if she requests Bob's record. The server needs to check <strong>who is asking</strong> and <strong>who owns the record</strong>.</p><p>A valid login answers the first question, not the second.</p>`,
    hints: ["Authentication establishes identity. Authorization decides what that identity may access."]
  },
  {
    kind: "TRY", title: "Request a different record.",
    content: `<ol><li>Stay signed in as Alice.</li><li>Return to the workspace. Enter <strong>102</strong> in the record ID field and choose <strong>Open</strong>.</li><li>Check the response and the user shown in the header.</li><li>Inspect its status in Network.</li></ol><p>Record 102 belongs to Bob. Did the server enforce that boundary?</p><p>You can also change the address directly to <code>/records/102</code>. Both actions ask the same server route.</p>`,
    hints: ["On the vulnerable version, Alice receives Bob's synthetic private content with status 200. Hiding a link doesn't prevent a direct request."]
  },
  {
    kind: "INSPECT", title: "Find the missing check.",
    content: `<p><a class="button" href="/workspace/code?lesson=4">View query to fix</a></p><p>The query checks the record ID. It also needs to check the signed-in owner.</p>`,
    hints: ["The index filters by g.user['id']. The detail route only filters by the requested ID."]
  },
  {
    kind: "FIX", title: "Require the owner to match.",
    content: `<ol><li>In VS Code, open the project folder, expand <strong>app</strong>, and open <strong>notes.py</strong>. Find <code>detail()</code>. The workspace code view is read-only.</li><li>Change the query so it checks both record ID and owner ID.</li><li>Take the owner identity from <code>g.user['id']</code>, never from a form or URL.</li><li>Keep SQL placeholders and the existing 404 handling.</li><li>Save. Stop the server with Ctrl+C, then restart it using <code>.venv\\Scripts\\python.exe run.py</code>. Refresh the code view to see your edit.</li></ol>`,
    hints: ["Combine conditions with AND. The ownership column is owner_id. Bind the record ID and authenticated user ID in the same order as the placeholders."]
  },
  {
    kind: "CHECK", title: "Repeat the request.",
    content: `<ol><li>As Alice, request <code>/records/102</code> again. Expect <strong>404</strong> and no Bob content.</li><li>Confirm Alice can still open record 101.</li><li>Choose the Bob lab role and confirm he can open record 102.</li><li>Run <code>.venv\\Scripts\\python.exe -m checks.check_lab1</code> from the project folder.</li></ol><p>The checker must fail before the fix and pass after it. Blocking every record won't pass.</p><p>To use two accounts at once, use a regular window and a private window. Ordinary tabs share login cookies.</p>`,
    hints: ["If the old behavior persists, restart Python. If your own records stop working, check the bound parameter order."]
  },
  {
    kind: "FINISH", title: "Know what you fixed.",
    content: `<p>The server now checks permission for the specific object being requested.</p><p>Be ready to explain why login alone failed, why hiding IDs isn't a permission check, and how you verified that legitimate access still works.</p><p>For your report, keep the before/after screenshots, code diff, real checker output, and actual time spent.</p>`,
    hints: ["This fix protects the ownership boundary. It doesn't protect against a compromised computer or someone using a stolen authenticated session."]
  }
];

function initializeWorkbook(): void {
if (!document.getElementById("step-content")) return;
const el = <T extends HTMLElement>(id: string): T => {
  const found = document.getElementById(id);
  if (!found) throw new Error(`Missing UI element: ${id}`);
  return found as T;
};
const chapter = document.body.dataset.chapter ?? "1";
const chapters: Record<string, Step[]> = {"1": chapterOne, "2": chapterTwo, "3": chapterThree, "4": chapterFour, "5": chapterFive, "6": chapterSix};
const steps = chapters[chapter] ?? chapterOne;
const hasLearner = document.body.dataset.learner === "true";
const storageKey = `bmn.guest.lab${chapter}.step`;
let currentStep = 0;
try {
  const saved = hasLearner ? Number(document.body.dataset.savedStep) : Number(localStorage.getItem(storageKey) ?? localStorage.getItem(`bmn.lab${chapter}.step`));
  if (Number.isInteger(saved) && saved >= 0 && saved < steps.length) currentStep = saved;
} catch { /* Navigation also works without browser storage. */ }
if (new URLSearchParams(window.location.search).get("lesson") === "4") {
  currentStep = 3;
}

let progressQueue: Promise<void> = Promise.resolve();
let saveVersion = 0;
function persistProgress(): void {
  const status = el("progress-status");
  if (!hasLearner) {
    try {
      localStorage.setItem(storageKey, String(currentStep));
      status.textContent = "Guest progress saved in this browser.";
      status.dataset.saveState = "guest";
    } catch { status.textContent = "Browser storage unavailable. Sign in to save progress."; status.dataset.saveState = "error"; }
    return;
  }
  const stepToSave = currentStep;
  const version = ++saveVersion;
  status.textContent = "Saving to your learner account…";
  status.dataset.saveState = "saving";
  progressQueue = progressQueue.then(async () => {
    const token = document.querySelector<HTMLMetaElement>('meta[name="csrf-token"]')?.content ?? "";
    const response = await fetch("/api/progress", {
      method: "POST", credentials: "same-origin", keepalive: true,
      headers: {"Content-Type": "application/json", "X-CSRF-Token": token},
      body: JSON.stringify({chapter: Number(chapter), step: stepToSave})
    });
    if (!response.ok) throw new Error(response.status === 401 ? "Sign in again to save progress." : "Progress wasn't saved. Try again.");
    if (version === saveVersion) { status.textContent = "Progress saved to your learner account."; status.dataset.saveState = "saved"; }
  }).catch((error: unknown) => {
    if (version === saveVersion) { status.textContent = error instanceof Error ? error.message : "Progress wasn't saved. Try again."; status.dataset.saveState = "error"; }
  });
}

function render(): void {
  const step = steps[currentStep];
  const number = String(currentStep + 1).padStart(2, "0");
  el("step-label").textContent = `STEP ${number} / ${String(steps.length).padStart(2, "0")}`;
  el("step-kind").textContent = `${number} / ${step.kind}`;
  el("step-title").textContent = step.title;
  // All lesson HTML is authored here; it contains no user input.
  el("step-content").innerHTML = step.content;
  const hints = el("hint-content");
  hints.replaceChildren();
  step.hints.forEach(hint => {
    const p = document.createElement("p");
    p.textContent = hint;
    hints.append(p);
  });
  el<HTMLDetailsElement>("hint-box").open = false;
  el<HTMLButtonElement>("previous-step").disabled = currentStep === 0;
  const nextButton = el<HTMLButtonElement>("next-step");
  nextButton.disabled = false;
  nextButton.textContent = currentStep === steps.length - 1 ? (Number(chapter) < 6 ? "Next lab →" : "Chapter index →") : "Next step →";
  document.querySelectorAll<HTMLElement>("[data-segment]").forEach((segment, i) => {
    segment.classList.toggle("current", i === currentStep);
    segment.classList.toggle("visited", i < currentStep);
  });
  const menu = el("step-menu");
  menu.replaceChildren();
  steps.forEach((s, i) => {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = `${i + 1}. ${s.title}`;
    if (i === currentStep) button.setAttribute("aria-current", "step");
    button.addEventListener("click", () => changeStep(i));
    menu.append(button);
  });
}
function changeStep(index: number): void {
  if (index < 0 || index >= steps.length) return;
  currentStep = index;
  const pageUrl = new URL(window.location.href);
  if (pageUrl.searchParams.has("lesson")) {
    pageUrl.searchParams.delete("lesson");
    window.history.replaceState(null, "", pageUrl.pathname + pageUrl.search + pageUrl.hash);
  }
  el("step-menu").hidden = true;
  el("step-menu-toggle").setAttribute("aria-expanded", "false");
  render();
  const readingPanel = document.querySelector<HTMLElement>(".lesson-body");
  if (readingPanel) readingPanel.scrollTop = 0;
  persistProgress();
  const heading = el("step-title");
  heading.tabIndex = -1;
  heading.focus({preventScroll: true});
}
el("previous-step").addEventListener("click", () => changeStep(currentStep - 1));
el("next-step").addEventListener("click", async () => {
  if (currentStep < steps.length - 1) { changeStep(currentStep + 1); return; }
  const button = el<HTMLButtonElement>("next-step");
  button.disabled = true;
  button.textContent = "Opening…";
  await progressQueue;
  window.location.assign(Number(chapter) < 6 ? `/labs/${Number(chapter) + 1}` : "/labs");
});
el("step-menu-toggle").addEventListener("click", () => {
  const menu = el("step-menu");
  menu.hidden = !menu.hidden;
  el("step-menu-toggle").setAttribute("aria-expanded", String(!menu.hidden));
});
document.addEventListener("keydown", event => {
  if (event.key === "Escape" && !el("step-menu").hidden) {
    el("step-menu").hidden = true;
    el("step-menu-toggle").setAttribute("aria-expanded", "false");
    el("step-menu-toggle").focus();
  }
});
document.addEventListener("click", event => {
  const target = event.target;
  if (target instanceof Node && !el("step-menu").contains(target) && !el("step-menu-toggle").contains(target)) {
    el("step-menu").hidden = true;
    el("step-menu-toggle").setAttribute("aria-expanded", "false");
  }
});
render();
if (/^\/(workspace|records|labs)(\/|$)/.test(window.location.pathname)) persistProgress();
}
initializeWorkbook();
