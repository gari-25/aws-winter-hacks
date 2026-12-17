export default function GuestList({ guests, onEdit, onDelete }) {
    const nameById = Object.fromEntries(guests.map((g) => [g.id, g.name]));
  
    return (
      <div className="guest-card">
        <h3>Guest List</h3>
        {guests.length === 0 ? (
          <div className="empty-state">
            No guests added yet. Use the form on the left to add wedding guests.
          </div>
        ) : (
          <div className="guest-table-wrapper">
            <table className="guest-table">
              <thead>
                <tr>
                  <th>ID</th>
                  <th>Name</th>
                  <th>Family</th>
                  <th>Requirements</th>
                  <th>Separate From</th>
                  <th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {guests.map((guest) => (
                  <tr key={guest.id}>
                    <td>{guest.id}</td>
                    <td>{guest.name}</td>
                    <td>{guest.familyId}</td>
                    <td>
                      {guest.isElderly && (
                        <span className="badge badge-elderly">Elderly</span>
                      )}
                      {guest.wheelchairRequired && (
                        <span className="badge badge-wheelchair">Wheelchair</span>
                      )}
                      {guest.avoidDraft && (
                        <span className="badge badge-draft">Avoid Draft</span>
                      )}
                      {!guest.isElderly &&
                        !guest.wheelchairRequired &&
                        !guest.avoidDraft && (
                          <span style={{ color: "#9ca3af" }}>None</span>
                        )}
                    </td>
                    <td>
                      {guest.mustSeparateFrom &&
                      guest.mustSeparateFrom.length > 0 ? (
                        guest.mustSeparateFrom.map((id) => (
                          <span key={id} className="badge badge-separate">
                            {nameById[id] ? `${nameById[id]} (${id})` : id}
                          </span>
                        ))
                      ) : (
                        <span style={{ color: "#9ca3af" }}>—</span>
                      )}
                    </td>
                    <td>
                      <div style={{ display: "flex", gap: "6px" }}>
                        <button
                          type="button"
                          className="btn-small"
                          onClick={() => onEdit(guest)}
                        >
                          Edit
                        </button>
                        <button
                          type="button"
                          className="btn-small btn-danger"
                          onClick={() => onDelete(guest.id)}
                        >
                          Delete
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    );
  }