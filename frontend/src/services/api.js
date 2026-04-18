/**
 * api.js — Centralized API service layer.
 *
 * WHY centralize: If the backend URL changes, we fix it in ONE place.
 * Components never import axios directly — they import these functions.
 * This makes mocking/testing much easier.
 */

import axios from 'axios'

const BASE_URL = '/api/v1'

const client = axios.create({
  baseURL: BASE_URL,
  timeout: 60000,  // 60s — LLM calls can take a while
  headers: { 'Content-Type': 'application/json' }
})

// Response interceptor — normalize errors
client.interceptors.response.use(
  response => response.data,
  error => {
    const message =
      error.response?.data?.detail ||
      error.response?.data?.message ||
      error.message ||
      'An unexpected error occurred'
    return Promise.reject(new Error(message))
  }
)

export const api = {
  /** Check if API is alive and how many chunks are indexed */
  health: () => client.get('/health'),

  /** Ask a question about the codebase */
  query: (question, filename = null, k = 4) =>
    client.post('/query', { question, filename, k }),

  /** Get all indexed source files */
  getSources: () => client.get('/sources'),

  /** Index a repository path */
  indexRepo: (repoPath, clearExisting = false) =>
    client.post('/index', {
      repo_path: repoPath,
      clear_existing: clearExisting
    }),

  /** Clear the entire index */
  clearIndex: () => client.delete('/index/clear'),
}