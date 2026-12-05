"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import SURVEY from "@/lib/survey.json";
import s from "./survey.module.css";

type Q = (typeof SURVEY.questions)[number] & { max?: number; other?: boolean; maxLength?: number; placeholder?: string };
const QUESTIONS = SURVEY.questions as Q[];
const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
/** One screen per question, then a last screen for the email. */
const STEPS = QUESTIONS.length + 1;
const EMAIL_STEP = QUESTIONS.length;
/** Milliseconds since the survey opened (a bot check on the server: real people take a while). */
const clock = () => Date.now();

type Answers = Record<string, string | string[]>;

export default function SurveyForm() {
  const [answers, setAnswers] = useState<Answers>({});
  const [others, setOthers] = useState<Record<string, string>>({});
  const [email, setEmail] = useState("");
  const [consent, setConsent] = useState(false);
  const [digest, setDigest] = useState(false);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [status, setStatus] = useState<"idle" | "sending" | "done">("idle");
  const [formError, setFormError] = useState("");
  const [step, setStep] = useState(0);
  const started = useRef(0);
  const source = useRef("web");
  const trap = useRef<HTMLInputElement>(null);
  const card = useRef<HTMLDivElement>(null);
  const advance = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    started.current = clock();
    const src = new URLSearchParams(window.location.search).get("src") || "";
    if (SURVEY.sources.includes(src)) source.current = src;
    return () => {
      if (advance.current) clearTimeout(advance.current);
    };
  }, []);

  // Each new question gets focus (screen readers announce it) without jumping the page around.
  useEffect(() => {
    card.current?.focus({ preventScroll: true });
  }, [step]);

  const pickedOf = (id: string) => (answers[id] as string[] | undefined) ?? [];

  function questionError(q: Q): string {
    const v = answers[q.id];
    const empty = q.type === "text" ? !String(v ?? "").trim() : q.type === "single" ? !v : !(v as string[] | undefined)?.length;
    return q.required && empty ? "Please answer this question." : "";
  }

  function emailErrors(): Record<string, string> {
    const e: Record<string, string> = {};
    const em = email.trim();
    if (!em) e.email = "Please enter your email.";
    else if (!EMAIL_RE.test(em) || em.length > 254) e.email = "Please enter a valid email address.";
    if (!consent) e.consent = "Please tick the box to agree.";
    return e;
  }

  function go(to: number) {
    if (advance.current) clearTimeout(advance.current);
    setFormError("");
    setStep(Math.max(0, Math.min(STEPS - 1, to)));
    document.getElementById("survey-top")?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function next() {
    const q = QUESTIONS[step];
    const err = questionError(q);
    if (err) return setErrors((e) => ({ ...e, [q.id]: err }));
    go(step + 1);
  }

  function toggle(q: Q, opt: string) {
    setErrors((e) => ({ ...e, [q.id]: "" }));
    if (q.type === "single") {
      setAnswers((a) => ({ ...a, [q.id]: opt }));
      // One tap answers a single-choice question: move on after a beat so the choice is seen.
      if (advance.current) clearTimeout(advance.current);
      advance.current = setTimeout(() => go(step + 1), 350);
      return;
    }
    const cur = pickedOf(q.id);
    if (cur.includes(opt)) return setAnswers((a) => ({ ...a, [q.id]: cur.filter((x) => x !== opt) }));
    if (q.max && cur.length >= q.max) {
      return setErrors((e) => ({ ...e, [q.id]: `Pick up to ${q.max}. Untick one to change.` }));
    }
    setAnswers((a) => ({ ...a, [q.id]: [...cur, opt] }));
  }

  async function submit(ev: React.FormEvent) {
    ev.preventDefault();
    if (step !== EMAIL_STEP) return next();
    setFormError("");
    // Any unanswered required question sends the person back to it.
    const missing = QUESTIONS.findIndex((x) => questionError(x));
    if (missing >= 0) {
      setErrors((e) => ({ ...e, [QUESTIONS[missing].id]: questionError(QUESTIONS[missing]) }));
      return go(missing);
    }
    const e = emailErrors();
    setErrors(e);
    if (Object.values(e).some(Boolean)) return;
    setStatus("sending");
    try {
      const r = await fetch("/api/survey", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          answers: { ...answers, ...Object.fromEntries(Object.entries(others).map(([k, v]) => [`${k}_other`, v])) },
          email: email.trim(),
          consent,
          digest,
          source: source.current,
          website: trap.current?.value || "",
          elapsed: clock() - started.current,
        }),
      });
      const d = await r.json().catch(() => ({}));
      if (r.ok && d.ok) {
        setStatus("done");
        window.scrollTo({ top: 0, behavior: "smooth" });
        return;
      }
      setStatus("idle");
      if (d.field) {
        setErrors({ [d.field]: d.error });
        const at = QUESTIONS.findIndex((x) => x.id === d.field);
        if (at >= 0) go(at);
      } else setFormError(d.error || "Something went wrong. Please try again.");
    } catch {
      setStatus("idle");
      setFormError("Couldn't reach CartCrush. Check your connection and try again.");
    }
  }

  if (status === "done") {
    return (
      <section className={`${s.card} ${s.done}`} aria-live="polite">
        <div className={s.tick} aria-hidden="true">✓</div>
        <h2>Thanks, your answers are in!</h2>
        <p>We&apos;ll use them to pick deals you actually want. Sent it before? Your newest answers replace the old ones.</p>
        <Link href="/" className={s.submit}>
          See today&apos;s best deals →
        </Link>
      </section>
    );
  }

  const q = step < EMAIL_STEP ? QUESTIONS[step] : null;
  const last = step === EMAIL_STEP;
  const pct = Math.round(((step + 1) / STEPS) * 100);
  const skippable = q && !q.required && !String(answers[q.id] ?? "").trim();

  return (
    <form className={s.form} onSubmit={submit} noValidate>
      <div id="survey-top" className={s.progress}>
        <div className={s.progressText}>
          <span>
            Question {step + 1} of {STEPS}
          </span>
          <span>{pct}%</span>
        </div>
        <div
          className={s.bar}
          role="progressbar"
          aria-label="Survey progress"
          aria-valuemin={1}
          aria-valuemax={STEPS}
          aria-valuenow={step + 1}
        >
          <span style={{ width: `${pct}%` }} />
        </div>
      </div>

      <div key={step} ref={card} tabIndex={-1} className={s.step}>
        {q ? (
          <fieldset id={`q-${q.id}`} className={`${s.card} ${errors[q.id] ? s.invalid : ""}`}>
            <legend className={s.legend}>
              <span className={s.num}>{step + 1}</span>
              <span>
                {q.title}
                {q.hint && <span className={s.hint}>{q.hint}</span>}
              </span>
            </legend>
            {q.type === "text" ? (
              <input
                className={s.input}
                type="text"
                maxLength={q.maxLength}
                placeholder={q.placeholder}
                value={String(answers[q.id] ?? "")}
                onChange={(e) => setAnswers((a) => ({ ...a, [q.id]: e.target.value }))}
                aria-label={q.title}
              />
            ) : (
              <div className={s.chips} role={q.type === "single" ? "radiogroup" : "group"}>
                {q.options!.map((opt) => {
                  const on = q.type === "single" ? answers[q.id] === opt : pickedOf(q.id).includes(opt);
                  return (
                    <button
                      key={opt}
                      type="button"
                      role={q.type === "single" ? "radio" : "checkbox"}
                      aria-checked={on}
                      className={`${s.chip} ${on ? s.on : ""}`}
                      onClick={() => toggle(q, opt)}
                    >
                      {opt}
                    </button>
                  );
                })}
              </div>
            )}
            {q.other && pickedOf(q.id).includes("Other") && (
              <input
                className={s.input}
                type="text"
                maxLength={80}
                placeholder={q.id === "stores" ? "Which other app or site?" : "What else?"}
                value={others[q.id] ?? ""}
                onChange={(e) => setOthers((o) => ({ ...o, [q.id]: e.target.value }))}
                aria-label={`Other: ${q.title}`}
              />
            )}
            {errors[q.id] && <p className={s.error}>{errors[q.id]}</p>}
          </fieldset>
        ) : (
          <fieldset id="q-email" className={`${s.card} ${errors.email || errors.consent ? s.invalid : ""}`}>
            <legend className={s.legend}>
              <span className={s.num}>{STEPS}</span>
              <span>
                Last one: your email
                <span className={s.hint}>So each person counts once, and so we can send deals if you want them.</span>
              </span>
            </legend>
            <input
              className={s.input}
              type="email"
              inputMode="email"
              autoComplete="email"
              placeholder="you@example.com"
              value={email}
              onChange={(e) => {
                setEmail(e.target.value);
                setErrors((x) => ({ ...x, email: "" }));
              }}
              aria-label="Your email"
              aria-invalid={!!errors.email}
              required
            />
            {errors.email && <p className={s.error}>{errors.email}</p>}
            <label id="q-consent" className={s.check}>
              <input
                type="checkbox"
                checked={consent}
                onChange={(e) => {
                  setConsent(e.target.checked);
                  setErrors((x) => ({ ...x, consent: "" }));
                }}
              />
              <span>
                I agree that CartCrush can store my answers and email to improve its deals. See our{" "}
                <Link href="/privacy#survey">privacy policy</Link>.
              </span>
            </label>
            {errors.consent && <p className={s.error}>{errors.consent}</p>}
            <label className={s.check}>
              <input type="checkbox" checked={digest} onChange={(e) => setDigest(e.target.checked)} />
              <span>Also email me a weekly deals digest (optional).</span>
            </label>
          </fieldset>
        )}
      </div>

      {/* Hidden from people; bots tend to fill it in. */}
      <input ref={trap} className={s.trap} type="text" name="website" tabIndex={-1} autoComplete="off" aria-hidden="true" />

      {formError && (
        <p className={s.formError} role="alert">
          {formError}
        </p>
      )}

      <div className={s.nav}>
        {step > 0 ? (
          <button type="button" className={s.back} onClick={() => go(step - 1)}>
            ← Back
          </button>
        ) : (
          <span />
        )}
        <button className={s.submit} type="submit" disabled={status === "sending"}>
          {last ? (status === "sending" ? "Sending…" : "Send my answers") : skippable ? "Skip →" : "Next →"}
        </button>
      </div>
      {last && <p className={s.note}>We never sell or share your email. You can ask us to delete your answers at any time.</p>}
    </form>
  );
}
