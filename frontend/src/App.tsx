import { useCallback, useEffect, useMemo, useState } from "react";
import { jsPDF } from "jspdf";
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

const API = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8002").replace(/\/$/, "");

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
  const [esp32Readings, setEsp32Readings] = useState<AnyRecord[]>([]);
  const [esp32Total, setEsp32Total] = useState(0);
  const [esp32Online, setEsp32Online] = useState(false);
  const [esp32Error, setEsp32Error] = useState("");
  const [liveRange, setLiveRange] = useState<"1m" | "5m" | "15m" | "1h" | "12h">("15m");
  const [clockNow, setClockNow] = useState(() => Date.now());
  const [devices, setDevices] = useState<AnyRecord[]>([]);
  const [carbon, setCarbon] = useState<AnyRecord>({});
  const [emissions, setEmissions] = useState<AnyRecord[]>([]);
  const [factors, setFactors] = useState<AnyRecord[]>([]);
  const [recommendations, setRecommendations] = useState<AnyRecord[]>([]);
  const [forecast, setForecast] = useState<AnyRecord | null>(null);
  const [anomalies, setAnomalies] = useState<AnyRecord[]>([]);
  const [models, setModels] = useState<AnyRecord[]>([]);
  const [simulatorModelInfo, setSimulatorModelInfo] = useState<AnyRecord | null>(null);
  const [simulatorLatest, setSimulatorLatest] = useState<AnyRecord | null>(null);
  const [simulatorMlLoading, setSimulatorMlLoading] = useState(false);
  const [simulatorMlError, setSimulatorMlError] = useState("");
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

  const loadReadings = useCallback(async () => {
    try {
      const summary = await request("/sensor-readings?limit=1");
      const total = Number(summary?.total ?? 0);
      const offset = Math.max(0, total - 100);

      const data = await request(
        `/sensor-readings?limit=100&offset=${offset}`
      );

      const latestItems = rows(data).sort((a, b) => {
        const timeDifference =
          new Date(b.recorded_at).getTime() -
          new Date(a.recorded_at).getTime();

        return timeDifference ||
          Number(b.reading_id ?? 0) - Number(a.reading_id ?? 0);
      });

      setReadings(latestItems);
    } catch (e: any) {
      setError(e.message || "Unable to refresh sensor readings.");
    }
  }, []);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    const jobs = await Promise.allSettled([
      request("/health"),
      request("/devices?limit=100"),
      request(`/carbon/daily-summary?start_date=${new Date(Date.now() - 6 * 24 * 60 * 60 * 1000).toISOString().slice(0, 10)}&end_date=${new Date().toISOString().slice(0, 10)}`),
      request("/carbon-emissions?limit=100&offset=0"),
      request("/carbon-factors?limit=100&offset=0"),
      request("/optimization-recommendations?limit=100&offset=0"),
      request("/predictions/power/latest"),
      request("/anomaly-results?limit=100&offset=0"),
      request("/model-runs?limit=100&offset=0")
    ]);
    const get = (i: number) => jobs[i].status === "fulfilled" ? jobs[i].value : null;
    setApiOnline(!!get(0));
    if (get(1)) setDevices(rows(get(1)));
    if (get(2)) setCarbon(get(2));
    if (get(3)) setEmissions(rows(get(3)));
    if (get(4)) setFactors(rows(get(4)));
    if (get(5)) setRecommendations(rows(get(5)));
    if (get(6)) setForecast(get(6));
    if (get(7)) setAnomalies(rows(get(7)));
    if (get(8)) setModels(rows(get(8)));
    if (!get(0)) setError("Cannot reach the backend. Check that FastAPI is running on port 8002.");
    setLoading(false);
  }, []);


  const loadSimulatorMl = useCallback(async () => {
    setSimulatorMlLoading(true);
    try {
      const [info, latest] = await Promise.all([
        request("/ml/simulator-appliances/model-info"),
        request("/ml/simulator-appliances/latest")
      ]);

      setSimulatorModelInfo(info);
      setSimulatorLatest(latest);
      setSimulatorMlError("");
    } catch (e: any) {
      setSimulatorMlError(
        e.message || "Unable to load simulator appliance predictions."
      );
    } finally {
      setSimulatorMlLoading(false);
    }
  }, []);

  const loadEsp32 = useCallback(async () => {
    try {
      const summary = await request("/sensor-readings?device_id=4&limit=1");
      const total = Number(summary?.total ?? 0);
      const offset = Math.max(0, total - 100);

      const data = await request(
        `/sensor-readings?device_id=4&limit=100&offset=${offset}`
      );

      const items = rows(data).sort(
        (a, b) => new Date(b.recorded_at).getTime() - new Date(a.recorded_at).getTime()
      );

      setEsp32Readings(items);
      setEsp32Total(total);
      setEsp32Online(true);
      setEsp32Error("");
    } catch (e: any) {
      setEsp32Online(false);
      setEsp32Error(e.message || "Unable to load virtual ESP32 telemetry.");
    }
  }, []);

  useEffect(() => {
    load();
    loadReadings();

    const interval = window.setInterval(loadReadings, 5000);
    return () => window.clearInterval(interval);
  }, [load, loadReadings]);

  useEffect(() => {
    loadEsp32();
    loadSimulatorMl();

    const interval = window.setInterval(() => {
      loadEsp32();
      loadSimulatorMl();
    }, 5000);

    return () => window.clearInterval(interval);
  }, [loadEsp32, loadSimulatorMl]);

  useEffect(() => {
    const clock = window.setInterval(() => setClockNow(Date.now()), 1000);
    return () => window.clearInterval(clock);
  }, []);

  const latestReading = readings[0] || {};
  const latestEsp32Reading = esp32Readings[0] || {};

  const liveRangeMs =
    liveRange === "1m" ? 60_000 :
    liveRange === "5m" ? 300_000 :
    liveRange === "15m" ? 900_000 :
    liveRange === "1h" ? 3_600_000 : 43_200_000;

  const livePowerData = useMemo(() => {
    const cutoff = clockNow - liveRangeMs;

    return esp32Readings
      .map(reading => ({
        timestamp: new Date(reading.recorded_at).getTime(),
        power: Number(reading.power_w),
      }))
      .filter(point =>
        Number.isFinite(point.timestamp) &&
        Number.isFinite(point.power) &&
        point.timestamp >= cutoff
      )
      .sort((a, b) => a.timestamp - b.timestamp);
  }, [esp32Readings, liveRangeMs, clockNow]);

  const liveLatest = livePowerData.length
    ? livePowerData[livePowerData.length - 1]
    : null;
  const latestMotorPower = latestEsp32Reading.original_record?.individual_load_power_w?.motor;

  const simulatorPrediction = simulatorLatest?.prediction?.predictions || {};
  const simulatorReadingId = simulatorLatest?.reading?.reading_id;

  const matchedSimulatorReading = esp32Readings.find(
    reading => Number(reading.reading_id) === Number(simulatorReadingId)
  );

  const measuredAppliancePower =
    matchedSimulatorReading?.original_record?.individual_load_power_w || {};

  const applianceComparisons = [
    { key: "fan", label: "Fan", predictionKey: "fan_power_w" },
    { key: "led", label: "LED", predictionKey: "led_power_w" },
    { key: "motor", label: "Motor", predictionKey: "motor_power_w" },
    { key: "heater", label: "Heater", predictionKey: "heater_power_w" }
  ];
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
    const doc = new jsPDF({ orientation: "portrait", unit: "mm", format: "a4" });
    const pageWidth = doc.internal.pageSize.getWidth();
    const pageHeight = doc.internal.pageSize.getHeight();
    const margin = 15;
    const contentWidth = pageWidth - margin * 2;
    const generatedAt = new Date();
    let y = 20;

    const safeText = (value: any): string => {
      if (value === null || value === undefined || value === "") return "—";
      if (typeof value === "object") {
        try { return JSON.stringify(value); } catch { return "[Data]"; }
      }
      return String(value);
    };

    const ensureSpace = (height: number) => {
      if (y + height > pageHeight - 18) {
        doc.addPage();
        y = 20;
      }
    };

    const addSection = (heading: string) => {
      ensureSpace(15);
      y += 5;
      doc.setFillColor(232, 243, 235);
      doc.roundedRect(margin, y - 5, contentWidth, 10, 2, 2, "F");
      doc.setTextColor(31, 91, 56);
      doc.setFont("helvetica", "bold");
      doc.setFontSize(11);
      doc.text(heading, margin + 3, y + 1.5);
      y += 12;
    };

    const addParagraph = (value: string) => {
      doc.setFont("helvetica", "normal");
      doc.setFontSize(9);
      doc.setTextColor(65, 75, 68);
      const lines = doc.splitTextToSize(value, contentWidth);
      ensureSpace(lines.length * 4.5 + 3);
      doc.text(lines, margin, y);
      y += lines.length * 4.5 + 3;
    };

    const addTable = (
      heading: string,
      data: any[],
      columns: [string, string][]
    ) => {
      addSection(heading);

      if (!Array.isArray(data) || data.length === 0) {
        addParagraph("No records are currently available for this section.");
        return;
      }

      const columnWidth = contentWidth / columns.length;
      const drawHeader = () => {
        doc.setFillColor(39, 91, 59);
        doc.rect(margin, y - 4, contentWidth, 9, "F");
        doc.setFont("helvetica", "bold");
        doc.setFontSize(7.5);
        doc.setTextColor(255, 255, 255);
        columns.forEach((column, index) => {
          doc.text(
            column[1],
            margin + index * columnWidth + 2,
            y + 1.5,
            { maxWidth: columnWidth - 4 }
          );
        });
        y += 8;
      };

      drawHeader();

      data.forEach((item, index) => {
        const values = columns.map(([key]) => {
          const value = item?.[key];
          return safeText(value);
        });

        const wrapped = values.map(value =>
          doc.splitTextToSize(value, columnWidth - 4)
        );
        const lineCount = Math.max(1, ...wrapped.map(lines => lines.length));
        const rowHeight = Math.max(8, lineCount * 3.5 + 4);

        if (y + rowHeight > pageHeight - 18) {
          doc.addPage();
          y = 20;
          drawHeader();
        }

        if (index % 2 === 0) {
          doc.setFillColor(247, 249, 247);
          doc.rect(margin, y - 4, contentWidth, rowHeight, "F");
        }

        doc.setFont("helvetica", "normal");
        doc.setFontSize(7);
        doc.setTextColor(45, 55, 48);

        wrapped.forEach((lines, columnIndex) => {
          doc.text(
            lines,
            margin + columnIndex * columnWidth + 2,
            y,
            { maxWidth: columnWidth - 4 }
          );
        });

        y += rowHeight;
      });

      y += 3;
    };

    const dailyRows = Array.isArray(carbon?.days)
      ? carbon.days
      : Array.isArray(carbon?.items)
        ? carbon.items
        : [];

    // Cover and report heading
    doc.setFillColor(28, 76, 48);
    doc.rect(0, 0, pageWidth, 43, "F");
    doc.setTextColor(255, 255, 255);
    doc.setFont("helvetica", "bold");
    doc.setFontSize(22);
    doc.text("ENERGYFLOW", margin, 19);
    doc.setFontSize(12);
    doc.setFont("helvetica", "normal");
    doc.text("Energy & Carbon Performance Report", margin, 29);
    doc.setFontSize(8);
    doc.text(
      `Generated: ${generatedAt.toLocaleString()}`,
      margin,
      37
    );

    y = 55;
    addSection("Executive Summary");

    const summaryItems = [
      ["Sensor reading records", readings.length],
      ["Live simulator records", esp32Readings.length],
      ["Registered devices", devices.length],
      ["Carbon emission records", emissions.length],
      ["Optimization recommendations", recommendations.length],
      ["Anomaly records", anomalies.length],
      ["Model runs", models.length],
      ["Simulator connection", esp32Online ? "Online" : "Offline"],
      ["Simulator records available", esp32Total]
    ];

    summaryItems.forEach(([label, value]) => {
      ensureSpace(7);
      doc.setFont("helvetica", "normal");
      doc.setFontSize(9);
      doc.setTextColor(70, 78, 72);
      doc.text(String(label), margin + 2, y);
      doc.setFont("helvetica", "bold");
      doc.setTextColor(35, 85, 53);
      doc.text(String(value), pageWidth - margin - 2, y, { align: "right" });
      y += 7;
    });

    addParagraph(
      "This report is a snapshot of the data currently loaded from the application. " +
      "Energy and carbon figures may include estimates and should not be treated as an independently audited result."
    );

    // Sensor and simulator telemetry
    addTable("Sensor Readings", readings, [
      ["reading_id", "Reading ID"],
      ["device_id", "Device"],
      ["power_w", "Power (W)"],
      ["energy_wh", "Energy (Wh)"],
      ["recorded_at", "Recorded At"]
    ]);

    addTable("Live Simulator Telemetry", esp32Readings, [
      ["reading_id", "Reading ID"],
      ["power_w", "Power (W)"],
      ["voltage_v", "Voltage (V)"],
      ["current_a", "Current (A)"],
      ["recorded_at", "Recorded At"]
    ]);

    addTable("Registered Devices", devices, [
      ["device_id", "Device ID"],
      ["device_name", "Device Name"],
      ["device_type", "Type"],
      ["data_source", "Data Source"],
      ["is_active", "Active"]
    ]);

    addTable("Daily Energy and Carbon Summary", dailyRows, [
      ["date", "Date"],
      ["reading_count", "Readings"],
      ["average_power_w", "Avg Power (W)"],
      ["estimated_energy_kwh", "Energy (kWh)"],
      ["estimated_emissions_kg_co2e", "Emissions (kg CO2e)"]
    ]);

    addTable("Carbon Emission Records", emissions, [
      ["emission_id", "Emission ID"],
      ["device_id", "Device"],
      ["energy_kwh", "Energy (kWh)"],
      ["emissions_kg_co2e", "Emissions (kg CO2e)"],
      ["calculated_at", "Calculated At"]
    ]);

    addTable("Carbon Factors", factors, [
      ["factor_id", "Factor ID"],
      ["region", "Region"],
      ["factor_kg_co2e_per_kwh", "Factor"],
      ["valid_from", "Valid From"],
      ["valid_to", "Valid To"]
    ]);

    addTable("Optimization Recommendations", recommendations, [
      ["recommendation_id", "ID"],
      ["title", "Recommendation"],
      ["status", "Status"],
      ["estimated_energy_savings_kwh", "Energy Savings"],
      ["estimated_carbon_savings_kg", "Carbon Savings"]
    ]);

    addTable("Anomaly Results", anomalies, [
      ["anomaly_id", "Anomaly ID"],
      ["severity", "Severity"],
      ["anomaly_type", "Type"],
      ["description", "Description"],
      ["detected_at", "Detected At"]
    ]);

    addTable("Machine Learning Model Runs", models, [
      ["model_run_id", "Run ID"],
      ["model_name", "Model"],
      ["model_type", "Type"],
      ["version", "Version"],
      ["status", "Status"]
    ]);

    if (forecast && typeof forecast === "object") {
      addTable("Latest Prediction / Forecast", [forecast], [
        ["prediction", "Prediction"],
        ["predicted_power_w", "Predicted Power (W)"],
        ["predicted_energy_wh", "Predicted Energy (Wh)"],
        ["predicted_at", "Predicted At"],
        ["model_name", "Model"]
      ]);
    }

    // Consistent footer and page numbering
    const totalPages = doc.getNumberOfPages();
    for (let page = 1; page <= totalPages; page++) {
      doc.setPage(page);
      doc.setDrawColor(215, 225, 217);
      doc.line(margin, pageHeight - 13, pageWidth - margin, pageHeight - 13);
      doc.setFont("helvetica", "normal");
      doc.setFontSize(7);
      doc.setTextColor(115, 125, 117);
      doc.text("EnergyFlow | Generated application data snapshot", margin, pageHeight - 8);
      doc.text(`Page ${page} of ${totalPages}`, pageWidth - margin, pageHeight - 8, {
        align: "right"
      });
    }

    const dateStamp = generatedAt.toISOString().slice(0, 10);
    doc.save(`EnergyFlow_Energy_Report_${dateStamp}.pdf`);
  }

  const heading: Record<Page, string> = {
    Dashboard: "Energy overview", Devices: "Device management", Energy: "Energy analytics",
    Carbon: "Carbon footprint", Optimization: "Energy optimization", Forecast: "Power forecast",
    Alerts: "Anomaly alerts", Reports: "Reports & exports", Settings: "System settings"
  };

  return <div className="app-shell">
    <div className="app-navigation">
      <div className="brand">
        <div className="brand-mark"><Zap size={22} fill="currentColor"/></div>
        <div><b>EnergyFlow</b><small>ENERGY INTELLIGENCE</small></div>
      </div>

      <nav className={`top-nav ${mobileOpen ? "mobile-open" : ""}`}>
        {nav.map(({ name, icon: Icon }) => (
          <button
            key={name}
            className={page === name ? "nav-item active" : "nav-item"}
            onClick={() => { setPage(name); setMobileOpen(false); }}
          >
            <Icon size={16}/>
            <span>{name}</span>
          </button>
        ))}
      </nav>

      <div className="nav-system-status">
        <span className={apiOnline ? "dot online" : "dot"}/>
        <span>{apiOnline ? "API Connected" : "API Offline"}</span>
      </div>
    </div>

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
          <div className="notice"><Cloud size={17}/><span>Historical public and synthetic readings remain available in Energy analytics. ESP32 telemetry is displayed separately below.</span></div>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Virtual ESP32 telemetry</h3>
                <p>EnergyFlow Virtual Controller · Device #4 · Synthetic MQTT stream · refresh every 5 seconds</p>
              </div>
              <span className={`status-pill ${esp32Online ? "good" : "bad"}`}>
                {esp32Online ? "API reachable" : "Unavailable"}
              </span>
            </div>

            {esp32Error && <div className="alert error">{esp32Error}</div>}

            {esp32Readings.length ? <>
              <div className="metric-grid">
                <Metric label="Voltage" value={number(latestEsp32Reading.voltage_v)} unit="V" icon={Gauge} hint="Latest ESP32 reading"/>
                <Metric label="Current" value={number(latestEsp32Reading.current_a)} unit="A" icon={Activity} hint="Latest ESP32 reading" tone="blue"/>
                <Metric label="Power" value={number(latestEsp32Reading.power_w, 4)} unit="W" icon={Zap} hint="Latest ESP32 reading" tone="orange"/>
                <Metric label="Energy" value={number(latestEsp32Reading.energy_wh, 5)} unit="Wh" icon={Bolt} hint="Latest ESP32 reading" tone="purple"/>
              </div>

              <div className="metric-grid">
                <Metric label="Temperature" value={number(latestEsp32Reading.temperature_c)} unit="°C" icon={Gauge} hint="Latest ESP32 reading"/>
                <Metric label="Pressure" value={number(latestEsp32Reading.pressure_hpa)} unit="hPa" icon={Activity} hint="Latest ESP32 reading" tone="blue"/>
                <Metric label="Light" value={number(latestEsp32Reading.light_lux)} unit="lux" icon={Bolt} hint="Latest ESP32 reading" tone="orange"/>
                <Metric label="Readings stored" value={esp32Total} unit="" icon={Database} hint="Virtual simulator records" tone="purple"/>
                <Metric label="Motor power" value={number(latestMotorPower)} unit="W" icon={Zap} hint={latestEsp32Reading.motor_state ? "Motor ON" : "Motor OFF"} tone="orange"/>
              </div>

              <div className="panel-heading">
                <div>
                  <h3>Device controls and environment</h3>
                  <p>Most recently recorded ESP32 values</p>
                </div>
                <span className="tag">VIRTUAL DEVICE #4</span>
              </div>

              <Table data={[latestEsp32Reading]} columns={[
                {key:"recorded_at",label:"Recorded",render:r=>r.recorded_at ? new Date(r.recorded_at).toLocaleString() : "—"},
                {key:"occupancy",label:"Occupancy",render:r=>r.occupancy == null ? "—" : r.occupancy ? "Occupied" : "Unoccupied"},
                {key:"fan_pwm_pct",label:"Fan",render:r=>r.fan_pwm_pct == null ? "—" : `${number(r.fan_pwm_pct)} %`},
                {key:"led_level_pct",label:"LED",render:r=>r.led_level_pct == null ? "—" : `${number(r.led_level_pct)} %`},
                {key:"motor_state",label:"Motor",render:r=>r.motor_state == null ? "—" : `${r.motor_state ? "ON" : "OFF"} (${number(r.original_record?.individual_load_power_w?.motor)} W)`}
              ]}/>
            </> : <Empty text={esp32Online ? "No virtual simulator readings have been recorded yet." : "Waiting for virtual simulator telemetry."}/>}
          </section>
          <div className="metric-grid">
            <Metric label="Average power" value={number(averagePower)} unit="W" icon={Zap} hint="From loaded sensor readings"/>
            <Metric label="Energy in loaded records" value={number(totalEnergy, 3)} unit="kWh" icon={Activity} hint="Sum of available energy_wh values" tone="blue"/>
            <Metric label="Recorded emissions" value={number(totalEmissions, 3)} unit="kg CO₂e" icon={Leaf} hint="From saved carbon calculations" tone="orange"/>
            <Metric label="Registered devices" value={devices.length} unit="" icon={Cpu} hint={`${devices.filter(d => d.is_active).length} currently marked active`} tone="purple"/>
          </div>
          <div className="section-grid">
            <section className="panel wide live-power-panel">
              <div className="panel-heading">
                <div>
                  <h3>Live power consumption</h3>
                  <p>Virtual device #4 · simulator telemetry · refreshed every 5 seconds</p>
                </div>
                <span className={`status-pill ${esp32Online ? "good" : "bad"}`}>
                  {esp32Online ? "LIVE" : "OFFLINE"}
                </span>
              </div>

              <div className="live-chart-toolbar">
                <div className="live-chart-reading">
                  <strong>{liveLatest ? `${number(liveLatest.power, 3)} W` : "—"}</strong>
                  <span>Latest measured power</span>
                </div>
                <div className="live-range-controls">
                  {(["1m", "5m", "15m", "1h", "12h"] as const).map(range => (
                    <button
                      key={range}
                      type="button"
                      className={`live-range-button ${liveRange === range ? "active" : ""}`}
                      onClick={() => setLiveRange(range)}
                    >
                      {range}
                    </button>
                  ))}
                </div>
              </div>

              <div className="live-chart-meta">
                <span>{new Date(clockNow).toLocaleDateString(undefined, {
                  weekday: "short", year: "numeric", month: "short", day: "numeric"
                })}</span>
                <span>Current time: {new Date(clockNow).toLocaleTimeString()}</span>
                <span>{livePowerData.length} actual readings in selected window</span>
              </div>

              {livePowerData.length ? (
                <div className="chart live-power-chart">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart key={liveRange} data={livePowerData} margin={{ top: 12, right: 18, left: 4, bottom: 4 }}>
                      <defs>
                        <linearGradient id="livePowerFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="0%" stopColor="#00d6a0" stopOpacity={0.28}/>
                          <stop offset="95%" stopColor="#00d6a0" stopOpacity={0.01}/>
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 5" vertical={false} stroke="#2a3d54"/>
                      <XAxis
                        dataKey="timestamp"
                        type="number"
                        scale="time"
                        domain={[clockNow - liveRangeMs, clockNow]} allowDataOverflow tickCount={6}
                        tickLine={false}
                        axisLine={false}
                        tick={{ fill: "#91a8bd", fontSize: 11 }}
                        minTickGap={40}
                        interval="preserveStartEnd"
                        tickFormatter={value => {
                          const date = new Date(Number(value));
                          if (liveRange === "1m" || liveRange === "5m") {
                            return date.toLocaleTimeString([], {
                              minute: "2-digit", second: "2-digit"
                            });
                          }
                          return date.toLocaleTimeString([], {
                            hour: "2-digit", minute: "2-digit"
                          });
                        }}
                      />
                      <YAxis
                        tickLine={false}
                        axisLine={false}
                        tick={{ fill: "#91a8bd", fontSize: 11 }}
                        tickFormatter={value => `${value} W`}
                      />
                      <Tooltip
                        labelFormatter={value => new Date(Number(value)).toLocaleString()}
                        formatter={value => [`${number(value, 3)} W`, "Measured power"]}
                        contentStyle={{
                          backgroundColor: "#101c2d",
                          border: "1px solid #2a3d54",
                          borderRadius: 10,
                          color: "#e8f0fa"
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="power"
                        name="Measured power"
                        stroke="#00d6a0"
                        strokeWidth={2.5}
                        fill="url(#livePowerFill)"
                        dot={false}
                        activeDot={{ r: 5, fill: "#00d6a0", stroke: "#e8f0fa", strokeWidth: 2 }}
                        isAnimationActive={false}
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              ) : (
                <Empty text={esp32Online
                  ? "No simulator readings are available in this time window. Try a wider range."
                  : "Waiting for live simulator telemetry."}/>
              )}
            </section>
            <section className="panel"><div className="panel-heading"><div><h3>System status</h3><p>Backend connectivity</p></div><span className={`status-pill ${apiOnline ? "good" : "bad"}`}>{apiOnline ? "Online" : "Offline"}</span></div><div className="status-list"><div><span><Database size={16}/> API service</span><b>{apiOnline ? "Connected" : "Unavailable"}</b></div><div><span><Cpu size={16}/> Devices</span><b>{devices.length}</b></div><div><span><Bell size={16}/> Anomaly records</span><b>{anomalies.length}</b></div><div><span><Factory size={16}/> Model runs</span><b>{models.length}</b></div></div><button className="text-button" onClick={load}>Refresh system data <ChevronRight size={15}/></button></section>
          </div>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Recent simulator readings</h3>
                <p>Latest virtual simulator telemetry · refreshes every 5 seconds</p>
              </div>
              <button className="text-button" onClick={() => setPage("Energy")}>
                View analytics <ChevronRight size={15}/>
              </button>
            </div>
            {esp32Readings.length > 0 ? (
              <Table
                data={esp32Readings.slice(0, 6)}
                columns={[
                  {
                    key: "recorded_at",
                    label: "Recorded",
                    render: r => r.recorded_at
                      ? new Date(r.recorded_at).toLocaleString()
                      : "—"
                  },
                  {
                    key: "device_id",
                    label: "Device",
                    render: r => r.device_id == null
                      ? "—"
                      : `Virtual #${r.device_id}`
                  },
                  {
                    key: "power_w",
                    label: "Power",
                    render: r => `${number(r.power_w)} W`
                  },
                  {
                    key: "energy_wh",
                    label: "Energy",
                    render: r => `${number(r.energy_wh)} Wh`
                  },
                  {
                    key: "temperature_c",
                    label: "Temperature",
                    render: r => r.temperature_c == null
                      ? "—"
                      : `${number(r.temperature_c)} °C`
                  }
                ]}
              />
            ) : (
              <Empty text={esp32Online
                ? "No simulator readings are available yet."
                : "Waiting for live simulator telemetry."}/>
            )}
          </section>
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
          <section className="panel"><div className="panel-heading"><div><h3>Daily energy summary</h3><p>Daily data from the carbon summary endpoint</p></div></div>{daily.length ? <div className="chart"><ResponsiveContainer width="100%" height="100%"><BarChart data={daily}><CartesianGrid strokeDasharray="3 3" vertical={false}/><XAxis dataKey="date" tickFormatter={dateLabel}/><YAxis/><Tooltip/><Bar dataKey="estimated_energy_kwh" name="Estimated energy (kWh)" fill="#20a879" radius={[5,5,0,0]}/></BarChart></ResponsiveContainer></div> : <Empty text="No daily summary returned for this date range."/>}</section>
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
              {result ? (
                <div className="optimization-result">
                  {(() => {
                    const recommendation = result.recommendation ?? {};
                    const analysis = result.analysis ?? {};
                    const savings = result.savings_scenario ?? {};
                    const factor = savings.carbon_factor ?? {};

                    return <>
                      <div className="optimization-result-banner">
                        <span className={`optimization-status ${recommendation.status === "proposed" ? "proposed" : ""}`}>
                          {recommendation.status ?? "Generated"}
                        </span>
                        <h4>{recommendation.title ?? "Optimization analysis"}</h4>
                        <p>{recommendation.description ?? "Scenario analysis completed."}</p>
                      </div>

                      <div className="optimization-metrics">
                        <div className="optimization-metric">
                          <span>Estimated energy saving</span>
                          <strong>{number(savings.estimated_energy_saving_kwh, 5)} <small>kWh</small></strong>
                        </div>
                        <div className="optimization-metric">
                          <span>Estimated cost saving</span>
                          <strong>₹{number(savings.estimated_cost_saving, 4)}</strong>
                        </div>
                        <div className="optimization-metric">
                          <span>Estimated CO₂ reduction</span>
                          <strong>{number(savings.estimated_emissions_reduction_kg, 5)} <small>kg</small></strong>
                        </div>
                      </div>

                      <div className="optimization-detail-grid">
                        <section className="optimization-detail">
                          <h4>Power analysis</h4>
                          <div><span>Input power</span><b>{number(analysis.power_w, 3)} W</b></div>
                          <div><span>Anomaly detected</span><b>{analysis.is_anomaly == null ? "—" : analysis.is_anomaly ? "Yes" : "No"}</b></div>
                          <div><span>Anomaly score</span><b>{number(analysis.anomaly_score, 5)}</b></div>
                          <div><span>High-power condition</span><b>{analysis.is_high_power == null ? "—" : analysis.is_high_power ? "Yes" : "No"}</b></div>
                          <div><span>Configured threshold</span><b>{analysis.high_power_threshold_w == null ? "—" : `${number(analysis.high_power_threshold_w, 2)} W`}</b></div>
                        </section>

                        <section className="optimization-detail">
                          <h4>Scenario assumptions</h4>
                          <div><span>Assumed reduction</span><b>{number(savings.assumed_reduction_pct, 2)}%</b></div>
                          <div><span>Duration</span><b>{number(savings.assumed_duration_minutes, 2)} min</b></div>
                          <div><span>Carbon-factor region</span><b>{factor.region ?? "—"}</b></div>
                          <div><span>Emission factor</span><b>{factor.factor_kg_co2e_per_kwh == null ? "—" : `${number(factor.factor_kg_co2e_per_kwh, 4)} kg/kWh`}</b></div>
                          <div><span>Reference year</span><b>{factor.reference_year ?? "—"}</b></div>
                        </section>
                      </div>

                      {savings.warning && (
                        <p className="optimization-warning">{savings.warning}</p>
                      )}
                      {factor.note && (
                        <p className="optimization-note">{factor.note}</p>
                      )}
                      <p className="optimization-disclaimer">
                        These are estimated savings based on the assumptions entered.
                        They are not measured or guaranteed energy reductions.
                      </p>
                    </>;
                  })()}
                </div>
              ) : <div className="empty tall"><Bolt size={26}/><span>Configure a scenario and generate a recommendation to see its estimated impact.</span></div>}
            </section>
          </div>
          <section className="panel"><div className="panel-heading"><div><h3>Saved recommendations</h3><p>Recommendations recorded in your database</p></div></div><Table data={[...recommendations].sort(
            (a, b) => Number(b.recommendation_id ?? 0) - Number(a.recommendation_id ?? 0)
          )} columns={[ {key:"recommendation_id",label:"ID"},{key:"title",label:"Recommendation"},{key:"recommendation_type",label:"Type"},{key:"estimated_energy_saving_kwh",label:"Energy saving",render:r=>r.estimated_energy_saving_kwh==null?"—":number(r.estimated_energy_saving_kwh,5)+" kWh"},{key:"estimated_cost_saving",label:"Cost saving",render:r=>r.estimated_cost_saving==null?"—":"₹"+number(r.estimated_cost_saving,3)},{key:"status",label:"Status"}]}/></section>
        </>}

        {page === "Forecast" && <>
          <div className="page-intro"><h2>Power prediction</h2><p>Review the latest prediction produced by your forecasting endpoint.</p></div>
          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Simulator appliance intelligence</h3>
                <p>Measured simulator power compared with multi-output ML predictions</p>
              </div>
              <span className={`status-pill ${matchedSimulatorReading ? "good" : "bad"}`}>
                {matchedSimulatorReading ? "Reading matched" : "Awaiting matching reading"}
              </span>
            </div>

            {simulatorMlError && <div className="notice"><AlertTriangle size={17}/><span>{simulatorMlError}</span></div>}

            <div className="forecast-meta">
              <span>Reading ID: {simulatorReadingId ?? "—"}</span>
              <span>Scenario: {simulatorLatest?.reading?.scenario ?? "—"}</span>
              <span>Recorded: {dateLabel(simulatorLatest?.reading?.recorded_at)}</span>
            </div>

            {!matchedSimulatorReading && simulatorLatest && (
              <div className="notice">
                <AlertTriangle size={17}/>
                <span>The prediction is available, but its matching measured reading is not in the currently loaded telemetry batch. Measured values and differences are withheld until a match is found.</span>
              </div>
            )}

            {simulatorMlLoading && !simulatorLatest && <Empty text="Loading simulator appliance predictions..."/>}

            <div className="metric-grid">
              {applianceComparisons.map(appliance => {
                const measured = measuredAppliancePower[appliance.key];
                const predicted = simulatorPrediction[appliance.predictionKey];
                const hasMeasured = matchedSimulatorReading && measured != null && Number.isFinite(Number(measured));
                const hasPredicted = predicted != null && Number.isFinite(Number(predicted));
                const difference = hasMeasured && hasPredicted
                  ? Number(predicted) - Number(measured)
                  : null;

                return (
                  <div className="metric-card" key={appliance.key}>
                    <div className="metric-top">
                      <span>{appliance.label}</span>
                      <span className="metric-icon green"><Zap size={18}/></span>
                    </div>
                    <div className="metric-value">
                      {hasMeasured ? number(measured, 3) : "—"}<small>W</small>
                    </div>
                    <div className="metric-hint">Measured power</div>
                    <div className="result-row">
                      <span>ML predicted</span>
                      <b>{hasPredicted ? number(predicted, 3) + " W" : "—"}</b>
                    </div>
                    <div className="result-row">
                      <span>Predicted − measured</span>
                      <b>{difference == null ? "—" : (difference > 0 ? "+" : "") + number(difference, 3) + " W"}</b>
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="notice">
              <AlertTriangle size={17}/>
              <span>Measured values come from the virtual simulator. Predicted values come from the trained ML model. The difference is a single-reading comparison, not a model-wide evaluation metric.</span>
            </div>
          </section>

          <section className="panel">
            <div className="panel-heading">
              <div>
                <h3>Simulator appliance model</h3>
                <p>Deployment model metadata</p>
              </div>
            </div>
            <div className="forecast-meta">
              <span>Algorithm: {simulatorModelInfo?.algorithm ?? "—"}</span>
              <span>Experiment: {simulatorModelInfo?.experiment ?? "—"}</span>
              <span>Training rows: {simulatorModelInfo?.training_rows ?? "—"}</span>
              <span>Model run: {simulatorModelInfo?.run_id ?? "—"}</span>
              <span>Created: {dateLabel(simulatorModelInfo?.created_at_utc)}</span>
              <span>Motor ON threshold: {simulatorModelInfo?.motor_on_threshold_w ?? "—"} W</span>
            </div>
            <p className="metric-hint">Targets: {Array.isArray(simulatorModelInfo?.target_columns) ? simulatorModelInfo.target_columns.join(", ") : "—"}</p>
          </section>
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
          <section className="panel report-banner"><div><div className="eyebrow">ENERGYFLOW DATA EXPORT</div><h2>Generate your report</h2><p>Generate a formatted PDF snapshot of sensor readings, simulator telemetry, devices, energy data, carbon records, recommendations, alerts and model runs.</p></div><button className="primary-button" onClick={downloadReport}><Download size={17}/> Download PDF report</button></section>
          <div className="metric-grid"><Metric label="Readings" value={readings.length} unit="" icon={Activity} hint="Loaded records"/><Metric label="Devices" value={devices.length} unit="" icon={Cpu} hint="Registered devices" tone="blue"/><Metric label="Emissions" value={emissions.length} unit="" icon={Leaf} hint="Saved calculations" tone="orange"/><Metric label="Recommendations" value={recommendations.length} unit="" icon={Sparkles} hint="Saved scenarios" tone="purple"/></div>
          <div className="notice"><Database size={17}/><span>The PDF contains a snapshot of currently loaded application data. Energy and carbon figures may include estimates and are not independently audited.</span></div>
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
