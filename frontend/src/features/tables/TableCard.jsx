function TableCard({ table, onEdit, onDelete }) {
  const zoneLabels = {
    quiet: "Quiet Zone",
    normal: "Standard Zone",
    drafty: "Drafty Zone",
  };

  return (
    <article className="table-card">
      <div className="table-card-top">
        <div className="table-number">
          <span className="table-card-eyebrow">TABLE</span>
          <h3>{table.id}</h3>
        </div>

        <span className={`zone-badge zone-${table.zone}`}>
          {zoneLabels[table.zone]}
        </span>
      </div>

      <div className="table-card-divider" />

      <div className="table-card-details">
        <div>
          <span className="detail-label">Guest capacity</span>
          <strong>{table.capacity} guests</strong>
        </div>

        <div>
          <span className="detail-label">Wheelchair spaces</span>
          <strong>{table.wheelchairSpaces}</strong>
        </div>
      </div>

      <div className="table-card-actions">
        <button
          type="button"
          className="table-action-button"
          onClick={() => onEdit(table)}
        >
          Edit details
        </button>

        <button
          type="button"
          className="table-delete-button"
          onClick={() => onDelete(table.id)}
          aria-label={`Delete ${table.id}`}
        >
          Delete
        </button>
      </div>
    </article>
  );
}

export default TableCard;