/**
 * Shared client utilities for ITATS UI.
 */

async function fetchJson(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json();
  return { ok: response.ok, status: response.status, data };
}

function escapeCsvCell(value) {
  const str = String(value ?? "");
  if (/[",\n\r]/.test(str)) {
    return `"${str.replace(/"/g, '""')}"`;
  }
  return str;
}

function downloadTableAsCsv(tableSelector, filename, skipLastColumn = false) {
  const table = document.querySelector(tableSelector);
  if (!table) return;

  const lines = [];
  const rows = Array.from(table.querySelectorAll("tr"));
  rows.forEach((row) => {
    const cells = Array.from(row.querySelectorAll("th, td"));
    if (skipLastColumn && cells.length > 0) {
      cells.pop();
    }
    if (cells.length > 0) {
      lines.push(cells.map((cell) => escapeCsvCell(cell.innerText.trim())).join(","));
    }
  });

  const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
  const link = document.createElement("a");
  link.href = URL.createObjectURL(blob);
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
}

function openModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) modal.classList.add("open");
}

function closeModal(modalId) {
  const modal = document.getElementById(modalId);
  if (modal) modal.classList.remove("open");
}

async function openAdminProfileModal() {
  openModal("profileModal");
  const target = document.getElementById("modalProfileText");
  if (!target) return;

  try {
    const { ok, data } = await fetchJson("/admin_profile");
    if (!ok) {
      target.textContent = "Unable to load profile.";
      return;
    }
    target.innerHTML = `
      <div class="form-grid" style="gap: 0.5rem;">
        <div><strong>Username:</strong> ${data.admin_username || "—"}</div>
        <div><strong>Department:</strong> ${data.admin_dept || "Super Admin (All)"}</div>
        <div><strong>Class:</strong> ${data.admin_class || "—"}</div>
      </div>
    `;
  } catch (err) {
    console.error("Failed to fetch admin profile", err);
    target.textContent = "Unable to load profile.";
  }
}

document.addEventListener("click", (event) => {
  if (event.target.classList && event.target.classList.contains("modal-backdrop")) {
    event.target.classList.remove("open");
  }
});
