import { useCallback, useEffect, useRef, useState } from "react";
import { TTLCache } from "@ttl";
import "./App.css";

const API = import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000";

type Tab = "ex1" | "ex2" | "ex3";

/**
 * Solo datos de demostración en la UI: el pipeline no compara contra estos números.
 * Cualquier body con la misma forma (idSiniestro, fechas, codRamo, etc.) se procesa igual.
 */
const SAMPLE_CLAIMS = `[
  {
    "idSiniestro": "SIN-2025-A",
    "nroStro": "1001",
    "codSucursal": 7,
    "codRamo": 12,
    "nroPol": "POL-998877",
    "fechaAvisoStro": "2025-02-28T15:20:00",
    "fechaOcurrenciaStro": "2025-02-28T15:25:00",
    "codCausaStro": 88,
    "nombreReporta": "Ana López",
    "existeInformeTransito": true,
    "detalleStro": "Ejemplo de relato",
    "codMunicipioStro": 76001,
    "direccionStro": "Carrera 1 # 2-3",
    "descripcionDaniosVehiculo": "",
    "descripcionDaniosVehiculoAfectado": "",
    "vehiculo": { "placa": "ABC123", "marca": "Genérica" }
  },
  {
    "idSiniestro": "SIN-2025-B",
    "codRamo": 12,
    "codMunicipioStro": 5001,
    "fechaAvisoStro": "2025-02-28T15:40:00"
  },
  { "nroStro": "999", "fechaAvisoStro": "2025-02-28T16:00:00" },
  {
    "idSiniestro": "SIN-2025-C",
    "codRamo": 5,
    "fechaAvisoStro": "fecha-mala"
  }
]`;

/** Demo visual: aviso del sistema del navegador (no es FCM; el ej. 3 y el PDF no lo exigen). */
async function browserNotificationDemo(titulo: string, mensaje: string): Promise<void> {
  if (typeof window === "undefined" || !("Notification" in window)) return;
  if (Notification.permission === "denied") return;
  let perm: NotificationPermission = Notification.permission;
  if (perm === "default") {
    perm = await Notification.requestPermission();
  }
  if (perm !== "granted") return;
  try {
    new Notification(titulo, { body: mensaje });
  } catch {
    /* sin soporte */
  }
}

export default function App() {
  const [tab, setTab] = useState<Tab>("ex1");

  return (
    <div className="shell">
      <header className="hero">
        <h1>Prueba técnica — demo en vivo</h1>
        <p>
          Ej. 1 y 2 vía API Python · Ej. 3 en el navegador con el mismo{" "}
          <code style={{ color: "var(--accent)" }}>TTLCache</code> del repo.
        </p>
      </header>

      <nav className="tabs" aria-label="Ejercicios">
        {(
          [
            ["ex1", "1 · Notificaciones"],
            ["ex2", "2 · Pipeline siniestros"],
            ["ex3", "3 · TTL cache"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            className={tab === id ? "active" : ""}
            onClick={() => setTab(id)}
          >
            {label}
          </button>
        ))}
      </nav>

      {tab === "ex1" && <PanelEx1 />}
      {tab === "ex2" && <PanelEx2 />}
      {tab === "ex3" && <PanelEx3 />}

      <p className="footer-note">
        Backend: <code className="mono-block" style={{ display: "inline", padding: "0.15rem 0.4rem" }}>python -m uvicorn main:app --reload</code> desde{" "}
        <code style={{ color: "var(--muted)" }}>server/</code>
      </p>
    </div>
  );
}

type ClienteRow = {
  id: number;
  nombre: string;
  email: string | null;
  telefono: string | null;
  timezone: string;
  channel_email?: number | null;
  channel_sms?: number | null;
  channel_push?: number | null;
};

function canalHabilitado(c: ClienteRow, canal: "email" | "sms" | "push"): boolean {
  const key =
    canal === "email" ? "channel_email" : canal === "sms" ? "channel_sms" : "channel_push";
  const v = c[key as keyof ClienteRow];
  if (v === undefined || v === null) return true;
  return Number(v) !== 0;
}

type NotifyMeta = {
  destino_email: string | null;
  destino_sms?: string | null;
  smtp_configurado: boolean;
  correo_por_smtp_real: boolean;
  motivo_email_simulado: string | null;
  sin_restriccion_horaria?: boolean;
};

type NotifyResultado = {
  cliente_id: number;
  cliente_nombre: string;
  registro_id: number;
  channels: { channel: string; sent: boolean; allowed_by_filters: boolean }[];
  order_sent: string[];
  delivery?: { channel: string; ok?: boolean; detail: string }[];
  meta?: NotifyMeta;
};

type BulkNotifyData = { resultados: NotifyResultado[]; total: number };

type PlantillaOpcion = { id: string; label: string };

const PLANTILLAS_EMAIL_DEF: PlantillaOpcion[] = [
  { id: "basico", label: "Básico — Hola + tu mensaje" },
  { id: "formal", label: "Formal — Estimado/a …" },
  { id: "solo_contenido", label: "Solo tu mensaje (sin saludo fijo)" },
];
const PLANTILLAS_SMS_DEF: PlantillaOpcion[] = [
  { id: "demo_buen_dia", label: "1 — Buen día + demostración prueba técnica" },
  { id: "demo_sms_prueba", label: "2 — SMS prueba de desarrollo" },
  { id: "demo_demostracion", label: "3 — Demostración prueba (corto)" },
];

function PanelEx1() {
  const [tz, setTz] = useState("Europe/Madrid");
  const [title, setTitle] = useState("Bienvenida");
  const [body, setBody] = useState("Tu cuenta está lista.");
  const [envioModo, setEnvioModo] = useState<"todos" | "seleccion">("todos");
  const [canalesBusyId, setCanalesBusyId] = useState<number | null>(null);
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [clientes, setClientes] = useState<ClienteRow[]>([]);
  const [newNombre, setNewNombre] = useState("");
  const [newEmail, setNewEmail] = useState("");
  const [newTelef, setNewTelef] = useState("");
  const [regBusy, setRegBusy] = useState(false);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [data, setData] = useState<BulkNotifyData | null>(null);
  const [sinRestriccionHoraria, setSinRestriccionHoraria] = useState(false);
  const [plantillasEmail, setPlantillasEmail] = useState<PlantillaOpcion[]>(PLANTILLAS_EMAIL_DEF);
  const [plantillasSms, setPlantillasSms] = useState<PlantillaOpcion[]>(PLANTILLAS_SMS_DEF);
  const [plantillaEmail, setPlantillaEmail] = useState("basico");
  const [plantillaSms, setPlantillaSms] = useState("demo_buen_dia");

  const reloadClientes = useCallback(() => {
    void fetch(`${API}/api/clientes`)
      .then((r) => r.json())
      .then((j) => setClientes(Array.isArray(j) ? j : []))
      .catch(() => setClientes([]));
  }, []);

  useEffect(() => {
    void fetch(`${API}/api/ex1/plantillas`)
      .then((r) => r.json())
      .then((j: { email?: PlantillaOpcion[]; sms?: PlantillaOpcion[] }) => {
        if (Array.isArray(j?.email) && j.email.length) setPlantillasEmail(j.email);
        if (Array.isArray(j?.sms) && j.sms.length) setPlantillasSms(j.sms);
      })
      .catch(() => {});
    reloadClientes();
  }, [reloadClientes]);

  const registrarCliente = useCallback(async () => {
    if (!newNombre.trim()) return;
    setRegBusy(true);
    setErr(null);
    try {
      const res = await fetch(`${API}/api/clientes`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          nombre: newNombre.trim(),
          email: newEmail.trim() || null,
          telefono: newTelef.trim() || null,
          timezone: tz,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const c = (await res.json()) as ClienteRow;
      setNewNombre("");
      setNewEmail("");
      setNewTelef("");
      await reloadClientes();
      setSelectedIds((prev) => (prev.includes(c.id) ? prev : [...prev, c.id]));
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Error");
    } finally {
      setRegBusy(false);
    }
  }, [newEmail, newNombre, newTelef, reloadClientes, tz]);

  const toggleCliente = useCallback((id: number) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  }, []);

  const marcarTodosSeleccion = useCallback(() => {
    setSelectedIds(clientes.map((c) => c.id));
  }, [clientes]);

  const desmarcarTodos = useCallback(() => {
    setSelectedIds([]);
  }, []);

  const actualizarCanalCliente = useCallback(
    async (c: ClienteRow, canal: "email" | "sms" | "push", habilitado: boolean) => {
      const channels_on = {
        email: canal === "email" ? habilitado : canalHabilitado(c, "email"),
        sms: canal === "sms" ? habilitado : canalHabilitado(c, "sms"),
        push: canal === "push" ? habilitado : canalHabilitado(c, "push"),
      };
      setCanalesBusyId(c.id);
      setErr(null);
      try {
        const res = await fetch(`${API}/api/clientes/${c.id}/canales`, {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ channels_on }),
        });
        if (!res.ok) throw new Error(await res.text());
        const updated = (await res.json()) as ClienteRow;
        setClientes((prev) => prev.map((row) => (row.id === updated.id ? { ...row, ...updated } : row)));
      } catch (e) {
        setErr(e instanceof Error ? e.message : "Error al guardar canales");
      } finally {
        setCanalesBusyId(null);
      }
    },
    [],
  );

  const run = useCallback(async () => {
    setLoading(true);
    setErr(null);
    setData(null);
    try {
      const res = await fetch(`${API}/api/ex1/notify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          modo: envioModo,
          cliente_ids: envioModo === "seleccion" ? selectedIds : [],
          user: { timezone: tz },
          notification: {
            title,
            body,
            plantilla_email: plantillaEmail,
            plantilla_sms: plantillaSms,
          },
          sin_restriccion_horaria: sinRestriccionHoraria,
        }),
      });
      if (!res.ok) throw new Error(await res.text());
      const j = (await res.json()) as BulkNotifyData;
      setData(j);
      const anyPush = j.resultados?.some((r) =>
        r.channels?.some((c) => c.channel === "push" && c.sent),
      );
      if (anyPush) {
        void browserNotificationDemo(title, body);
      }
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Error");
    } finally {
      setLoading(false);
    }
  }, [body, envioModo, plantillaEmail, plantillaSms, selectedIds, sinRestriccionHoraria, title, tz]);

  return (
    <section className="card">
      <h2>Ejercicio 1 — Sistema de notificaciones</h2>

      <fieldset
        className="recipient-mode destinatarios-canales"
        style={{ marginTop: "1rem", border: "1px solid var(--border)", borderRadius: 8, padding: "0.75rem 1rem" }}
      >
        <legend style={{ padding: "0 0.35rem" }}>Destinatarios y canales</legend>
        <p className="hint" style={{ marginTop: 0, marginBottom: "0.75rem" }}>
          En una sola tabla: quién entra en el envío (si eliges “solo seleccionados”) y qué canales tiene
          habilitados cada persona (se guarda en la base de datos).
        </p>
        <div className="toggle-row" style={{ marginBottom: "0.75rem" }}>
          <label className="toggle">
            <input
              type="radio"
              name="envioModo"
              checked={envioModo === "todos"}
              onChange={() => setEnvioModo("todos")}
            />
            Todos los clientes
          </label>
          <label className="toggle">
            <input
              type="radio"
              name="envioModo"
              checked={envioModo === "seleccion"}
              onChange={() => setEnvioModo("seleccion")}
            />
            Solo los seleccionados
          </label>
        </div>
        {envioModo === "seleccion" && (
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", marginBottom: "0.5rem" }}>
            <button type="button" className="btn btn-ghost" onClick={marcarTodosSeleccion} disabled={!clientes.length}>
              Marcar todos
            </button>
            <button type="button" className="btn btn-ghost" onClick={desmarcarTodos}>
              Desmarcar
            </button>
          </div>
        )}
        {clientes.length === 0 ? (
          <p className="hint" style={{ margin: 0 }}>
            No hay clientes. Usa “Nuevo cliente” más abajo y vuelve aquí.
          </p>
        ) : (
          <div style={{ overflowX: "auto", maxHeight: "min(55vh, 22rem)", overflowY: "auto", border: "1px solid var(--border)", borderRadius: 8 }}>
            <table className="canales-matriz" style={{ width: "100%", borderCollapse: "collapse", fontSize: "0.9rem" }}>
              <thead>
                <tr style={{ background: "var(--surface-2, rgba(0,0,0,0.04))", textAlign: "left" }}>
                  {envioModo === "seleccion" && (
                    <th style={{ padding: "0.5rem 0.5rem", width: "4.5rem", textAlign: "center" }} title="Incluir en este envío">
                      Enviar
                    </th>
                  )}
                  <th style={{ padding: "0.5rem 0.75rem" }}>Cliente</th>
                  <th style={{ padding: "0.5rem 0.75rem", textAlign: "center" }}>Email</th>
                  <th style={{ padding: "0.5rem 0.75rem", textAlign: "center" }}>SMS</th>
                  <th style={{ padding: "0.5rem 0.75rem", textAlign: "center" }}>Push</th>
                </tr>
              </thead>
              <tbody>
                {clientes.map((c) => (
                  <tr key={c.id} style={{ borderTop: "1px solid var(--border)" }}>
                    {envioModo === "seleccion" && (
                      <td style={{ padding: "0.35rem", textAlign: "center", verticalAlign: "middle" }}>
                        <input
                          type="checkbox"
                          checked={selectedIds.includes(c.id)}
                          onChange={() => toggleCliente(c.id)}
                          aria-label={`Incluir a ${c.nombre} en este envío`}
                        />
                      </td>
                    )}
                    <td style={{ padding: "0.45rem 0.75rem", verticalAlign: "middle" }}>
                      <strong>#{c.id}</strong> {c.nombre}
                      <div style={{ fontSize: "0.82rem", color: "var(--muted, #666)", marginTop: "0.15rem" }}>
                        {[c.email, c.telefono].filter(Boolean).join(" · ") || "—"}
                      </div>
                    </td>
                    {(["email", "sms", "push"] as const).map((canal) => (
                      <td key={canal} style={{ padding: "0.35rem", textAlign: "center", verticalAlign: "middle" }}>
                        <input
                          type="checkbox"
                          checked={canalHabilitado(c, canal)}
                          disabled={canalesBusyId === c.id}
                          onChange={(e) => void actualizarCanalCliente(c, canal, e.target.checked)}
                          aria-label={`Canal ${canal} para ${c.nombre}`}
                        />
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </fieldset>

      <div className="grid2" style={{ marginTop: "1rem" }}>
        <div>
          <span className="field-label">Nuevo cliente</span>
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem", alignItems: "flex-end" }}>
            <input
              style={{ flex: "1 1 120px", minWidth: 0 }}
              placeholder="Nombre"
              value={newNombre}
              onChange={(e) => setNewNombre(e.target.value)}
            />
            <input
              style={{ flex: "1 1 120px", minWidth: 0 }}
              placeholder="Email"
              value={newEmail}
              onChange={(e) => setNewEmail(e.target.value)}
            />
            <input
              style={{ flex: "1 1 100px", minWidth: 0 }}
              placeholder="Cel. CO (312… o +57…)"
              value={newTelef}
              onChange={(e) => setNewTelef(e.target.value)}
            />
            <button type="button" className="btn btn-ghost" disabled={regBusy} onClick={() => void registrarCliente()}>
              {regBusy ? "…" : "Registrar"}
            </button>
          </div>
        </div>
      </div>

      <div style={{ marginTop: "1rem" }}>
        <label htmlFor="tz">Zona horaria (nuevos clientes y respaldo si el cliente no tiene zona en BD)</label>
        <select id="tz" value={tz} onChange={(e) => setTz(e.target.value)} style={{ marginTop: "0.35rem" }}>
          <option value="UTC">UTC</option>
          <option value="Europe/Madrid">Europe/Madrid</option>
          <option value="America/Mexico_City">America/Mexico_City</option>
          <option value="America/New_York">America/New_York</option>
        </select>
      </div>

      <div style={{ marginTop: "1rem" }}>
        <label className="toggle" style={{ display: "flex", alignItems: "flex-start", gap: "0.5rem", cursor: "pointer" }}>
          <input
            type="checkbox"
            checked={sinRestriccionHoraria}
            onChange={(e) => setSinRestriccionHoraria(e.target.checked)}
            style={{ marginTop: "0.2rem" }}
          />
          <span>
            <strong>Sin restricción horaria (pruebas)</strong>
            <span className="hint" style={{ display: "block", marginTop: "0.25rem" }}>
              Omite el filtro de horas quietas (22:00–08:00, hora local del cliente) para{" "}
              <strong>todos</strong> los destinatarios de este envío. Aplica <strong>todos los días</strong>{" "}
              (no hay regla especial por domingo ni fin de semana en esta demo). El filtro de canal desactivado
              sigue aplicando.
            </span>
          </span>
        </label>
      </div>

      <div className="grid2" style={{ marginTop: "1rem", gap: "1rem" }}>
        <div>
          <label htmlFor="pe">Plantilla de correo</label>
          <select
            id="pe"
            value={plantillaEmail}
            onChange={(e) => setPlantillaEmail(e.target.value)}
            style={{ marginTop: "0.35rem", width: "100%", maxWidth: "28rem" }}
          >
            {plantillasEmail.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label htmlFor="ps">Plantilla de SMS</label>
          <select
            id="ps"
            value={plantillaSms}
            onChange={(e) => setPlantillaSms(e.target.value)}
            style={{ marginTop: "0.35rem", width: "100%", maxWidth: "28rem" }}
          >
            {plantillasSms.map((p) => (
              <option key={p.id} value={p.id}>
                {p.label}
              </option>
            ))}
          </select>
        </div>
      </div>

      <div style={{ marginTop: "1rem" }}>
        <label htmlFor="t">Título</label>
        <input id="t" value={title} onChange={(e) => setTitle(e.target.value)} />
      </div>
      <div style={{ marginTop: "0.75rem" }}>
        <label htmlFor="b">Cuerpo</label>
        <input id="b" value={body} onChange={(e) => setBody(e.target.value)} />
      </div>

      <div className="actions">
        <button type="button" className="btn" disabled={loading} onClick={run}>
          {loading ? "Enviando…" : "Ejecutar notify"}
        </button>
      </div>

      {err && <div className="err">{err}</div>}

      {data && data.resultados && (
        <div className="results">
          <p className="hint" style={{ marginBottom: "1rem" }}>
            Procesados <strong>{data.total}</strong> cliente(s); un <code>registro</code> por destinatario.
          </p>
          {data.resultados.map((r) => (
            <details
              key={r.cliente_id}
              className="notify-cliente-block"
              style={{ marginBottom: "1rem", border: "1px solid var(--border)", borderRadius: 8, padding: "0.5rem 0.75rem" }}
              open={data.total <= 3}
            >
              <summary style={{ cursor: "pointer", fontWeight: 600 }}>
                #{r.cliente_id} {r.cliente_nombre || "(sin nombre)"} · registro #{r.registro_id}
              </summary>
              {r.meta && (
                <div
                  className={r.meta.correo_por_smtp_real ? "meta-ok" : "meta-warn"}
                  style={{
                    marginTop: "0.75rem",
                    padding: "0.75rem 1rem",
                    borderRadius: 8,
                    fontSize: "0.88rem",
                    border: "1px solid var(--border)",
                  }}
                >
                  <strong>Correo:</strong> <code>{r.meta.destino_email ?? "(ninguno)"}</code>
                  {" · "}
                  {r.meta.correo_por_smtp_real ? (
                    <>SMTP real.</>
                  ) : (
                    <>
                      simulado. {r.meta.motivo_email_simulado}
                    </>
                  )}
                  {r.meta.destino_sms != null && r.meta.destino_sms !== "" && (
                    <>
                      {" "}
                      <strong>SMS:</strong> <code>{r.meta.destino_sms}</code>
                    </>
                  )}
                  {r.meta.sin_restriccion_horaria && (
                    <>
                      {" "}
                      <strong>Horas quietas:</strong> omitidas (modo prueba).
                    </>
                  )}
                </div>
              )}
              <h4 style={{ marginTop: "0.75rem", marginBottom: "0.5rem" }}>Canales</h4>
              <div className="channel-list">
                {r.channels.map((c) => {
                  const blocked = !c.allowed_by_filters;
                  return (
                    <div key={c.channel} className="channel-pill">
                      <strong>{c.channel}</strong>
                      <span className={"badge " + (c.sent ? "ok" : blocked ? "skip" : "fail")}>
                        {c.sent ? "Enviado" : blocked ? "Filtrado" : "—"}
                      </span>
                    </div>
                  );
                })}
              </div>
              <p className="hint" style={{ marginTop: "0.5rem" }}>
                Orden: {r.order_sent.length ? r.order_sent.join(" → ") : "ninguno"}
              </p>
              {r.delivery && r.delivery.length > 0 && (
                <>
                  <h4 style={{ marginTop: "0.75rem" }}>Entrega</h4>
                  <ul className="delivery-list">
                    {r.delivery.map((d, i) => (
                      <li key={i}>
                        <strong>{d.channel}</strong>: {d.detail}
                        {d.ok === false && <span className="badge fail"> error</span>}
                      </li>
                    ))}
                  </ul>
                </>
              )}
            </details>
          ))}
        </div>
      )}
    </section>
  );
}

/** Misma lógica que `_ex2_format_filter_log` en el servidor (texto del cuadro de vacíos). */
function formatEx2FilterLogFromClaims(transformed: unknown[]): string {
  const blocks: string[] = [];
  for (const row of transformed) {
    if (row === null || typeof row !== "object") continue;
    const o = row as Record<string, unknown>;
    const meta = o.meta;
    if (!meta || typeof meta !== "object") continue;
    const vacios = (meta as Record<string, unknown>).vacios_omitidos;
    if (!Array.isArray(vacios) || vacios.length === 0) continue;
    const sid = o.idSiniestro ?? "?";
    const lines = vacios.map((p) => `  • ${String(p)}`).join("\n");
    blocks.push(`idSiniestro=${sid} (${vacios.length} campo(s)):\n${lines}`);
  }
  if (blocks.length === 0) return "";
  return (
    'Filtrado de vacíos (strings "" y null eliminados en todo el JSON):\n\n' + blocks.join("\n\n")
  );
}

function combineEx2ErrorLog(pipelineErrors: string | null | undefined, filterPart: string): string {
  const errPart = (pipelineErrors ?? "").trim();
  if (errPart && filterPart) {
    return `=== Errores ===\n${errPart}\n\n=== Detalle del filtrado ===\n${filterPart}`;
  }
  if (errPart) return errPart;
  if (filterPart) return filterPart;
  return "(sin errores ni campos vacíos que filtrar en los siniestros que pasaron el pipeline)";
}

/** Consume `POST /api/ex2/pipeline/stream` (NDJSON) sin cargar todo el body como JSON de una vez. */
async function parseEx2PipelineNdjsonStream(res: Response): Promise<{
  transformedClaims: unknown[];
  windows: unknown[];
  pipelineErrorsRaw: string | null;
}> {
  const reader = res.body?.getReader();
  if (!reader) throw new Error("La respuesta no trae cuerpo en streaming");
  const dec = new TextDecoder();
  let carry = "";
  const transformedClaims: unknown[] = [];
  const windows: unknown[] = [];
  let pipelineErrorsRaw: string | null = null;

  const consumeLine = (line: string) => {
    const t = line.trim();
    if (!t) return;
    let ev: { kind?: string; data?: unknown };
    try {
      ev = JSON.parse(t) as { kind?: string; data?: unknown };
    } catch {
      return;
    }
    if (ev.kind === "claim" && ev.data !== undefined) transformedClaims.push(ev.data);
    else if (ev.kind === "window" && ev.data !== undefined) windows.push(ev.data);
    else if (ev.kind === "pipeline_errors") {
      pipelineErrorsRaw =
        typeof ev.data === "string" ? ev.data : ev.data == null ? null : String(ev.data);
    }
  };

  for (;;) {
    const { done, value } = await reader.read();
    carry += dec.decode(value ?? new Uint8Array(), { stream: !done });
    const parts = carry.split("\n");
    carry = parts.pop() ?? "";
    for (const p of parts) consumeLine(p);
    if (done) break;
  }
  if (carry.trim()) consumeLine(carry);

  return { transformedClaims, windows, pipelineErrorsRaw };
}

function PanelEx2() {
  const [json, setJson] = useState(SAMPLE_CLAIMS);
  const [loading, setLoading] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [windows, setWindows] = useState<unknown[] | null>(null);
  const [transformedClaims, setTransformedClaims] = useState<unknown[] | null>(null);
  const [errorLog, setErrorLog] = useState<string | null>(null);
  const [lastMode, setLastMode] = useState<"json" | "stream" | null>(null);

  const run = useCallback(async () => {
    setLoading(true);
    setErr(null);
    setWindows(null);
    setTransformedClaims(null);
    setErrorLog(null);
    setLastMode("json");
    try {
      const raw = JSON.parse(json) as unknown;
      const claims = Array.isArray(raw)
        ? raw
        : raw !== null && typeof raw === "object"
          ? [raw as Record<string, unknown>]
          : null;
      if (claims === null) throw new Error("El JSON debe ser un objeto de siniestro o un array de ellos");
      const res = await fetch(`${API}/api/ex2/pipeline`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ claims }),
      });
      if (!res.ok) throw new Error(await res.text());
      const out = (await res.json()) as {
        transformed_claims: unknown[];
        windows: unknown[];
        error_log: string;
      };
      setTransformedClaims(Array.isArray(out.transformed_claims) ? out.transformed_claims : []);
      setWindows(out.windows);
      setErrorLog(out.error_log || "(vacío)");
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Error");
    } finally {
      setLoading(false);
    }
  }, [json]);

  const runStream = useCallback(async () => {
    setLoading(true);
    setErr(null);
    setWindows(null);
    setTransformedClaims(null);
    setErrorLog(null);
    setLastMode("stream");
    try {
      const raw = JSON.parse(json) as unknown;
      const claims = Array.isArray(raw)
        ? raw
        : raw !== null && typeof raw === "object"
          ? [raw as Record<string, unknown>]
          : null;
      if (claims === null) throw new Error("El JSON debe ser un objeto de siniestro o un array de ellos");
      const res = await fetch(`${API}/api/ex2/pipeline/stream`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ claims }),
      });
      if (!res.ok) throw new Error(await res.text());
      const { transformedClaims: tc, windows: w, pipelineErrorsRaw } =
        await parseEx2PipelineNdjsonStream(res);
      setTransformedClaims(tc);
      setWindows(w);
      const filterPart = formatEx2FilterLogFromClaims(tc);
      setErrorLog(combineEx2ErrorLog(pipelineErrorsRaw ?? undefined, filterPart));
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Error");
    } finally {
      setLoading(false);
    }
  }, [json]);

  return (
    <section className="card">
      <h2>Ejercicio 2 — Pipeline de siniestros (generadores)</h2>

      <label htmlFor="ev">JSON: un siniestro (objeto) o varios (array de objetos)</label>
      <textarea id="ev" value={json} onChange={(e) => setJson(e.target.value)} spellCheck={false} />

      <div className="actions" style={{ flexWrap: "wrap", gap: "0.5rem" }}>
        <button type="button" className="btn" disabled={loading} onClick={run}>
          {loading ? "Procesando…" : "Ejecutar pipeline (JSON)"}
        </button>
        <button type="button" className="btn btn-ghost" disabled={loading} onClick={runStream}>
          {loading ? "Procesando…" : "NDJSON stream"}
        </button>
        {lastMode && !loading && (
          <span className="hint" style={{ alignSelf: "center" }}>
            Última ejecución: {lastMode === "stream" ? "stream lazy" : "JSON único"}
          </span>
        )}
      </div>

      {err && <div className="err">{err}</div>}

      {(transformedClaims !== null || windows || errorLog) && (
        <>
          {transformedClaims !== null && (
            <div className="results" style={{ marginTop: "1rem" }}>
              <h3>Tras filtros, limpieza, fechas UTC y enrich</h3>
              <p className="hint" style={{ marginTop: 0 }}>
                JSON ya sin <code>""</code> ni <code>null</code> en anidados. Revisa{" "}
                <code>meta.vacios_omitidos</code> para la lista de rutas eliminadas. Fechas en ISO y{" "}
                <code>_instante_utc</code>.
              </p>
              <pre className="mono-block scroll-tall">
                {JSON.stringify(transformedClaims, null, 2)}
              </pre>
            </div>
          )}
          <div className="results split" style={{ marginTop: "1rem" }}>
            <div>
              <h3>Ventanas 5 min (UTC)</h3>
              <pre className="mono-block">{windows ? JSON.stringify(windows, null, 2) : "—"}</pre>
            </div>
            <div>
              <h3>Log pipeline (errores + filtrado de vacíos)</h3>
              <pre className="mono-block">{errorLog ?? "—"}</pre>
            </div>
          </div>
        </>
      )}
    </section>
  );
}

function PanelEx3() {
  const cacheRef = useRef<TTLCache | null>(null);
  if (!cacheRef.current) cacheRef.current = new TTLCache({ maxSize: 4 });
  const cache = cacheRef.current;
  const [key, setKey] = useState("demo:key");
  const [ttlMs, setTtlMs] = useState(60_000);
  const [val, setVal] = useState("hola");
  const [log, setLog] = useState<string[]>([]);
  const push = useCallback((s: string) => {
    setLog((prev) => [...prev.slice(-12), `${new Date().toISOString().slice(11, 19)}  ${s}`]);
  }, []);

  const doGet = () => {
    const g = cache.get(key);
    push(`get("${key}") → ${g === null ? "null" : JSON.stringify(g)}`);
  };

  const doSet = () => {
    cache.set(key, val, ttlMs);
    push(`set("${key}", ${JSON.stringify(val)}, ttl=${ttlMs}ms)`);
  };

  const doFetchRace = async () => {
    let n = 0;
    const p1 = cache.getOrFetch(
      "race:weather",
      async () => {
        n += 1;
        await new Promise((r) => setTimeout(r, 400));
        return { ok: true, n };
      },
      30_000,
    );
    const p2 = cache.getOrFetch("race:weather", async () => ({ bad: true }), 30_000);
    const [a, b] = await Promise.all([p1, p2]);
    push(`2× getOrFetch misma clave → ${JSON.stringify(a)} y ${JSON.stringify(b)} (fetchFn debió ejecutarse 1 vez: n=${(a as { n?: number }).n})`);
  };

  return (
    <section className="card">
      <h2>Ejercicio 3 — TTLCache</h2>
      <p className="hint">
        Código importado desde <code>ejercicio_3_ttl_cache.mjs</code>. Prueba get / set y carrera en{" "}
        <code>getOrFetch</code>.
      </p>

      <div className="grid2">
        <div>
          <label htmlFor="k">Clave</label>
          <input id="k" value={key} onChange={(e) => setKey(e.target.value)} />
        </div>
        <div>
          <label htmlFor="ttl">TTL (ms)</label>
          <input
            id="ttl"
            type="number"
            min={1000}
            step={1000}
            value={ttlMs}
            onChange={(e) => setTtlMs(Number(e.target.value))}
          />
        </div>
      </div>
      <div style={{ marginTop: "0.75rem" }}>
        <label htmlFor="v">Valor (set)</label>
        <input id="v" value={val} onChange={(e) => setVal(e.target.value)} />
      </div>

      <div className="actions">
        <button type="button" className="btn" onClick={doSet}>
          set
        </button>
        <button type="button" className="btn btn-ghost" onClick={doGet}>
          get
        </button>
        <button type="button" className="btn btn-ghost" onClick={() => void doFetchRace()}>
          probar thundering herd
        </button>
      </div>

      <div className="results">
        <h3>Bitácora</h3>
        <pre className="mono-block">{log.length ? log.join("\n") : "Sin acciones aún."}</pre>
      </div>
    </section>
  );
}
