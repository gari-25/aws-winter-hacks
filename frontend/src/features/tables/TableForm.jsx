import { useEffect, useState } from "react";

function NumberStepper({
  label,
  value,
  onChange,
  min,
  max,
  id,
}) {
  const numericValue = Number(value);
  const canDecrease = numericValue > min;
  const canIncrease =
    Number.isFinite(numericValue) && numericValue < max;

  function changeBy(amount) {
    const current = Number(value);
    const safeCurrent = Number.isFinite(current) ? current : min;
    const next = Math.min(max, Math.max(min, safeCurrent + amount));
    onChange(String(next));
  }

  return (
    <label className="form-field" htmlFor={id}>
      <span>{label}</span>

      <div className="number-stepper">
        <input
          id={id}
          type="number"
          min={min}
          max={max}
          step="1"
          value={value}
          onChange={(event) => onChange(event.target.value)}
          required
        />

        <div className="stepper-controls">
          <button
            type="button"
            className="stepper-button"
            onClick={() => changeBy(1)}
            disabled={!canIncrease}
            aria-label={`Increase ${label.toLowerCase()}`}
          >
            <span className="stepper-chevron">⌃</span>
          </button>

          <button
            type="button"
            className="stepper-button"
            onClick={() => changeBy(-1)}
            disabled={!canDecrease}
            aria-label={`Decrease ${label.toLowerCase()}`}
          >
            <span className="stepper-chevron">⌄</span>
          </button>
        </div>
      </div>
    </label>
  );
}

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
      setError(
        "Wheelchair spaces must be between 0 and the table capacity."
      );
      return;
    }

    onSave({
      id: cleanId,
      capacity: numericCapacity,
      zone,
      wheelchairSpaces: numericWheelchairSpaces,
    });
  }

  function handleCapacityChange(nextValue) {
    setCapacity(nextValue);

    const nextCapacity = Number(nextValue);
    const currentWheelchairSpaces = Number(wheelchairSpaces);

    if (
      Number.isInteger(nextCapacity) &&
      nextCapacity >= 1 &&
      currentWheelchairSpaces > nextCapacity
    ) {
      setWheelchairSpaces(String(nextCapacity));
    }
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

        <NumberStepper
          id="table-capacity"
          label="Guest capacity"
          value={capacity}
          onChange={handleCapacityChange}
          min={1}
          max={1000}
        />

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

        <NumberStepper
          id="wheelchair-spaces"
          label="Wheelchair spaces"
          value={wheelchairSpaces}
          onChange={setWheelchairSpaces}
          min={0}
          max={Math.max(0, Number(capacity) || 0)}
        />
      </div>

      {error && (
        <p className="form-error" role="alert">
          {error}
        </p>
      )}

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