'use client';
import { useEffect, useMemo, useRef, useState } from 'react';
import { felText, INGEN_SERVER } from './api';

const API = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8080';

async function fetchAuth(input: RequestInfo | URL, init: RequestInit = {}) {
  const headers = new Headers(init.headers || {});
  if (!headers.has('Content-Type') && init.body) {
    headers.set('Content-Type', 'application/json');
  }
  return fetch(input, { credentials: 'include', ...init, headers });
}

type Trip = {
  id: number;
  vehicle_reg: string;
  started_at: string;
  ended_at: string | null;
  distance_km?: number | null;
  start_odometer_km?: number | null;
  end_odometer_km?: number | null;
  purpose?: string | null;
  business: boolean;
  driver_name?: string | null;
  start_address?: string | null;
  end_address?: string | null;
};

type Template = {
  id: number;
  name: string;
  default_purpose?: string | null;
  business: boolean;
  default_vehicle_reg?: string | null;
  default_driver_name?: string | null;
  default_start_address?: string | null;
  default_end_address?: string | null;
};

// Datumhjälpare
const parseServerDate = (isoOrNaive: string | null): Date | null => {
  if (!isoOrNaive) return null;
  const s = isoOrNaive.trim();
  if (/[zZ]$/.test(s) || /[+-]\d{2}:\d{2}$/.test(s)) return new Date(s);
  return new Date(s + 'Z');
};
const fmtLocal = (isoOrNaive: string | null) => {
  const d = parseServerDate(isoOrNaive);
  return d ? d.toLocaleString(undefined, { dateStyle: 'short', timeStyle: 'short' }) : '';
};
const fmtDate = (isoOrNaive: string | null) => {
  const d = parseServerDate(isoOrNaive);
  return d ? d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' }) : '';
};
const fmtTime = (isoOrNaive: string | null) => {
  const d = parseServerDate(isoOrNaive);
  return d ? d.toLocaleTimeString(undefined, { hour: '2-digit', minute: '2-digit' }) : '';
};
const toLocalInputValue = (isoOrNaive: string | null) => {
  const d = parseServerDate(isoOrNaive);
  if (!d) return '';
  const pad = (n: number) => String(n).padStart(2, '0');
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
};
const fromLocalInputToISOStringUTC = (val: string | null) => {
  if (!val) return null;
  const d = new Date(val);
  return isNaN(d.getTime()) ? null : d.toISOString();
};

type HaVag = 'poll' | 'force-update-and-poll';
type HaSvar = { km: number } | { fel: string };

const medPunkt = (s: string) => s.replace(/\.?$/, '.');

/* Decimal-safe input: hanterar komma som decimaltecken (mobil, sv_SE)
   och blanksteg som tusentalsavgränsare, även hårda. */
const tolkaDecimal = (s: string) => parseFloat(s.replace(/\s/g, '').replace(',', '.'));

function DecimalInput({ value, onValueChange, className, ...props }: {
  value: number | null;
  onValueChange: (v: number | null) => void;
  placeholder?: string;
  style?: React.CSSProperties;
  className?: string;
  ref?: React.Ref<HTMLInputElement>;
  disabled?: boolean;
}) {
  const [raw, setRaw] = useState(value != null ? String(value) : '');

  useEffect(() => {
    const cur = tolkaDecimal(raw);
    if (value == null) {
      if (raw !== '') setRaw('');
    } else if (isNaN(cur) || Math.abs(cur - value) > 0.0001) {
      setRaw(String(value));
    }
  }, [value]);

  return (
    <input
      inputMode="decimal"
      value={raw}
      onChange={e => {
        const v = e.target.value;
        setRaw(v);
        if (v === '') { onValueChange(null); return; }
        const n = tolkaDecimal(v);
        if (!isNaN(n)) onValueChange(n);
      }}
      className={className}
      {...props}
    />
  );
}

export default function Home() {
  const [trips, setTrips] = useState<Trip[]>([]);
  const [vehicle, setVehicle] = useState('');
  const [status, setStatus] = useState<string>('');

  const [year, setYear] = useState<number>(new Date().getFullYear());
  const years = useMemo(() => {
    const y = new Date().getFullYear();
    return [y - 2, y - 1, y, y + 1, y + 2];
  }, []);

  const [purpose, setPurpose] = useState<string>('Kundbesök');
  const [business, setBusiness] = useState<boolean>(true);
  const [driver, setDriver] = useState<string>('');
  const [startAddress, setStartAddress] = useState<string>('');
  const [endAddress, setEndAddress] = useState<string>('');
  const [startOdo, setStartOdo] = useState<number | null>(null);
  const [endOdo, setEndOdo] = useState<number | null>(null);

  const [loading, setLoading] = useState(false);
  const [starting, setStarting] = useState(false);
  const [stopping, setStopping] = useState(false);

  const [editId, setEditId] = useState<number | null>(null);
  const [editVehicle, setEditVehicle] = useState('');
  const [editPurpose, setEditPurpose] = useState('');
  const [editBusiness, setEditBusiness] = useState<boolean>(true);
  const [editDriver, setEditDriver] = useState('');
  const [editStartAddr, setEditStartAddr] = useState('');
  const [editEndAddr, setEditEndAddr] = useState('');
  const [editStartOdo, setEditStartOdo] = useState<number | null>(null);
  const [editEndOdo, setEditEndOdo] = useState<number | null>(null);
  const [editDistance, setEditDistance] = useState<number | null>(null);
  const [editStartedAt, setEditStartedAt] = useState('');
  const [editEndedAt, setEditEndedAt] = useState('');
  const [editSaving, setEditSaving] = useState(false);
  const [editDeleting, setEditDeleting] = useState(false);

  const [templates, setTemplates] = useState<Template[]>([]);
  const [selectedTemplate, setSelectedTemplate] = useState<number | ''>('');

  // Regnr som Home Assistant är kopplat till. Tomt = alla fordon, som förr.
  const [haVehicleReg, setHaVehicleReg] = useState<string | null>(null);

  // Ett start eller avslut kan bli klart långt efter att filtret bytts, och ska
  // då hämta listan för den bil som visas nu.
  const vehicleRef = useRef(vehicle);

  const loadTrips = async () => {
    try {
      setLoading(true);
      const filter = vehicleRef.current.trim();
      const urlBase = filter
        ? `${API}/trips?vehicle=${encodeURIComponent(filter)}`
        : `${API}/trips`;
      const url = `${urlBase}${urlBase.includes('?') ? '&' : '?'}include_active=true&_ts=${Date.now()}`;
      const r = await fetchAuth(url, { cache: 'no-store', headers: { 'Cache-Control': 'no-cache' } });
      if (!r.ok) throw new Error(`GET /trips ${r.status}`);
      const data = (await r.json()) as Trip[];
      setTrips(data);
      setStatus(`${data.length} resor`);
    } catch (e: any) {
      setStatus(`Fel: ${e?.message || e}`);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { vehicleRef.current = vehicle; loadTrips(); }, [vehicle]);

  useEffect(() => {
    const loadTemplates = async () => {
      try {
        const r = await fetchAuth(`${API}/templates?_ts=${Date.now()}`, { cache: 'no-store' });
        if (r.ok) setTemplates(await r.json());
      } catch (e) {
        console.error('Kunde inte ladda mallar', e);
      }
    };
    loadTemplates();

    const loadHaVehicle = async () => {
      try {
        const r = await fetchAuth(`${API}/settings?_ts=${Date.now()}`, { cache: 'no-store' });
        if (r.ok) {
          const s = await r.json();
          setHaVehicleReg((s.ha_vehicle_reg || '') as string);
        }
      } catch (e) {
        console.error('Kunde inte läsa HA-inställning', e);
      }
    };
    loadHaVehicle();
  }, []);

  // Har HA ingen bil angiven gäller den alla fordon — så betedde den sig innan
  // kopplingen kunde låsas till ett regnr.
  const haCoversVehicle = (reg: string) =>
    !haVehicleReg || haVehicleReg.trim().toUpperCase() === reg.trim().toUpperCase();

  const activeTrip = useMemo(() => {
    const list = trips.filter(t => t.ended_at === null);
    if (vehicle.trim()) return list.find(t => t.vehicle_reg === vehicle.trim()) || null;
    return list[0] || null;
  }, [trips, vehicle]);

  // Ett försök hör till en resa (avslut) eller ett regnr (start). Svaret kan dröja
  // över en minut, så det jämförs med vad kortet visar när det kommer.
  const kortNyckel = activeTrip ? `resa:${activeTrip.id}` : `start:${vehicle.trim()}`;
  const kortRef = useRef(kortNyckel);
  const [kortFel, setKortFel] = useState<{ text: string; fokus: boolean } | null>(null);
  const startOdoRef = useRef<HTMLInputElement>(null);
  const endOdoRef = useRef<HTMLInputElement>(null);

  useEffect(() => { setEndOdo(null); }, [activeTrip?.id]);
  useEffect(() => {
    kortRef.current = kortNyckel;
    setKortFel(null);
    // Lämnar föraren sidan syns inget kort, och ett sent fel ska komma i en ruta.
    return () => { kortRef.current = ''; };
  }, [kortNyckel]);

  // Fälten är spärrade medan något pågår och går att fokusera först efteråt.
  useEffect(() => {
    if (kortFel?.fokus && !starting && !stopping) (activeTrip ? endOdoRef : startOdoRef).current?.focus();
  }, [kortFel, starting, stopping]);

  // Visas en annan resa sägs det i en ruta, så att inget fel försvinner tyst.
  const visaFel = (forsok: string, reg: string, text: string, fokus = false) => {
    if (kortRef.current === forsok) setKortFel({ text, fokus });
    else alert(`Resan ${reg}: ${text}`);
  };

  // Utan svar eller vid 5xx kan servern ha hunnit spara. 4xx betyder att den inte gjorde det.
  const sparaResa = async (
    vag: 'start' | 'finish', body: object, forsok: string, reg: string,
  ): Promise<boolean> => {
    let fel = INGEN_SERVER;
    try {
      const r = await fetchAuth(`${API}/trips/${vag}`, { method: 'POST', body: JSON.stringify(body) });
      if (r.ok) return true;
      const text = await felText(r);
      if (r.status < 500) {
        alert(`Kunde inte ${vag === 'start' ? 'starta' : 'avsluta'} resa ${reg}: ${text}`);
        return false;
      }
      fel = text;
    } catch {}
    visaFel(forsok, reg, `${medPunkt(fel)} Det är osäkert om resan sparades. Ladda om sidan och kontrollera.`);
    return false;
  };

  // HA helpers
  // Regnr skickas in i stället för att läsas från formuläret: en resa startad
  // från HA-knappen lämnar formulärets fält tomt, och då nekade backend (409)
  // avslutet för "UNKNOWN" så resan fick tomt slutvärde.
  const haHamta = async (reg: string, vag: HaVag): Promise<HaSvar> => {
    try {
      const res = await fetchAuth(`${API}/integrations/home-assistant/${vag}`, {
        method: 'POST',
        body: JSON.stringify({ vehicle_reg: reg.trim() }),
      });
      if (!res.ok) return { fel: await felText(res) };
      const data = await res.json().catch(() => null);
      return typeof data?.value_km === 'number'
        ? { km: data.value_km }
        : { fel: 'Home Assistant gav ingen mätarställning' };
    } catch { return { fel: INGEN_SERVER }; }
  };

  // Provar vägarna i tur och ordning. Faller båda visas felet från den vanliga
  // avläsningen (poll).
  const haAvlas = async (reg: string, ordning: HaVag[]): Promise<HaSvar> => {
    let fel = '';
    for (const vag of ordning) {
      const svar = await haHamta(reg, vag);
      if ('km' in svar) return svar;
      if (vag === 'poll') fel = svar.fel;
    }
    return { fel };
  };

  const startTrip = async () => {
    if (!vehicle.trim()) { alert('Fyll i Regnr först (eller välj).'); return; }
    const reg = vehicle.trim();
    const forsok = `start:${reg}`;
    try {
      setStarting(true);
      setKortFel(null);
      let odo = startOdo;
      if (odo == null) {
        // Att fråga HA om en bil den inte känner ger den ANDRA bilens
        // mätarställning — tyst och rakt in i journalen.
        if (!haCoversVehicle(vehicle)) {
          alert(`Fyll i startmätarställning — Home Assistant är kopplat till ${haVehicleReg}, inte ${vehicle.trim()}.`);
          return;
        }
        const svar = await haAvlas(vehicle, ['poll', 'force-update-and-poll']);
        if ('fel' in svar) {
          visaFel(forsok, reg, `Resan är inte sparad. ${medPunkt(svar.fel)} Fyll i startmätarställningen.`, true);
          return;
        }
        odo = svar.km;
      }
      const body = {
        vehicle_reg: vehicle.trim(),
        start_odometer_km: odo,
        purpose: purpose || undefined,
        business,
        driver_name: driver || undefined,
        start_address: startAddress || undefined,
        end_address: endAddress || undefined,
      };
      if (!await sparaResa('start', body, forsok, reg)) return;
      setStartOdo(null);
      await loadTrips();
    } finally { setStarting(false); }
  };

  const finishTrip = async () => {
    if (!activeTrip) { alert('Ingen pågående resa att avsluta.'); return; }
    try {
      setStopping(true);
      setKortFel(null);
      const reg = activeTrip.vehicle_reg || vehicle;
      const forsok = `resa:${activeTrip.id}`;
      let endVal = endOdo;
      // Ett redan sparat slutvärde behåller API:t när avslutet skickas utan.
      if (endVal == null && activeTrip.end_odometer_km == null) {
        if (!haCoversVehicle(reg)) {
          // Utan slutvärde skrivs resan som 0 km, och det upptäcks först när
          // journalen ska stämma vid deklarationen.
          alert(`Fyll i slutmätarställning — Home Assistant är kopplat till ${haVehicleReg}, inte ${reg}.`);
          return;
        }
        const svar = await haAvlas(reg, ['force-update-and-poll', 'poll']);
        if ('fel' in svar) {
          visaFel(forsok, reg, `Resan är inte sparad. ${medPunkt(svar.fel)} Fyll i slutmätarställningen, eller avsluta resan utan värde under Redigera.`, true);
          return;
        }
        endVal = svar.km;
      }
      const body = { trip_id: activeTrip.id, end_odometer_km: endVal ?? undefined };
      if (!await sparaResa('finish', body, forsok, reg)) return;
      setEndOdo(null);
      // Ett startsvar som tappats lämnar värdet kvar, fast resan sparades. Fältet
      // är spärrat under avslutet, så inget nytt kan ha skrivits där.
      setStartOdo(null);
      await loadTrips();
    } finally { setStopping(false); }
  };

  const onPickTemplate = (val: string) => {
    if (!val) { setSelectedTemplate(''); return; }
    const id = parseInt(val, 10);
    setSelectedTemplate(id);
    const t = templates.find(x => x.id === id);
    if (t) {
      if (t.default_vehicle_reg) setVehicle(t.default_vehicle_reg);
      if (t.default_driver_name) setDriver(t.default_driver_name);
      if (t.default_start_address) setStartAddress(t.default_start_address);
      if (t.default_end_address) setEndAddress(t.default_end_address);
      if (typeof t.business === 'boolean') setBusiness(t.business);
      if (t.default_purpose) setPurpose(t.default_purpose);
    }
  };

  const round1 = (n: number) => Math.round(n * 10) / 10;

  const loadTripIntoEditor = (t: Trip) => {
    setEditId(t.id);
    setEditVehicle(t.vehicle_reg || '');
    setEditPurpose(t.purpose || '');
    setEditBusiness(!!t.business);
    setEditDriver(t.driver_name || '');
    setEditStartAddr(t.start_address || '');
    setEditEndAddr(t.end_address || '');
    setEditStartOdo(t.start_odometer_km ?? null);
    setEditEndOdo(t.end_odometer_km ?? null);
    const dist = t.distance_km != null
      ? t.distance_km
      : (t.start_odometer_km != null && t.end_odometer_km != null)
        ? round1(t.end_odometer_km - t.start_odometer_km)
        : null;
    setEditDistance(dist);
    setEditStartedAt(toLocalInputValue(t.started_at));
    setEditEndedAt(toLocalInputValue(t.ended_at));
    setTimeout(() => {
      document.getElementById('edit-panel')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }, 0);
  };

  const resetEditor = () => {
    setEditId(null); setEditVehicle(''); setEditPurpose(''); setEditBusiness(true);
    setEditDriver(''); setEditStartAddr(''); setEditEndAddr('');
    setEditStartOdo(null); setEditEndOdo(null); setEditDistance(null);
    setEditStartedAt(''); setEditEndedAt('');
  };

  const handleEditStartOdo = (val: number | null) => {
    setEditStartOdo(val);
    if (val != null && editEndOdo != null) {
      setEditDistance(round1(editEndOdo - val));
    } else if (val != null && editDistance != null) {
      setEditEndOdo(round1(val + editDistance));
    }
  };

  const handleEditEndOdo = (val: number | null) => {
    setEditEndOdo(val);
    if (val != null && editStartOdo != null) {
      setEditDistance(round1(val - editStartOdo));
    } else if (val != null && editDistance != null) {
      setEditStartOdo(round1(val - editDistance));
    }
  };

  const handleEditDistance = (val: number | null) => {
    setEditDistance(val);
    if (val != null && editStartOdo != null) {
      setEditEndOdo(round1(editStartOdo + val));
    } else if (val != null && editEndOdo != null) {
      setEditStartOdo(round1(editEndOdo - val));
    }
  };

  const saveEdit = async () => {
    if (!editId) return;
    if (!editVehicle.trim()) { alert('Regnr krävs.'); return; }
    if (!editStartedAt) { alert('Starttid krävs.'); return; }
    try {
      setEditSaving(true);
      const payload: any = {
        vehicle_reg: editVehicle.trim(),
        started_at: fromLocalInputToISOStringUTC(editStartedAt),
        ended_at: editEndedAt ? fromLocalInputToISOStringUTC(editEndedAt) : null,
        start_odometer_km: editStartOdo ?? null,
        end_odometer_km: editEndOdo ?? null,
        purpose: editPurpose || null,
        business: editBusiness,
        driver_name: editDriver || null,
        start_address: editStartAddr || null,
        end_address: editEndAddr || null,
        distance_km: editDistance ?? null,
      };
      let r: Response;
      try {
        r = await fetchAuth(`${API}/trips/${editId}`, { method: 'PUT', body: JSON.stringify(payload) });
      } catch { alert(`${INGEN_SERVER}. Det är osäkert om ändringen sparades. Ladda om sidan och kontrollera.`); return; }
      if (!r.ok) { alert(`Kunde inte spara resan: ${await felText(r)}`); return; }
      await loadTrips();
      resetEditor();
    } finally { setEditSaving(false); }
  };

  const deleteEdit = async () => {
    if (!editId) return;
    if (!confirm('Ta bort den här resan?')) return;
    try {
      setEditDeleting(true);
      let r: Response;
      try {
        r = await fetchAuth(`${API}/trips/${editId}`, { method: 'DELETE' });
      } catch { alert(`${INGEN_SERVER}. Det är osäkert om resan togs bort. Ladda om sidan och kontrollera.`); return; }
      if (!r.ok) { alert(`Kunde inte ta bort resan: ${await felText(r)}`); return; }
      await loadTrips();
      resetEditor();
    } finally { setEditDeleting(false); }
  };

  const csvUrl = `${API}/exports/journal.csv?year=${year}${vehicle ? `&vehicle=${encodeURIComponent(vehicle)}` : ''}`;
  const pdfUrl = `${API}/exports/journal.pdf?year=${year}${vehicle ? `&vehicle=${encodeURIComponent(vehicle)}` : ''}`;

  const kortFelRuta = kortFel &&
    <div className="alert-error" role="alert">{kortFel.text}</div>;

  return (
    <div>
      {/* Toolbar: filter + export */}
      <div className="toolbar">
        <div className="field">
          <span className="field-label">Regnr</span>
          <input
            type="text"
            value={vehicle}
            onChange={e => setVehicle(e.target.value)}
            placeholder="Alla fordon"
            style={{ width: 150 }}
          />
        </div>
        <div className="field">
          <span className="field-label">År</span>
          <select value={year} onChange={e => setYear(Number(e.target.value))} style={{ width: 100 }}>
            {years.map(y => <option key={y} value={y}>{y}</option>)}
          </select>
        </div>
        <div className="field" style={{ alignSelf: 'flex-end' }}>
          <div className="btn-group">
            <button className="btn btn-ghost btn-sm" onClick={() => window.open(csvUrl, '_blank')}>CSV</button>
            <button className="btn btn-ghost btn-sm" onClick={() => window.open(pdfUrl, '_blank')}>PDF</button>
          </div>
        </div>
      </div>

      {/* Template + form fields */}
      <div className="card section">
        <div className="card-header">Resuppgifter</div>
        <div className="form-grid">
          <div className="field">
            <span className="field-label">Mall</span>
            <select value={String(selectedTemplate)} onChange={e => onPickTemplate(e.target.value)}>
              <option value="">– Välj mall –</option>
              {templates.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
            </select>
          </div>
          <div className="field">
            <span className="field-label">Syfte</span>
            <input type="text" value={purpose} onChange={e => setPurpose(e.target.value)} />
          </div>
          <div className="field">
            <span className="field-label">Typ</span>
            <div className="field-row" style={{ minHeight: 44 }}>
              <input type="checkbox" checked={business} onChange={e => setBusiness(e.target.checked)} id="chk-business" />
              <label htmlFor="chk-business" style={{ fontSize: 15, cursor: 'pointer' }}>Tjänsteresa</label>
            </div>
          </div>
          <div className="field">
            <span className="field-label">Förare</span>
            <input type="text" value={driver} onChange={e => setDriver(e.target.value)} />
          </div>
          <div className="field">
            <span className="field-label">Startadress</span>
            <input type="text" value={startAddress} onChange={e => setStartAddress(e.target.value)} />
          </div>
          <div className="field">
            <span className="field-label">Slutadress</span>
            <input type="text" value={endAddress} onChange={e => setEndAddress(e.target.value)} />
          </div>
        </div>
      </div>

      {/* Active trip / Start trip */}
      {activeTrip ? (
        <div className="card card-warning section">
          <div className="card-header">
            <span className="badge badge-active">Pågående</span>
            {activeTrip.vehicle_reg} — start {fmtLocal(activeTrip.started_at)}
          </div>
          <div style={{ fontSize: 14, color: '#78350f', marginBottom: 12 }}>
            Förare: <strong>{activeTrip.driver_name || driver || '–'}</strong>
            {' · '}Start-odo: <strong>{activeTrip.start_odometer_km ?? '–'}</strong>
            {(activeTrip.start_odometer_km != null && endOdo != null) && <> · Km: <strong>{round1(endOdo - activeTrip.start_odometer_km)}</strong></>}
            {(activeTrip.start_address || startAddress) && <> · {activeTrip.start_address || startAddress}</>}
          </div>
          {kortFelRuta}
          <div className="form-grid" style={{ gridTemplateColumns: '1fr auto' }}>
            <div className="field">
              <span className="field-label">Slut mätarställning (km)</span>
              <DecimalInput ref={endOdoRef} disabled={starting || stopping} value={endOdo} onValueChange={setEndOdo} placeholder="t.ex. 12358,1" />
            </div>
            <div className="field" style={{ alignSelf: 'flex-end' }}>
              <button className="btn btn-danger" onClick={finishTrip} disabled={stopping}>
                {stopping ? 'Avslutar…' : 'Avsluta resa'}
              </button>
            </div>
          </div>
          <p className="text-xs text-light mt-8">Lämna tomt för att hämta från Home Assistant.</p>
        </div>
      ) : (
        <div className="card card-success section">
          <div className="card-header">Starta ny resa</div>
          {kortFelRuta}
          <div className="form-grid" style={{ gridTemplateColumns: '1fr auto' }}>
            <div className="field">
              <span className="field-label">Start mätarställning (km)</span>
              <DecimalInput ref={startOdoRef} disabled={starting || stopping} value={startOdo} onValueChange={setStartOdo} placeholder="t.ex. 12345,6" />
            </div>
            <div className="field" style={{ alignSelf: 'flex-end' }}>
              <button className="btn btn-success" onClick={startTrip} disabled={starting || !vehicle.trim()}>
                {starting ? 'Startar…' : 'Starta resa'}
              </button>
            </div>
          </div>
          <p className="text-xs text-light mt-8">Lämna tomt för att hämta från Home Assistant.</p>
        </div>
      )}

      {/* Edit panel */}
      <div className="section" id="edit-panel">
        <h2>Redigera resa</h2>
        {editId ? (
          <div className="card">
            <div className="form-grid">
              <div className="field">
                <span className="field-label">Regnr</span>
                <input type="text" value={editVehicle} onChange={e => setEditVehicle(e.target.value)} />
              </div>
              <div className="field">
                <span className="field-label">Syfte</span>
                <input type="text" value={editPurpose} onChange={e => setEditPurpose(e.target.value)} />
              </div>
              <div className="field">
                <span className="field-label">Typ</span>
                <div className="field-row" style={{ minHeight: 44 }}>
                  <input type="checkbox" checked={editBusiness} onChange={e => setEditBusiness(e.target.checked)} id="chk-edit-biz" />
                  <label htmlFor="chk-edit-biz" style={{ fontSize: 15, cursor: 'pointer' }}>Tjänsteresa</label>
                </div>
              </div>
              <div className="field">
                <span className="field-label">Förare</span>
                <input type="text" value={editDriver} onChange={e => setEditDriver(e.target.value)} />
              </div>
              <div className="field">
                <span className="field-label">Startadress</span>
                <input type="text" value={editStartAddr} onChange={e => setEditStartAddr(e.target.value)} />
              </div>
              <div className="field">
                <span className="field-label">Slutadress</span>
                <input type="text" value={editEndAddr} onChange={e => setEditEndAddr(e.target.value)} />
              </div>
              <div className="field">
                <span className="field-label">Start mätarställning</span>
                <DecimalInput value={editStartOdo} onValueChange={handleEditStartOdo} />
              </div>
              <div className="field">
                <span className="field-label">Slut mätarställning</span>
                <DecimalInput value={editEndOdo} onValueChange={handleEditEndOdo} />
              </div>
              <div className="field">
                <span className="field-label">Körsträcka (km)</span>
                <DecimalInput value={editDistance} onValueChange={handleEditDistance} placeholder="Beräknas automatiskt" />
              </div>
              <div className="field">
                <span className="field-label">Starttid</span>
                <input type="datetime-local" value={editStartedAt} onChange={e => setEditStartedAt(e.target.value)} />
              </div>
              <div className="field">
                <span className="field-label">Sluttid</span>
                <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                  <input type="datetime-local" value={editEndedAt} onChange={e => setEditEndedAt(e.target.value)} style={{ flex: 1, minWidth: 0 }} />
                  {/* iOS "Nollställ" återställer till ursprungsvärdet, inte tomt — därför egen knapp */}
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => setEditEndedAt('')} disabled={!editEndedAt}>
                    Rensa
                  </button>
                </div>
              </div>
            </div>
            <div className="btn-group mt-16">
              <button className="btn btn-primary" onClick={saveEdit} disabled={editSaving}>
                {editSaving ? 'Sparar…' : 'Spara ändringar'}
              </button>
              <button className="btn btn-ghost" onClick={resetEditor}>Avbryt</button>
              <button className="btn btn-danger" onClick={deleteEdit} disabled={editDeleting}>
                {editDeleting ? 'Tar bort…' : 'Ta bort'}
              </button>
            </div>
          </div>
        ) : (
          <p className="text-muted">Klicka &quot;Redigera&quot; på en resa nedan.</p>
        )}
      </div>

      {/* Trip list */}
      <div className="section">
        <h2>Resor {!loading && <span className="text-light text-sm">({trips.length})</span>}</h2>

        {loading ? (
          <p className="text-muted">Laddar…</p>
        ) : (
          <>
            {/* Desktop table */}
            <div className="trip-list-desktop">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Start</th>
                    <th>Slut</th>
                    <th>Regnr</th>
                    <th>Förare</th>
                    <th>Startadress</th>
                    <th>Slutadress</th>
                    <th>Start-odo</th>
                    <th>Slut-odo</th>
                    <th>Km</th>
                    <th>Syfte</th>
                    <th>Typ</th>
                    <th></th>
                  </tr>
                </thead>
                <tbody>
                  {trips.map(t => (
                    <tr key={t.id}>
                      <td>{fmtLocal(t.started_at)}</td>
                      <td>{t.ended_at ? fmtLocal(t.ended_at) : <span className="badge badge-active">Pågår</span>}</td>
                      <td><strong>{t.vehicle_reg}</strong></td>
                      <td>{t.driver_name || ''}</td>
                      <td>{t.start_address || ''}</td>
                      <td>{t.end_address || ''}</td>
                      <td>{t.start_odometer_km ?? '–'}</td>
                      <td>{t.ended_at ? (t.end_odometer_km ?? '–') : '–'}</td>
                      <td><strong>{t.ended_at ? (t.distance_km ?? '–') : '–'}</strong></td>
                      <td>{t.purpose || ''}</td>
                      <td><span className={`badge ${t.business ? 'badge-business' : 'badge-private'}`}>{t.business ? 'Tjänst' : 'Privat'}</span></td>
                      <td><button className="btn btn-ghost btn-sm" onClick={() => loadTripIntoEditor(t)}>Redigera</button></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>

            {/* Mobile cards */}
            <div className="trip-list-mobile">
              {trips.map(t => (
                <div key={t.id} className={`trip-card ${!t.ended_at ? 'trip-card-active' : ''}`}>
                  <div className="trip-card-row">
                    <span className="trip-card-date">
                      {fmtDate(t.started_at)} {fmtTime(t.started_at)}
                      {t.ended_at ? ` → ${fmtTime(t.ended_at)}` : ''}
                    </span>
                    <span className={`badge ${t.business ? 'badge-business' : 'badge-private'}`}>
                      {t.business ? 'Tjänst' : 'Privat'}
                    </span>
                  </div>
                  <div className="trip-card-row">
                    <span className="trip-card-km">
                      {t.ended_at
                        ? (t.distance_km != null ? `${t.distance_km} km` : '–')
                        : <span className="badge badge-active">Pågår</span>
                      }
                    </span>
                    <span className="trip-card-detail">{t.vehicle_reg}</span>
                  </div>
                  {t.purpose && <div className="trip-card-purpose">{t.purpose}</div>}
                  {(t.start_address || t.end_address) && (
                    <div className="trip-card-addresses">
                      {t.start_address || '?'} → {t.end_address || '?'}
                    </div>
                  )}
                  <div className="trip-card-row" style={{ marginTop: 8 }}>
                    <span className="text-xs text-light">
                      {t.start_odometer_km ?? '–'} → {t.ended_at ? (t.end_odometer_km ?? '–') : '–'}
                      {t.driver_name ? ` · ${t.driver_name}` : ''}
                    </span>
                    <button className="btn btn-ghost btn-sm" onClick={() => loadTripIntoEditor(t)}>Redigera</button>
                  </div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>

      <div className="status-bar">
        <code>{API}</code> — {status}
      </div>
    </div>
  );
}
