"use client";

import { useEffect, useState } from "react";

import {
  API_URL,
  downloadExampleFile,
  type Optimization,
  optimizePortfolio,
} from "../lib/api";
import { CsvPreview } from "./csv-preview";

const NO_RISK_LIMIT = 1; // 1 means 100%

type RiskRange = { min: number; max: number };

export default function Home() {
  const [file, setFile] = useState<File | null>(null);
  const [maxWeight, setMaxWeight] = useState("0.15");
  const [riskLevel, setRiskLevel] = useState("");
  const [range, setRange] = useState<RiskRange | null>(null);
  const [result, setResult] = useState<Optimization | null>(null);
  const [error, setError] = useState("");
  const [loadingRange, setLoadingRange] = useState(false);
  const [optimizing, setOptimizing] = useState(false);

  // The valid risk range depends on the file and on max_weight, so it is
  // requested again every time one of them changes.
  useEffect(() => {
    if (!file || !isValidWeight(maxWeight)) return;

    let outdated = false;
    const timer = setTimeout(async () => {
      setLoadingRange(true);
      try {
        const { metrics } = await optimizePortfolio(
          file,
          NO_RISK_LIMIT,
          Number(maxWeight),
        );
        if (outdated) return;
        const newRange = toRange(metrics);
        setRange(newRange);
        // Start in the middle of the range, unless the user already chose a risk.
        setRiskLevel((current) => current || middle(newRange));
      } catch (error) {
        if (!outdated) setError((error as Error).message);
      } finally {
        if (!outdated) setLoadingRange(false);
      }
    }, 400); // wait until the user stops typing

    return () => {
      outdated = true;
      clearTimeout(timer);
    };
  }, [file, maxWeight]);

  function clearResults() {
    setResult(null);
    setError("");
  }

  function changeFile(newFile: File | null) {
    setFile(newFile);
    setRange(null);
    setRiskLevel("");
    setLoadingRange(false);
    clearResults();
  }

  async function loadExample() {
    try {
      changeFile(await downloadExampleFile());
    } catch (error) {
      setError((error as Error).message);
    }
  }

  function changeMaxWeight(value: string) {
    setMaxWeight(value);
    setRange(null);
    setLoadingRange(false);
    clearResults();
  }

  function changeRiskLevel(value: string) {
    setRiskLevel(value);
    clearResults();
  }

  async function submit(event: React.FormEvent) {
    event.preventDefault();
    if (!file) return;

    clearResults();
    setOptimizing(true);
    try {
      setResult(await optimizePortfolio(file, Number(riskLevel), Number(maxWeight)));
    } catch (error) {
      setError((error as Error).message);
    } finally {
      setOptimizing(false);
    }
  }

  const risk = Number(riskLevel);
  const riskTooLow = range !== null && riskLevel !== "" && risk < range.min;
  const riskAboveMax = range !== null && risk > range.max;
  const canSubmit = range !== null && riskLevel !== "" && !riskTooLow;

  return (
    <main className="mx-auto max-w-4xl px-5 py-12">
      <h1 className="text-4xl font-medium tracking-tight">Portfolio Optimizer</h1>
      <p className="mt-3 text-sm break-words text-muted">
        API:{" "}
        <a href={`${API_URL}/docs`} className="text-accent hover:underline">
          {API_URL}/optimize-portfolio
        </a>
      </p>
      <p className="mt-2 text-lg text-muted">
        Find the highest expected return within the risk you accept.
      </p>

      <div className="mt-10 grid items-start gap-6 md:grid-cols-2">
        <form onSubmit={submit} className="rounded-3xl bg-surface p-6">
          {/* Locked while optimizing, so the result always matches the inputs. */}
          <fieldset disabled={optimizing} className="space-y-6">
            <div>
              <p className="mb-2 font-medium">Daily returns (CSV)</p>
              <div className="flex items-center gap-3 text-sm">
                <label className="cursor-pointer rounded-xl bg-accent-soft px-4 py-2.5 font-medium text-accent has-focus-visible:outline-2">
                  Choose file
                  <input
                    type="file"
                    accept=".csv"
                    className="sr-only"
                    // Allow choosing the same file again after removing it.
                    onClick={(event) => (event.currentTarget.value = "")}
                    onChange={(event) => changeFile(event.target.files?.[0] ?? null)}
                  />
                </label>
                <span className="truncate">{file?.name ?? "No file chosen"}</span>
                {file && (
                  <>
                    <CsvPreview file={file} />
                    <button
                      type="button"
                      onClick={() => changeFile(null)}
                      aria-label="Remove file"
                      title="Remove file"
                      className="cursor-pointer text-2xl leading-none text-muted hover:text-danger"
                    >
                      ×
                    </button>
                  </>
                )}
              </div>
              <button
                type="button"
                onClick={loadExample}
                className="mt-3 cursor-pointer text-sm text-accent hover:underline"
              >
                Load example file
              </button>
            </div>

            <Field
              label="Maximum weight per asset"
              hint={
                isValidWeight(maxWeight)
                  ? `At most ${percent(Number(maxWeight))} in a single asset.`
                  : "Enter a value above 0 and up to 1. For example, 0.15 is 15%."
              }
            >
              <input
                type="number"
                step="any"
                className={INPUT_STYLE}
                value={maxWeight}
                onChange={(event) => changeMaxWeight(event.target.value)}
              />
            </Field>

            <Field
              label="Maximum risk"
              hint={
                range
                  ? `${percent(risk)} average loss on the worst 5% of days. With this file it can go from ${range.min} to ${range.max}.`
                  : "Average loss on the worst 5% of days. Upload a file to see its range."
              }
            >
              <input
                type="number"
                step="any"
                className={INPUT_STYLE}
                value={riskLevel}
                disabled={!range}
                onChange={(event) => changeRiskLevel(event.target.value)}
              />
            </Field>

            {riskTooLow && (
              <Alert>
                The risk is too low. With at most {percent(Number(maxWeight))} per asset,
                the safest portfolio already has a risk of {percent(range.min)}. Increase
                the maximum risk or the maximum weight.
              </Alert>
            )}

            {riskAboveMax && (
              <p role="status" className="rounded-xl bg-accent-soft p-4 text-sm">
                Above {percent(range.max)} the portfolio stays the same: no other one has a
                higher expected return.
              </p>
            )}

            <button
              disabled={!canSubmit}
              className="w-full cursor-pointer rounded-xl bg-accent py-3 font-medium text-white hover:bg-accent-dark disabled:cursor-not-allowed disabled:bg-line disabled:text-muted"
            >
              Optimize
            </button>
          </fieldset>
        </form>

        <section className="rounded-3xl border border-line p-6">
          {loadingRange || optimizing ? (
            <p role="status" className="text-muted">
              Calculating… The first request can take about a minute.
            </p>
          ) : error ? (
            <Alert>{error}</Alert>
          ) : result ? (
            <Result result={result} />
          ) : (
            <p className="text-muted">Your optimal portfolio will appear here.</p>
          )}
        </section>
      </div>
    </main>
  );
}

const INPUT_STYLE =
  "w-full rounded-xl border border-line bg-white px-4 py-2.5 disabled:text-muted";

type FieldProps = { label: string; hint: string; children: React.ReactNode };

function Field({ label, hint, children }: FieldProps) {
  return (
    <label className="block">
      <span className="mb-2 block font-medium">{label}</span>
      {children}
      <span className="mt-2 block text-sm text-muted">{hint}</span>
    </label>
  );
}

function Alert({ children }: { children: React.ReactNode }) {
  return (
    <p role="alert" className="rounded-xl bg-danger-soft p-4 text-sm text-danger">
      {children}
    </p>
  );
}

function Result({ result }: { result: Optimization }) {
  const [view, setView] = useState("Chart");
  const assets = Object.entries(result.optimal_portfolio).sort(
    ([, weightA], [, weightB]) => weightB - weightA,
  );
  const largestWeight = assets[0][1];

  return (
    <>
      <div className="flex flex-wrap items-center justify-between gap-3">
        <h2 className="text-2xl font-medium tracking-tight">Optimal portfolio</h2>
        <div className="flex rounded-full bg-surface p-1 text-sm font-medium">
          {["Chart", "Table"].map((option) => (
            <button
              key={option}
              aria-pressed={view === option}
              className="cursor-pointer rounded-full px-3 py-1 text-muted aria-pressed:bg-accent-soft aria-pressed:text-accent"
              onClick={() => setView(option)}
            >
              {option}
            </button>
          ))}
        </div>
      </div>

      <dl className="my-6 grid grid-cols-2 gap-4">
        <div>
          <dt className="text-sm text-muted">Past annual return</dt>
          <dd className="text-3xl font-medium text-accent">
            {percent(result.metrics.annual_return)}
          </dd>
        </div>
        <div>
          <dt className="text-sm text-muted">Risk</dt>
          <dd className="text-3xl font-medium">{percent(result.metrics.risk)}</dd>
        </div>
      </dl>

      {view === "Table" ? (
        <table className="w-full text-sm">
          <thead className="text-muted">
            <tr className="border-b border-line">
              <th className="py-2 text-left font-normal">Asset</th>
              <th className="py-2 text-right font-normal">Weight</th>
              <th className="py-2 text-right font-normal">Annual return</th>
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {assets.map(([ticker, weight]) => (
              <tr key={ticker} className="border-b border-line">
                <td className="py-2">{ticker}</td>
                <td className="py-2 text-right font-medium">{percent(weight)}</td>
                <td className="py-2 text-right">
                  {percent(result.metrics.asset_returns[ticker])}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      ) : (
        <ul className="space-y-3">
          {assets.map(([ticker, weight]) => (
            <li key={ticker}>
              <div className="flex justify-between text-sm">
                <span>{ticker}</span>
                <span className="font-medium tabular-nums">{percent(weight)}</span>
              </div>
              <div
                className="mt-1 h-1.5 rounded-full bg-accent"
                style={{ width: `${(weight / largestWeight) * 100}%` }}
              />
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function isValidWeight(value: string): boolean {
  return Number(value) > 0 && Number(value) <= 1;
}

// Round both limits up to 4 decimals, so the minimum shown is always valid.
function toRange(metrics: Optimization["metrics"]): RiskRange {
  const roundUp = (value: number) => Math.ceil(value * 10_000) / 10_000;
  return { min: roundUp(metrics.min_risk), max: roundUp(metrics.max_risk) };
}

function middle(range: RiskRange): string {
  return ((range.min + range.max) / 2).toFixed(4);
}

function percent(value: number): string {
  return `${(value * 100).toFixed(2)}%`;
}
