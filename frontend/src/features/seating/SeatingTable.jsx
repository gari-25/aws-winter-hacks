function SeatingTable({ table, guests = [] }) {
  const zoneLabels = {
    quiet: "Quiet Zone",
    normal: "Standard Zone",
    drafty: "Drafty Zone",
  };

  const occupied = guests.length;
  const remaining = Math.max(table.capacity - occupied, 0);
  const occupancy = table.capacity > 0
    ? Math.min((occupied / table.capacity) * 100, 100)
    : 0;

  return (
    <article className="seating-table">
      <div className="seating-table-header">
        <div>
          <span className="seating-eyebrow">TABLE</span>
          <h3>{table.id}</h3>
        </div>

        <span className={`seating-zone zone-${table.zone}`}>
          {zoneLabels[table.zone] || table.zone}
        </span>
      </div>

      <div className="seating-occupancy">
        <div className="seating-occupancy-label">
          <span>Occupancy</span>
          <strong>
            {occupied} / {table.capacity}
          </strong>
        </div>

        <div className="seating-progress-track">
          <div
            className="seating-progress-fill"
            style={{ width: `${occupancy}%` }}
          />
        </div>

        <span className="seating-remaining">
          {remaining === 0 ? "Table full" : `${remaining} seats available`}
        </span>
      </div>

      <div className="seating-guests">
        <span className="seating-eyebrow">SEATED GUESTS</span>

        {guests.length > 0 ? (
          <ul>
            {guests.map((guest) => (
              <li key={guest.id}>
                <span className="guest-avatar">
                  {guest.name?.charAt(0)?.toUpperCase() || "G"}
                </span>
                <span className="seating-guest-name">
                  {guest.name || guest.id}
                </span>

                {guest.isElderly && (
                  <span className="guest-tag">Elderly</span>
                )}

                {guest.wheelchairRequired && (
                  <span className="guest-tag">Accessibility</span>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p className="seating-empty-guests">No guests assigned yet.</p>
        )}
      </div>

      <div className="seating-table-footer">
        <span>Wheelchair spaces</span>
        <strong>{table.wheelchairSpaces}</strong>
      </div>
    </article>
  );
}

export default SeatingTable;