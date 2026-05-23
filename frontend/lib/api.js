const API_BASE = process.env.NEXT_PUBLIC_BACKEND_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, options);
  const contentType = response.headers.get("content-type") || "";
  const data = contentType.includes("application/json") ? await response.json() : await response.text();
  if (!response.ok) {
    const message = typeof data === "object" && data?.detail ? data.detail : `Request failed: ${response.status}`;
    throw new Error(message);
  }
  return data;
}

export function assetUrl(path) {
  if (!path) return "";
  if (path.startsWith("http")) return path;
  return `${API_BASE}${path}`;
}

export function createJob() {
  return request("/api/jobs/create", { method: "POST" });
}

export function uploadDataset(jobId, file, onProgress) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();

    xhr.open("POST", `${API_BASE}/api/jobs/${jobId}/upload`);
    xhr.setRequestHeader("Content-Type", "application/zip");
    xhr.setRequestHeader("X-Upload-Filename", encodeURIComponent(file.name));
    xhr.upload.onprogress = (event) => {
      if (event.lengthComputable && onProgress) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    };
    xhr.onload = () => {
      const contentType = xhr.getResponseHeader("content-type") || "";
      let body = xhr.responseText;
      if (contentType.includes("application/json")) {
        try {
          body = JSON.parse(xhr.responseText || "{}");
        } catch {
          body = {};
        }
      }
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(body);
      } else {
        reject(new Error(body?.detail || `Upload failed: ${xhr.status}`));
      }
    };
    xhr.onerror = () => reject(new Error("Upload failed due to a network error."));
    xhr.send(file);
  });
}

export function startProcessing(jobId) {
  return request(`/api/jobs/${jobId}/process`, { method: "POST" });
}

export function getJobStatus(jobId) {
  return request(`/api/jobs/${jobId}/status`);
}

export function getJobResults(jobId) {
  return request(`/api/jobs/${jobId}/results`);
}

export function downloadResult(jobId) {
  window.location.href = `${API_BASE}/api/jobs/${jobId}/download`;
}
