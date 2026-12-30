// The country list on phone inputs. The server validates the number for the chosen country and
// stores it in E.164 form, so this only has to say which country was chosen.
(() => {
  if (!window.intlTelInput) return; // the plain input keeps working
  const page = document.documentElement;
  // The spoken name starts with what the button shows, the dial code (WCAG 2.5.3).
  const words =
    page.lang === "ar"
      ? { ...window.itiArabic, selectedCountryAriaLabel: "${dialCode} ${countryName}، تغيير دولة رقم الهاتف" }
      : { selectedCountryAriaLabel: "${dialCode} ${countryName}, change the country of the phone number" };

  for (const input of document.querySelectorAll("input[data-phone]")) {
    const country = input.form.elements.namedItem(`${input.name}_country`);
    const focused = document.activeElement === input;
    const selector = window.intlTelInput(input, {
      initialCountry: country.value.toLowerCase(),
      countryOrder: ["jo"],
      separateDialCode: true,
      formatAsYouType: false,
      strictMode: false,
      placeholderNumberPolicy: "OFF",
      countryNameLocale: page.lang,
      uiTranslations: words,
    });
    // The number reads left to right; the list of countries follows the page.
    const list = input.parentElement.querySelector(".iti__country-selector");
    if (list) list.dir = page.dir;
    input.addEventListener("countrychange", () => {
      const chosen = selector.getSelectedCountry();
      if (chosen) country.value = chosen.iso2.toUpperCase();
    });
    // A saved +number picks its own country when the list is built.
    const chosen = selector.getSelectedCountry();
    if (chosen) country.value = chosen.iso2.toUpperCase();
    if (focused) input.focus();
  }
})();
