import {
  getWedding,
  getWeddingGuests,
  getWeddingTables,
  getLatestValidSeatingPlan,
} from "./api";

const NO_PLAN_MESSAGE =
  "No valid seating plan found. Generate a seating plan first.";

function csvEscape(value) {
  const text = String(value ?? "");
  return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text;
}

function dateStamp() {
  return new Date().toISOString().slice(0, 10);
}

async function fetchExportData(weddingId) {
  // The wedding record is optional for exports; guests, tables and the
  // latest valid plan are required.
  const weddingPromise = getWedding(weddingId).catch(() => null);

  const [weddingData, guestsData, tablesData, planData] =
    await Promise.all([
      weddingPromise,
      getWeddingGuests(weddingId),
      getWeddingTables(weddingId),
      getLatestValidSeatingPlan(weddingId),
    ]);

  const plan = planData?.result;
  if (!plan) {
    throw new Error(NO_PLAN_MESSAGE);
  }

  return {
    weddingName:
      weddingData?.wedding?.details?.name ||
      weddingData?.wedding?.name ||
      `Wedding ${weddingId}`,
    guests: guestsData.guests || [],
    tables: tablesData.tables || [],
    plan,
  };
}

function buildRows({ guests, tables, plan }) {
  const guestById = new Map(guests.map((g) => [g.id, g]));
  const tableById = new Map(tables.map((t) => [t.id, t]));

  const rows = (plan.assignments || []).map((assignment) => {
    const table = tableById.get(assignment.tableId) || {};
    const seated = assignment.guestIds || [];

    return {
      tableId: assignment.tableId,
      capacity: table.capacity ?? "",
      assignedCount: seated.length,
      guestIds: seated.join("; "),
      guestNames: seated
        .map((id) => guestById.get(id)?.name || id)
        .join("; "),
    };
  });

  const unassignedIds = plan.unassignedGuests || [];
  const unassigned = unassignedIds.map(
    (id) => `${id} - ${guestById.get(id)?.name || "Unknown"}`
  );

  return { rows, unassigned, unassignedIds };
}

export function buildSeatingCsv(data) {
  const { rows, unassigned } = buildRows(data);

  const lines = [
    `Wedding Name,${csvEscape(data.weddingName)}`,
    `Exported At,${new Date().toISOString()}`,
    "",
    "Table ID,Capacity,Assigned Count,Guest IDs,Guest Names",
    ...rows.map((row) =>
      [
        csvEscape(row.tableId),
        csvEscape(row.capacity),
        csvEscape(row.assignedCount),
        csvEscape(row.guestIds),
        csvEscape(row.guestNames),
      ].join(",")
    ),
    "",
    "Unassigned Guests",
    ...(unassigned.length > 0
      ? unassigned.map(csvEscape)
      : ["None"]),
  ];

  return lines.join("\r\n");
}

function buildPdfHtml(data) {
  const { rows, unassigned } = buildRows(data);
  const generatedAt = new Date().toLocaleString();

  const tableSections = rows.length
    ? rows
        .map(
          (row) => `
        <section class="table-card">
          <header>
            <h2>Table ${escapeHtml(row.tableId)}</h2>
            <span class="meta">Capacity ${escapeHtml(row.capacity)} · ${row.assignedCount} seated</span>
          </header>
          <ul>
            ${row.guestIds
              ? row.guestNames
                  .split("; ")
                  .map((name) => `<li>${escapeHtml(name)}</li>`)
                  .join("")
              : '<li class="muted">No guests assigned</li>'}
          </ul>
        </section>`
        )
        .join("")
    : '<p class="muted">No table assignments in this plan.</p>';

  const unassignedSection = unassigned.length
    ? `<section class="unassigned">
         <h2>Unassigned Guests</h2>
         <ul>${unassigned
           .map((line) => `<li>${escapeHtml(line)}</li>`)
           .join("")}</ul>
       </section>`
    : '<p class="muted">All guests have been assigned a seat.</p>';

  return `<!doctype html>
<html>
<head>
<meta charset="utf-8" />
<title>Seating Plan - ${escapeHtml(data.weddingName)}</title>
<style>
  body { font-family: Georgia, 'Times New Roman', serif; color: #1d1a17;
         margin: 32px; }
  h1 { font-size: 26px; margin: 0 0 4px; }
  .subtitle { color: #6b6259; font-size: 13px; margin-bottom: 24px; }
  .table-card { border: 1px solid #d8c9a8; border-radius: 8px;
                padding: 14px 18px; margin-bottom: 14px;
                page-break-inside: avoid; }
  .table-card header { display: flex; justify-content: space-between;
                       align-items: baseline; border-bottom: 1px solid #eee;
                       padding-bottom: 8px; margin-bottom: 8px; }
  .table-card h2 { font-size: 17px; margin: 0; }
  .meta { font-size: 12px; color: #6b6259; }
  ul { margin: 0; padding-left: 20px; }
  li { font-size: 13px; margin-bottom: 4px; }
  .unassigned { margin-top: 20px; border-top: 2px solid #b5122a;
                padding-top: 12px; page-break-inside: avoid; }
  .unassigned h2 { font-size: 16px; color: #8f1429; }
  .muted { color: #8a8177; font-style: italic; }
  .footer { margin-top: 28px; font-size: 11px; color: #8a8177;
            border-top: 1px solid #ddd; padding-top: 10px; }
  @media print { body { margin: 12mm; } }
</style>
</head>
<body>
  <h1>${escapeHtml(data.weddingName)}</h1>
  <p class="subtitle">Seating Plan &middot; Exported ${escapeHtml(generatedAt)}</p>
  ${tableSections}
  ${unassignedSection}
  <p class="footer">Generated by Shaadi Seating Solver</p>
</body>
</html>`;
}

function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

export async function exportSeatingPlanCsv(weddingId) {
  const data = await fetchExportData(weddingId);
  const csv = buildSeatingCsv(data);
  const blob = new Blob(["\uFEFF" + csv], {
    type: "text/csv;charset=utf-8;",
  });

  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = `seating-plan-${weddingId}-${dateStamp()}.csv`;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  URL.revokeObjectURL(url);
}

export async function exportSeatingPlanPdf(weddingId) {
  // Open the print window synchronously (user gesture) so popup blockers
  // do not interfere while data is being fetched.
  const printWindow = window.open("", "_blank", "width=820,height=900");

  try {
    const data = await fetchExportData(weddingId);

    if (!printWindow) {
      throw new Error(
        "Popup blocked. Please allow popups to export the PDF."
      );
    }

    printWindow.document.write(buildPdfHtml(data));
    printWindow.document.close();
    printWindow.focus();
    printWindow.print();
  } catch (error) {
    if (printWindow) {
      printWindow.document.write(
        `<html><body style="font-family:sans-serif;padding:40px">
           <h2>Export failed</h2><p>${escapeHtml(error.message)}</p>
         </body></html>`
      );
      printWindow.document.close();
    }
    throw error;
  }
}
