import { useEffect, useMemo, useState } from "react";
import {
  Activity,
  AlertTriangle,
  Calendar,
  Check,
  CheckCircle2,
  Code2,
  Copy,
  Database,
  ExternalLink,
  FlaskConical,
  Layers,
  Lock,
  LogOut,
  MapPin,
  Minus,
  Plus,
  PlusCircle,
  RefreshCw,
  Search,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Ticket,
  Users,
  X,
  Zap,
} from "lucide-react";

const API_BASE = "/api/v1";

const TIER_CONFIG = {
  standard: { label: "General", badge: "1.0x", factor: 1.0, desc: "Acceso estándar" },
  vip: { label: "VIP", badge: "+50%", factor: 1.5, desc: "Zona preferencial" },
  student: { label: "Estudiante", badge: "-25%", factor: 0.75, desc: "Tarifa académica" },
};

const CATEGORY_GRADIENTS = {
  Conferencia: "from-indigo-600/30 via-blue-600/20 to-slate-900",
  Concierto: "from-fuchsia-600/30 via-purple-600/20 to-slate-900",
  Especial: "from-amber-600/30 via-orange-600/20 to-slate-900",
};

const SOLID_MAP = [
  { letter: "S", title: "Single Responsibility", file: "core/exceptions.py, services/*, repositories/*" },
  { letter: "O", title: "Open / Closed", file: "domain/strategies.py (PricingStrategy)" },
  { letter: "L", title: "Liskov Substitution", file: "domain/strategies.py (PaymentGateway)" },
  { letter: "I", title: "Interface Segregation", file: "domain/interfaces.py (Reader vs Writer)" },
  { letter: "D", title: "Dependency Inversion", file: "services/purchase_service.py + dependencies.py" },
];

function TicketQrCode({ value }) {
  const size = 9;
  const cells = [];
  let hash = 2166136261;
  for (let i = 0; i < value.length; i++) {
    hash ^= value.charCodeAt(i);
    hash = Math.imul(hash, 16777619);
  }
  for (let r = 0; r < size; r++) {
    for (let c = 0; c < size; c++) {
      const isCorner =
        (r < 3 && c < 3) || (r < 3 && c >= size - 3) || (r >= size - 3 && c < 3);
      const bit = ((hash >> ((r * size + c) % 31)) & 1) === 1;
      if (isCorner || bit) {
        cells.push(<rect key={`${r}-${c}`} x={c * 4} y={r * 4} width="3.4" height="3.4" rx="0.6" />);
      }
    }
  }
  return (
    <svg
      viewBox={`0 0 ${size * 4} ${size * 4}`}
      className="w-16 h-16 p-1.5 bg-white text-slate-950 rounded-xl shrink-0"
      fill="currentColor"
      aria-label={`QR ${value}`}
    >
      {cells}
    </svg>
  );
}

export default function App() {
  const [token, setToken] = useState(() => localStorage.getItem("tv_token") || "");
  const [user, setUser] = useState(() => {
    const raw = localStorage.getItem("tv_user");
    return raw ? JSON.parse(raw) : null;
  });
  const [activeTab, setActiveTab] = useState("events");

  // Auth form
  const [authMode, setAuthMode] = useState("login");
  const [username, setUsername] = useState("admin");
  const [password, setPassword] = useState("admin123");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [authError, setAuthError] = useState("");

  // Data & Filters
  const [events, setEvents] = useState([]);
  const [orders, setOrders] = useState([]);
  const [logs, setLogs] = useState([]);
  const [selectedTiers, setSelectedTiers] = useState({});
  const [selectedQty, setSelectedQty] = useState({});
  const [categoryFilter, setCategoryFilter] = useState("Todas");
  const [searchQuery, setSearchQuery] = useState("");
  const [feedback, setFeedback] = useState(null);
  const [copiedId, setCopiedId] = useState("");

  // Demo lab
  const [demoResult, setDemoResult] = useState(null);
  const [liveMetrics, setLiveMetrics] = useState(null);
  const [logFilter, setLogFilter] = useState("ALL");
  const [loading, setLoading] = useState(false);

  // Create Event Modal
  const [showCreateModal, setShowCreateModal] = useState(false);
  const [newEvent, setNewEvent] = useState({
    title: "",
    venue: "",
    event_date: "2027-01-15 19:00",
    category: "Conferencia",
    base_price: 30,
    total_stock: 10,
  });

  const fetchEvents = async () => {
    try {
      const res = await fetch(`${API_BASE}/events`);
      if (res.ok) {
        const data = await res.json();
        setEvents(data);
      }
    } catch {
      /* ignore */
    }
  };

  const fetchOrders = async (currentToken = token) => {
    if (!currentToken) return;
    try {
      const res = await fetch(`${API_BASE}/orders/my`, {
        headers: { Authorization: `Bearer ${currentToken}` },
      });
      if (res.ok) {
        setOrders(await res.json());
      } else if (res.status === 401) {
        handleLogout();
      }
    } catch {
      /* ignore */
    }
  };

  const fetchLogs = async () => {
    try {
      const res = await fetch(`${API_BASE}/demo/logs`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        const data = await res.json();
        setLogs(data.logs || []);
      }
    } catch {
      /* ignore */
    }
  };

  const fetchMetrics = async () => {
    try {
      const res = await fetch(`${API_BASE}/demo/metrics`, {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (res.ok) {
        setLiveMetrics(await res.json());
      }
    } catch {
      /* ignore */
    }
  };

  useEffect(() => {
    fetchEvents();
  }, []);

  useEffect(() => {
    if (token) {
      fetchOrders(token);
      fetchLogs();
      fetchMetrics();
    }
  }, [token]);

  const copyText = (text) => {
    if (!text) return;
    navigator.clipboard?.writeText(text);
    setCopiedId(text);
    setTimeout(() => setCopiedId(""), 1800);
  };

  const handleAuthSubmit = async (e) => {
    e.preventDefault();
    setAuthError("");
    setLoading(true);
    try {
      if (authMode === "register") {
        const regRes = await fetch(`${API_BASE}/auth/register`, {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ username, email, full_name: fullName, password }),
        });
        const regData = await regRes.json();
        if (!regRes.ok) {
          setAuthError(regData.message || "Error al registrar usuario");
          return;
        }
      }

      const loginRes = await fetch(`${API_BASE}/auth/login`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const loginData = await loginRes.json();
      if (!loginRes.ok) {
        setAuthError(loginData.message || "Credenciales inválidas");
        return;
      }

      localStorage.setItem("tv_token", loginData.access_token);
      localStorage.setItem("tv_user", JSON.stringify(loginData.user));
      setToken(loginData.access_token);
      setUser(loginData.user);
      setFeedback({ type: "success", text: `Sesión JWT iniciada como ${loginData.user.full_name}` });
    } catch {
      setAuthError("No se pudo conectar con el servidor");
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem("tv_token");
    localStorage.removeItem("tv_user");
    setToken("");
    setUser(null);
    setOrders([]);
    setLogs([]);
    setLiveMetrics(null);
    setDemoResult(null);
  };

  const handlePurchase = async (eventId) => {
    if (!token) {
      setFeedback({ type: "error", text: "Debes iniciar sesión para comprar entradas." });
      return;
    }
    setLoading(true);
    const tier = selectedTiers[eventId] || "standard";
    const quantity = Number(selectedQty[eventId] || 1);
    try {
      const res = await fetch(`${API_BASE}/orders`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ event_id: eventId, quantity, tier }),
      });
      const data = await res.json();
      if (res.ok) {
        setFeedback({
          type: "success",
          text: `Compra #${data.id} confirmada ($${data.total_amount.toFixed(2)}) • Ref: ${data.payment_reference}`,
          traceId: data.trace_id,
        });
        await fetchEvents();
        await fetchOrders();
      } else {
        setFeedback({
          type: "error",
          text: `[${data.error_code}] ${data.message}`,
          traceId: data.trace_id,
        });
      }
      await fetchLogs();
      await fetchMetrics();
    } finally {
      setLoading(false);
    }
  };

  const handleCreateEvent = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/events`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          ...newEvent,
          base_price: Number(newEvent.base_price),
          total_stock: Number(newEvent.total_stock),
        }),
      });
      const data = await res.json();
      if (res.ok) {
        setShowCreateModal(false);
        setNewEvent({
          title: "",
          venue: "",
          event_date: "2027-01-15 19:00",
          category: "Conferencia",
          base_price: 30,
          total_stock: 10,
        });
        setFeedback({
          type: "success",
          text: `Evento "${data.title}" creado con ${data.total_stock} entradas disponibles.`,
        });
        await fetchEvents();
        await fetchLogs();
      } else {
        setFeedback({ type: "error", text: data.message || "Error al crear evento" });
      }
    } finally {
      setLoading(false);
    }
  };

  // Demo Lab Actions
  const callDemo = async (title, fn) => {
    setLoading(true);
    try {
      const { status, payload } = await fn();
      setDemoResult({ title, status, payload });
      await Promise.all([fetchOrders(), fetchLogs(), fetchMetrics()]);
    } catch {
      setDemoResult({ title, status: null, payload: { message: "No se pudo consultar la API." } });
    } finally {
      setLoading(false);
    }
  };

  const runPurchaseDemo = (scenario, title) =>
    callDemo(title, async () => {
      const res = await fetch(`${API_BASE}/demo/${scenario}`, {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      return { status: res.status, payload: await res.json() };
    });

  const runDemoUnauthorized = () =>
    callDemo("Autenticación JWT — Solicitud sin token", async () => {
      const res = await fetch(`${API_BASE}/orders/my`);
      return { status: res.status, payload: await res.json() };
    });

  const demoEvidence = demoResult?.payload.details ?? demoResult?.payload;

  const filteredEvents = useMemo(() => {
    return events.filter((ev) => {
      const matchesCat = categoryFilter === "Todas" || ev.category === categoryFilter;
      const q = searchQuery.trim().toLowerCase();
      const matchesSearch =
        !q || ev.title.toLowerCase().includes(q) || ev.venue.toLowerCase().includes(q);
      return matchesCat && matchesSearch;
    });
  }, [events, categoryFilter, searchQuery]);

  const totalAvailable = useMemo(
    () => events.reduce((acc, ev) => acc + ev.available_stock, 0),
    [events]
  );

  const filteredLogs = useMemo(() => {
    if (logFilter === "ALL") return logs;
    return logs.filter((l) => l.severity === logFilter);
  }, [logs, logFilter]);

  const eventMap = useMemo(() => {
    const map = {};
    events.forEach((e) => {
      map[e.id] = e;
    });
    return map;
  }, [events]);

  if (!token || !user) {
    return (
      <div className="min-h-screen bg-slate-950 relative overflow-hidden flex items-center justify-center p-4">
        <div className="pointer-events-none absolute -top-40 -left-40 w-96 h-96 bg-indigo-600/20 rounded-full blur-3xl" />
        <div className="pointer-events-none absolute -bottom-40 -right-40 w-96 h-96 bg-fuchsia-600/15 rounded-full blur-3xl" />

        <div className="w-full max-w-md bg-slate-900/90 backdrop-blur-xl border border-white/10 rounded-3xl p-8 shadow-2xl relative z-10">
          <div className="flex items-center gap-3.5 mb-7">
            <div className="p-3 bg-gradient-to-br from-indigo-500 to-violet-600 text-white rounded-2xl shadow-lg shadow-indigo-500/25">
              <Ticket className="w-7 h-7" />
            </div>
            <div>
              <h1 className="text-2xl font-extrabold tracking-tight text-white">TicketVault</h1>
              <p className="text-xs text-slate-400">
                Ticketing Transaccional • SOLID + ACID + SigNoz
              </p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-1.5 mb-6 bg-slate-950/80 p-1.5 rounded-xl border border-white/5">
            <button
              onClick={() => setAuthMode("login")}
              className={`py-2 text-xs font-semibold rounded-lg transition ${
                authMode === "login"
                  ? "bg-indigo-600 text-white shadow"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Iniciar Sesión
            </button>
            <button
              onClick={() => setAuthMode("register")}
              className={`py-2 text-xs font-semibold rounded-lg transition ${
                authMode === "register"
                  ? "bg-indigo-600 text-white shadow"
                  : "text-slate-400 hover:text-white"
              }`}
            >
              Crear Cuenta
            </button>
          </div>

          <form onSubmit={handleAuthSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Usuario</label>
              <input
                type="text"
                value={username}
                onChange={(e) => setUsername(e.target.value)}
                required
                className="w-full px-3.5 py-2.5 bg-slate-950/80 border border-white/10 rounded-xl text-sm text-white focus:outline-none focus:border-indigo-500 transition"
              />
            </div>

            {authMode === "register" && (
              <>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Nombre completo
                  </label>
                  <input
                    type="text"
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    required
                    className="w-full px-3.5 py-2.5 bg-slate-950/80 border border-white/10 rounded-xl text-sm text-white focus:outline-none focus:border-indigo-500 transition"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Correo electrónico
                  </label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    className="w-full px-3.5 py-2.5 bg-slate-950/80 border border-white/10 rounded-xl text-sm text-white focus:outline-none focus:border-indigo-500 transition"
                  />
                </div>
              </>
            )}

            <div>
              <label className="block text-xs font-medium text-slate-300 mb-1.5">Contraseña</label>
              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                className="w-full px-3.5 py-2.5 bg-slate-950/80 border border-white/10 rounded-xl text-sm text-white focus:outline-none focus:border-indigo-500 transition"
              />
            </div>

            {authError && (
              <div className="p-3 bg-rose-500/10 border border-rose-500/30 rounded-xl text-xs text-rose-300">
                {authError}
              </div>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 text-white font-semibold rounded-xl text-sm shadow-lg shadow-indigo-600/25 transition"
            >
              {loading
                ? "Verificando..."
                : authMode === "login"
                ? "Ingresar con Token JWT"
                : "Registrar e Ingresar"}
            </button>
          </form>

          <div className="mt-6 pt-5 border-t border-white/10 text-xs text-slate-400">
            <p className="font-medium text-slate-300 mb-2">Acceso rápido (Demo):</p>
            <div className="grid grid-cols-2 gap-2">
              <button
                type="button"
                onClick={() => {
                  setAuthMode("login");
                  setUsername("admin");
                  setPassword("admin123");
                }}
                className="px-3 py-2 bg-slate-950 hover:bg-slate-800 border border-white/10 rounded-xl text-slate-200 font-mono text-[11px] transition"
              >
                admin / admin123
              </button>
              <button
                type="button"
                onClick={() => {
                  setAuthMode("login");
                  setUsername("estudiante");
                  setPassword("espe2026");
                }}
                className="px-3 py-2 bg-slate-950 hover:bg-slate-800 border border-white/10 rounded-xl text-slate-200 font-mono text-[11px] transition"
              >
                estudiante / espe2026
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100 flex flex-col">
      {/* Top Navbar */}
      <header className="border-b border-white/10 bg-slate-900/75 backdrop-blur-xl sticky top-0 z-30">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-gradient-to-br from-indigo-500 to-violet-600 text-white rounded-xl shadow-md shadow-indigo-500/20">
              <Ticket className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center gap-2">
                <span className="font-extrabold text-lg tracking-tight text-white">TicketVault</span>
                <span className="hidden md:inline-flex items-center gap-1 text-[11px] font-medium px-2 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/25">
                  <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                  PostgreSQL + OTel Activos
                </span>
              </div>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <a
              href="http://localhost:8080"
              target="_blank"
              rel="noreferrer"
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-amber-500/10 hover:bg-amber-500/20 text-amber-300 rounded-xl border border-amber-500/25 transition"
            >
              <Activity className="w-3.5 h-3.5" />
              SigNoz UI (:8080)
              <ExternalLink className="w-3 h-3" />
            </a>
            <a
              href="http://localhost:8000/docs"
              target="_blank"
              rel="noreferrer"
              className="hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 text-xs font-semibold bg-sky-500/10 hover:bg-sky-500/20 text-sky-300 rounded-xl border border-sky-500/25 transition"
            >
              Swagger API
              <ExternalLink className="w-3 h-3" />
            </a>
            <div className="flex items-center gap-2 px-3 py-1.5 bg-slate-950/80 border border-white/10 rounded-xl text-xs">
              <ShieldCheck className="w-3.5 h-3.5 text-indigo-400" />
              <span className="text-slate-400 hidden sm:inline">JWT:</span>
              <strong className="text-white">{user.username}</strong>
            </div>
            <button
              onClick={handleLogout}
              className="p-2 text-slate-400 hover:text-rose-400 hover:bg-rose-500/10 rounded-xl border border-transparent hover:border-rose-500/20 transition"
              title="Cerrar sesión"
            >
              <LogOut className="w-4 h-4" />
            </button>
          </div>
        </div>
      </header>

      {/* Main Container */}
      <div className="max-w-7xl w-full mx-auto px-4 sm:px-6 py-6 flex-1 space-y-6">
        {/* KPI Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
          <div className="bg-slate-900/70 border border-white/10 rounded-2xl p-4 flex items-center gap-3.5">
            <div className="p-2.5 rounded-xl bg-indigo-500/15 text-indigo-400">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400">Eventos</p>
              <p className="text-xl font-bold text-white">{events.length} en cartelera</p>
            </div>
          </div>
          <div className="bg-slate-900/70 border border-white/10 rounded-2xl p-4 flex items-center gap-3.5">
            <div className="p-2.5 rounded-xl bg-emerald-500/15 text-emerald-400">
              <Ticket className="w-5 h-5" />
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400">Stock Global</p>
              <p className="text-xl font-bold text-white">{totalAvailable} entradas</p>
            </div>
          </div>
          <div className="bg-slate-900/70 border border-white/10 rounded-2xl p-4 flex items-center gap-3.5">
            <div className="p-2.5 rounded-xl bg-violet-500/15 text-violet-400">
              <CheckCircle2 className="w-5 h-5" />
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400">Mis Compras</p>
              <p className="text-xl font-bold text-white">{orders.length} confirmadas</p>
            </div>
          </div>
          <div className="bg-slate-900/70 border border-white/10 rounded-2xl p-4 flex items-center gap-3.5">
            <div className="p-2.5 rounded-xl bg-amber-500/15 text-amber-400">
              <Database className="w-5 h-5" />
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-slate-400">Motor ACID</p>
              <p className="text-sm font-bold text-white">PostgreSQL FOR UPDATE</p>
            </div>
          </div>
        </div>

        {/* Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-white/10 pb-4">
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => setActiveTab("events")}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold transition ${
                activeTab === "events"
                  ? "bg-indigo-600 text-white shadow-lg shadow-indigo-600/20"
                  : "bg-slate-900 text-slate-400 hover:text-white border border-white/10"
              }`}
            >
              <Ticket className="w-4 h-4" />
              Cartelera y Compra
            </button>
            <button
              onClick={() => setActiveTab("orders")}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold transition ${
                activeTab === "orders"
                  ? "bg-indigo-600 text-white shadow-lg shadow-indigo-600/20"
                  : "bg-slate-900 text-slate-400 hover:text-white border border-white/10"
              }`}
            >
              <CheckCircle2 className="w-4 h-4" />
              Mis Entradas ({orders.length})
            </button>
            <button
              onClick={() => {
                setActiveTab("demo");
                fetchLogs();
                fetchMetrics();
              }}
              className={`inline-flex items-center gap-2 px-4 py-2 rounded-xl text-sm font-semibold transition ${
                activeTab === "demo"
                  ? "bg-amber-600 text-white shadow-lg shadow-amber-600/20"
                  : "bg-slate-900 text-amber-300 hover:bg-slate-800 border border-amber-500/30"
              }`}
            >
              <FlaskConical className="w-4 h-4" />
              Demo Técnica (Defensa)
            </button>
          </div>

          {activeTab === "events" && (
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  placeholder="Buscar evento o lugar..."
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  className="pl-8 pr-3 py-1.5 bg-slate-900 border border-white/10 rounded-xl text-xs text-white focus:outline-none focus:border-indigo-500"
                />
              </div>
              {["Todas", "Conferencia", "Concierto", "Especial"].map((cat) => (
                <button
                  key={cat}
                  onClick={() => setCategoryFilter(cat)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-medium transition ${
                    categoryFilter === cat
                      ? "bg-white text-slate-950"
                      : "bg-slate-900 text-slate-400 hover:text-white border border-white/10"
                  }`}
                >
                  {cat}
                </button>
              ))}
              <button
                onClick={() => setShowCreateModal(true)}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white shadow transition"
              >
                <PlusCircle className="w-3.5 h-3.5" />
                Nuevo Evento
              </button>
            </div>
          )}
        </div>

        {/* Toast / Feedback */}
        {feedback && (
          <div
            className={`p-4 rounded-2xl border text-sm flex flex-wrap items-center justify-between gap-3 ${
              feedback.type === "success"
                ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-200"
                : "bg-rose-500/10 border-rose-500/30 text-rose-200"
            }`}
          >
            <div className="flex items-center gap-2.5">
              {feedback.type === "success" ? (
                <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0" />
              ) : (
                <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0" />
              )}
              <span>{feedback.text}</span>
            </div>
            <div className="flex items-center gap-3">
              {feedback.traceId && (
                <button
                  onClick={() => copyText(feedback.traceId)}
                  className="inline-flex items-center gap-1.5 px-2.5 py-1 bg-slate-950/60 border border-white/10 rounded-lg font-mono text-xs text-amber-300 hover:bg-slate-900"
                >
                  {copiedId === feedback.traceId ? (
                    <Check className="w-3 h-3 text-emerald-400" />
                  ) : (
                    <Copy className="w-3 h-3" />
                  )}
                  trace: {feedback.traceId.slice(0, 12)}…
                </button>
              )}
              <button onClick={() => setFeedback(null)} className="text-xs underline opacity-80">
                Cerrar
              </button>
            </div>
          </div>
        )}

        {/* TAB 1: CARTELERA */}
        {activeTab === "events" && (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
            {filteredEvents.map((ev) => {
              const tier = selectedTiers[ev.id] || "standard";
              const qty = Number(selectedQty[ev.id] || 1);
              const unitPrice = ev.base_price * TIER_CONFIG[tier].factor;
              const total = (unitPrice * qty).toFixed(2);
              const stockPct = Math.round((ev.available_stock / Math.max(ev.total_stock, 1)) * 100);
              const gradient = CATEGORY_GRADIENTS[ev.category] || CATEGORY_GRADIENTS.Conferencia;

              return (
                <div
                  key={ev.id}
                  className="bg-slate-900/90 border border-white/10 rounded-3xl overflow-hidden flex flex-col justify-between shadow-xl hover:border-indigo-500/40 transition"
                >
                  <div>
                    <div className={`p-5 bg-gradient-to-br ${gradient} border-b border-white/10`}>
                      <div className="flex items-center justify-between mb-3">
                        <span className="text-[11px] font-semibold px-2.5 py-1 rounded-full bg-slate-950/60 text-white border border-white/10">
                          {ev.category}
                        </span>
                        <span
                          className={`text-[11px] font-bold px-2.5 py-1 rounded-full border ${
                            ev.available_stock === 0
                              ? "bg-rose-500/20 text-rose-200 border-rose-500/30"
                              : ev.available_stock <= 3
                              ? "bg-amber-500/20 text-amber-200 border-amber-500/30"
                              : "bg-emerald-500/20 text-emerald-200 border-emerald-500/30"
                          }`}
                        >
                          {ev.available_stock === 0
                            ? "Agotado"
                            : ev.available_stock <= 3
                            ? `¡Últimas ${ev.available_stock}!`
                            : `${ev.available_stock} disponibles`}
                        </span>
                      </div>

                      <h2 className="text-xl font-extrabold text-white leading-snug mb-2">
                        {ev.title}
                      </h2>
                      <div className="space-y-1 text-xs text-slate-300">
                        <div className="flex items-center gap-2">
                          <MapPin className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                          <span className="truncate">{ev.venue}</span>
                        </div>
                        <div className="flex items-center gap-2">
                          <Calendar className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                          <span>{ev.event_date}</span>
                        </div>
                      </div>
                    </div>

                    <div className="px-5 pt-4">
                      <div className="flex items-center justify-between text-[11px] text-slate-400 mb-1.5">
                        <span>Disponibilidad del evento</span>
                        <span className="font-mono text-slate-300">
                          {ev.available_stock}/{ev.total_stock} ({stockPct}%)
                        </span>
                      </div>
                      <div className="w-full bg-slate-950 h-2 rounded-full overflow-hidden border border-white/5">
                        <div
                          className={`h-full transition-all duration-500 ${
                            ev.available_stock === 0
                              ? "bg-rose-500"
                              : ev.available_stock <= 3
                              ? "bg-amber-500"
                              : "bg-gradient-to-r from-indigo-500 to-violet-500"
                          }`}
                          style={{ width: `${stockPct}%` }}
                        />
                      </div>
                    </div>
                  </div>

                  <div className="p-5 space-y-4">
                    {/* Selector de tarifa tipo Pills */}
                    <div>
                      <span className="block text-[11px] font-medium text-slate-400 mb-1.5">
                        Selecciona Tarifa (Estrategia OCP/LSP)
                      </span>
                      <div className="grid grid-cols-3 gap-1.5">
                        {Object.entries(TIER_CONFIG).map(([key, cfg]) => {
                          const active = tier === key;
                          return (
                            <button
                              key={key}
                              type="button"
                              onClick={() =>
                                setSelectedTiers((prev) => ({ ...prev, [ev.id]: key }))
                              }
                              className={`p-2 rounded-xl border text-left transition ${
                                active
                                  ? "bg-indigo-600/20 border-indigo-500 text-white"
                                  : "bg-slate-950/60 border-white/10 text-slate-400 hover:text-white"
                              }`}
                            >
                              <div className="text-xs font-bold">{cfg.label}</div>
                              <div className="text-[10px] opacity-80">{cfg.badge}</div>
                            </button>
                          );
                        })}
                      </div>
                    </div>

                    {/* Cantidad + Precio */}
                    <div className="flex items-center justify-between bg-slate-950/70 border border-white/10 rounded-2xl p-3">
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() =>
                            setSelectedQty((prev) => ({
                              ...prev,
                              [ev.id]: Math.max(1, Number(prev[ev.id] || 1) - 1),
                            }))
                          }
                          className="p-1.5 bg-slate-800 hover:bg-slate-700 rounded-lg text-white"
                        >
                          <Minus className="w-3.5 h-3.5" />
                        </button>
                        <span className="w-7 text-center font-mono text-sm font-bold text-white">
                          {qty}
                        </span>
                        <button
                          type="button"
                          onClick={() =>
                            setSelectedQty((prev) => ({
                              ...prev,
                              [ev.id]: Math.min(20, Number(prev[ev.id] || 1) + 1),
                            }))
                          }
                          className="p-1.5 bg-slate-800 hover:bg-slate-700 rounded-lg text-white"
                        >
                          <Plus className="w-3.5 h-3.5" />
                        </button>
                      </div>

                      <div className="text-right">
                        <div className="text-[10px] text-slate-400">
                          ${unitPrice.toFixed(2)} c/u
                        </div>
                        <div className="text-lg font-extrabold text-white">${total}</div>
                      </div>
                    </div>

                    <button
                      disabled={loading || ev.available_stock === 0}
                      onClick={() => handlePurchase(ev.id)}
                      className="w-full py-3 bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-500 hover:to-violet-500 disabled:from-slate-800 disabled:to-slate-800 disabled:text-slate-500 text-white font-semibold rounded-xl text-sm shadow-lg shadow-indigo-600/20 transition"
                    >
                      {ev.available_stock === 0 ? "Entradas Agotadas" : "Confirmar Compra"}
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}

        {/* TAB 2: MIS ENTRADAS (DIGITAL PASSES) */}
        {activeTab === "orders" && (
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-lg font-bold text-white">Pases Digitales Confirmados</h2>
                <p className="text-xs text-slate-400">
                  Cada compra persistida en PostgreSQL incluye su referencia de pago y su Trace ID de OpenTelemetry.
                </p>
              </div>
              <button
                onClick={() => fetchOrders()}
                className="inline-flex items-center gap-1.5 px-3.5 py-2 text-xs font-medium bg-slate-900 hover:bg-slate-800 border border-white/10 rounded-xl"
              >
                <RefreshCw className="w-3.5 h-3.5" />
                Actualizar
              </button>
            </div>

            {orders.length === 0 ? (
              <div className="bg-slate-900/60 border border-white/10 rounded-3xl p-12 text-center text-slate-400">
                <Ticket className="w-10 h-10 mx-auto mb-3 opacity-40" />
                <p className="font-medium text-slate-300">Aún no tienes entradas compradas.</p>
                <p className="text-xs mt-1">
                  Ve a la pestaña Cartelera y Compra para adquirir tu primer pase.
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
                {orders.map((o) => {
                  const ev = eventMap[o.event_id];
                  return (
                    <div
                      key={o.id}
                      className="bg-slate-900 border border-white/10 rounded-2xl flex flex-col sm:flex-row overflow-hidden shadow-lg"
                    >
                      <div className="flex-1 p-5 space-y-2.5">
                        <div className="flex items-center justify-between">
                          <span className="text-xs font-mono text-indigo-300 font-semibold">
                            ORDEN #{o.id}
                          </span>
                          <span className="text-[11px] font-bold px-2.5 py-0.5 rounded-full bg-emerald-500/15 text-emerald-300 border border-emerald-500/30">
                            {o.status}
                          </span>
                        </div>
                        <h3 className="font-bold text-white text-base">
                          {ev ? ev.title : `Evento #${o.event_id}`}
                        </h3>
                        <p className="text-xs text-slate-400">
                          {o.quantity}x entrada(s) • Tarifa{" "}
                          <span className="uppercase text-indigo-300 font-semibold">{o.tier}</span>{" "}
                          (${o.unit_price.toFixed(2)} c/u)
                        </p>
                        <div className="pt-2 flex flex-wrap items-center gap-2">
                          <span className="text-[11px] font-mono px-2 py-1 rounded bg-slate-950 border border-white/10 text-slate-300">
                            {o.payment_reference}
                          </span>
                          {o.trace_id && (
                            <>
                              <button
                                onClick={() => copyText(o.trace_id)}
                                className="inline-flex items-center gap-1 text-[11px] font-mono px-2 py-1 rounded bg-amber-500/10 border border-amber-500/25 text-amber-300 hover:bg-amber-500/20"
                              >
                                {copiedId === o.trace_id ? (
                                  <Check className="w-3 h-3 text-emerald-400" />
                                ) : (
                                  <Copy className="w-3 h-3" />
                                )}
                                Trace: {o.trace_id.slice(0, 12)}…
                              </button>
                              <a
                                href={`http://localhost:8080/trace/${o.trace_id}`}
                                target="_blank"
                                rel="noreferrer"
                                className="inline-flex items-center gap-1 text-[11px] px-2 py-1 rounded bg-sky-500/10 border border-sky-500/25 text-sky-300 hover:bg-sky-500/20"
                              >
                                SigNoz
                                <ExternalLink className="w-3 h-3" />
                              </a>
                            </>
                          )}
                        </div>
                      </div>

                      <div className="sm:w-44 bg-slate-950/70 border-t sm:border-t-0 sm:border-l border-dashed border-white/15 p-4 flex sm:flex-col items-center justify-between sm:justify-center gap-2 text-center">
                        <TicketQrCode value={`${o.id}-${o.payment_reference}`} />
                        <div>
                          <div className="text-[10px] uppercase tracking-wider text-slate-400">
                            Total Pagado
                          </div>
                          <div className="text-xl font-extrabold text-emerald-400">
                            ${o.total_amount.toFixed(2)}
                          </div>
                        </div>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        )}

        {/* TAB 3: DEMO TÉCNICA */}
        {activeTab === "demo" && (
          <div className="space-y-6">
            {/* Métricas cuantitativas en vivo */}
            {liveMetrics && (
              <div className="grid grid-cols-2 sm:grid-cols-5 gap-3">
                <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-4">
                  <div className="text-[11px] text-slate-400 uppercase">Intentos Compra</div>
                  <div className="text-2xl font-extrabold text-white mt-1">
                    {liveMetrics.total_purchases}
                  </div>
                </div>
                <div className="bg-slate-900/80 border border-emerald-500/25 rounded-2xl p-4">
                  <div className="text-[11px] text-emerald-300 uppercase">Exitosas (Commit)</div>
                  <div className="text-2xl font-extrabold text-emerald-400 mt-1">
                    {liveMetrics.successful_purchases}
                  </div>
                </div>
                <div className="bg-slate-900/80 border border-rose-500/25 rounded-2xl p-4">
                  <div className="text-[11px] text-rose-300 uppercase">Rollbacks / Errores</div>
                  <div className="text-2xl font-extrabold text-rose-400 mt-1">
                    {liveMetrics.failed_purchases}
                  </div>
                </div>
                <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-4">
                  <div className="text-[11px] text-slate-400 uppercase">Tasa de Éxito</div>
                  <div className="text-2xl font-extrabold text-indigo-300 mt-1">
                    {liveMetrics.success_rate_pct}%
                  </div>
                </div>
                <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-4">
                  <div className="text-[11px] text-slate-400 uppercase">Latencia Prom.</div>
                  <div className="text-2xl font-extrabold text-amber-300 mt-1">
                    {liveMetrics.avg_duration_ms} ms
                  </div>
                </div>
              </div>
            )}

            {/* Mapa SOLID rápido para la exposición */}
            <div className="bg-slate-900/80 border border-white/10 rounded-2xl p-5">
              <div className="flex items-center gap-2 mb-3">
                <Layers className="w-4 h-4 text-indigo-400" />
                <h3 className="text-sm font-bold text-white">
                  Mapa Rápido de Arquitectura SOLID (para tu exposición)
                </h3>
              </div>
              <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-2.5">
                {SOLID_MAP.map((item) => (
                  <div
                    key={item.letter}
                    className="p-3 bg-slate-950/80 border border-white/10 rounded-xl"
                  >
                    <div className="flex items-center gap-2 mb-1">
                      <span className="w-6 h-6 rounded-lg bg-indigo-600/25 text-indigo-300 font-bold text-xs flex items-center justify-center">
                        {item.letter}
                      </span>
                      <span className="text-xs font-semibold text-white">{item.title}</span>
                    </div>
                    <p className="text-[11px] font-mono text-slate-400 leading-relaxed">
                      {item.file}
                    </p>
                  </div>
                ))}
              </div>
            </div>

            {/* Laboratorio de pruebas en vivo */}
            <div className="bg-slate-900/90 border border-white/10 rounded-2xl p-6">
              <div className="flex flex-wrap items-center justify-between gap-4 mb-5">
                <div>
                  <h2 className="text-lg font-bold text-white">
                    Laboratorio de Pruebas en Vivo (ACID, Auth y Excepciones)
                  </h2>
                  <p className="text-xs text-slate-400">
                    Cada prueba ACID usa un evento nuevo con una entrada. Revisa el estado antes y después.
                  </p>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                <button
                  disabled={loading}
                  onClick={() => runPurchaseDemo("atomicity", "Atomicidad — Pago rechazado")}
                  className="flex items-start gap-3 p-4 bg-slate-950/80 hover:bg-slate-800/80 border border-rose-500/30 rounded-xl text-left transition"
                >
                  <AlertTriangle className="w-5 h-5 text-rose-400 shrink-0 mt-0.5" />
                  <div>
                    <div className="text-sm font-semibold text-white">
                      1. ACID Atomicidad (Rollback)
                    </div>
                    <div className="text-xs text-slate-400 mt-0.5">
                      Fuerza un pago rechazado después del descuento de stock.
                    </div>
                  </div>
                </button>

                <button
                  disabled={loading}
                  onClick={() => runPurchaseDemo("concurrency", "Aislamiento — Última entrada")}
                  className="flex items-start gap-3 p-4 bg-slate-950/80 hover:bg-slate-800/80 border border-amber-500/30 rounded-xl text-left transition"
                >
                  <Users className="w-5 h-5 text-amber-400 shrink-0 mt-0.5" />
                  <div>
                    <div className="text-sm font-semibold text-white">
                      2. ACID Aislamiento (2 Hilos)
                    </div>
                    <div className="text-xs text-slate-400 mt-0.5">
                      2 compras simultáneas con SELECT ... FOR UPDATE.
                    </div>
                  </div>
                </button>

                <button
                  disabled={loading}
                  onClick={runDemoUnauthorized}
                  className="flex items-start gap-3 p-4 bg-slate-950/80 hover:bg-slate-800/80 border border-purple-500/30 rounded-xl text-left transition"
                >
                  <Lock className="w-5 h-5 text-purple-400 shrink-0 mt-0.5" />
                  <div>
                    <div className="text-sm font-semibold text-white">
                      3. Rechazo Auth JWT (401)
                    </div>
                    <div className="text-xs text-slate-400 mt-0.5">
                      Envía petición protegida sin token Bearer.
                    </div>
                  </div>
                </button>

                <button
                  disabled={loading}
                  onClick={() => runPurchaseDemo("consistency", "Consistencia — Stock insuficiente")}
                  className="flex items-start gap-3 p-4 bg-slate-950/80 hover:bg-slate-800/80 border border-orange-500/30 rounded-xl text-left transition"
                >
                  <ShieldAlert className="w-5 h-5 text-orange-400 shrink-0 mt-0.5" />
                  <div>
                    <div className="text-sm font-semibold text-white">
                      4. Excepción Controlada (409)
                    </div>
                    <div className="text-xs text-slate-400 mt-0.5">
                      Solicita 20 entradas para activar handler global.
                    </div>
                  </div>
                </button>

                <a
                  href="http://localhost:8080"
                  target="_blank"
                  rel="noreferrer"
                  className="flex items-start gap-3 p-4 bg-slate-950/80 hover:bg-slate-800/80 border border-emerald-500/30 rounded-xl text-left transition"
                >
                  <Zap className="w-5 h-5 text-emerald-400 shrink-0 mt-0.5" />
                  <div>
                    <div className="text-sm font-semibold text-white">
                      5. Abrir SigNoz UI (:8080)
                    </div>
                    <div className="text-xs text-slate-400 mt-0.5">
                      Inspeccionar Logs, Metrics y Traces en tiempo real.
                    </div>
                  </div>
                </a>
              </div>

              {demoResult && (
                <div className="mt-5 p-4 bg-slate-950 border border-white/10 rounded-xl">
                  <div className="flex items-center justify-between mb-2">
                    <span className="inline-flex items-center gap-2 text-xs font-bold text-indigo-300">
                      <Code2 className="w-4 h-4" />
                      {demoResult.title}
                    </span>
                    <span className="text-xs font-mono px-2.5 py-0.5 rounded-lg bg-slate-800 text-slate-200">
                      {demoResult.status ? `HTTP ${demoResult.status}` : "Sin respuesta"}
                    </span>
                  </div>
                  {demoEvidence?.before && demoEvidence?.after && (
                    <table className="mb-3 w-full text-left text-sm text-slate-200">
                      <caption className="pb-2 text-left text-xs text-slate-400">
                        Estado en PostgreSQL · Evento #{demoEvidence.event_id}
                      </caption>
                      <thead>
                        <tr>
                          <th scope="col">Dato</th>
                          <th scope="col">Antes</th>
                          <th scope="col">Después</th>
                        </tr>
                      </thead>
                      <tbody>
                        <tr>
                          <th scope="row">Stock</th>
                          <td>{demoEvidence.before.stock}</td>
                          <td>{demoEvidence.after.stock}</td>
                        </tr>
                        <tr>
                          <th scope="row">Órdenes confirmadas</th>
                          <td>{demoEvidence.before.confirmed_order_ids.length}</td>
                          <td>{demoEvidence.after.confirmed_order_ids.length}</td>
                        </tr>
                      </tbody>
                    </table>
                  )}
                  <pre className="text-xs font-mono text-emerald-300 overflow-x-auto leading-relaxed">
                    {JSON.stringify(demoResult.payload, null, 2)}
                  </pre>
                </div>
              )}
            </div>

            {/* Live Structured Logs */}
            <div className="bg-slate-900/90 border border-white/10 rounded-2xl p-6">
              <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
                <div>
                  <h3 className="font-bold text-white">Logs JSON Estructurados (En Vivo)</h3>
                  <p className="text-xs text-slate-400">
                    Correlacionados con trace_id y enviados vía OTLP al collector de SigNoz.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  {["ALL", "INFO", "WARNING"].map((sev) => (
                    <button
                      key={sev}
                      onClick={() => setLogFilter(sev)}
                      className={`px-2.5 py-1 rounded-lg text-xs font-medium ${
                        logFilter === sev
                          ? "bg-indigo-600 text-white"
                          : "bg-slate-950 text-slate-400 border border-white/10"
                      }`}
                    >
                      {sev}
                    </button>
                  ))}
                  <button
                    onClick={fetchLogs}
                    className="inline-flex items-center gap-1.5 px-3 py-1 text-xs bg-slate-800 hover:bg-slate-700 rounded-lg"
                  >
                    <RefreshCw className="w-3.5 h-3.5" />
                    Refrescar
                  </button>
                </div>
              </div>

              <div className="max-h-72 overflow-y-auto space-y-2 font-mono text-xs">
                {filteredLogs.slice(0, 20).map((log, idx) => (
                  <div
                    key={idx}
                    className="p-2.5 bg-slate-950/90 border border-white/10 rounded-xl flex flex-wrap items-center gap-2"
                  >
                    <span className="text-slate-500">{log.time}</span>
                    <span
                      className={`px-1.5 py-0.5 rounded text-[10px] font-bold ${
                        log.severity === "WARNING" || log.severity === "ERROR"
                          ? "bg-rose-500/20 text-rose-300"
                          : "bg-emerald-500/20 text-emerald-300"
                      }`}
                    >
                      {log.severity}
                    </span>
                    <span className="text-slate-200">{log.message}</span>
                    {log.trace_id && (
                      <button
                        onClick={() => copyText(log.trace_id)}
                        className="ml-auto text-amber-300 hover:underline"
                        title="Copiar trace_id"
                      >
                        trace_id={log.trace_id.slice(0, 16)}…
                      </button>
                    )}
                  </div>
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Modal Nuevo Evento */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 bg-slate-950/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="w-full max-w-md bg-slate-900 border border-white/15 rounded-3xl p-6 shadow-2xl">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-lg font-bold text-white">Crear Nuevo Evento (JWT)</h3>
              <button
                onClick={() => setShowCreateModal(false)}
                className="p-1.5 text-slate-400 hover:text-white rounded-lg"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <form onSubmit={handleCreateEvent} className="space-y-3.5">
              <div>
                <label className="block text-xs text-slate-300 mb-1">Título del evento</label>
                <input
                  type="text"
                  required
                  value={newEvent.title}
                  onChange={(e) => setNewEvent((p) => ({ ...p, title: e.target.value }))}
                  placeholder="Ej: Hackathon ESPE 2026"
                  className="w-full px-3 py-2 bg-slate-950 border border-white/10 rounded-xl text-sm text-white"
                />
              </div>
              <div>
                <label className="block text-xs text-slate-300 mb-1">Lugar / Sede</label>
                <input
                  type="text"
                  required
                  value={newEvent.venue}
                  onChange={(e) => setNewEvent((p) => ({ ...p, venue: e.target.value }))}
                  placeholder="Ej: Bloque B - Aula Magna"
                  className="w-full px-3 py-2 bg-slate-950 border border-white/10 rounded-xl text-sm text-white"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Fecha y hora</label>
                  <input
                    type="text"
                    required
                    value={newEvent.event_date}
                    onChange={(e) => setNewEvent((p) => ({ ...p, event_date: e.target.value }))}
                    className="w-full px-3 py-2 bg-slate-950 border border-white/10 rounded-xl text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Categoría</label>
                  <select
                    value={newEvent.category}
                    onChange={(e) => setNewEvent((p) => ({ ...p, category: e.target.value }))}
                    className="w-full px-3 py-2 bg-slate-950 border border-white/10 rounded-xl text-sm text-white"
                  >
                    <option value="Conferencia">Conferencia</option>
                    <option value="Concierto">Concierto</option>
                    <option value="Especial">Especial</option>
                  </select>
                </div>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Precio base ($)</label>
                  <input
                    type="number"
                    min="1"
                    step="0.5"
                    required
                    value={newEvent.base_price}
                    onChange={(e) => setNewEvent((p) => ({ ...p, base_price: e.target.value }))}
                    className="w-full px-3 py-2 bg-slate-950 border border-white/10 rounded-xl text-sm text-white"
                  />
                </div>
                <div>
                  <label className="block text-xs text-slate-300 mb-1">Stock inicial</label>
                  <input
                    type="number"
                    min="1"
                    max="1000"
                    required
                    value={newEvent.total_stock}
                    onChange={(e) => setNewEvent((p) => ({ ...p, total_stock: e.target.value }))}
                    className="w-full px-3 py-2 bg-slate-950 border border-white/10 rounded-xl text-sm text-white"
                  />
                </div>
              </div>
              <button
                type="submit"
                disabled={loading}
                className="w-full py-2.5 bg-indigo-600 hover:bg-indigo-500 text-white font-semibold rounded-xl text-sm transition"
              >
                {loading ? "Guardando..." : "Publicar Evento"}
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
