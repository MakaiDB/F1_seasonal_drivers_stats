const statusEl = document.getElementById("status");
const table = document.getElementById("standings");
const tbody = table.querySelector("tbody");
const resultsEl = document.getElementById("results");

let drivers = [];
let favorites = new Map(); // driver_id -> note

function showMessage(text, cls = "") {
  statusEl.textContent = text;
  statusEl.className = cls;
}

async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (res.status === 204) return null;
  const data = await res.json();
  if (!res.ok) throw new Error(data.error || "Request failed");
  return data;
}

function cell(text) {
  const td = document.createElement("td");
  td.textContent = text ?? "";
  return td;
}

function nameCell(d) {
  const td = document.createElement("td");
  const btn = document.createElement("button");
  btn.className = "link";
  btn.textContent = d.name;
  btn.addEventListener("click", () => loadDriverResults(d));
  td.append(btn);
  return td;
}

function starCell(d) {
  const td = document.createElement("td");
  const btn = document.createElement("button");
  const isFav = favorites.has(d.driver_id);
  btn.className = "star";
  btn.textContent = isFav ? "★" : "☆";
  btn.title = isFav ? "Remove favorite" : "Add favorite";
  btn.addEventListener("click", () => toggleFavorite(d.driver_id, btn));
  td.append(btn);
  return td;
}

function noteCell(d) {
  const td = document.createElement("td");
  if (!favorites.has(d.driver_id)) return td;
  const input = document.createElement("input");
  input.type = "text";
  input.maxLength = 500;
  input.placeholder = "Add a note…";
  input.value = favorites.get(d.driver_id);
  const save = document.createElement("button");
  save.textContent = "Save";
  save.addEventListener("click", () => saveNote(d.driver_id, input.value, save));
  td.append(input, save);
  return td;
}

function render() {
  tbody.replaceChildren();
  for (const d of drivers) {
    const tr = document.createElement("tr");
    tr.append(cell(d.position), nameCell(d), cell(d.team), cell(d.points), cell(d.wins));
    tr.append(starCell(d), noteCell(d));
    tbody.append(tr);
  }
}

async function toggleFavorite(id, btn) {
  btn.disabled = true;
  try {
    if (favorites.has(id)) {
      await api(`/api/favorites/${encodeURIComponent(id)}`, { method: "DELETE" });
      favorites.delete(id);
    } else {
      await api("/api/favorites", { method: "POST", body: JSON.stringify({ driver_id: id }) });
      favorites.set(id, "");
    }
    showMessage("");
    render();
  } catch (err) {
    showMessage("Error: " + err.message, "error");
    btn.disabled = false;
  }
}

async function saveNote(id, note, btn) {
  btn.disabled = true;
  btn.textContent = "Saving…";
  try {
    const fav = await api(`/api/favorites/${encodeURIComponent(id)}`, {
      method: "PUT",
      body: JSON.stringify({ note }),
    });
    favorites.set(id, fav.note);
    showMessage("Note saved.");
  } catch (err) {
    showMessage("Error: " + err.message, "error");
  } finally {
    btn.disabled = false;
    btn.textContent = "Save";
  }
}

async function loadDriverResults(driver) {
  resultsEl.hidden = false;
  resultsEl.className = "";
  resultsEl.textContent = `Loading ${driver.name} results…`;
  try {
    const data = await api(`/api/drivers/${encodeURIComponent(driver.driver_id)}/results`);
    const heading = document.createElement("h2");
    heading.textContent = `${driver.name}: ${data.results.length} races`;
    const t = document.createElement("table");
    const thead = document.createElement("thead");
    const hr = document.createElement("tr");
    for (const label of ["Race", "Round", "Grid", "Final Pos", "Pts", "Status"]) {
      const th = document.createElement("th");
      th.textContent = label;
      hr.append(th);
    }
    thead.append(hr);
    const body = document.createElement("tbody");
    for (const r of data.results) {
      const tr = document.createElement("tr");
      tr.append(cell(r.race), cell(r.round), cell(r.grid), cell(r.position), cell(r.points), cell(r.status));
      body.append(tr);
    }
    t.append(thead, body);
    resultsEl.replaceChildren(heading, t);
  } catch (err) {
    resultsEl.className = "error";
    resultsEl.textContent = "Error: " + err.message;
  }
}

async function init() {
  try {
    const [data, favData] = await Promise.all([api("/api/drivers"), api("/api/favorites")]);
    document.getElementById("season").textContent = data.season;
    drivers = data.drivers;
    favorites = new Map(favData.favorites.map((f) => [f.driver_id, f.note]));
    render();
    table.hidden = false;
    showMessage(data.warning || "", data.warning ? "warn" : "");
  } catch (err) {
    showMessage("Error: " + err.message, "error");
  }
}

init();