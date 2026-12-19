
import { useState, useRef } from "react";
import "./App.css";
import navbarFrame from "./assets/ornaments/navbar-frame.png";
import activeTabFrame from "./assets/ornaments/active-tab-frame.png";
import goldDivider from "./assets/ornaments/gold-divider.png";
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

const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");

function delay(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

export default function App() {
  const [activeTab, setActiveTab] = useState("guests");
  const [guests, setGuests] = useState(INITIAL_GUESTS);
  const [tables, setTables] = useState(INITIAL_TABLES);
  const [allocationResult, setAllocationResult] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);

  const generatingRef = useRef(false);

  function handleGuestsChange(updater) {
    setGuests(updater);
    setAllocationResult(null);
  }

  function handleTablesChange(nextTables) {
    setTables(nextTables);
    setAllocationResult(null);
  }

  async function handleGenerateAllocation() {
    if (generatingRef.current || tables.length === 0 || guests.length === 0) {
      return;
    }

    if (!API_BASE) {
      setAllocationResult({
        status: "error",
        assignments: [],
        unassignedGuests: guests.map((g) => g.id),
        constraintViolations: ["VITE_API_URL is not configured."],
      });
      return;
    }

    generatingRef.current = true;
    setIsGenerating(true);

    try {
      // 1. Start the allocation workflow.
      const startResponse = await fetch(`${API_BASE}/allocate`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          guests,
          tables,
          preferences: { keepFamiliesTogether: true },
        }),
      });

      const startData = await startResponse.json();

      if (!startResponse.ok) {
        throw new Error(startData.message || `API error: ${startResponse.status}`);
      }

      const executionArn = startData.executionArn;

      if (!executionArn) {
        throw new Error("API did not return an execution ARN.");
      }

      // 2. Poll Step Functions until the workflow finishes.
      for (let attempt = 0; attempt < 60; attempt++) {
        await delay(2000);

        const statusResponse = await fetch(
          `${API_BASE}/allocate?executionArn=${encodeURIComponent(executionArn)}`
        );

        const statusData = await statusResponse.json();

        if (!statusResponse.ok) {
          throw new Error(statusData.message || `Status API error: ${statusResponse.status}`);
        }

        if (statusData.status === "completed") {
          if (!statusData.result) {
            throw new Error("Workflow completed without an allocation result.");
          }

          setAllocationResult(statusData.result);
          return;
        }

        if (statusData.status !== "pending") {
          throw new Error(
            statusData.message || `Allocation workflow ended with status: ${statusData.status}`
          );
        }
      }

      throw new Error("Allocation is taking too long. Please try again.");
    } catch (err) {
      setAllocationResult({
        status: "error",
        assignments: [],
        unassignedGuests: guests.map((g) => g.id),
        constraintViolations: [err.message || "Could not generate seating allocation."],
      });
    } finally {
      generatingRef.current = false;
      setIsGenerating(false);
    }
  }
 
  return (
    <div className="app-shell">
      <header className="app-header">
        <p className="app-eyebrow">The Celebration Begins Here</p>

        <h1 className="app-title">
          Shaadi <span>Seating</span> Solver
        </h1>

        <p className="app-subtitle">
          Thoughtful seating. Seamless celebrations.
        </p>
      </header>      
      
      <nav className="preview-toolbar" aria-label="Main navigation">
        <div className="nav-ornament-frame" aria-hidden="true">
          <img src={navbarFrame} alt="" />
        </div>

        <button
          type="button"
          className={activeTab === "guests" ? "active" : ""}
          aria-current={activeTab === "guests" ? "page" : undefined}
          onClick={() => setActiveTab("guests")}
        >
          {activeTab === "guests" && (
            <img className="nav-active-frame" src={activeTabFrame} alt="" />
          )}
          <span>Guests ({guests.length})</span>
        </button>

        <img className="nav-divider" src={goldDivider} alt="" aria-hidden="true" />

        <button
          type="button"
          className={activeTab === "tables" ? "active" : ""}
          aria-current={activeTab === "tables" ? "page" : undefined}
          onClick={() => setActiveTab("tables")}
        >
          {activeTab === "tables" && (
            <img className="nav-active-frame" src={activeTabFrame} alt="" />
          )}
          <span>Tables ({tables.length})</span>
        </button>

        <img className="nav-divider" src={goldDivider} alt="" aria-hidden="true" />

        <button
          type="button"
          className={activeTab === "seating" ? "active" : ""}
          aria-current={activeTab === "seating" ? "page" : undefined}
          onClick={() => setActiveTab("seating")}
        >
          {activeTab === "seating" && (
            <img className="nav-active-frame" src={activeTabFrame} alt="" />
          )}
          <span>Seating Plan</span>
        </button>
      </nav>

      <main className="app-main">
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
      </main>
    </div>
  );
}
