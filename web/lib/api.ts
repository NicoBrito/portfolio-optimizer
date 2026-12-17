export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ??
  "https://portfolio-optimizer-api-1s2o.onrender.com";

const EXAMPLE_FILE_URL =
  "https://raw.githubusercontent.com/NicoBrito/portfolio-optimizer/master/data/returns.csv";

export async function downloadExampleFile(): Promise<File> {
  const response = await fetch(EXAMPLE_FILE_URL).catch(() => null);
  if (!response?.ok) throw new Error("The example file could not be loaded.");
  return new File([await response.blob()], "returns.csv");
}

export type Optimization = {
  optimal_portfolio: Record<string, number>;
  metrics: {
    annual_return: number;
    asset_returns: Record<string, number>;
    risk: number;
    min_risk: number;
    max_risk: number;
  };
};

export async function optimizePortfolio(
  file: File,
  riskLevel: number,
  maxWeight: number,
): Promise<Optimization> {
  const form = new FormData();
  form.append("file", file);
  form.append("risk_level", String(riskLevel));
  form.append("max_weight", String(maxWeight));

  let response: Response;
  try {
    response = await fetch(`${API_URL}/optimize-portfolio/details`, {
      method: "POST",
      body: form,
    });
  } catch {
    throw new Error("The service could not be reached. Please try again.");
  }

  if (!response.ok) throw new Error(await readError(response));
  return response.json();
}

async function readError(response: Response): Promise<string> {
  const body = await response.json().catch(() => null);
  // Our own errors are a text. FastAPI reports invalid parameters as a list.
  if (typeof body?.detail === "string") return body.detail;
  return body?.detail?.[0]?.msg ?? "The service failed. Please try again.";
}
