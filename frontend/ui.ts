// Presentation-only controls. Lab requests and account authorization stay on the server.
document.body.classList.add("js-ready");

function setView(view: "app" | "workbook"): void {
  document.body.dataset.mobileView = view;
  document.querySelectorAll<HTMLButtonElement>("[data-view]").forEach(control => {
    control.setAttribute("aria-pressed", String(control.dataset.view === view));
  });
}
document.querySelectorAll<HTMLButtonElement>("[data-view]").forEach(button => {
  button.addEventListener("click", () => {
    const view = button.dataset.view;
    if (view !== "app" && view !== "workbook") return;
    setView(view);
  });
});
document.querySelector('.skip-link[href="#workspace"]')?.addEventListener("click", () => setView("app"));
document.querySelector('.guide-skip')?.addEventListener("click", () => setView("workbook"));

document.querySelectorAll<HTMLButtonElement>("[data-password-toggle]").forEach(button => {
  button.addEventListener("click", () => {
    const field = document.getElementById(button.dataset.passwordToggle ?? "");
    if (!(field instanceof HTMLInputElement)) return;
    const show = field.type === "password";
    field.type = show ? "text" : "password";
    button.textContent = show ? "Hide" : "Show";
    button.setAttribute("aria-pressed", String(show));
    button.setAttribute("aria-label", show ? "Hide password" : "Show password");
  });
});

document.querySelectorAll<HTMLButtonElement>("[data-copy-code]").forEach(button => {
  button.addEventListener("click", async () => {
    const source = document.getElementById(button.dataset.copyCode ?? "");
    const status = document.getElementById("copy-status");
    if (!source) return;
    const code = Array.from(source.querySelectorAll(".source-line code")).map(line => line.textContent ?? "").join("\n");
    try {
      await navigator.clipboard.writeText(code);
      button.textContent = "Copied";
      if (status) status.textContent = "Code copied. Make your repair in your editor.";
      window.setTimeout(() => { button.textContent = "Copy code"; }, 1800);
    } catch {
      if (status) status.textContent = "Copy unavailable. Select the code and copy it manually.";
      button.textContent = "Copy unavailable";
      window.setTimeout(() => { button.textContent = "Copy code"; }, 2400);
    }
  });
});

if (document.body.dataset.learner !== "true") {
  document.querySelectorAll<HTMLElement>("[data-guest-chapter]").forEach(label => {
    const chapter = label.dataset.guestChapter;
    const count = Number(label.dataset.stepCount);
    try {
      const raw = localStorage.getItem(`bmn.guest.lab${chapter}.step`) ?? localStorage.getItem(`bmn.lab${chapter}.step`);
      if (raw === null) return;
      const step = Number(raw);
      if (Number.isInteger(step) && step >= 0 && step < count) label.textContent = `Resume / step ${step + 1}`;
    } catch { /* The chapter index works without browser storage. */ }
  });
}
