import { useState } from "react";
import GuestManagement from "./features/guests/GuestManagement";
import TableConfiguration from "./features/tables/TableConfiguration";
import SeatingArrangement from "./features/seating/SeatingArrangement";

const INITIAL_GUESTS = [
  {
    id: "G001",
    name: "Aarav Sharma",
    familyId: "F001",
    isElderly: true,
    wheelchairRequired: false,
    avoidDraft: true,
    mustSeparateFrom: ["G002"],
  },
  {
    id: "G002",
    name: "Rajesh Uncle",
    familyId: "F002",
    isElderly: false,
    wheelchairRequired: false,
    avoidDraft: false,
    mustSeparateFrom: ["G001"],
  },
  {
    id: "G003",
    name: "Meera Devi",
    familyId: "F001",
    isElderly: true,
    wheelchairRequired: true,
    avoidDraft: true,
    mustSeparateFrom: [],
  },
];

const INITIAL_TABLES = [
  { id: "T01", capacity: 8, zone: "quiet", wheelchairSpaces: 2 },
  { id: "T02", capacity: 8, zone: "normal", wheelchairSpaces: 1 },
  { id: "T03", capacity: 6, zone: "drafty", wheelchairSpaces: 0 },
];

export default function App() {
  const [activeTab, setActiveTab] = useState("guests");
  const [guests, setGuests] = useState(INITIAL_GUESTS);
  const [tables, setTables] = useState(INITIAL_TABLES);
  const [allocationResult, setAllocationResult] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);

  function handleGuestsChange(updater) {
    setGuests(updater);
    setAllocationResult(null);
  }

  function handleTablesChange(nextTables) {
    setTables(nextTables);
    setAllocationResult(null);
  }

  async function handleGenerateAllocation() {
    if (tables.length === 0 || guests.length === 0) return;

    setIsGenerating(true);
    try {
      const apiBase = import.meta.env.VITE_API_URL || "";
      const response = await fetch(`${apiBase}/allocate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          guests,
          tables,
          preferences: { keepFamiliesTogether: true },
        }),
      });

      if (!response.ok) {
        throw new Error(`Server responded with status ${response.status}`);
      }

      const data = await response.json();
      setAllocationResult(data);
    } catch (err) {
      setAllocationResult({
        status: "infeasible",
        assignments: [],
        unassignedGuests: guests.map((g) => g.id),
        constraintViolations: [
          `Could not reach allocation API: ${err.message}. Make sure VITE_API_URL is configured.`,
        ],
      });
    } finally {
      setIsGenerating(false);
    }
  }

  return (
    <div>
      <nav className="preview-toolbar" aria-label="Main navigation">
        <button
          type="button"
          className={activeTab === "guests" ? "active" : ""}
          onClick={() => setActiveTab("guests")}
        >
          Guests ({guests.length})
        </button>

        <button
          type="button"
          className={activeTab === "tables" ? "active" : ""}
          onClick={() => setActiveTab("tables")}
        >
          Tables ({tables.length})
        </button>

        <button
          type="button"
          className={activeTab === "seating" ? "active" : ""}
          onClick={() => setActiveTab("seating")}
        >
          Seating Plan
        </button>
      </nav>

      {activeTab === "guests" && (
        <GuestManagement
          guests={guests}
          onGuestsChange={handleGuestsChange}
        />
      )}

      {activeTab === "tables" && (
        <TableConfiguration
          initialTables={tables}
          onTablesChange={handleTablesChange}
          assignments={allocationResult?.assignments || []}
        />
      )}

      {activeTab === "seating" && (
        <SeatingArrangement
          tables={tables}
          guests={guests}
          allocationResult={allocationResult}
          onGenerateAllocation={handleGenerateAllocation}
          isGenerating={isGenerating}
        />
      )}
    </div>
  );
}