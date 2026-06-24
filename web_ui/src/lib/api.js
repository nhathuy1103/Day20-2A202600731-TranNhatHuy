const jsonHeaders = { "Content-Type": "application/json" };

export async function compareSystems({ query, provider }) {
  const response = await fetch("/api/compare", {
    method: "POST",
    headers: jsonHeaders,
    body: JSON.stringify({ query, provider }),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Compare request failed");
  return data;
}

export async function runCheckSuite({ provider }) {
  const response = await fetch("/api/kiem-tra", {
    method: "POST",
    headers: jsonHeaders,
    body: JSON.stringify({ provider }),
  });
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Check suite failed");
  return data;
}

export async function fetchReport() {
  const response = await fetch("/api/report");
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "Report request failed");
  return data.markdown || "";
}
