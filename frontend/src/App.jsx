
import { useState, useRef, useEffect } from "react";
import "./App.css";
import cornerLeft from "./assets/ornaments/corner-left.png";
import cornerRight from "./assets/ornaments/corner-right.png";
import floralCorner from "./assets/ornaments/floral-corner.png";
import navbarFrame from "./assets/ornaments/navbar-frame.png";
import activeTabFrame from "./assets/ornaments/active-tab-frame.png";
import goldDivider from "./assets/ornaments/gold-divider.png";
import GuestManagement from "./features/guests/GuestManagement";
import TableConfiguration from "./features/tables/TableConfiguration";
import SeatingArrangement from "./features/seating/SeatingArrangement";
import {
  isApiConfigured,
  getWeddingGuests,
  getWeddingTables,
  saveWeddingGuest,
  deleteWeddingGuest,
  replaceWeddingTables,
  reassignGuest,
} from "./services/api";
import {
  exportSeatingPlanCsv,
  exportSeatingPlanPdf,
} from "./services/export";
import { getAuthHeaders } from "./services/auth";
import { AuthProvider } from "./auth/AuthContext";
import { useAuth } from "./auth/useAuth";
import AuthScreens, {
  AuthLoading,
  AuthNotConfigured,
} from "./features/auth/AuthScreens";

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

function getOrCreateWeddingId() {
  try {
    let id = window.localStorage.getItem("shaadi.weddingId");
    if (!id) {
      id =
        typeof crypto !== "undefined" && crypto.randomUUID
          ? crypto.randomUUID()
          : `w-${Date.now()}-${Math.random().toString(36).slice(2)}`;
      window.localStorage.setItem("shaadi.weddingId", id);
    }
    return id;
  } catch {
    return `w-${Date.now()}`;
  }
}

export default function App() {
  return (
    <AuthProvider>
      <AppGate />
    </AuthProvider>
  );
}

function AppGate() {
  const { configured, loading, user } = useAuth();

  if (loading) {
    return <AuthLoading />;
  }

  if (!configured) {
    return <AuthNotConfigured />;
  }

  if (!user) {
    return <AuthScreens />;
  }

  return <AppDashboard />;
}

function AppDashboard() {
  const { user, logout } = useAuth();
  const [activeTab, setActiveTab] = useState("guests");
  const [guests, setGuests] = useState(INITIAL_GUESTS);
  const [tables, setTables] = useState(INITIAL_TABLES);
  const [allocationResult, setAllocationResult] = useState(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const [exportingFormat, setExportingFormat] = useState(null);
  const [weddingId] = useState(getOrCreateWeddingId);

  const generatingRef = useRef(false);

  // Load the persisted guests and tables for this wedding on start-up.
  useEffect(() => {
    if (!isApiConfigured()) {
      return;
    }

    let cancelled = false;

    (async () => {
      try {
        const [guestsData, tablesData] = await Promise.all([
          getWeddingGuests(weddingId),
          getWeddingTables(weddingId),
        ]);

        if (cancelled) {
          return;
        }

        if (Array.isArray(guestsData.guests)) {
          setGuests(guestsData.guests);
        }
        if (Array.isArray(tablesData.tables)) {
          setTables(tablesData.tables);
        }
      } catch {
        // Keep the local defaults when the API is unreachable.
      }
    })();

    return () => {
      cancelled = true;
    };
  }, [weddingId]);

  function handleGuestsChange(updater) {
    setGuests(updater);
    setAllocationResult(null);
  }

  function handleTablesChange(nextTables) {
    setTables(nextTables);
    setAllocationResult(null);

    // Persist the table configuration independently of allocation.
    if (isApiConfigured()) {
      replaceWeddingTables(weddingId, nextTables).catch((err) => {
        setAllocationResult({
          status: "error",
          assignments: [],
          unassignedGuests: [],
          constraintViolations: [
            err.message || "Could not save table changes.",
          ],
        });
      });
    }
  }

  async function handleGenerateAllocation(overrides = {}) {
    const guestsToUse = overrides.guests ?? guests;
    const tablesToUse = overrides.tables ?? tables;

    if (
      generatingRef.current ||
      tablesToUse.length === 0 ||
      guestsToUse.length === 0
    ) {
      return;
    }

    if (!API_BASE) {
      setAllocationResult({
        status: "error",
        assignments: [],
        unassignedGuests: guestsToUse.map((g) => g.id),
        constraintViolations: ["VITE_API_URL is not configured."],
      });
      return;
    }

    generatingRef.current = true;
    setIsGenerating(true);

    try {
      const authHeaders = await getAuthHeaders();

      // 1. Start the allocation workflow.
      const startResponse = await fetch(`${API_BASE}/allocate`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...authHeaders,
        },
        body: JSON.stringify({
          weddingId,
          guests: guestsToUse,
          tables: tablesToUse,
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
          `${API_BASE}/allocate?executionArn=${encodeURIComponent(executionArn)}`,
          { headers: authHeaders }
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
        unassignedGuests: guestsToUse.map((g) => g.id),
        constraintViolations: [err.message || "Could not generate seating allocation."],
      });
    } finally {
      generatingRef.current = false;
      setIsGenerating(false);
    }
  }

  // Persist a guest add/update/delete, then regenerate the seating
  // plan so it always reflects the latest guest list.
  async function handleGuestsPersisted(nextGuests, change) {
    if (!isApiConfigured()) {
      return;
    }

    try {
      if (change.type === "delete") {
        await deleteWeddingGuest(weddingId, change.guestId);
      } else {
        await saveWeddingGuest(weddingId, change.guest);
      }
    } catch (err) {
      setAllocationResult({
        status: "error",
        assignments: [],
        unassignedGuests: nextGuests.map((g) => g.id),
        constraintViolations: [
          err.message || "Could not save guest changes.",
        ],
      });
      return;
    }

    await handleGenerateAllocation({ guests: nextGuests, tables });
  }

  // Move a guest to another table. The backend validates the move and
  // stores a new seating-plan version; the UI only updates when the
  // backend confirms success.
  async function handleReassignGuest(guestId, toTableId) {
    if (!isApiConfigured()) {
      throw new Error("Seating changes require the API to be configured.");
    }

    const data = await reassignGuest(weddingId, guestId, toTableId);

    if (data?.result) {
      setAllocationResult(data.result);
    }

    return data?.result;
  }

  // Export the latest saved valid seating plan (includes manual
  // reassignments and late-RSVP regenerations) as CSV or PDF.
  async function handleExportPlan(format) {
    if (!isApiConfigured() || exportingFormat) {
      return;
    }

    setExportingFormat(format);

    try {
      if (format === "csv") {
        await exportSeatingPlanCsv(weddingId);
      } else {
        await exportSeatingPlanPdf(weddingId);
      }
    } catch (err) {
      setAllocationResult({
        status: "error",
        assignments: [],
        unassignedGuests: [],
        constraintViolations: [
          err.message || "Could not export the seating plan.",
        ],
      });
    } finally {
      setExportingFormat(null);
    }
  }

  return (
    <div className="app-shell">
      
      <header className="app-header">
        <img
          src={floralCorner}
          className="header-floral header-floral-left"
          alt=""
          aria-hidden="true"
        />

        <img
          src={floralCorner}
          className="header-floral header-floral-right"
          alt=""
          aria-hidden="true"
        />

        <div className="header-content">
          <p className="app-eyebrow">
            The Celebration Begins Here
          </p>

          <h1 className="app-title">
            Shaadi <span>Seating</span> Solver
          </h1>

          <p className="app-subtitle">
            Thoughtful seating. Seamless celebrations.
          </p>

          <img
            src={goldDivider}
            className="header-divider"
            alt=""
            aria-hidden="true"
          />
        </div>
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

        <img className="nav-divider" src={goldDivider} alt="" aria-hidden="true" />

        <button
          type="button"
          className="nav-signout"
          onClick={logout}
          title={user?.username ? `Signed in as ${user.username}` : "Sign out"}
        >
          <span>Sign Out</span>
        </button>
      </nav>

      {allocationResult?.status === "error" && activeTab !== "seating" && (
        <div className="app-error-banner" role="alert">
          <span>
            {allocationResult.constraintViolations?.[0] ||
              "Something went wrong. Please try again."}
          </span>
          <button
            type="button"
            className="app-error-banner-close"
            aria-label="Dismiss error"
            onClick={() => setAllocationResult(null)}
          >
            ✕
          </button>
        </div>
      )}

      <main className="app-main">
        {activeTab === "guests" && (
          <GuestManagement
            guests={guests}
            onGuestsChange={handleGuestsChange}
            onGuestsPersisted={handleGuestsPersisted}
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
            onReassignGuest={handleReassignGuest}
            onExportCsv={() => handleExportPlan("csv")}
            onExportPdf={() => handleExportPlan("pdf")}
            exportingFormat={exportingFormat}
            exportsEnabled={isApiConfigured()}
          />
        )}

        <div className="app-page-end" aria-hidden="true">
          <img
            src={cornerLeft}
            className="page-end-corner page-end-corner-left"
            alt=""
          />

          <img
            src={cornerRight}
            className="page-end-corner page-end-corner-right"
            alt=""
          />
        </div>
      </main>
    </div>
  );
}
