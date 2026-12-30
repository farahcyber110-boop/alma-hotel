// Accessibility touches on the staff admin. Loaded in <head>, so it follows the page as it is
// parsed and as the theme and Django's widgets add to it later.
(function () {
  function fix(element) {
    // The theme draws icons as words in an icon font ("filter_list"): a screen reader would read
    // them out. Every control that has only an icon carries its name in text or aria-label.
    if (element.matches(".material-symbols-outlined")) element.setAttribute("aria-hidden", "true");
    // Django's picker help icon is an empty span with a label, which needs a role to allow one.
    if (element.matches(".help-tooltip[aria-label]")) element.setAttribute("role", "img");
    if (element.matches("iframe.related-modal-frame")) follow(element);
  }
  // The menu beside a related field is shown a moment after it is opened, and a hidden link
  // cannot take the focus: try again until it does.
  window.almaFocusFirst = function focusFirst(menu, tries = 40) {
    const link = menu.querySelector("a[href]");
    link?.focus();
    if (link && document.activeElement !== link && tries > 0) {
      setTimeout(() => focusFirst(menu, tries - 1), 25);
    }
  };
  // The theme opens a related record's form in a modal frame but leaves the keyboard behind it.
  // Take the focus into the form, and bring it back to the menu button when the form closes.
  function follow(frame) {
    const menu = document.getElementById(frame.name)?.closest("nav[id^=related-widget-wrapper-]");
    const opener = menu && document.querySelector(`[data-id="${menu.id}"] button[aria-expanded]`);
    const back = () => setTimeout(() => opener?.focus(), 100);
    frame.addEventListener("load", () => {
      const form = frame.contentDocument;
      if (form.getElementById("django-admin-popup-response-constants")) return back();
      form.addEventListener("keydown", (event) => {
        if (event.key !== "Escape") return;
        window.Alpine.$data(document.body).openModal = false;
        back();
      });
      setTimeout(() => {
        const first = "#content-main :is(input:not([type=hidden]), select, textarea, a[href])";
        // Not if someone is already in the form: that would pull them back to the first field.
        const inside = document.activeElement === frame
          && form.activeElement?.closest("#content-main");
        if (!inside) form.querySelector(first)?.focus();
      }, 100);
    });
  }
  const WANTED = ".material-symbols-outlined, .help-tooltip[aria-label], iframe.related-modal-frame";
  new MutationObserver((changes) => {
    for (const change of changes) {
      for (const node of change.addedNodes) {
        if (node.nodeType !== Node.ELEMENT_NODE) continue;
        fix(node);
        node.querySelectorAll(WANTED).forEach(fix);
      }
    }
  }).observe(document.documentElement, { childList: true, subtree: true });
})();
