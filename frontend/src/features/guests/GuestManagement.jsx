import { useState } from "react";
import GuestForm from "./GuestForm";
import GuestList from "./GuestList";
import "./guests.css";

const SAMPLE_GUESTS = [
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

export default function GuestManagement({ guests: externalGuests, onGuestsChange }) {
  const [internalGuests, setInternalGuests] = useState(SAMPLE_GUESTS);
  const [editingGuest, setEditingGuest] = useState(null);

  const guests = externalGuests ?? internalGuests;
  const setGuests = onGuestsChange ?? setInternalGuests;

  function handleSaveGuest(guestData) {
    setGuests((prev) => {
      const exists = prev.some((g) => g.id === guestData.id);
      if (exists) {
        return prev.map((g) => (g.id === guestData.id ? guestData : g));
      }
      return [...prev, guestData];
    });
    setEditingGuest(null);
  }

  function handleDeleteGuest(guestId) {
    setGuests((prev) =>
      prev
        .filter((g) => g.id !== guestId)
        .map((g) => ({
          ...g,
          mustSeparateFrom: (g.mustSeparateFrom || []).filter(
            (id) => id !== guestId
          ),
        }))
    );
    if (editingGuest && editingGuest.id === guestId) {
      setEditingGuest(null);
    }
  }

  return (
    <section className="guest-module">
      <div className="guest-header">
        <h2>Guest Management</h2>
        <span className="guest-count">{guests.length} Guests</span>
      </div>

      <div className="guest-layout">
        <GuestForm
          guests={guests}
          editingGuest={editingGuest}
          onSave={handleSaveGuest}
          onCancelEdit={() => setEditingGuest(null)}
        />
        <GuestList
          guests={guests}
          onEdit={(guest) => setEditingGuest(guest)}
          onDelete={handleDeleteGuest}
        />
      </div>
    </section>
  );
}