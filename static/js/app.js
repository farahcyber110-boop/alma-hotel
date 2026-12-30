// Small shared behaviour; search, stay and quote are all plain form posts and links.
document.documentElement.classList.add("js");

// A check-out before the new check-in moves to the following day. Both events are heard: some
// engines report a filled date with "input" only.
function followCheckIn(event) {
  const input = event.target;
  if (input.name !== "check_in" || !input.value) return;
  const checkOut = input.form?.elements.namedItem("check_out");
  if (!checkOut) return;
  const next = new Date(`${input.value}T00:00:00Z`);
  next.setUTCDate(next.getUTCDate() + 1);
  const earliest = next.toISOString().slice(0, 10);
  checkOut.min = earliest;
  if (checkOut.value <= input.value) checkOut.value = earliest;
}
document.addEventListener("input", followCheckIn);
document.addEventListener("change", followCheckIn);

// Keep unsent stay fields over a language switch by carrying them in the return address.
document.addEventListener("submit", (event) => {
  const next = event.target.querySelector("input[name=next]");
  const form = document.querySelector("form[data-keep-form]");
  if (!next || !form) return;
  const url = new URL(next.value, window.location.origin);
  for (const field of form.querySelectorAll("[data-keep]")) url.searchParams.set(field.name, field.value);
  next.value = url.pathname + url.search;
});

// The language menu also closes on Escape, on choosing the current language and on leaving it.
function closeLanguageMenus(keep) {
  for (const menu of document.querySelectorAll("details.lang[open]")) {
    if (!menu.contains(keep)) menu.open = false;
  }
}
document.addEventListener("click", (event) => {
  closeLanguageMenus(event.target);
  const current = event.target.closest(".lang-menu [aria-current]");
  if (!current) return;
  const menu = current.closest("details");
  menu.open = false;
  menu.querySelector("summary").focus();
});
document.addEventListener("focusin", (event) => closeLanguageMenus(event.target));
document.addEventListener("keydown", (event) => {
  const menu = event.key === "Escape" && document.querySelector("details.lang[open]");
  if (!menu) return;
  menu.open = false;
  menu.querySelector("summary").focus();
});

// Show or hide a password without sending it anywhere.
document.addEventListener("click", (event) => {
  const button = event.target.closest("[data-reveal]");
  if (!button) return;
  const input = document.getElementById(button.dataset.reveal);
  const show = input.type === "password";
  input.type = show ? "text" : "password";
  button.setAttribute("aria-pressed", String(show));
});

// Account forms keep typed values over a language switch in this tab only, never in the
// address. Passwords and hidden fields are left out.
const KEPT = "alma-form";
const keptFields = (form) =>
  [...form.elements].filter(
    (el) =>
      el.name &&
      !el.dataset.reveal &&
      ("phoneCountry" in el.dataset || !["password", "hidden", "submit"].includes(el.type)),
  );

document.addEventListener("submit", (event) => {
  const form = document.querySelector("form[data-preserve]");
  if (!form || !event.target.querySelector("input[name=next]") || event.target === form) return;
  if (!event.submitter || event.submitter.name !== "language") return;
  const values = Object.fromEntries(
    keptFields(form).map((el) => [el.name, el.type === "checkbox" ? el.checked : el.value]),
  );
  sessionStorage.setItem(KEPT, JSON.stringify({ form: form.dataset.preserve, values }));
});

(() => {
  const saved = JSON.parse(sessionStorage.getItem(KEPT) || "null");
  sessionStorage.removeItem(KEPT);
  const form = document.querySelector("form[data-preserve]");
  if (!saved || !form || form.dataset.preserve !== saved.form) return;
  for (const el of keptFields(form)) {
    if (!(el.name in saved.values)) continue;
    if (el.type === "checkbox") el.checked = saved.values[el.name];
    else el.value = saved.values[el.name];
  }
})();

// Editing the stay from Checkout keeps the typed guest details for the way back, in this tab and
// for this account only. The tick box is left out: a changed stay is accepted again.
const DRAFT = "alma-checkout";
document.addEventListener("click", (event) => {
  if (!event.target.closest("[data-keep-draft]")) return;
  const form = document.querySelector('form[data-preserve="checkout"]');
  if (!form) return;
  const values = Object.fromEntries(
    keptFields(form).filter((el) => el.type !== "checkbox").map((el) => [el.name, el.value]),
  );
  sessionStorage.setItem(DRAFT, JSON.stringify({ owner: form.dataset.owner, values }));
});

(() => {
  if (document.querySelector("[data-booking-done]")) sessionStorage.removeItem(DRAFT);
  const form = document.querySelector('form[data-preserve="checkout"]');
  if (!form) return;
  const saved = JSON.parse(sessionStorage.getItem(DRAFT) || "null");
  sessionStorage.removeItem(DRAFT);
  if (!saved || saved.owner !== form.dataset.owner) return;
  for (const el of keptFields(form)) if (el.name in saved.values) el.value = saved.values[el.name];
})();

// Errors. A message goes away only when the browser can repeat the check that failed; anything
// only the server can judge (a taken address, a wrong password) stays until it is sent again.
const phoneLooksRight = (value) => {
  // Only the shape: whether it is a real number for its country is the server's to say.
  const digits = value.replace(/\D/g, "").length;
  return /^\+?[0-9 ()-]+$/.test(value.trim()) && digits >= 5 && digits <= 15;
};

function isCorrected(input, kind) {
  const value = input.type === "checkbox" ? (input.checked ? "on" : "") : input.value.trim();
  const form = input.form;
  if (kind === "required") return value !== "";
  if (kind === "invalid") return input.type === "email" && /^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(value);
  if (kind === "phone") return phoneLooksRight(value);
  if (kind === "password_mismatch") {
    const first = form.elements.namedItem(input.name.replace("2", "1"));
    return value !== "" && first?.value === input.value;
  }
  // Today in Amman, as the server counts it.
  if (kind === "past") return value >= new Date().toLocaleDateString("en-CA", { timeZone: "Asia/Amman" });
  if (kind === "order") return value > form.elements.namedItem("check_in").value;
  return false;
}

function clearCorrected(form) {
  if (!form) return;
  for (const message of form.querySelectorAll("[data-error-for]")) {
    const input = document.getElementById(message.dataset.errorFor);
    if (!input || !isCorrected(input, message.dataset.kind)) continue;
    input.removeAttribute("aria-invalid");
    const rest = (input.getAttribute("aria-describedby") || "")
      .split(" ")
      .filter((id) => id && id !== message.id);
    if (rest.length) input.setAttribute("aria-describedby", rest.join(" "));
    else input.removeAttribute("aria-describedby");
    message.remove();
  }
}
for (const type of ["input", "change"]) {
  document.addEventListener(type, (event) => clearCorrected(event.target.form));
}

// After a send with errors, take the reader to the first one.
function showFirstError() {
  const first =
    document.querySelector("main [aria-invalid='true']") ||
    document.querySelector("main [data-error-summary]");
  if (!first || !first.offsetParent) return;
  first.focus({ preventScroll: true });
  first.scrollIntoView({ block: "center" });
}

// The password rules the browser can judge. The server still applies every rule.
const RULES = { length: (v) => v.length >= 8, digits: (v) => v !== "" && !/^\d+$/.test(v) };
document.addEventListener("input", (event) => {
  const list = document.querySelector(`[data-rules="${event.target.id}"]`);
  if (!list) return;
  const met = list.parentElement.querySelector("template[data-met]").content.textContent;
  for (const item of list.querySelectorAll("[data-rule]")) {
    const ok = RULES[item.dataset.rule](event.target.value);
    item.classList.toggle("text-success", ok);
    item.querySelector(".rule-mark").textContent = ok ? "✓" : "○";
    item.querySelector("[data-rule-state]").textContent = ok ? `: ${met}` : "";
  }
});

// The current password is asked for only once the email is being changed.
function watchEmailChange() {
  const block = document.querySelector("[data-email-confirm]");
  if (!block) return;
  const email = document.getElementById(block.dataset.emailConfirm);
  const password = block.querySelector("input");
  const update = () => {
    const changed = email.value.trim() !== block.dataset.original;
    block.hidden = !changed && !block.querySelector("[data-error-for]");
    if (block.hidden) password.value = "";
  };
  email.addEventListener("input", update);
  update();
}
watchEmailChange();
showFirstError();

// One press is enough to confirm; the server also refuses duplicates.
document.addEventListener("submit", (event) => {
  if (!event.target.matches("form[data-once]")) return;
  if (event.target.dataset.sent) event.preventDefault();
  event.target.dataset.sent = "1";
  for (const button of event.target.querySelectorAll("[type=submit]")) button.setAttribute("aria-disabled", "true");
});
window.addEventListener("pageshow", () => {
  for (const form of document.querySelectorAll("form[data-once]")) {
    delete form.dataset.sent;
    for (const button of form.querySelectorAll("[type=submit]")) button.removeAttribute("aria-disabled");
  }
});

// Copy the booking reference and say so.
document.addEventListener("click", async (event) => {
  const button = event.target.closest("[data-copy]");
  if (!button) return;
  const status = document.getElementById("copy-status");
  try {
    await navigator.clipboard.writeText(button.dataset.copy);
    status.textContent = status.dataset.done;
  } catch {
    // No clipboard access: select the reference so it can be copied by hand.
    window.getSelection().selectAllChildren(document.getElementById("reference"));
    status.textContent = status.dataset.failed;
  }
});

// Share Confirmation: the phone's share sheet where files can be shared, else the plain download
// link. The PDF is fetched ahead, because fetching after the tap can lose the permission to share.
(() => {
  const link = document.querySelector("a[data-share]");
  if (!link || !navigator.canShare) return;
  let file = null;
  fetch(link.href, { credentials: "same-origin" })
    .then((response) => (response.ok && !response.redirected ? response.blob() : null))
    .then((blob) => {
      if (!blob) return;
      const candidate = new File([blob], link.dataset.share, { type: "application/pdf" });
      if (navigator.canShare({ files: [candidate] })) file = candidate;
    })
    .catch(() => {});
  const download = () => {
    const anchor = document.createElement("a");
    anchor.href = URL.createObjectURL(file);
    anchor.download = file.name;
    anchor.click();
    URL.revokeObjectURL(anchor.href);
  };
  link.addEventListener("click", (event) => {
    if (!file) return; // the link downloads
    event.preventDefault();
    navigator.share({ files: [file] }).catch((error) => {
      // Closing the share sheet is a choice, not a failure.
      if (error.name !== "AbortError") download();
    });
  });
})();

// Content still below the screen rises once as it is reached (motion.css). Without scripts, or
// with reduced motion, it is simply there. Positions are read on scroll, so nothing depends on
// having seen an element cross the edge: a jump past it shows it too.
(() => {
  const moving = window.matchMedia("screen and (prefers-reduced-motion: no-preference)");
  if (!moving.matches) return;
  const items = (target) => (target.hasAttribute("data-rise-group") ? [...target.children] : [target]);
  const pending = new Set();
  let order = 0; // things that arrive together follow one another

  function arrive(target) {
    pending.delete(target);
    for (const element of items(target)) {
      const delay = Math.min(order++, 3) * 90;
      element.style.setProperty("--rise-delay", `${delay}ms`);
      element.dataset.rise = "in";
      // Cleared afterwards, so the card's own hover transitions are not delayed.
      setTimeout(() => {
        element.removeAttribute("data-rise");
        element.style.removeProperty("--rise-delay");
      }, delay + 700);
    }
  }

  let queued = false;
  function check() {
    queued = false;
    order = 0;
    const line = window.innerHeight * 0.95;
    for (const target of pending) if (target.getBoundingClientRect().top < line) arrive(target);
  }
  function queue() {
    if (queued || !pending.size) return;
    queued = true;
    setTimeout(check, 60);
  }

  const targets = [...document.querySelectorAll("[data-rise]")];
  for (const group of document.querySelectorAll("[data-rise-group]")) {
    // A sideways row arrives as one; a list is revealed item by item. The first three of a
    // staggered list already have their own entrance.
    if (group.scrollWidth > group.clientWidth + 1) targets.push(group);
    else targets.push(...[...group.children].slice(group.classList.contains("stagger") ? 3 : 0));
  }
  for (const target of targets) {
    if (target.getBoundingClientRect().top <= window.innerHeight) continue;
    for (const element of items(target)) element.dataset.rise = "wait";
    pending.add(target);
  }
  window.addEventListener("scroll", queue, { passive: true });
  window.addEventListener("resize", queue);
})();

// A browser may skip a page transition (a hidden tab, a slow page). That is not an error.
for (const type of ["pageswap", "pagereveal"]) {
  window.addEventListener(type, (event) => {
    event.viewTransition?.ready.catch(() => {});
    event.viewTransition?.finished.catch(() => {});
  });
}

// Which slide of a scrolling row is in view, in either text direction.
function watchSlides(component) {
  const observer = new IntersectionObserver(
    (entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) component.index = Number(entry.target.dataset.slide);
      }
    },
    { root: component.$refs.track, threshold: 0.8 },
  );
  for (const slide of component.$refs.track.children) observer.observe(slide);
}

function scrollToSlide(component, index) {
  component.index = index;
  component.$refs.track.children[index].scrollIntoView({ block: "nearest", inline: "center" });
}

document.addEventListener("alpine:init", () => {
  window.Alpine.data("carousel", () => ({
    index: 0,
    init() {
      watchSlides(this);
    },
    go(index) {
      scrollToSlide(this, index);
    },
  }));

  window.Alpine.data("gallery", () => ({
    index: 0,
    open: false,
    openedAt: 0,
    rtl: document.documentElement.dir === "rtl",
    init() {
      watchSlides(this);
    },
    go(index) {
      scrollToSlide(this, index);
    },
    show(index) {
      this.index = index;
      this.openedAt = index;
      this.open = true;
    },
    close() {
      if (!this.open) return;
      this.open = false;
      this.index = this.openedAt;
    },
    step(by) {
      const count = this.$refs.track.children.length;
      this.index = (this.index + by + count) % count;
    },
  }));
});
