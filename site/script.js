// The page is complete without JavaScript: controls start hidden and every panel is visible.

const board = document.querySelector(".board");
const views = board.querySelector(".switch");
const cells = [...board.querySelectorAll("[data-json]")];
for (const cell of cells) cell.dataset.printed = cell.textContent;
board.querySelectorAll("tbody tr").forEach((row, i) => row.style.setProperty("--row", i));
views.hidden = false;

views.addEventListener("click", (event) => {
  const button = event.target.closest("button");
  if (!button || button.getAttribute("aria-pressed") === "true") return;
  for (const b of views.children) b.setAttribute("aria-pressed", String(b === button));
  const view = button.dataset.view;
  for (const cell of cells) cell.textContent = cell.dataset[view];
  board.classList.toggle("is-json", view === "json");
  board.classList.remove("turning");
  void board.offsetWidth; // restart the animation
  board.classList.add("turning");
});

const tablist = document.querySelector("[role=tablist]");
const tabs = [...tablist.children];

function select(tab) {
  for (const t of tabs) {
    const active = t === tab;
    t.setAttribute("aria-selected", String(active));
    t.tabIndex = active ? 0 : -1;
    document.getElementById(t.getAttribute("aria-controls")).hidden = !active;
  }
}

for (const panel of document.querySelectorAll(".panel")) panel.setAttribute("role", "tabpanel");
tablist.hidden = false;
select(tabs[0]);

tablist.addEventListener("click", (event) => {
  const tab = event.target.closest("[role=tab]");
  if (tab) select(tab);
});
tablist.addEventListener("keydown", (event) => {
  const i = tabs.indexOf(document.activeElement);
  const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[event.key];
  if (next === undefined) return;
  event.preventDefault();
  const tab = tabs[(next + tabs.length) % tabs.length];
  select(tab);
  tab.focus();
});

document.querySelector("[data-copy]").addEventListener("click", async (event) => {
  const button = event.currentTarget;
  const source = document.getElementById(button.dataset.copy);
  try {
    await navigator.clipboard.writeText(source.textContent);
    button.textContent = "Copied";
    setTimeout(() => { button.textContent = "Copy"; }, 2000);
  } catch {
    getSelection().selectAllChildren(source); // clipboard blocked: leave the text selected
  }
});
