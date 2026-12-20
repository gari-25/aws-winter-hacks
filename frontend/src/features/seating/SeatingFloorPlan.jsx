function getInitials(name, id) {
  if (!name) return id?.slice(0, 2) || "G";

  return name
    .trim()
    .split(/\s+/)
    .slice(0, 2)
    .map((part) => part.charAt(0).toUpperCase())
    .join("");
}

function buildHoneycombRows(tables) {
  const rows = [];
  const pattern = [3, 4, 3, 4, 3];
  let tableIndex = 0;
  let rowIndex = 0;

  while (tableIndex < tables.length) {
    const rowCapacity =
      pattern[rowIndex] ?? (rowIndex % 2 === 1 ? 4 : 3);

    const rowTables = tables.slice(
      tableIndex,
      tableIndex + rowCapacity
    );

    const positions =
      rowCapacity === 3
        ? [2, 4, 6]
        : [1, 3, 5, 7];

    let rowPositions;

    if (rowTables.length === 1) {
      rowPositions = [4];
    } else {
      const start = Math.floor(
        (positions.length - rowTables.length) / 2
      );

      rowPositions = positions.slice(
        start,
        start + rowTables.length
      );
    }

    rows.push(
      rowTables.map((table, index) => ({
        table,
        column: rowPositions[index],
      }))
    );

    tableIndex += rowTables.length;
    rowIndex += 1;
  }

  return rows;
}

function SeatingFloorPlan({
  tables = [],
  assignmentMap = new Map(),
  dnd,
}) {
  const zoneLabels = {
    quiet: "Quiet",
    normal: "Standard",
    drafty: "Drafty",
  };

  const honeycombRows = buildHoneycombRows(tables);

  return (
    <section className="seating-floor-section">
      <div className="seating-section-heading">
        <div>
          <span className="seating-eyebrow">THE RECEPTION</span>
          <h2>Reception Floor Plan</h2>
        </div>

        <span className="seating-table-total">
          {tables.length} tables arranged
        </span>
      </div>

      <div className="floor-plan">
        <div className="floor-plan-stage">
          <span className="floor-plan-stage-ornament">✦</span>
          <span>THE STAGE</span>
          <span className="floor-plan-stage-ornament">✦</span>
        </div>

        {tables.length > 0 ? (
          <div className="floor-plan-tables">
            {honeycombRows.map((row, rowIndex) => (
              <div
                className="floor-plan-row"
                key={`row-${rowIndex}`}
              >
                {row.map(({ table, column }) => {
                  const guests =
                    assignmentMap.get(table.id) || [];

                  const isDropTarget =
                    dnd?.dragOverTableId === table.id;

                  return (
                    <article
                      className={`floor-plan-table floor-plan-${table.zone}${
                        isDropTarget ? " drag-over" : ""
                      }`}
                      key={table.id}
                      style={{
                        "--table-column": column,
                      }}
                      {...(dnd?.tableProps
                        ? dnd.tableProps(table.id)
                        : {})}
                    >
                      <div className="floor-plan-table-top">
                        {guests.map((guest, guestIndex) => {
                          const guestAngle =
                            (guestIndex /
                              Math.max(guests.length, 1)) *
                              Math.PI *
                              2 -
                            Math.PI / 2;

                          const radius = 43;
                          const left =
                            50 + Math.cos(guestAngle) * radius;
                          const top =
                            50 + Math.sin(guestAngle) * radius;

                          return (
                            <span
                              className={`floor-plan-guest${
                                dnd?.dragGuest?.id === guest.id
                                  ? " dragging"
                                  : ""
                              }`}
                              key={guest.id}
                              style={{
                                left: `${left}%`,
                                top: `${top}%`,
                              }}
                              title={guest.name || guest.id}
                              {...(dnd?.guestProps
                                ? dnd.guestProps(guest)
                                : {})}
                            >
                              {getInitials(guest.name, guest.id)}
                            </span>
                          );
                        })}

                        <div className="floor-plan-table-center">
                          <span>TABLE</span>
                          <strong>{table.id}</strong>
                          <small>
                            {guests.length}/{table.capacity}
                          </small>
                        </div>
                      </div>

                      <div className="floor-plan-table-info">
                        <span>
                          {zoneLabels[table.zone] || table.zone}
                        </span>
                        <span>{guests.length} seated</span>
                      </div>
                    </article>
                  );
                })}
              </div>
            ))}
          </div>
        ) : (
          <p className="seating-empty-state">
            Configure tables to see the reception floor plan.
          </p>
        )}

        <div className="floor-plan-legend">
          <span>
            <i className="legend-quiet" /> Quiet Zone
          </span>
          <span>
            <i className="legend-normal" /> Standard Zone
          </span>
          <span>
            <i className="legend-drafty" /> Drafty Zone
          </span>
        </div>
      </div>
    </section>
  );
}

export default SeatingFloorPlan;