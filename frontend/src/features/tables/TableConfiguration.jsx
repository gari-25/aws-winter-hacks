import { useState } from "react";
import TableCard from "./TableCard";
import TableForm from "./TableForm";
import "./tables.css";

function TableConfiguration({ initialTables = [], onTablesChange }) {
  const [tables, setTables] = useState(initialTables);
  const [showForm, setShowForm] = useState(false);
  const [editingTable, setEditingTable] = useState(null);
  const [message, setMessage] = useState("");

  function updateTables(nextTables) {
    setTables(nextTables);
    onTablesChange?.(nextTables);
  }

  function openAddForm() {
    setEditingTable(null);
    setMessage("");
    setShowForm(true);
  }

  function openEditForm(table) {
    setEditingTable(table);
    setMessage("");
    setShowForm(true);
  }

  function handleSave(tableData) {
    if (editingTable) {
      const nextTables = tables.map((table) =>
        table.id === editingTable.id ? tableData : table
      );

      updateTables(nextTables);
      setMessage(`${tableData.id} has been updated.`);
    } else {
      const duplicate = tables.some(
        (table) => table.id.toLowerCase() === tableData.id.toLowerCase()
      );

      if (duplicate) {
        setMessage(`A table with ID ${tableData.id} already exists.`);
        return;
      }

      updateTables([...tables, tableData]);
      setMessage(`${tableData.id} has been created.`);
    }

    setShowForm(false);
    setEditingTable(null);
  }

  function handleDelete(tableId) {
    const nextTables = tables.filter((table) => table.id !== tableId);
    updateTables(nextTables);
    setMessage(`${tableId} has been deleted.`);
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

        {message && (
          <p className="table-feedback" role="status">
            {message}
          </p>
        )}

        {showForm && (
          <TableForm
            table={editingTable}
            onSave={handleSave}
            onCancel={() => {
              setShowForm(false);
              setEditingTable(null);
            }}
          />
        )}

        {tables.length > 0 ? (
          <div className="table-grid">
            {tables.map((table) => (
              <TableCard
                key={table.id}
                table={table}
                onEdit={openEditForm}
                onDelete={handleDelete}
              />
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
    </main>
  );
}

export default TableConfiguration;