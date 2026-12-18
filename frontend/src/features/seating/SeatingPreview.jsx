import { useState } from "react";
import { createRoot } from "react-dom/client";

import TableConfiguration from "../tables/TableConfiguration";
import SeatingArrangement from "./SeatingArrangement";

import "../tables/tables.css";

const sampleGuests = [
  {
    id: "G001",
    name: "Aarav Sharma",
    isElderly: true,
    wheelchairRequired: false,
  },
  {
    id: "G002",
    name: "Meera Sharma",
    isElderly: false,
    wheelchairRequired: false,
  },
  {
    id: "G003",
    name: "Rajesh Verma",
    isElderly: false,
    wheelchairRequired: true,
  },
  {
    id: "G004",
    name: "Ananya Mehta",
    isElderly: false,
    wheelchairRequired: false,
  },
];

const sampleTables = [
  {
    id: "T01",
    capacity: 8,
    zone: "quiet",
    wheelchairSpaces: 1,
  },
  {
    id: "T02",
    capacity: 6,
    zone: "normal",
    wheelchairSpaces: 1,
  },
  {
    id: "T03",
    capacity: 8,
    zone: "drafty",
    wheelchairSpaces: 0,
  },
];

const sampleAllocation = {
  status: "success",
  assignments: [
    {
      tableId: "T01",
      guestIds: ["G001", "G002"],
    },
    {
      tableId: "T02",
      guestIds: ["G003"],
    },
  ],
  unassignedGuests: ["G004"],
  constraintViolations: [],
};

function Preview() {
  const [tables, setTables] = useState(sampleTables);
  const [showSeating, setShowSeating] = useState(false);
  const [allocationIsCurrent, setAllocationIsCurrent] = useState(true);

  function handleTablesChange(nextTables) {
    setTables(nextTables);
    setAllocationIsCurrent(false);
  }

  return (
    <div>
      <div className="preview-toolbar">
            <button
                className={!showSeating ? "active" : ""}
                onClick={() => setShowSeating(false)}
            >
                Table Configuration
            </button>

            <button
                className={showSeating ? "active" : ""}
                onClick={() => setShowSeating(true)}
            >
                Seating Arrangement
            </button>
        </div>

      {showSeating ? (
        <SeatingArrangement
          tables={tables}
          guests={sampleGuests}
          allocationResult={
            allocationIsCurrent ? sampleAllocation : null
          }
        />
      ) : (
        <TableConfiguration
          initialTables={tables}
          onTablesChange={handleTablesChange}
          assignments={sampleAllocation.assignments}
        />
      )}
    </div>
  );
}

createRoot(document.getElementById("root")).render(<Preview />);