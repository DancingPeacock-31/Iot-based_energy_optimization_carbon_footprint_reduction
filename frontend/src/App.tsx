import { useCallback, useEffect, useMemo, useState } from "react";
import {
  Activity, AlertTriangle, BarChart3,
  Bell, Bolt, CheckCircle2, ChevronRight, Cloud, Cpu, Database,
  Download, Factory, Gauge, Leaf, LayoutDashboard, Menu, RefreshCw,
  Settings, ShieldCheck, SlidersHorizontal, Sparkles, TrendingDown,
  TrendingUp, X, Zap
} from "lucide-react";
import {
  Area, AreaChart, CartesianGrid, ResponsiveContainer, Tooltip,
  XAxis, YAxis, BarChart, Bar
} from "recharts";
import "./App.css";

const API = "http://127.0.0.1:8002";

type AnyRecord = Record<string, any>;
type Page =
  | "Dashboard" | "Devices" | "Energy" | "Carbon"
  | "Optimization" | "Forecast" | "Alerts" | "Reports" | "Settings";

const nav: { name: Page; icon: any }[] = [
  { name: "Dashboard", icon: LayoutDashboard },
  { name: "Devices", icon: Cpu },
  { name: "Energy", icon: Zap },
  { name: "Carbon", icon: Leaf },
  { name: "Optimization", icon: SlidersHorizontal },
  { name: "Forecast", icon: TrendingUp },
  { name: "Alerts", icon: Bell },
  { name: "Reports", icon: BarChart3 },
  { name: "Settings", icon: Settings }
];

async function request(path: string, options?: RequestInit) {
  const response = await fetch(`${API}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options?.headers || {})
    }
  });
  const body = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = body?.detail;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail || body));
  }
  return body;
}

function rows(data: any): AnyRecord[] {
  if (Array.isArray(data)) return data;
  if (!data || typeof data !== "object") return [];
  for (const key of ["items", "data", "results", "readings", "devices", "days", "records", "emissions", "recommendations", "anomalies", "model_runs"]) {
    if (Array.isArray(data[key])) return data[key];
  }
  return [];
}

function number(value: any, digits = 2) {
  const n = Number(value);
  return Number.isFinite(n) ? n.toLocaleString(undefined, { maximumFractionDigits: digits }) : "—";
}

function dateLabel(value: any) {
  if (!value) return "—";
  const d = new Date(value);
  return Number.isNaN(d.getTime()) ? String(value) : d.toLocaleDateString();
}

function Metric({ label, value, unit, icon: Icon, hint, tone = "green" }: any) {
  return <div className="metric-card">
    <div className="metric-top"><span>{label}</span><span className={`metric-icon ${tone}`}><Icon size={18}/></span></div>
    <div className="metric-value">{value}<small>{unit}</small></div>
    <div className="metric-hint">{hint}</div>
  </div>;
}

function Empty({ text }: { text: string }) {
  return <div className="empty"><Database size={22}/><span>{text}</span></div>;
}

function Table({ data, columns }: { data: AnyRecord[]; columns: { key: string; label: string; render?: (r: AnyRecord) => any }[] }) {
  if (!data.length) return <Empty text="No records available yet."/>;
  return <div className="table-wrap"><table><thead><tr>{columns.map(c => <th key={c.key}>{c.label}</th>)}</tr></thead>
    <tbody>{data.map((r, i) => <tr key={r.id || r.reading_id || r.device_id || r.emission_id || r.recommendation_id || i}>
      {columns.map(c => <td key={c.key}>{c.render ? c.render(r) : String(r[c.key] ?? "—")}</td>)}
    </tr>)}</tbody></table></div>;
}

export default function App() {
  const [page, setPage] = useState<Page>("Dashboard");
  const [mobileOpen, setMobileOpen] = useState(false);
  const [loading, setLoading] = useState(false);
  const [apiOnline, setApiOnline] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [readings, setReadings] = useState<AnyRecord[]>([]);
  const [devices, setDevices] = useState<AnyRecord[]>([]);
  const [carbon, setCarbon] = useState<AnyRecord>({});
  const [emissions, setEmissions] = useState<AnyRecord[]>([]);
  const [factors, setFactors] = useState<AnyRecord[]>([]);
  const [recommendations, setRecommendations] = useState<AnyRecord[]>([]);
  const [forecast, setForecast] = useState<AnyRecord | null>(null);
  const [anomalies, setAnomalies] = useState<AnyRecord[]>([]);
  const [models, setModels] = useState<AnyRecord[]>([]);
  const [power, setPower] = useState("250");
  const [duration, setDuration] = useState("10");
  const [reduction, setReduction] = useState("10");
  const [price, setPrice] = useState("8");
  const [anomalyPower, setAnomalyPower] = useState("250");
  const [result, setResult] = useState<AnyRecord | null>(null);
  const [anomalyResult, setAnomalyResult] = useState<AnyRecord | null>(null);
  const [deviceForm, setDeviceForm] = useState({
    device_name: "", device_type: "Smart meter", data_source: "iot",
    location_label: "", is_active: true
  });
  const [savingDevice, setSavingDevice] = useState(false);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    const jobs = await Promise.allSettled([
      request("/health"),
      request("/sensor-readings?limit=100"),
      request("/devices?limit=100"),
      request("/carbon/daily-summary?start_date=2016-04-01&end_date=2016-04-07"),
      request("/carbon-emissions?limit=100&offset=0"),
      request("/carbon-factors?limit=100&offset=0"),
      request("/optimization-recommendations?limit=100&offset=0"),
      request("/predictions/power/latest"),
      request("/anomaly-results?limit=100&offset=0"),
      request("/model-runs?limit=100&offset=0")
    ]);
    const get = (i: number) => jobs[i].status === "fulfilled" ? jobs[i].value : null;
    setApiOnline(!!get(0));
    if (get(1)) setReadings(rows(get(1)));
    if (get(2)) setDevices(rows(get(2)));
    if (get(3)) setCarbon(get(3));
    if (get(4)) setEmissions(rows(get(4)));
    if (get(5)) setFactors(rows(get(5)));
    if (get(6)) setRecommendations(rows(get(6)));
    if (get(7)) setForecast(get(7));
    if (get(8)) setAnomalies(rows(get(8)));
    if (get(9)) setModels(rows(get(9)));
    if (!get(0)) setError("Cannot reach the backend. Check that FastAPI is running on port 8002.");
    setLoading(false);
  }, []);

  useEffect(() => { load(); }, [load]);

  const latestReading = readings[0] || {};
  const totalEnergy = useMemo(() => readings.reduce((sum, r) => sum + Number(r.energy_wh || 0), 0) / 1000, [readings]);
  const averagePower = useMemo(() => {
    const values = readings.map(r => Number(r.power_w)).filter(Number.isFinite);
    return values.length ? values.reduce((a, b) => a + b, 0) / values.length : 0;
  }, [readings]);
  const totalEmissions = emissions.reduce((sum, r) => sum + Number(r.emissions_kg_co2e || 0), 0);
  const daily = rows(carbon);
  const chartData = [...readings].reverse().slice(-35).map(r => ({
    time: r.recorded_at ? new Date(r.recorded_at).toLocaleDateString(undefined, { month: "short", day: "numeric" }) : "—",
    power: Number(r.power_w || 0),
    energy: Number(r.energy_wh || 0)
  }));

  async function generateOptimization(e: React.FormEvent) {
    e.preventDefault(); setError(""); setNotice(""); setResult(null);
    try {
      const data = await request("/optimization/generate", {
        method: "POST",
        body: JSON.stringify({
          power_w: Number(power),
          duration_minutes: Number(duration),
          assumed_reduction_pct: Number(reduction),
          energy_price_per_kwh: Number(price)
        })
      });
      setResult(data);
      setNotice("Recommendation generated. Savings shown are estimates, not measured results.");
      load();
    } catch (e: any) { setError(e.message); }
  }

  async function runAnomaly(e: React.FormEvent) {
    e.preventDefault(); setError(""); setAnomalyResult(null);
    try {
      const data = await request("/ml/anomaly/predict", {
        method: "POST",
        body: JSON.stringify({ power_w: Number(anomalyPower) })
      });
      setAnomalyResult(data);
      load();
    } catch (e: any) { setError(e.message); }
  }

  async function createDevice(e: React.FormEvent) {
    e.preventDefault(); setSavingDevice(true); setError(""); setNotice("");
    try {
      await request("/devices", { method: "POST", body: JSON.stringify({
        ...deviceForm, location_label: deviceForm.location_label || null
      })});
      setDeviceForm({ device_name: "", device_type: "Smart meter", data_source: "iot", location_label: "", is_active: true });
      setNotice("Device created successfully.");
      await load();
    } catch (e: any) { setError(e.message); }
    finally { setSavingDevice(false); }
  }

  function downloadReport() {
    const payload = {
      generated_at: new Date().toISOString(),
      note: "Historical and estimated data. Not live telemetry.",
      readings, devices, carbon, emissions, recommendations, forecast, anomalies, models
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a"); a.href = url; a.download = "energyflow-report.json"; a.click();
    URL.revokeObjectURL(url);
  }

  const heading: Record<Page, string> = {
    Dashboard: "Energy overview", Devices: "Device management", Energy: "Energy analytics",
    Carbon: "Carbon footprint", Optimization: "Energy optimization", Forecast: "Power forecast",
    Alerts: "Anomaly alerts", Reports: "Reports & exports", Settings: "System settings"
  };

  return <div className="app-shell">
    <aside className={`sidebar ${mobileOpen ? "open" : ""}`}>
      <div className="brand"><div className="brand-mark"><Zap size={22} fill="currentColor"/></div><div><b>EnergyFlow</b><small>SMART ENERGY PLATFORM</small></div><button className="mobile-close" onClick={() => setMobileOpen(false)}><X/></button></div>
      <div className="workspace-label">WORKSPACE</div>
      <nav>{nav.map(({ name, icon: Icon }) => <button key={name} className={page === name ? "nav-item active" : "nav-item"} onClick={() => { setPage(name); setMobileOpen(false); }}><Icon size={18}/><span>{name}</span>{page === name && <ChevronRight size={15}/>}</button>)}</nav>
      <div className="sidebar-bottom"><div className="api-indicator"><span className={apiOnline ? "dot online" : "dot"}/><div><b>Backend API</b><small>{apiOnline ? "Connected · Port 8002" : "Connection unavailable"}</small></div></div><div className="sidebar-foot">Energy intelligence, made clearer.</div></div>
    </aside>

    <main className="main">
      <header className="topbar">
        <button className="menu-button" onClick={() => setMobileOpen(true)}><Menu/></button>
        <div><div className="breadcrumb">Workspace <span>/</span> {page}</div><h1>{heading[page]}</h1></div>
        <div className="top-actions"><span className="date-chip">{new Date().toLocaleDateString(undefined, { weekday: "short", month: "short", day: "numeric" })}</span><button className="icon-button" onClick={load} title="Refresh"><RefreshCw size={17} className={loading ? "spin" : ""}/></button><div className="avatar">EF</div></div>
      </header>

      {error && <div className="alert error"><AlertTriangle size={18}/><span>{error}</span><button onClick={() => setError("")}><X size={16}/></button></div>}
      {notice && <div className="alert success"><CheckCircle2 size={18}/><span>{notice}</span><button onClick={() => setNotice("")}><X size={16}/></button></div>}

      <div className="content">
        {page === "Dashboard" && <>
          <div className="welcome-row"><div><div className="eyebrow"><Sparkles size={14}/> YOUR ENERGY, IN FOCUS</div><h2>Make every watt count.</h2><p>Understand consumption, identify patterns and explore smarter energy decisions.</p></div><button className="primary-button" onClick={() => setPage("Optimization")}><Zap size={16}/> Optimize energy</button></div>
          <div className="notice"><Cloud size={17}/><span>Historical public dataset and stored records are shown here. This dashboard does not currently represent live ESP32 telemetry.</span></div>
          <div className="metric-grid">
            <Metric label="Average power" value={number(averagePower)} unit="W" icon={Zap} hint="From loaded sensor readings"/>
            <Metric label="Energy in loaded records" value={number(totalEnergy, 3)} unit="kWh" icon={Activity} hint="Sum of available energy_wh values" tone="blue"/>
            <Metric label="Recorded emissions" value={number(totalEmissions, 3)} unit="kg CO₂e" icon={Leaf} hint="From saved carbon calculations" tone="orange"/>
            <Metric label="Registered devices" value={devices.length} unit="" icon={Cpu} hint={`${devices.filter(d => d.is_active).length} currently marked active`} tone="purple"/>
          </div>
          <div className="section-grid">
            <section className="panel wide"><div className="panel-heading"><div><h3>Power consumption</h3><p>Recent loaded readings · watts</p></div><span className="tag">HISTORICAL DATA</span></div>
              {chartData.length ? <div className="chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><defs><linearGradient id="powerFill" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stopColor="#20a879" stopOpacity={0.22}/><stop offset="95%" stopColor="#20a879" stopOpacity={0}/></linearGradient></defs><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#edf0ee"/><XAxis dataKey="time" tickLine={false} axisLine={false} tick={{ fill: "#8a9690", fontSize: 11 }}/><YAxis tickLine={false} axisLine={false} tick={{ fill: "#8a9690", fontSize: 11 }}/><Tooltip/><Area type="monotone" dataKey="power" stroke="#20a879" strokeWidth={2.5} fill="url(#powerFill)"/></AreaChart></ResponsiveContainer></div> : <Empty text="No power readings available."/>}
            </section>
            <section className="panel"><div className="panel-heading"><div><h3>System status</h3><p>Backend connectivity</p></div><span className={`status-pill ${apiOnline ? "good" : "bad"}`}>{apiOnline ? "Online" : "Offline"}</span></div><div className="status-list"><div><span><Database size={16}/> API service</span><b>{apiOnline ? "Connected" : "Unavailable"}</b></div><div><span><Cpu size={16}/> Devices</span><b>{devices.length}</b></div><div><span><Bell size={16}/> Anomaly records</span><b>{anomalies.length}</b></div><div><span><Factory size={16}/> Model runs</span><b>{models.length}</b></div></div><button className="text-button" onClick={load}>Refresh system data <ChevronRight size={15}/></button></section>
          </div>
          <section className="panel"><div className="panel-heading"><div><h3>Recent sensor readings</h3><p>Latest records returned by the API</p></div><button className="text-button" onClick={() => setPage("Energy")}>View analytics <ChevronRight size={15}/></button></div><Table data={readings.slice(0, 6)} columns={[{key:"recorded_at",label:"Recorded",render:r=>dateLabel(r.recorded_at)},{key:"data_source",label:"Source"},{key:"power_w",label:"Power",render:r=>`${number(r.power_w)} W`},{key:"energy_wh",label:"Energy",render:r=>`${number(r.energy_wh)} Wh`},{key:"temperature_c",label:"Temperature",render:r=>r.temperature_c == null ? "—" : `${number(r.temperature_c)} °C`}]}/></section>
        </>}

        {page === "Devices" && <>
          <div className="page-intro"><h2>Connected assets</h2><p>Register devices and review their data-source classification.</p></div>
          <div className="section-grid">
            <section className="panel"><div className="panel-heading"><div><h3>Add a device</h3><p>Register a new device in the backend</p></div><Cpu size={19}/></div>
              <form className="form" onSubmit={createDevice}>
                <label>Device name<input required value={deviceForm.device_name} onChange={e=>setDeviceForm({...deviceForm,device_name:e.target.value})} placeholder="e.g. Living room meter"/></label>
                <label>Device type<input required value={deviceForm.device_type} onChange={e=>setDeviceForm({...deviceForm,device_type:e.target.value})} placeholder="Smart meter"/></label>
                <label>Data source<select value={deviceForm.data_source} onChange={e=>setDeviceForm({...deviceForm,data_source:e.target.value})}><option value="iot">IoT</option><option value="synthetic">Synthetic</option><option value="public">Public dataset</option></select></label>
                <label>Location label<input value={deviceForm.location_label} onChange={e=>setDeviceForm({...deviceForm,location_label:e.target.value})} placeholder="e.g. Office"/></label>
                <button className="primary-button" disabled={savingDevice}>{savingDevice ? "Saving…" : "Create device"}</button>
              </form>
            </section>
            <section className="panel"><div className="panel-heading"><div><h3>Device summary</h3><p>Current registered devices</p></div></div><div className="big-number">{devices.length}<small> registered devices</small></div><div className="status-list"><div><span>Active</span><b>{devices.filter(d=>d.is_active).length}</b></div><div><span>IoT source</span><b>{devices.filter(d=>d.data_source==="iot").length}</b></div><div><span>Public source</span><b>{devices.filter(d=>d.data_source==="public").length}</b></div><div><span>Synthetic source</span><b>{devices.filter(d=>d.data_source==="synthetic").length}</b></div></div></section>
          </div>
          <section className="panel"><div className="panel-heading"><div><h3>Device registry</h3><p>Devices stored in your database</p></div></div><Table data={devices} columns={[{key:"device_id",label:"ID"},{key:"device_name",label:"Device"},{key:"device_type",label:"Type"},{key:"data_source",label:"Source"},{key:"location_label",label:"Location"},{key:"is_active",label:"Status",render:r=><span className={`status-pill ${r.is_active?"good":"bad"}`}>{r.is_active?"Active":"Inactive"}</span>}]}/></section>
        </>}

        {page === "Energy" && <>
          <div className="page-intro"><h2>Consumption patterns</h2><p>Explore power and energy values from the sensor readings currently stored in the backend.</p></div>
          <div className="metric-grid"><Metric label="Average power" value={number(averagePower)} unit="W" icon={Zap} hint="Loaded sample average"/><Metric label="Total energy" value={number(totalEnergy,3)} unit="kWh" icon={Activity} hint="Sum of energy_wh values" tone="blue"/><Metric label="Readings loaded" value={readings.length} unit="" icon={Database} hint="Current API result set" tone="purple"/><Metric label="Latest power" value={number(latestReading.power_w)} unit="W" icon={Gauge} hint={dateLabel(latestReading.recorded_at)} tone="orange"/></div>
          <section className="panel"><div className="panel-heading"><div><h3>Power trend</h3><p>Recent sensor readings · W</p></div></div><div className="chart large-chart"><ResponsiveContainer width="100%" height="100%"><AreaChart data={chartData}><CartesianGrid strokeDasharray="3 3" vertical={false} stroke="#edf0ee"/><XAxis dataKey="time" tickLine={false} axisLine={false}/><YAxis tickLine={false} axisLine={false}/><Tooltip/><Area type="monotone" dataKey="power" stroke="#20a879" fill="#20a879" fillOpacity={0.1}/></AreaChart></ResponsiveContainer></div></section>
          <section className="panel"><div className="panel-heading"><div><h3>Sensor data</h3><p>Readings returned from the API</p></div></div><Table data={readings.slice(0,30)} columns={[{key:"reading_id",label:"ID"},{key:"recorded_at",label:"Recorded",render:r=>dateLabel(r.recorded_at)},{key:"data_source",label:"Source"},{key:"voltage_v",label:"Voltage",render:r=>number(r.voltage_v)+" V"},{key:"current_a",label:"Current",render:r=>number(r.current_a)+" A"},{key:"power_w",label:"Power",render:r=>number(r.power_w)+" W"},{key:"energy_wh",label:"Energy",render:r=>number(r.energy_wh)+" Wh"}]}/></section>
        </>}

        {page === "Carbon" && <>
          <div className="page-intro"><h2>Measure your footprint</h2><p>Review recorded carbon calculations and the daily summary returned by your backend.</p></div>
          <div className="metric-grid"><Metric label="Recorded emissions" value={number(totalEmissions,3)} unit="kg CO₂e" icon={Leaf} hint="Sum of saved emission records"/><Metric label="Emission records" value={emissions.length} unit="" icon={Database} hint="Stored carbon calculations" tone="blue"/><Metric label="Available factors" value={factors.length} unit="" icon={Factory} hint="Carbon-factor records" tone="purple"/><Metric label="Daily summary" value={daily.length} unit="days" icon={BarChart3} hint="Returned summary points" tone="orange"/></div>
          {carbon.note && <div className="notice"><Leaf size={17}/><span>{carbon.note}</span></div>}
          <section className="panel"><div className="panel-heading"><div><h3>Daily energy summary</h3><p>Daily data from the carbon summary endpoint</p></div></div>{daily.length ? <div className="chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={daily}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="date" tickFormatter={dateLabel}/><YAxis/><Tooltip/><Bar dataKey="energy_kwh" fill="#20a879" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div> : <Empty text="No daily summary returned for this date range."/>}</section>
          <section className="panel"><div className="panel-heading"><div><h3>Carbon emission records</h3><p>Calculated emissions saved in the database</p></div></div><Table data={emissions} columns={[{key:"emission_id",label:"ID"},{key:"calculated_at",label:"Calculated",render:r=>dateLabel(r.calculated_at)},{key:"energy_kwh",label:"Energy",render:r=>number(r.energy_kwh,4)+" kWh"},{key:"factor_kg_co2e_per_kwh",label:"Factor",render:r=>number(r.factor_kg_co2e_per_kwh,3)},{key:"emissions_kg_co2e",label:"Emissions",render:r=>number(r.emissions_kg_co2e,4)+" kg"},{key:"calculation_method",label:"Method"}]}/></section>
          <section className="panel"><div className="panel-heading"><div><h3>Carbon factors</h3><p>Sources and reference years configured in the backend</p></div></div><Table data={factors} columns={[{key:"region",label:"Region"},{key:"factor_kg_co2e_per_kwh",label:"kg CO₂e / kWh"},{key:"source_name",label:"Source"},{key:"reference_year",label:"Reference year"},{key:"valid_from",label:"Valid from"}]}/></section>
          <div className="footnote">Carbon estimates depend on the factor and calculation method stored with each record. Historical factors should not be interpreted as current grid intensity.</div>
        </>}

        {page === "Optimization" && <>
          <div className="page-intro"><h2>Explore energy-saving scenarios</h2><p>Generate a recommendation using an assumed reduction. Results are estimates, not proof of realized savings.</p></div>
          <div className="section-grid">
            <section className="panel"><div className="panel-heading"><div><h3>Optimization scenario</h3><p>Adjust the assumptions below</p></div><Sparkles size={19}/></div>
              <form className="form" onSubmit={generateOptimization}>
                <label>Power consumption (W)<input type="number" min="0" max="100000" step="any" value={power} onChange={e=>setPower(e.target.value)} required/></label>
                <label>Duration (minutes)<input type="number" min="0.01" max="1440" step="any" value={duration} onChange={e=>setDuration(e.target.value)} required/></label>
                <label>Assumed reduction (%)<input type="number" min="0.01" max="100" step="any" value={reduction} onChange={e=>setReduction(e.target.value)} required/></label>
                <label>Energy price (₹ / kWh)<input type="number" min="0" step="any" value={price} onChange={e=>setPrice(e.target.value)} required/></label>
                <button className="primary-button"><Sparkles size={16}/> Generate recommendation</button>
              </form>
            </section>
            <section className="panel result-panel"><div className="panel-heading"><div><h3>Scenario result</h3><p>Estimated potential impact</p></div><TrendingDown size={20}/></div>
              {result ? <div className="result-content">{Object.entries(result).map(([k,v])=><div className="result-row" key={k}><span>{k.replaceAll("_"," ")}</span><b>{typeof v==="object"?JSON.stringify(v):String(v)}</b></div>)}</div> : <div className="empty tall"><Bolt size={26}/><span>Configure a scenario and generate a recommendation to see its estimated impact.</span></div>}
            </section>
          </div>
          <section className="panel"><div className="panel-heading"><div><h3>Saved recommendations</h3><p>Recommendations recorded in your database</p></div></div><Table data={recommendations} columns={[{key:"recommendation_id",label:"ID"},{key:"title",label:"Recommendation"},{key:"recommendation_type",label:"Type"},{key:"estimated_energy_saving_kwh",label:"Energy saving",render:r=>r.estimated_energy_saving_kwh==null?"—":number(r.estimated_energy_saving_kwh,5)+" kWh"},{key:"estimated_cost_saving",label:"Cost saving",render:r=>r.estimated_cost_saving==null?"—":"₹"+number(r.estimated_cost_saving,3)},{key:"status",label:"Status"}]}/></section>
        </>}

        {page === "Forecast" && <>
          <div className="page-intro"><h2>Power prediction</h2><p>Review the latest prediction produced by your forecasting endpoint.</p></div>
          <section className="panel forecast-card"><div className="forecast-icon"><TrendingUp size={24}/></div><div className="eyebrow">LATEST MODEL OUTPUT</div><div className="forecast-number">{number(forecast?.predicted_power_w)} <small>W</small></div><p>Predicted power consumption</p><div className="forecast-meta"><span>Timestamp: {dateLabel(forecast?.forecast_timestamp)}</span><span>Horizon: {forecast?.forecast_horizon_minutes ?? "—"} minutes</span><span>Model: {forecast?.model_name ?? "—"}</span></div></section>
          <div className="notice"><AlertTriangle size={17}/><span>This endpoint returns a prediction associated with the backend's latest available record. It is not necessarily a live or future ESP32 forecast.</span></div>
          <section className="panel"><div className="panel-heading"><div><h3>Model runs</h3><p>Saved model metadata and evaluation metrics</p></div></div><Table data={models} columns={[{key:"model_run_id",label:"Run ID"},{key:"model_name",label:"Model"},{key:"model_type",label:"Type"},{key:"model_version",label:"Version"},{key:"target_variable",label:"Target"},{key:"created_at",label:"Created",render:r=>dateLabel(r.created_at)},{key:"metrics",label:"Metrics",render:r=>r.metrics?JSON.stringify(r.metrics):"—"}]}/></section>
        </>}

        {page === "Alerts" && <>
          <div className="page-intro"><h2>Monitor unusual power patterns</h2><p>Run a model check or review previously stored anomaly results.</p></div>
          <section className="panel"><div className="panel-heading"><div><h3>Run anomaly detection</h3><p>Submit a power value in watts</p></div><ShieldCheck size={20}/></div><form className="inline-form" onSubmit={runAnomaly}><label>Power (W)<input type="number" min="0" max="100000" step="any" value={anomalyPower} onChange={e=>setAnomalyPower(e.target.value)} required/></label><button className="primary-button">Analyze reading</button></form>
            {anomalyResult && <div className={`anomaly-result ${anomalyResult.is_anomaly?"warning":"normal"}`}><div>{anomalyResult.is_anomaly?<AlertTriangle/>:<CheckCircle2/>}<b>{anomalyResult.status || (anomalyResult.is_anomaly?"Anomaly detected":"Normal pattern")}</b></div><p>{anomalyResult.explanation || "Model response received."}</p><small>Score: {number(anomalyResult.anomaly_score,5)} · This score is not a probability.</small></div>}
          </section>
          <section className="panel"><div className="panel-heading"><div><h3>Recorded anomaly results</h3><p>Previously saved model detections</p></div><span className="tag">{anomalies.length} RECORDS</span></div><Table data={anomalies} columns={[{key:"anomaly_id",label:"ID"},{key:"detected_at",label:"Detected",render:r=>dateLabel(r.detected_at)},{key:"reading_id",label:"Reading ID"},{key:"is_anomaly",label:"Classification",render:r=><span className={`status-pill ${r.is_anomaly?"bad":"good"}`}>{r.is_anomaly?"Anomaly":"Normal"}</span>},{key:"severity",label:"Severity"},{key:"anomaly_score",label:"Score",render:r=>number(r.anomaly_score,5)},{key:"explanation",label:"Explanation"}]}/></section>
        </>}

        {page === "Reports" && <>
          <div className="page-intro"><h2>Your energy data, in one place</h2><p>Export a snapshot of the data currently returned by the backend.</p></div>
          <section className="panel report-banner"><div><div className="eyebrow">ENERGYFLOW DATA EXPORT</div><h2>Generate your report</h2><p>Download a JSON snapshot of readings, devices, carbon records, recommendations, predictions, alerts and model runs.</p></div><button className="primary-button" onClick={downloadReport}><Download size={17}/> Download report</button></section>
          <div className="metric-grid"><Metric label="Readings" value={readings.length} unit="" icon={Activity} hint="Loaded records"/><Metric label="Devices" value={devices.length} unit="" icon={Cpu} hint="Registered devices" tone="blue"/><Metric label="Emissions" value={emissions.length} unit="" icon={Leaf} hint="Saved calculations" tone="orange"/><Metric label="Recommendations" value={recommendations.length} unit="" icon={Sparkles} hint="Saved scenarios" tone="purple"/></div>
          <div className="notice"><Database size={17}/><span>The report is a raw JSON data export, not an independently audited carbon or energy report.</span></div>
        </>}

        {page === "Settings" && <>
          <div className="page-intro"><h2>Platform configuration</h2><p>Review connection information and carbon-factor configuration.</p></div>
          <section className="panel"><div className="panel-heading"><div><h3>Backend connection</h3><p>FastAPI service configuration</p></div><Activity size={20}/></div><div className="settings-row"><div><b>API base URL</b><small>{API}</small></div><span className={`status-pill ${apiOnline?"good":"bad"}`}>{apiOnline?"Connected":"Offline"}</span></div><div className="settings-row"><div><b>Health endpoint</b><small>{API}/health</small></div><button className="secondary-button" onClick={load}>Check connection</button></div><div className="settings-row"><div><b>OpenAPI documentation</b><small>{API}/docs</small></div><a className="secondary-button" href={`${API}/docs`} target="_blank" rel="noreferrer">Open API docs</a></div></section>
          <section className="panel"><div className="panel-heading"><div><h3>Carbon factors</h3><p>Configured emission factors from the backend</p></div></div><Table data={factors} columns={[{key:"region",label:"Region"},{key:"factor_kg_co2e_per_kwh",label:"Factor kg CO₂e/kWh"},{key:"source_name",label:"Source"},{key:"reference_year",label:"Reference year"},{key:"valid_from",label:"Valid from"},{key:"valid_to",label:"Valid to"}]}/></section>
          <div className="notice"><ShieldCheck size={17}/><span>This frontend reads and creates records through the existing API. It does not change backend configuration or device firmware.</span></div>
        </>}
      </div>
      <footer className="footer"><span>© {new Date().getFullYear()} EnergyFlow</span><span>Energy intelligence · Carbon awareness</span></footer>
    </main>
  </div>;
}
