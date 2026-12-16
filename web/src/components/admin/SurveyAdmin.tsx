"use client";
import { collection, getDocs, getFirestore, limit, orderBy, query } from "firebase/firestore";
import { useCallback, useEffect, useMemo, useState } from "react";
import { firebaseApp } from "@/lib/firebase";
import SURVEY from "@/lib/survey.json";
import s from "./admin.module.css";

type Q = (typeof SURVEY.questions)[number] & { options?: string[] };
const QUESTIONS = SURVEY.questions as Q[];
const DAY = 864e5;
const SOURCE_NAMES: Record<string, string> = {
  ig: "Instagram", fb: "Facebook", x: "X", web: "Website", app: "Android app", wa: "WhatsApp", email: "Email",
};

type Resp = {
  id: string;
  at: number;
  source: string;
  email: string;
  digest: boolean;
  submissions: number;
  answers: Record<string, string | string[]>;
  others: Record<string, string>;
};

function millis(v: unknown): number {
  if (v && typeof v === "object" && "toMillis" in v && typeof (v as { toMillis: unknown }).toMillis === "function") {
    return (v as { toMillis: () => number }).toMillis();
  }
  const t = Date.parse(String(v ?? ""));
  return Number.isFinite(t) ? t : 0;
}

/** a***@gmail.com: enough to tell people apart without showing the address on screen. */
function mask(email: string): string {
  const [user, host] = email.split("@");
  return host ? `${user.slice(0, 1)}***@${host}` : "—";
}

function when(t: number): string {
  return t
    ? new Date(t).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "numeric", minute: "2-digit", timeZone: "Asia/Kolkata" })
    : "—";
}

function csv(rows: Resp[]): string {
  const head = ["submitted_at", "source", "email", "weekly_digest", "times_sent", ...QUESTIONS.map((q) => q.id)];
  const cell = (v: unknown) => `"${String(v ?? "").replace(/"/g, '""')}"`;
  const lines = rows.map((r) =>
    [
      new Date(r.at).toISOString(),
      r.source,
      r.email,
      r.digest ? "yes" : "no",
      r.submissions,
      ...QUESTIONS.map((q) => {
        const v = r.answers[q.id];
        const list = Array.isArray(v) ? v.join("; ") : (v ?? "");
        return r.others[q.id] ? `${list} (Other: ${r.others[q.id]})` : list;
      }),
    ]
      .map(cell)
      .join(","),
  );
  return [head.map(cell).join(","), ...lines].join("\n");
}

function Bars({ items, total }: { items: [string, number][]; total: number }) {
  const max = Math.max(1, ...items.map(([, n]) => n));
  return (
    <ul className={s.bars}>
      {items.map(([label, n]) => (
        <li key={label}>
          <span className={s.barLabel}>{label}</span>
          <span className={s.barTrack}>
            <span className={s.barFill} style={{ width: `${(n / max) * 100}%` }} />
          </span>
          <span className={s.barNum}>
            {n}
            <small> · {total ? Math.round((n / total) * 100) : 0}%</small>
          </span>
        </li>
      ))}
    </ul>
  );
}

/** Survey results: who answered, from where, and what they want. Owner only (Firestore rules). */
export function SurveyAdmin() {
  const [rows, setRows] = useState<Resp[]>([]);
  const [busy, setBusy] = useState(true);
  const [err, setErr] = useState("");
  const [now, setNow] = useState(0);
  const [showEmails, setShowEmails] = useState(false);

  const load = useCallback(async () => {
    setBusy(true);
    setErr("");
    try {
      const db = getFirestore(firebaseApp());
      const snap = await getDocs(query(collection(db, "survey_responses"), orderBy("submitted_at", "desc"), limit(2000)));
      setNow(Date.now());
      setRows(
        snap.docs.map((d) => {
          const x = d.data();
          return {
            id: d.id,
            at: millis(x.submitted_at),
            source: String(x.source ?? "web"),
            email: String(x.email ?? ""),
            digest: x.digest_optin === true,
            submissions: Number(x.submissions ?? 1),
            answers: (x.answers as Resp["answers"]) ?? {},
            others: (x.others as Resp["others"]) ?? {},
          };
        }),
      );
    } catch (e) {
      setErr(e instanceof Error ? e.message : "Could not load survey responses");
    } finally {
      setBusy(false);
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial data load
    void load();
  }, [load]);

  const stats = useMemo(() => {
    const total = rows.length;
    const sources = new Map<string, number>();
    for (const r of rows) sources.set(r.source, (sources.get(r.source) ?? 0) + 1);
    // Last 14 days, India time, oldest first.
    const dayKey = (t: number) => new Date(t + 5.5 * 36e5).toISOString().slice(0, 10);
    const days: [string, number][] = [];
    for (let i = 13; i >= 0; i--) {
      const k = dayKey(now - i * DAY);
      days.push([k, rows.filter((r) => dayKey(r.at) === k).length]);
    }
    const perQuestion = QUESTIONS.map((q) => {
      const counts = new Map<string, number>();
      let answered = 0;
      const texts: string[] = [];
      for (const r of rows) {
        const v = r.answers[q.id];
        if (q.type === "text") {
          if (typeof v === "string" && v.trim()) texts.push(v.trim());
          continue;
        }
        const list = Array.isArray(v) ? v : v ? [v] : [];
        if (list.length) answered++;
        for (const o of list) counts.set(o, (counts.get(o) ?? 0) + 1);
      }
      const order = q.options ?? [...counts.keys()];
      const items = order.map((o) => [o, counts.get(o) ?? 0] as [string, number]).sort((a, b) => b[1] - a[1]);
      return { q, answered, items, texts };
    });
    return {
      total,
      week: rows.filter((r) => r.at > now - 7 * DAY).length,
      today: rows.filter((r) => r.at > now - DAY).length,
      digest: rows.filter((r) => r.digest).length,
      sources: [...sources.entries()].sort((a, b) => b[1] - a[1]).map(([k, n]) => [SOURCE_NAMES[k] ?? k, n] as [string, number]),
      days,
      perQuestion,
    };
  }, [rows, now]);

  function download() {
    const blob = new Blob([csv(rows)], { type: "text/csv;charset=utf-8" });
    const a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = `cartcrush-survey-${new Date().toISOString().slice(0, 10)}.csv`;
    a.click();
    URL.revokeObjectURL(a.href);
  }

  const maxDay = Math.max(1, ...stats.days.map(([, n]) => n));

  return (
    <section className={s.surveyWrap}>
      <div className={s.toolbar}>
        <p className={s.muted} style={{ marginRight: "auto" }}>
          Answers from cartcrush.in/survey. One row per email; sending again replaces the answers.
        </p>
        <button type="button" className={`${s.secondary} ${s.small}`} onClick={() => void load()} disabled={busy}>
          {busy ? "Loading…" : "Refresh"}
        </button>
        <button type="button" className={`${s.secondary} ${s.small}`} onClick={download} disabled={!rows.length}>
          Export CSV
        </button>
      </div>
      {err && <p className={s.error}>{err}</p>}

      <div className={s.kpis}>
        <div className={s.kpi}>
          <span>Responses</span>
          <b>{busy ? "…" : stats.total}</b>
          <small>all time</small>
        </div>
        <div className={`${s.kpi} ${s.kpiAccent}`}>
          <span>Last 7 days</span>
          <b>{busy ? "…" : stats.week}</b>
          <small>{busy ? "" : `${stats.today} in the last 24 h`}</small>
        </div>
        <div className={s.kpi}>
          <span>Weekly digest</span>
          <b>{busy ? "…" : stats.digest}</b>
          <small>opted in by email</small>
        </div>
        <div className={s.kpi}>
          <span>Top source</span>
          <b style={{ fontSize: 20 }}>{busy ? "…" : (stats.sources[0]?.[0] ?? "—")}</b>
          <small>where people came from</small>
        </div>
      </div>

      {!busy && !rows.length && !err && <p className={s.muted}>No responses yet.</p>}

      {rows.length > 0 && (
        <>
          <div className={s.surveyGrid}>
            <div className={s.card}>
              <p className={s.section}>Responses per day (last 14 days)</p>
              <div className={s.days} role="img" aria-label="Responses per day for the last 14 days">
                {stats.days.map(([d, n]) => (
                  <div key={d} className={s.dayCol} title={`${d}: ${n}`}>
                    <span className={s.dayNum}>{n || ""}</span>
                    <span className={s.dayBar} style={{ height: `${(n / maxDay) * 100}%` }} />
                    <span className={s.dayLabel}>{Number(d.slice(8))}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className={s.card}>
              <p className={s.section}>Where they came from</p>
              <Bars items={stats.sources} total={stats.total} />
            </div>
          </div>

          <div className={s.surveyGrid}>
            {stats.perQuestion.map(({ q, answered, items, texts }) => (
              <div key={q.id} className={s.card}>
                <p className={s.section}>{q.title}</p>
                {q.type === "text" ? (
                  texts.length ? (
                    <ul className={s.texts}>
                      {texts.slice(0, 30).map((t, i) => (
                        <li key={i}>{t}</li>
                      ))}
                    </ul>
                  ) : (
                    <p className={s.hint}>No answers yet (optional question).</p>
                  )
                ) : (
                  <>
                    <Bars items={items} total={answered} />
                    <p className={s.hint}>
                      {answered} answered{q.type === "multi" ? " · people could pick more than one" : ""}
                    </p>
                  </>
                )}
              </div>
            ))}
          </div>

          <div className={s.card}>
            <div className={s.toolbar}>
              <p className={s.section} style={{ margin: 0, marginRight: "auto" }}>
                Latest responses
              </p>
              <label className={s.hint} style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <input type="checkbox" checked={showEmails} onChange={(e) => setShowEmails(e.target.checked)} /> Show
                full emails
              </label>
            </div>
            <div className={s.tableWrap}>
              <table className={s.table}>
                <thead>
                  <tr>
                    <th>When</th>
                    <th>From</th>
                    <th>Email</th>
                    <th>Shops for</th>
                    <th>Budget</th>
                    <th>Digest</th>
                  </tr>
                </thead>
                <tbody>
                  {rows.slice(0, 100).map((r) => (
                    <tr key={r.id}>
                      <td>{when(r.at)}</td>
                      <td>{SOURCE_NAMES[r.source] ?? r.source}</td>
                      <td>{showEmails ? r.email : mask(r.email)}</td>
                      <td>{([] as string[]).concat(r.answers.categories ?? []).join(", ")}</td>
                      <td>{String(r.answers.budget ?? "")}</td>
                      <td>{r.digest ? "Yes" : "—"}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
