import axios from 'axios';

const client = axios.create({
  baseURL: 'http://localhost:8000',
});

export async function getSettings() {
  const response = await client.get('/settings');
  return response.data;
}

export async function saveSettings(settings) {
  const response = await client.post('/settings', settings);
  return response.data;
}

export async function uploadCode(payload) {
  const response = await client.post('/upload', payload);
  return response.data;
}

export async function getRepositoryFiles() {
  const response = await client.get('/files');
  return response.data;
}

export async function getRepositoryFileContent(filename) {
  const response = await client.get(`/files/${encodeURIComponent(filename)}`);
  return response.data;
}

export async function deleteRepositoryFile(payload) {
  const response = await client.delete('/files', { data: payload });
  return response.data;
}

export async function getCalendar() {
  const response = await client.get('/calendar');
  return response.data;
}

export async function updateCalendarDay(dateKey, payload) {
  const response = await client.put(
    `/calendar/${encodeURIComponent(dateKey)}`,
    payload,
  );
  return response.data;
}
