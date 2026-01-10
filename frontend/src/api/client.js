const API_BASE = '/api';

export async function startConversation(query) {
  const res = await fetch(`${API_BASE}/conversation/start`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query })
  });
  if (!res.ok) throw new Error('Failed to start conversation');
  return res.json();
}

export async function continueConversation(message) {
  const res = await fetch(`${API_BASE}/conversation/continue`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message })
  });
  if (!res.ok) throw new Error('Failed to continue conversation');
  return res.json();
}

export async function executeSearch(maxResults = 10) {
  const res = await fetch(`${API_BASE}/conversation/execute`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ max_results: maxResults })
  });
  if (!res.ok) throw new Error('Failed to execute search');
  return res.json();
}

export async function search(query, maxResults = 10) {
  const res = await fetch(`${API_BASE}/search`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, max_results: maxResults })
  });
  if (!res.ok) throw new Error('Search failed');
  return res.json();
}

export async function cancelConversation() {
  await fetch(`${API_BASE}/conversation`, { method: 'DELETE' });
}

export async function chat(message) {
  const res = await fetch(`${API_BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message })
  });
  if (!res.ok) throw new Error('Chat failed');
  return res.json();
}