// Copy-to-clipboard for example test cases (Codeforces-style).
// Any element with [data-copy] copies the text of the element whose id
// matches its data-copy value, then shows brief "Copied!" feedback.
document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-copy]");
  if (!button) return;

  const target = document.getElementById(button.dataset.copy);
  if (!target) return;

  try {
    await navigator.clipboard.writeText(target.textContent);
    const original = button.textContent;
    button.textContent = "Copied!";
    setTimeout(() => {
      button.textContent = original;
    }, 1200);
  } catch {
    // Clipboard API can fail on insecure origins; ignore silently.
  }
});

// Submit form: enable the button only when a problem is chosen and code is present.
(() => {
  const form = document.querySelector('form[action="/submit"]');
  if (!form) return;

  const problem = form.querySelector("#problem_id");
  const code = form.querySelector("#source_code");
  const button = form.querySelector("#submit-btn");

  const refresh = () => {
    button.disabled = !(problem.value && code.value.trim());
  };

  problem.addEventListener("change", refresh);
  code.addEventListener("input", refresh);
  refresh(); // set initial state (e.g. problem pre-selected from URL)
})();

// In the code textarea, Tab inserts spaces instead of moving focus away.
(() => {
  const code = document.getElementById("source_code");
  if (!code) return;

  const INDENT = "    "; // 4 spaces

  code.addEventListener("keydown", (event) => {
    if (event.key !== "Tab") return;
    event.preventDefault();

    const start = code.selectionStart;
    const end = code.selectionEnd;
    code.value = code.value.slice(0, start) + INDENT + code.value.slice(end);
    // Put the caret right after the inserted spaces.
    code.selectionStart = code.selectionEnd = start + INDENT.length;

    // The value changed programmatically: re-run the submit-button check.
    code.dispatchEvent(new Event("input"));
  });
})();

// Submission detail: poll the API until the verdict is in, then stop.
(() => {
  const el = document.getElementById("verdict");
  if (!el) return;

  const status = el.dataset.status;
  // Already finished on page load (done/error): nothing to poll.
  if (status === "done" || status === "error") return;

  const id = el.dataset.submissionId;
  const runtimeEl = document.getElementById("runtime");

  const verdictClass = (verdict) => (verdict === "AC" ? "text-ok" : "text-fail");

  const poll = async () => {
    try {
      const res = await fetch(`/api/v1/submissions/${id}`);
      if (!res.ok) return;
      const data = await res.json();

      if (data.status === "done") {
        el.textContent = data.verdict;
        el.className = "font-semibold " + verdictClass(data.verdict);
        if (runtimeEl && data.runtime_ms != null) runtimeEl.textContent = data.runtime_ms + " ms";
        clearInterval(timer); // stop polling: we have a verdict
      } else if (data.status === "error") {
        el.textContent = "error";
        el.className = "font-semibold text-sys";
        clearInterval(timer);
      } else {
        el.textContent = data.status; // still queued/judging
      }
    } catch {
      // network hiccup: keep polling
    }
  };

  const timer = setInterval(poll, 2000); // every 2s
  poll(); // and once immediately
})();
