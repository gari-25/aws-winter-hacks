import { useEffect, useState } from "react";

function TableForm({ table, onSave, onCancel }) {
  const [id, setId] = useState("");
  const [capacity, setCapacity] = useState("8");
  const [zone, setZone] = useState("normal");
  const [wheelchairSpaces, setWheelchairSpaces] = useState("0");
  const [error, setError] = useState("");

  useEffect(() => {
    if (table) {
      setId(table.id);
      setCapacity(String(table.capacity));
      setZone(table.zone);
      setWheelchairSpaces(String(table.wheelchairSpaces));
    } else {
      setId("");
      setCapacity("8");
      setZone("normal");
      setWheelchairSpaces("0");
    }

    setError("");
  }, [table]);

  function handleSubmit(event) {
    event.preventDefault();

    const cleanId = id.trim();
    const numericCapacity = Number(capacity);
    const numericWheelchairSpaces = Number(wheelchairSpaces);

    if (!cleanId) {
      setError("Please enter a table ID.");
      return;
    }

    if (!Number.isInteger(numericCapacity) || numericCapacity < 1) {
      setError("Capacity must be a positive whole number.");
      return;
    }

    if (
      !Number.isInteger(numericWheelchairSpaces) ||
      numericWheelchairSpaces < 0 ||
      numericWheelchairSpaces > numericCapacity
    ) {
      setError("Wheelchair spaces must be between 0 and the table capacity.");
      return;
    }

    onSave({
      id: cleanId,
      capacity: numericCapacity,
      zone,
      wheelchairSpaces: numericWheelchairSpaces,
    });
  }

  return (
    <form className="table-form" onSubmit={handleSubmit}>
      <div className="form-heading">
        <div>
          <span className="section-eyebrow">
            {table ? "UPDATE YOUR SETUP" : "CREATE A NEW TABLE"}
          </span>
          <h3>{table ? "Edit Table" : "Add a Table"}</h3>
        </div>

        <button
          type="button"
          className="form-close-button"
          onClick={onCancel}
          aria-label="Close form"
        >
          ×
        </button>
      </div>

      <div className="form-grid">
        <label className="form-field">
          <span>Table ID</span>
          <input
            value={id}
            onChange={(event) => setId(event.target.value)}
            placeholder="e.g. T01"
            disabled={Boolean(table)}
            required
          />
        </label>

        <label className="form-field">
          <span>Guest capacity</span>
          <input
            type="number"
            min="1"
            step="1"
            value={capacity}
            onChange={(event) => setCapacity(event.target.value)}
            required
          />
        </label>

        <label className="form-field">
          <span>Table zone</span>
          <select
            value={zone}
            onChange={(event) => setZone(event.target.value)}
          >
            <option value="quiet">Quiet</option>
            <option value="normal">Normal</option>
            <option value="drafty">Drafty</option>
          </select>
        </label>

        <label className="form-field">
          <span>Wheelchair spaces</span>
          <input
            type="number"
            min="0"
            step="1"
            value={wheelchairSpaces}
            onChange={(event) =>
              setWheelchairSpaces(event.target.value)
            }
            required
          />
        </label>
      </div>

      {error && <p className="form-error">{error}</p>}

      <div className="form-actions">
        <button
          type="button"
          className="secondary-button"
          onClick={onCancel}
        >
          Cancel
        </button>

        <button type="submit" className="primary-button">
          {table ? "Save Changes" : "Create Table"}
        </button>
      </div>
    </form>
  );
}

export default TableForm;