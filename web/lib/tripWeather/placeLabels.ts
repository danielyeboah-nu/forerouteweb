const STATE_ABBREV: Record<string, string> = {
  maine: "ME",
  massachusetts: "MA",
  "new hampshire": "NH",
  vermont: "VT",
  connecticut: "CT",
  "rhode island": "RI",
  "new york": "NY",
};

const STATE_NAMES = new Set(Object.keys(STATE_ABBREV));

/** Strip country and expand full state names → "Portland, ME". */
export function cleanEndpointLabel(raw: string | undefined | null): string {
  if (!raw || !raw.trim()) return "";
  let s = raw.trim();

  // Drop trailing country.
  s = s.replace(/,\s*(United States|USA|US)\s*$/i, "");

  const parts = s.split(",").map((p) => p.trim()).filter(Boolean);
  if (parts.length === 0) return "";

  // Keep city (+ optional state); drop deeper admin levels.
  if (parts.length === 1) return parts[0];

  const city = parts[0];
  let statePart = parts[1];

  const lower = statePart.toLowerCase();
  if (STATE_ABBREV[lower]) {
    statePart = STATE_ABBREV[lower];
  } else if (/^[A-Z]{2}$/.test(statePart)) {
    // already abbrev
  } else if (STATE_NAMES.has(lower)) {
    statePart = STATE_ABBREV[lower];
  } else if (parts.length >= 3) {
    // e.g. "Street, City, MA" — prefer city + state
    const maybeCity = parts[parts.length - 2];
    const maybeState = parts[parts.length - 1];
    const stLower = maybeState.toLowerCase();
    if (STATE_ABBREV[stLower] || /^[A-Z]{2}$/.test(maybeState)) {
      return `${maybeCity}, ${STATE_ABBREV[stLower] ?? maybeState}`;
    }
  }

  if (/^[A-Z]{2}$/.test(statePart) || STATE_ABBREV[statePart.toLowerCase()]) {
    const abbr = STATE_ABBREV[statePart.toLowerCase()] ?? statePart;
    return `${city}, ${abbr}`;
  }

  return city;
}

export function stateAbbrevFromLabel(label: string): string | null {
  const m = label.match(/,\s*([A-Z]{2})\s*$/);
  return m ? m[1] : null;
}

export function townOnly(label: string): string {
  const comma = label.indexOf(",");
  return comma >= 0 ? label.slice(0, comma).trim() : label.trim();
}
