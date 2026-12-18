function UnassignedGuests({ guestIds = [], guests = [] }) {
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
        </div>

        <span className="unassigned-count">{unassigned.length}</span>
      </div>

      {unassigned.length > 0 ? (
        <div className="unassigned-list">
          {unassigned.map((guest) => (
            <div className="unassigned-guest" key={guest.id}>
              <span className="guest-avatar">
                {guest.name?.charAt(0)?.toUpperCase() || "G"}
              </span>

              <div>
                <strong>{guest.name || guest.id}</strong>
                <span>{guest.id}</span>
              </div>
            </div>
          ))}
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