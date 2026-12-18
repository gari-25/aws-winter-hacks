import { useEffect, useRef, useState } from "react";
import TableCard from "./TableCard";
import TableForm from "./TableForm";
import "./tables.css";

function TableConfiguration({
  initialTables = [],
  onTablesChange,
  assignments = [],
}) {
  const [tables, setTables] = useState(initialTables);
  const [showForm, setShowForm] = useState(false);
  const [editingTable, setEditingTable] = useState(null);
  const [deleteTarget, setDeleteTarget] = useState(null);
  const [toast, setToast] = useState(null);
  const [removingTableId, setRemovingTableId] = useState(null);

  const toastTimer = useRef(null);
  const removalTimer = useRef(null);

  useEffect(() => {
    return () => {
      window.clearTimeout(toastTimer.current);
      window.clearTimeout(removalTimer.current);
    };
  }, []);

  function showToast(message, type = "success") {
    window.clearTimeout(toastTimer.current);
    setToast({ message, type });

    toastTimer.current = window.setTimeout(() => {
      setToast(null);
    }, 3000);
  }

  function updateTables(nextTables) {
    setTables(nextTables);
    onTablesChange?.(nextTables);
  }

  function getAssignedGuestCount(tableId) {
    const assignment = assignments.find(
      (item) => item.tableId === tableId
    );

    return assignment?.guestIds?.length ?? 0;
  }

  function openAddForm() {
    setEditingTable(null);
    setShowForm(true);
  }

  function openEditForm(table) {
    setEditingTable(table);
    setShowForm(true);
  }

  function closeForm() {
    setShowForm(false);
    setEditingTable(null);
  }

  function handleSave(tableData) {
    if (editingTable) {
      const assignedCount = getAssignedGuestCount(editingTable.id);

      if (tableData.capacity < assignedCount) {
        showToast(
          `Capacity cannot be lower than the ${assignedCount} guests assigned to this table.`,
          "error"
        );
        return;
      }

      const nextTables = tables.map((table) =>
        table.id === editingTable.id ? tableData : table
      );

      updateTables(nextTables);
      showToast(`${tableData.id} details updated.`);
    } else {
      const duplicate = tables.some(
        (table) =>
          table.id.toLowerCase() === tableData.id.toLowerCase()
      );

      if (duplicate) {
        showToast(
          `A table with ID ${tableData.id} already exists.`,
          "error"
        );
        return;
      }

      updateTables([...tables, tableData]);
      showToast(`${tableData.id} added successfully.`);
    }

    closeForm();
  }

  function openDeleteDialog(tableId) {
    const table = tables.find((item) => item.id === tableId);
    if (!table) return;

    setDeleteTarget({
      id: table.id,
      assignedCount: getAssignedGuestCount(tableId),
    });
  }

  function closeDeleteDialog() {
    if (removingTableId) return;
    setDeleteTarget(null);
  }

  function confirmDelete() {
    if (!deleteTarget || deleteTarget.assignedCount > 0) return;

    const tableId = deleteTarget.id;

    setRemovingTableId(tableId);
    setDeleteTarget(null);

    removalTimer.current = window.setTimeout(() => {
      const nextTables = tables.filter(
        (table) => table.id !== tableId
      );

      updateTables(nextTables);
      setRemovingTableId(null);
      showToast(`${tableId} deleted successfully.`);
    }, 220);
  }

  const totalCapacity = tables.reduce(
    (total, table) => total + table.capacity,
    0
  );

  const totalWheelchairSpaces = tables.reduce(
    (total, table) => total + table.wheelchairSpaces,
    0
  );

  return (
    <main className="table-management">
      <header className="table-page-header">
        <div className="table-brand">
          <span className="brand-symbol">✦</span>
          <div>
            <p className="brand-name">SHAADI</p>
            <p className="brand-subtitle">SEATING SOLVER</p>
          </div>
        </div>

        <span className="wedding-edition">THE WEDDING EDITION</span>
      </header>

      <section className="table-page-intro">
        <p className="section-eyebrow">WEDDING MANAGEMENT / TABLES</p>
        <h1>Every guest, a place of their own.</h1>
        <p className="intro-description">
          Create and manage your tables with care. A beautiful celebration
          begins with thoughtful arrangements.
        </p>
      </section>

      <section className="table-summary" aria-label="Table summary">
        <div className="summary-card">
          <span className="summary-icon">♧</span>
          <div>
            <p>Total tables</p>
            <strong>{tables.length}</strong>
          </div>
        </div>

        <div className="summary-card">
          <span className="summary-icon">♙</span>
          <div>
            <p>Total guest capacity</p>
            <strong>{totalCapacity}</strong>
          </div>
        </div>

        <div className="summary-card">
          <span className="summary-icon">♿</span>
          <div>
            <p>Wheelchair spaces</p>
            <strong>{totalWheelchairSpaces}</strong>
          </div>
        </div>
      </section>

      <section className="tables-section">
        <div className="tables-section-heading">
          <div>
            <p className="section-eyebrow">YOUR WEDDING LAYOUT</p>
            <h2>Table Configuration</h2>
            <p className="section-description">
              Manage capacity, zones and accessibility for every table.
            </p>
          </div>

          <button
            type="button"
            className="primary-button add-table-button"
            onClick={openAddForm}
          >
            <span>+</span> Add a table
          </button>
        </div>

        {tables.length > 0 ? (
          <div className="table-grid">
            {tables.map((table) => (
              <div
                key={table.id}
                className={
                  removingTableId === table.id
                    ? "table-card-wrapper is-removing"
                    : "table-card-wrapper"
                }
              >
                <TableCard
                  table={table}
                  onEdit={openEditForm}
                  onDelete={openDeleteDialog}
                />
              </div>
            ))}
          </div>
        ) : (
          <div className="empty-tables">
            <span className="empty-flower">✿</span>
            <h3>Your table story starts here.</h3>
            <p>
              You haven't added any tables yet. Create your first table
              to begin arranging your wedding seating.
            </p>
            <button
              type="button"
              className="secondary-button"
              onClick={openAddForm}
            >
              + Create your first table
            </button>
          </div>
        )}
      </section>

      <footer className="table-page-footer">
        <span>✦</span>
        EVERY GUEST, THOUGHTFULLY PLACED
        <span>✦</span>
      </footer>

      {showForm && (
        <div
          className="table-modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) closeForm();
          }}
        >
          <section
            className="table-modal"
            role="dialog"
            aria-modal="true"
            aria-labelledby="table-form-title"
          >
            <TableForm
              table={editingTable}
              onSave={handleSave}
              onCancel={closeForm}
            />
          </section>
        </div>
      )}

      {deleteTarget && (
        <div
          className="table-modal-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) {
              closeDeleteDialog();
            }
          }}
        >
          <section
            className="table-confirm-dialog"
            role="alertdialog"
            aria-modal="true"
            aria-labelledby="delete-dialog-title"
            aria-describedby="delete-dialog-description"
          >
            <div className="confirm-icon">!</div>

            <p className="section-eyebrow">TABLE MANAGEMENT</p>
            <h2 id="delete-dialog-title">Delete table?</h2>

            <p id="delete-dialog-description">
              Are you sure you want to delete Table{" "}
              <strong>{deleteTarget.id}</strong>?
            </p>

            <div className="delete-warning">
              {deleteTarget.assignedCount > 0 ? (
                <>
                  <strong>
                    {deleteTarget.assignedCount} guest
                    {deleteTarget.assignedCount === 1 ? " is" : "s are"} still
                    assigned to this table.
                  </strong>
                  <p>
                    Reassign all guests to other available tables before deleting
                    this table. Their seating assignments must be updated first.
                  </p>
                </>
              ) : (
                <p>
                  If guests are assigned to this table, reassign them to other
                  available tables first. Deleting this table will remove it from
                  your wedding layout and cannot be undone.
                </p>
              )}
            </div>

            <div className="confirm-actions">
              <button
                type="button"
                className="secondary-button"
                onClick={closeDeleteDialog}
              >
                {deleteTarget.assignedCount > 0 ? "Got it" : "Cancel"}
              </button>

              {deleteTarget.assignedCount === 0 && (
                <button
                  type="button"
                  className="danger-confirm-button"
                  onClick={confirmDelete}
                >
                  Delete table
                </button>
              )}
            </div>
          </section>
        </div>
      )}

      {toast && (
        <div
          className={`table-toast table-toast-${toast.type}`}
          role={toast.type === "error" ? "alert" : "status"}
          aria-live="polite"
        >
          <span className="toast-icon">
            {toast.type === "error" ? "!" : "✓"}
          </span>
          {toast.message}
          <button
            type="button"
            className="toast-close"
            onClick={() => {
              window.clearTimeout(toastTimer.current);
              setToast(null);
            }}
            aria-label="Dismiss notification"
          >
            ×
          </button>
        </div>
      )}
    </main>
  );
}

export default TableConfiguration;