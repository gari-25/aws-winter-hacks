import { getAuthHeaders, notifyUnauthorized } from "./auth";

const API_BASE = (import.meta.env.VITE_API_URL || "").replace(/\/+$/, "");

export function isApiConfigured() {
  return Boolean(API_BASE);
}

async function request(path, options = {}) {
  const authHeaders = await getAuthHeaders();

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...authHeaders,
      ...(options.headers || {}),
    },
  });

  if (response.status === 401) {
    notifyUnauthorized();
  }

  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(data.message || `API error: ${response.status}`);
  }

  return data;
}

export function getWedding(weddingId) {
  return request(`/weddings/${encodeURIComponent(weddingId)}`);
}

export function getWeddingGuests(weddingId) {
  return request(`/weddings/${encodeURIComponent(weddingId)}/guests`);
}

export function getWeddingTables(weddingId) {
  return request(`/weddings/${encodeURIComponent(weddingId)}/tables`);
}

export function replaceWeddingTables(weddingId, tables) {
  return request(
    `/weddings/${encodeURIComponent(weddingId)}/tables/replace`,
    {
      method: "POST",
      body: JSON.stringify({ tables }),
    }
  );
}

export function getLatestSeatingPlan(weddingId) {
  return request(
    `/weddings/${encodeURIComponent(weddingId)}/seating-plans/latest`
  );
}

export function getLatestValidSeatingPlan(weddingId) {
  return request(
    `/weddings/${encodeURIComponent(weddingId)}/seating-plans/latest-valid`
  );
}

export function saveWeddingGuest(weddingId, guest) {
  return request(`/weddings/${encodeURIComponent(weddingId)}/guests`, {
    method: "POST",
    body: JSON.stringify(guest),
  });
}

export function deleteWeddingGuest(weddingId, guestId) {
  return request(
    `/weddings/${encodeURIComponent(weddingId)}/guests/delete`,
    {
      method: "POST",
      body: JSON.stringify({ guestId }),
    }
  );
}

export function reassignGuest(weddingId, guestId, toTableId) {
  return request(
    `/weddings/${encodeURIComponent(weddingId)}/seating-plans/reassign`,
    {
      method: "POST",
      body: JSON.stringify({ guestId, toTableId }),
    }
  );
}
