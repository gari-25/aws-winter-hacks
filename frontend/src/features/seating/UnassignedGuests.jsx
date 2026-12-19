import headingDivider from "../../assets/ornaments/heading-lotus-divider.png";

function UnassignedGuests({ guestIds = [], guests = [], tables = [], dnd }) {
  const guestMap = new Map(
    guests.map((guest) => [guest.id, guest])
  );

  const unassigned = guestIds.map(
    (id) => guestMap.get(id) || { id, name: id }
  );

  return (
    <section className="unassigned-section">
      <div className="seating-section-heading">
        <div>
          <span className="seating-eyebrow">NEEDS ATTENTION</span>
          <h2>Unassigned Guests</h2>
          <div className="seating-heading-ornament">
            <img src={headingDivider} alt="" aria-hidden="true" />
          </div>
        </div>

        <span className="unassigned-count">{unassigned.length}</span>
      </div>

      {unassigned.length > 0 ? (
        <div className="unassigned-list">
          {unassigned.map((guest) => {
            const isDragging = dnd?.dragGuest?.id === guest.id;
            return (
              <div
                className={`unassigned-guest${isDragging ? " dragging" : ""}`}
                key={guest.id}
                {...(dnd?.guestProps ? dnd.guestProps(guest) : {})}
              >
                <span className="guest-avatar">
                  {guest.name?.charAt(0)?.toUpperCase() || "G"}
                </span>
                <div>
                  <strong>{guest.name || guest.id}</strong>
                  <span>{guest.id}</span>
                </div>

                {dnd?.canReassign && tables.length > 0 && (
                  <select
                    className="unassigned-move-select"
                    value=""
                    disabled={dnd.isReassigning}
                    aria-label={`Assign ${guest.name || guest.id} to a table`}
                    onChange={(event) => {
                      const tableId = event.target.value;
                      event.target.value = "";
                      if (tableId) {
                        dnd.selectMove(guest.id, tableId);
                      }
                    }}
                  >
                    <option value="">Assign to table…</option>
                    {tables.map((table) => (
                      <option key={table.id} value={table.id}>
                        {table.id}
                      </option>
                    ))}
                  </select>
                )}
              </div>
            );
          })}
        </div>
      ) : (
        <p className="seating-success-message">
          All guests have been assigned a seat.
        </p>
      )}
    </section>
  );
}

export default UnassignedGuests;
