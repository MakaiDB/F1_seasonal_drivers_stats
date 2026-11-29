const statusEl = document.getElementById("status");
const table = document.getElementById("standings");
const tbody = table.querySelector("tbody");

function cell(text) {
  const td = document.createElement("td");
  td.textContent = text ?? "";
  return td;
}

async function loadDrivers() {
  try {
    const res = await fetch("/api/drivers");
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || "Request failed");

    document.getElementById("season").textContent = data.season;
    tbody.replaceChildren();
    for (const d of data.drivers) {
      const tr = document.createElement("tr");
      tr.append(cell(d.position), cell(d.name), cell(d.team), cell(d.points), cell(d.wins));
      tbody.append(tr);
    }
    table.hidden = false;
    statusEl.textContent = data.warning || "";
    statusEl.className = data.warning ? "warn" : "";
  } catch (err) {
    statusEl.textContent = "Error: " + err.message;
    statusEl.className = "error";
  }
}

loadDrivers();