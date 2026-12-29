/* Felsvar från API:t som läsbar text. */

/* När anropet inte fick något svar alls. */
export const INGEN_SERVER = 'Servern gick inte att nå';

export async function felText(r: Response): Promise<string> {
  const data = await r.json().catch(() => null);
  const detail = data?.detail;
  if (typeof detail === 'string') {
    return /^HA .* not configured$/.test(detail) ? 'Home Assistant är inte fullständigt inställt' : detail;
  }
  // 422: bara fält och meddelande. `input` kan innehålla det användaren skickade in.
  if (Array.isArray(detail)) {
    return detail
      .map(e => `${(e.loc ?? []).filter((del: unknown) => del !== 'body').join('.')}: ${e.msg}`)
      .join(', ');
  }
  // Hastighetsgränsen (429) svarar med `error`.
  return typeof data?.error === 'string' ? data.error : `HTTP ${r.status}`;
}
