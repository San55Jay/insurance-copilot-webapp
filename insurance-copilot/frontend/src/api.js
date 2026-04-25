const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000/api/v1";

async function parseJson(response) {
  const data = await response.json().catch(() => ({}));

  if (!response.ok) {
    const message = data.detail || "Request failed";
    throw new Error(message);
  }

  return data;
}

export async function submitAssessment(payload) {
  const response = await fetch(`${API_BASE_URL}/assessments`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  return parseJson(response);
}

export async function fetchReport(assessmentId) {
  const response = await fetch(`${API_BASE_URL}/assessments/${assessmentId}/report`);
  return parseJson(response);
}

export async function fetchPacket(assessmentId) {
  const response = await fetch(`${API_BASE_URL}/assessments/${assessmentId}/packet`);
  return parseJson(response);
}

export async function uploadDocument(assessmentId, { documentType, file, notes }) {
  const formData = new FormData();
  formData.append("document_type", documentType);
  formData.append("file", file);
  if (notes) {
    formData.append("notes", notes);
  }

  const response = await fetch(`${API_BASE_URL}/assessments/${assessmentId}/documents`, {
    method: "POST",
    body: formData,
  });

  return parseJson(response);
}

export function getBrokerExportUrl(assessmentId) {
  return `${API_BASE_URL}/assessments/${assessmentId}/broker-export.pdf`;
}

export function getBrokerExportPreviewUrl(assessmentId) {
  return `${API_BASE_URL}/assessments/${assessmentId}/broker-export`;
}
