const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '') + '/api';

export async function uploadFiles(files) {
  const formData = new FormData();
  for (const file of files) {
    formData.append('files', file);
  }

  const res = await fetch(`${API_BASE}/upload`, {
    method: 'POST',
    body: formData,
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Upload failed');
  }

  return res.json();
}

export async function analyzeProject(projectId) {
  const res = await fetch(`${API_BASE}/analyze/${projectId}`, {
    method: 'POST',
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Analysis failed');
  }

  return res.json();
}

export async function getProject(projectId) {
  const res = await fetch(`${API_BASE}/projects/${projectId}`);

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Failed to fetch project');
  }

  return res.json();
}

export async function getTimeline(projectId) {
  const res = await fetch(`${API_BASE}/timeline/${projectId}`);

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Failed to fetch timeline');
  }

  return res.json();
}

export async function approveTimeline(projectId) {
  const res = await fetch(`${API_BASE}/timeline/${projectId}/approve`, {
    method: 'POST',
  });

  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail || 'Approval failed');
  }

  return res.json();
}

export function getThumbnailUrl(projectId, fileId) {
  return `${API_BASE}/projects/${projectId}/thumbnail/${fileId}`;
}

export function getFileUrl(projectId, fileId) {
  return `${API_BASE}/projects/${projectId}/file/${fileId}`;
}
