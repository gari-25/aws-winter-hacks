import { useState, useEffect } from "react";

const EMPTY_FORM = {
  id: "",
  name: "",
  familyId: "",
  isElderly: false,
  wheelchairRequired: false,
  avoidDraft: false,
  mustSeparateFrom: [],
};

export default function GuestForm({
  guests,
  editingGuest,
  onSave,
  onCancelEdit,
}) {
  const [form, setForm] = useState(EMPTY_FORM);
  const [error, setError] = useState("");

  useEffect(() => {
    if (editingGuest) {
      setForm({
        ...editingGuest,
        mustSeparateFrom: editingGuest.mustSeparateFrom || [],
      });
    } else {
      setForm({
        ...EMPTY_FORM,
        id: generateNextId(guests),
      });
    }
    setError("");
  }, [editingGuest, guests]);

  function generateNextId(list) {
    let maxNum = 0;
    list.forEach((g) => {
      const match = /^G(\d+)$/i.exec(g.id || "");
      if (match) maxNum = Math.max(maxNum, Number(match[1]));
    });
    return `G${String(maxNum + 1).padStart(3, "0")}`;
  }

  function handleToggleSeparate(otherId) {
    setForm((prev) => {
      const exists = prev.mustSeparateFrom.includes(otherId);
      return {
        ...prev,
        mustSeparateFrom: exists
          ? prev.mustSeparateFrom.filter((id) => id !== otherId)
          : [...prev.mustSeparateFrom, otherId],
      };
    });
  }

  function handleSubmit(e) {
    e.preventDefault();
    const trimmedId = form.id.trim();
    const trimmedName = form.name.trim();
    const trimmedFamily = form.familyId.trim();

    if (!trimmedId || !trimmedName || !trimmedFamily) {
      setError("Guest ID, Name, and Family ID are required.");
      return;
    }

    const duplicate = guests.some(
      (g) => g.id === trimmedId && (!editingGuest || g.id !== editingGuest.id)
    );
    if (duplicate) {
      setError(`Guest ID "${trimmedId}" already exists. IDs must be unique.`);
      return;
    }

    onSave({
      id: trimmedId,
      name: trimmedName,
      familyId: trimmedFamily,
      isElderly: Boolean(form.isElderly),
      wheelchairRequired: Boolean(form.wheelchairRequired),
      avoidDraft: Boolean(form.avoidDraft),
      mustSeparateFrom: form.mustSeparateFrom.filter((id) => id !== trimmedId),
    });

    setError("");
  }

  const otherGuests = guests.filter((g) => g.id !== form.id);

  return (
    <div className="guest-card">
      <h3>{editingGuest ? `Edit Guest (${editingGuest.id})` : "Add Guest"}</h3>
      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label htmlFor="guest-id">Guest ID</label>
          <input
            id="guest-id"
            type="text"
            value={form.id}
            disabled={Boolean(editingGuest)}
            onChange={(e) => setForm({ ...form, id: e.target.value })}
            placeholder="e.g. G001"
          />
        </div>

        <div className="form-group">
          <label htmlFor="guest-name">Guest Name</label>
          <input
            id="guest-name"
            type="text"
            value={form.name}
            onChange={(e) => setForm({ ...form, name: e.target.value })}
            placeholder="e.g. Aarav Sharma"
          />
        </div>

        <div className="form-group">
          <label htmlFor="family-id">Family ID</label>
          <input
            id="family-id"
            type="text"
            value={form.familyId}
            onChange={(e) => setForm({ ...form, familyId: e.target.value })}
            placeholder="e.g. F001"
          />
        </div>

        <div className="checkbox-group">
          <label className="checkbox-item">
            <input
              type="checkbox"
              checked={form.isElderly}
              onChange={(e) =>
                setForm({ ...form, isElderly: e.target.checked })
              }
            />
            Elderly guest
          </label>

          <label className="checkbox-item">
            <input
              type="checkbox"
              checked={form.wheelchairRequired}
              onChange={(e) =>
                setForm({ ...form, wheelchairRequired: e.target.checked })
              }
            />
            Wheelchair required
          </label>

          <label className="checkbox-item">
            <input
              type="checkbox"
              checked={form.avoidDraft}
              onChange={(e) =>
                setForm({ ...form, avoidDraft: e.target.checked })
              }
            />
            Avoid draughty tables
          </label>
        </div>

        <div className="form-group">
          <label>Must Separate From</label>
          {otherGuests.length === 0 ? (
            <p style={{ fontSize: "0.85rem", color: "#6b7280", margin: 0 }}>
              Add more guests first to set separation rules.
            </p>
          ) : (
            <div className="separate-list">
              {otherGuests.map((other) => (
                <label key={other.id} className="checkbox-item">
                  <input
                    type="checkbox"
                    checked={form.mustSeparateFrom.includes(other.id)}
                    onChange={() => handleToggleSeparate(other.id)}
                  />
                  {other.name} ({other.id})
                </label>
              ))}
            </div>
          )}
        </div>

        {error && <p className="error-text">{error}</p>}

        <div className="btn-row">
          <button type="submit" className="btn-primary">
            {editingGuest ? "Update Guest" : "Add Guest"}
          </button>
          {editingGuest && (
            <button
              type="button"
              className="btn-secondary"
              onClick={onCancelEdit}
            >
              Cancel
            </button>
          )}
        </div>
      </form>
    </div>
  );
}