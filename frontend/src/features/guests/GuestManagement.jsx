import { useState } from "react";
import headingDivider from "../../assets/ornaments/heading-lotus-divider.png";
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

export default function GuestManagement({ guests: externalGuests, onGuestsChange, onGuestsPersisted }) {
  const [internalGuests, setInternalGuests] = useState(SAMPLE_GUESTS);
  const [editingGuest, setEditingGuest] = useState(null);

  const guests = externalGuests ?? internalGuests;
  const setGuests = onGuestsChange ?? setInternalGuests;

  function handleSaveGuest(guestData) {
    const exists = guests.some((g) => g.id === guestData.id);
    const nextGuests = exists
      ? guests.map((g) => (g.id === guestData.id ? guestData : g))
      : [...guests, guestData];

    setGuests(nextGuests);
    setEditingGuest(null);
    onGuestsPersisted?.(nextGuests, { type: "upsert", guest: guestData });
  }

  function handleDeleteGuest(guestId) {
    const nextGuests = guests
      .filter((g) => g.id !== guestId)
      .map((g) => ({
        ...g,
        mustSeparateFrom: (g.mustSeparateFrom || []).filter(
          (id) => id !== guestId
        ),
      }));

    setGuests(nextGuests);
    if (editingGuest && editingGuest.id === guestId) {
      setEditingGuest(null);
    }
    onGuestsPersisted?.(nextGuests, { type: "delete", guestId });
  }

  return (
    <section className="guest-module">
      <div className="guest-section-heading">
        <div className="guest-header">
          <h2>Guest Management</h2>
          <span className="guest-count">{guests.length} Guests</span>
        </div>

        <div className="guest-heading-ornament">
          <img
            src={headingDivider}
            alt=""
            aria-hidden="true"
          />
        </div>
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