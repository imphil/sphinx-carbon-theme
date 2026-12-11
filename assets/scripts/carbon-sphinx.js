// Runtime behaviour for the Carbon Sphinx theme.
//
// The UI shell is static HTML styled by @carbon/styles, complete without
// this script. The script only adds behaviour by toggling Carbon's state
// classes: the menu on small screens, the search panel, tooltips, the
// light/dark toggle, navigation expand/collapse and the TOC scroll spy.

const MODE_KEY = "carbon-sphinx-mode";
const MODES = ["auto", "light", "dark"];
const MODE_LABELS = {
  auto: "Theme: match system",
  light: "Theme: light",
  dark: "Theme: dark",
};

// ---------------------------------------------------------------- theme mode

function readMode() {
  try {
    const mode = localStorage.getItem(MODE_KEY);
    return MODES.includes(mode) ? mode : "auto";
  } catch {
    return "auto";
  }
}

function writeMode(mode) {
  try {
    localStorage.setItem(MODE_KEY, mode);
  } catch {
    // Storage unavailable (private mode, blocked cookies): keep in-memory only.
  }
}

const darkQuery = window.matchMedia("(prefers-color-scheme: dark)");

/** Apply the Carbon theme zone class for `mode` to <body>. */
function applyMode(mode) {
  const body = document.body;
  const light = body.dataset.lightTheme;
  const dark = body.dataset.darkTheme;
  const useDark = mode === "dark" || (mode === "auto" && darkQuery.matches);
  body.classList.remove(`cds--${light}`, `cds--${dark}`);
  body.classList.add(`cds--${useDark ? dark : light}`);
  body.dataset.mode = mode;
  document.documentElement.style.colorScheme = useDark ? "dark" : "light";

  const toggle = document.querySelector("[data-carbon-theme-toggle]");
  if (toggle) {
    // The tooltip text is also the button's accessible name.
    const tooltip = document.getElementById(toggle.getAttribute("aria-labelledby"));
    if (tooltip) tooltip.textContent = MODE_LABELS[mode];
    for (const icon of toggle.querySelectorAll("[data-mode-icon]")) {
      // SVG elements have no `hidden` property; set the attribute.
      icon.toggleAttribute("hidden", icon.dataset.modeIcon !== mode);
    }
  }
}

function setupThemeToggle() {
  applyMode(readMode());
  darkQuery.addEventListener("change", () => applyMode(readMode()));
  document.querySelector("[data-carbon-theme-toggle]")?.addEventListener("click", () => {
    const next = MODES[(MODES.indexOf(readMode()) + 1) % MODES.length];
    writeMode(next);
    applyMode(next);
  });
}

// ---------------------------------------------------------------- navigation

/**
 * Add expand/collapse buttons to every navigation entry that has children.
 * Branches leading to the current page start expanded. Without JavaScript
 * the full tree is shown, so navigation never depends on this code.
 */
function setupNavigation() {
  const nav = document.querySelector(".carbon-nav-tree");
  if (!nav) return;
  const chevron = document.getElementById("carbon-icon-chevron");
  let counter = 0;
  for (const item of nav.querySelectorAll("li")) {
    const sublist = item.querySelector(":scope > ul");
    if (!sublist) continue;
    const id = sublist.id || `carbon-nav-${counter++}`;
    sublist.id = id;
    const expanded = item.classList.contains("current");
    const button = document.createElement("button");
    button.type = "button";
    button.className = "carbon-nav__toggle";
    button.setAttribute("aria-controls", id);
    button.setAttribute("aria-expanded", String(expanded));
    const label = item.querySelector(":scope > a")?.textContent?.trim() ?? "";
    button.setAttribute("aria-label", `Toggle ${label}`);
    if (chevron) button.append(chevron.content.cloneNode(true));
    button.addEventListener("click", () => {
      const open = button.getAttribute("aria-expanded") === "true";
      button.setAttribute("aria-expanded", String(!open));
    });
    item.classList.add("carbon-nav__parent");
    item.insertBefore(button, sublist);
  }
  // Keep the current page visible in a long navigation tree.
  nav.querySelector("a.current")?.scrollIntoView({ block: "center" });
}

// ---------------------------------------------------------------- menu

/** The header menu button opens the side nav on small screens. */
function setupMenu() {
  const button = document.querySelector("[data-carbon-menu-toggle]");
  const nav = document.getElementById("carbon-side-nav");
  const overlay = document.querySelector("[data-carbon-side-nav-overlay]");
  if (!button || !nav) return;

  const setOpen = (open) => {
    nav.classList.toggle("cds--side-nav--expanded", open);
    overlay?.classList.toggle("cds--side-nav__overlay-active", open);
    button.classList.toggle("cds--header__action--active", open);
    button.setAttribute("aria-expanded", String(open));
    const label = open ? button.dataset.labelClose : button.dataset.labelOpen;
    button.setAttribute("aria-label", label);
    button.title = label;
    for (const icon of button.querySelectorAll("[data-menu-icon]")) {
      icon.toggleAttribute("hidden", icon.dataset.menuIcon !== (open ? "open" : "closed"));
    }
  };
  const isOpen = () => button.getAttribute("aria-expanded") === "true";

  button.addEventListener("click", () => setOpen(!isOpen()));
  overlay?.addEventListener("click", () => setOpen(false));
  // Following a link (possibly to a section of this page) closes the menu.
  nav.addEventListener("click", (event) => {
    if (event.target.closest("a")) setOpen(false);
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && isOpen()) {
      setOpen(false);
      button.focus();
    }
  });
}

// ---------------------------------------------------------------- search

/**
 * The header search action is a link to the search page; with this script
 * it opens Carbon's header panel with a search field instead.
 */
function setupSearchPanel() {
  const action = document.querySelector("[data-carbon-search-toggle]");
  const panel = document.getElementById("carbon-search-panel");
  if (!action || !panel) return;
  action.setAttribute("role", "button");
  action.setAttribute("aria-controls", panel.id);
  action.setAttribute("aria-expanded", "false");

  const isOpen = () => panel.classList.contains("cds--header-panel--expanded");
  const setOpen = (open) => {
    panel.classList.toggle("cds--header-panel--expanded", open);
    action.classList.toggle("cds--header__action--active", open);
    action.setAttribute("aria-expanded", String(open));
    // preventScroll: the panel is still zero wide while it opens; scrolling
    // the input into view would shift the panel's content sideways.
    if (open) panel.querySelector("input")?.focus({ preventScroll: true });
  };

  action.addEventListener("click", (event) => {
    event.preventDefault();
    setOpen(!isOpen());
  });
  // Close on Escape and on clicks outside the panel.
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && isOpen()) {
      setOpen(false);
      action.focus();
    }
  });
  document.addEventListener("click", (event) => {
    if (isOpen() && !panel.contains(event.target) && !action.contains(event.target)) {
      setOpen(false);
    }
  });
  // "/" opens search, like most documentation sites.
  document.addEventListener("keydown", (event) => {
    if (event.key !== "/" || event.defaultPrevented) return;
    if (event.target.closest?.("input, textarea, select, [contenteditable]")) return;
    event.preventDefault();
    setOpen(true);
  });
}

// ---------------------------------------------------------------- tooltips

/**
 * Show Carbon's icon-button tooltips (markup from the header_action macro)
 * on hover and keyboard focus, as Carbon's Tooltip does.
 */
function setupTooltips() {
  for (const container of document.querySelectorAll("[data-carbon-tooltip]")) {
    const trigger = container.querySelector("a, button");
    const popover = container.querySelector(".cds--popover");
    let timer;
    const setOpen = (open, delay = 0) => {
      clearTimeout(timer);
      timer = setTimeout(() => {
        container.classList.toggle("cds--popover--open", open);
        popover?.setAttribute("aria-hidden", String(!open));
      }, delay);
    };
    container.addEventListener("pointerenter", () => setOpen(true, 100));
    container.addEventListener("pointerleave", () => setOpen(false, 300));
    trigger?.addEventListener("focus", () => {
      if (trigger.matches(":focus-visible")) setOpen(true);
    });
    trigger?.addEventListener("blur", () => setOpen(false));
    // Clicking the button (opening a panel, switching theme) hides it.
    trigger?.addEventListener("click", () => setOpen(false));
    container.addEventListener("keydown", (event) => {
      if (event.key === "Escape") setOpen(false);
    });
  }
}

// ---------------------------------------------------------------- page toc

/**
 * Highlight the in-page TOC entry for the section being read: the last
 * section whose heading has scrolled past the top of the viewport. Sections
 * hidden by `toc_depth` highlight their nearest visible parent entry.
 */
function setupScrollSpy() {
  const toc = document.querySelector(".carbon-toc");
  if (!toc) return;
  const entries = [];
  for (const link of toc.querySelectorAll("a[href^='#']")) {
    if (link.hash.length < 2) continue; // the page title entry ("#")
    const section = document.getElementById(decodeURIComponent(link.hash.slice(1)));
    if (!section) continue;
    // Sphinx puts the id on <section>; measure its heading if it has one.
    const heading = section.querySelector(":scope > :is(h1, h2, h3, h4, h5, h6)") ?? section;
    entries.push({ link, heading });
  }
  if (!entries.length) return;

  const visibleLink = (link) => {
    let current = link;
    while (current && !current.offsetParent) {
      current = current.closest("ul")?.closest("li")?.querySelector(":scope > a") ?? null;
    }
    return current;
  };

  let active = null;
  let scheduled = false;
  const update = () => {
    scheduled = false;
    const threshold = parseFloat(getComputedStyle(document.documentElement).scrollPaddingTop) || 64;
    let current = entries[0];
    for (const entry of entries) {
      if (entry.heading.getBoundingClientRect().top - threshold <= 1) current = entry;
      else break;
    }
    // At the very bottom, the last section counts as read.
    if (window.innerHeight + window.scrollY >= document.documentElement.scrollHeight - 2) {
      current = entries[entries.length - 1];
    }
    const link = visibleLink(current.link);
    if (link === active) return;
    active?.classList.remove("carbon-toc__active");
    active = link;
    active?.classList.add("carbon-toc__active");
  };
  const schedule = () => {
    if (!scheduled) {
      scheduled = true;
      requestAnimationFrame(update);
    }
  };
  window.addEventListener("scroll", schedule, { passive: true });
  window.addEventListener("resize", schedule, { passive: true });
  update();
}

// ---------------------------------------------------------------- tables

/** Let wide tables scroll horizontally instead of overflowing the page. */
function wrapTables() {
  for (const table of document.querySelectorAll(".carbon-article table.docutils")) {
    if (table.parentElement.classList.contains("carbon-table-wrapper")) continue;
    const wrapper = document.createElement("div");
    wrapper.className = "carbon-table-wrapper";
    table.before(wrapper);
    wrapper.append(table);
  }
}

function init() {
  setupThemeToggle();
  wrapTables();
  setupNavigation();
  setupMenu();
  setupSearchPanel();
  setupTooltips();
  setupScrollSpy();
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", init);
} else {
  init();
}
