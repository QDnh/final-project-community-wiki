// Toasts, HTMX error messages, "Copy link" buttons, infobox pre-fill and the
// Archivist-promotion confirmation.
(function () {
  const TOAST_MS = 5000;

  function container() {
    return document.getElementById("toasts");
  }

  // Each toast closes on click. Success and info toasts also close after a few
  // seconds; warnings and errors stay until clicked, so there is time to read them.
  function arm(toast) {
    if (toast.dataset.armed) return;
    toast.dataset.armed = "1";
    toast.title = "Click to close";
    toast.addEventListener("click", () => toast.remove());
    const stays = toast.matches(".alert-warning, .alert-error");
    if (!stays) setTimeout(() => toast.remove(), TOAST_MS);
  }

  function armAll() {
    container().querySelectorAll("[data-toast]").forEach(arm);
  }

  function showToast(text, kind) {
    const toast = document.createElement("div");
    toast.setAttribute("role", "alert");
    toast.dataset.toast = "";
    const kinds = { error: "alert-error", success: "alert-success" };
    toast.className = "alert cursor-pointer " + (kinds[kind] || "alert-info");
    const span = document.createElement("span");
    span.textContent = text;
    toast.appendChild(span);
    container().appendChild(toast);
  }

  document.addEventListener("DOMContentLoaded", () => {
    armAll();
    // Toasts added later (HTMX out-of-band swaps, showToast) are armed as they arrive.
    new MutationObserver(armAll).observe(container(), { childList: true });
  });

  // The server answered with an error status.
  document.addEventListener("htmx:responseError", (event) => {
    const status = event.detail.xhr.status;
    let text;
    if (status === 403) text = "You don't have permission to do that.";
    else if (status === 404) text = "That item no longer exists. Reload the page and try again.";
    else if (status === 400) text = "That request was not valid. Reload the page and try again.";
    else text = `Something went wrong on the server (error ${status}). Please try again.`;
    showToast(text, "error");
  });

  // The request never reached the server.
  document.addEventListener("htmx:sendError", () => {
    showToast("Could not reach the server. Check your connection and try again.", "error");
  });

  // "Copy link" buttons copy their entry's canonical URL to the clipboard.
  document.addEventListener("click", (event) => {
    const button = event.target.closest("[data-copy-link]");
    if (!button) return;
    if (!navigator.clipboard) {
      // The clipboard API only exists on secure pages (https or localhost).
      showToast("Could not copy the link. Copy it from the address bar.", "error");
      return;
    }
    navigator.clipboard
      .writeText(button.dataset.copyLink)
      .then(() => showToast("Link copied to the clipboard.", "success"))
      .catch(() => showToast("Could not copy the link. Copy it from the address bar.", "error"));
  });

  // Entry form: choosing a type pre-fills the infobox with that type's suggested labels,
  // but only while the infobox is empty or still holds an untouched pre-fill.
  document.addEventListener("change", (event) => {
    const select = event.target;
    if (select.name !== "entry_type" || !select.closest("[data-infobox-prefill]")) return;
    const data = document.getElementById("infobox-templates");
    const infobox = select.form.elements.namedItem("infobox");
    if (!data || !infobox) return;
    const templates = JSON.parse(data.textContent);
    const untouched = infobox.value.trim() === "" || infobox.value === infobox.dataset.prefilled;
    if (!untouched) return;
    infobox.value = templates[select.value] || "";
    infobox.dataset.prefilled = infobox.value;
  });

  // Promoting to Archivist can only be undone by the site owner, so ask first.
  document.addEventListener("htmx:confirm", (event) => {
    const form = event.detail.elt;
    if (!form.matches("[data-confirm-archivist]")) return;
    if (form.querySelector("select[name=tier]").value !== "3") return;
    event.preventDefault();
    const name = form.dataset.confirmArchivist;
    if (confirm(`Promote ${name} to Archivist? Only the site owner can undo this.`)) {
      event.detail.issueRequest(true);
    }
  });
})();
