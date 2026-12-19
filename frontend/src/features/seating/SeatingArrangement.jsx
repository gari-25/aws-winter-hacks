import { useState } from "react";
import SeatingTable from "./SeatingTable";
import UnassignedGuests from "./UnassignedGuests";
import SeatingFloorPlan from "./SeatingFloorPlan";
import "./seating.css";

function SeatingArrangement({
  tables = [],
  guests = [],
  allocationResult = null,
  onGenerateAllocation,
  isGenerating = false,
  onReassignGuest,
  onExportCsv,
  onExportPdf,
  exportingFormat = null,
  exportsEnabled = true,
}) {
  const [dragGuest, setDragGuest] = useState(null);
  const [dragOverTableId, setDragOverTableId] = useState(null);
  const [isReassigning, setIsReassigning] = useState(false);
  const [moveMessage, setMoveMessage] = useState(null);
  const assignments = allocationResult?.assignments || [];
  const unassignedGuestIds = allocationResult?.unassignedGuests || [];
  const violations = allocationResult?.constraintViolations || [];

  const guestMap = new Map(
    guests.map((guest) => [guest.id, guest])
  );

  const assignmentMap = new Map(
    assignments.map((assignment) => [
      assignment.tableId,
      assignment.guestIds
        .map((guestId) => guestMap.get(guestId))
        .filter(Boolean),
    ])
  );

  const assignedCount = assignments.reduce(
    (total, assignment) => total + assignment.guestIds.length,
    0
  );

  const status = allocationResult?.status || "pending";
  const canReassign = Boolean(onReassignGuest) && status !== "pending";

  async function attemptMove(guestId, tableId) {
    if (!canReassign || isReassigning || !guestId || !tableId) {
      return;
    }

    const guest = guestMap.get(guestId);

    setMoveMessage(null);
    setIsReassigning(true);

    try {
      await onReassignGuest(guestId, tableId);
      setMoveMessage({
        type: "success",
        text: `${guest?.name || guestId} moved to table ${tableId}.`,
      });
    } catch (err) {
      setMoveMessage({
        type: "error",
        text: err.message || "Could not move guest. Please try again.",
      });
    } finally {
      setIsReassigning(false);
      setDragGuest(null);
      setDragOverTableId(null);
    }
  }

  const dnd = {
    dragGuest,
    dragOverTableId,
    isReassigning,
    canReassign,
    guestProps: (guest) => ({
      draggable: canReassign,
      onDragStart: (event) => {
        event.dataTransfer.setData("text/plain", guest.id);
        event.dataTransfer.effectAllowed = "move";
        setDragGuest(guest);
      },
      onDragEnd: () => {
        setDragGuest(null);
        setDragOverTableId(null);
      },
    }),
    tableProps: (tableId) => ({
      onDragOver: (event) => {
        if (!canReassign) return;
        event.preventDefault();
        event.dataTransfer.dropEffect = "move";
        setDragOverTableId(tableId);
      },
      onDragLeave: (event) => {
        if (event.currentTarget.contains(event.relatedTarget)) return;
        setDragOverTableId((current) =>
          current === tableId ? null : current
        );
      },
      onDrop: (event) => {
        event.preventDefault();
        const guestId =
          dragGuest?.id || event.dataTransfer.getData("text/plain");
        setDragOverTableId(null);
        attemptMove(guestId, tableId);
      },
    }),
    selectMove: attemptMove,
  };

  return (
    <main className="seating-arrangement">
      <header className="seating-page-header">
        <div className="seating-brand">
          <span className="seating-brand-mark">✦</span>
          <span>THE WEDDING EDIT</span>
        </div>

        <span className="seating-header-caption">
          THE SEATING PLAN
        </span>
      </header>

      <section className="seating-intro">
        <span className="seating-eyebrow">A PLACE FOR EVERYONE</span>
        <h1>The Seating <em>Arrangement</em></h1>
        <p>
          Every detail considered. Every guest thoughtfully placed.
        </p>
      </section>

      <section className="seating-summary">
        <div className="seating-summary-card">
          <span>Tables</span>
          <strong>{tables.length}</strong>
        </div>

        <div className="seating-summary-card">
          <span>Guests Seated</span>
          <strong>{assignedCount}</strong>
        </div>

        <div className="seating-summary-card">
          <span>Awaiting Seats</span>
          <strong>{unassignedGuestIds.length}</strong>
        </div>

        <div className="seating-summary-card">
          <span>Issues Found</span>
          <strong>{violations.length}</strong>
        </div>
      </section>

      {(onExportCsv || onExportPdf) && (
        <div className="seating-export-bar">
          <span className="seating-eyebrow">EXPORT SEATING PLAN</span>
          <div className="seating-export-buttons">
            {!exportsEnabled && (
              <span className="seating-export-note">
                Exports require the API to be configured (VITE_API_URL).
              </span>
            )}
            {onExportCsv && (
              <button
                type="button"
                className="export-button"
                onClick={onExportCsv}
                disabled={exportingFormat !== null || !exportsEnabled}
              >
                {exportingFormat === "csv"
                  ? "Preparing CSV…"
                  : "Export CSV"}
              </button>
            )}
            {onExportPdf && (
              <button
                type="button"
                className="export-button"
                onClick={onExportPdf}
                disabled={exportingFormat !== null || !exportsEnabled}
              >
                {exportingFormat === "pdf"
                  ? "Preparing PDF…"
                  : "Export PDF"}
              </button>
            )}
          </div>
        </div>
      )}

      {moveMessage && (
        <p
          className={`seating-move-message ${moveMessage.type}`}
          role="status"
        >
          {moveMessage.text}
        </p>
      )}

      {status === "pending" ? (
        <section className="seating-notice">
          <span className="seating-eyebrow">YOUR SEATING PLAN</span>
          <h2>Seating plan needs to be regenerated</h2>
          <p>
            Your table configuration has changed. Generate a new seating
            allocation to view the latest guest assignments.
          </p>

          <button
            type="button"
            className="primary-button generate-seating-button"
            onClick={onGenerateAllocation}
            disabled={!onGenerateAllocation || isGenerating || tables.length === 0}
          >
            {isGenerating ? "Generating seating plan..." : "Generate seating plan"}
          </button>
        </section>
      ) : (
        <>
          <SeatingFloorPlan
            tables={tables}
            assignmentMap={assignmentMap}
            dnd={dnd}
          />

          <section className="seating-tables-section">
            <div className="seating-section-heading">
              <div>
                <span className="seating-eyebrow">THE RECEPTION</span>
                <h2>Table Overview</h2>
              </div>

              <span className="seating-table-total">
                {tables.length} tables configured
              </span>
            </div>

            {tables.length > 0 ? (
              <div className="seating-table-grid">
                {tables.map((table) => (
                  <SeatingTable
                    key={table.id}
                    table={table}
                    guests={assignmentMap.get(table.id) || []}
                    allGuests={guests}
                    dnd={dnd}
                  />
                ))}
              </div>
            ) : (
              <p className="seating-empty-state">
                No tables have been configured yet.
              </p>
            )}
          </section>

          <UnassignedGuests
            guestIds={unassignedGuestIds}
            guests={guests}
            tables={tables}
            dnd={dnd}
          />

          <section className="constraint-section">
            <div className="seating-section-heading">
              <div>
                <span className="seating-eyebrow">ALLOCATION CHECK</span>
                <h2>Constraint Violations</h2>
              </div>

              <span className="constraint-count">
                {violations.length}
              </span>
            </div>

            {violations.length > 0 ? (
              <ul className="constraint-list">
                {violations.map((violation, index) => (
                  <li key={`${index}-${violation}`}>
                    <span>!</span>
                    {violation}
                  </li>
                ))}
              </ul>
            ) : (
              <p className="seating-success-message">
                No constraint violations reported.
              </p>
            )}
          </section>
        </>
      )}

      <footer className="seating-footer">
        <span>MADE WITH CARE, FOR YOUR SPECIAL DAY</span>
        <span>✦</span>
      </footer>
    </main>
  );
}

export default SeatingArrangement;