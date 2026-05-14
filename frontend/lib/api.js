const API_BASE = process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, options);
  if (!res.ok) {
    let detail = `Request failed with ${res.status}`;
    try {
      const payload = await res.json();
      detail = payload.detail || detail;
    } catch {}
    throw new Error(detail);
  }
  return res.json();
}

export function staticUrl(path) {
  if (!path) return "";
  return path.startsWith("http") ? path : `${API_BASE}${path}`;
}

export async function getModelInfo() {
  return request("/api/system/model");
}

export async function createJob() {
  return request("/api/jobs/create", { method: "POST" });
}

export async function uploadZip(jobId, file) {
  const form = new FormData();
  form.append("file", file);
  return request(`/api/jobs/${jobId}/upload`, { method: "POST", body: form });
}

export async function processJob(jobId) {
  return request(`/api/jobs/${jobId}/process`, { method: "POST" });
}

export async function getJobStatus(jobId) {
  return request(`/api/jobs/${jobId}/status`);
}

export async function getJobResults(jobId) {
  return request(`/api/jobs/${jobId}/results`);
}

export const apiBase = API_BASE;
