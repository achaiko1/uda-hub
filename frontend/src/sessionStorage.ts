import type { Session } from './api'

const STORAGE_KEY = 'udahub_session'

interface StoredSession {
  session: Session
  email: string
}

export function saveSession(
  session: Session,
  email: string,
): void {
  sessionStorage.setItem(
    STORAGE_KEY,
    JSON.stringify({ session, email }),
  )
}

export function loadSession(): StoredSession | null {
  try {
    const raw = sessionStorage.getItem(STORAGE_KEY)

    if (!raw) return null

    const data = JSON.parse(raw)

    if (
      typeof data?.session?.session_id !== 'string' ||
      typeof data?.session?.access_token !== 'string' ||
      typeof data?.email !== 'string'
    ) {
      clearSession()
      return null
    }

    return data as StoredSession
  } catch {
    return null
  }
}

export function clearSession(): void {
  sessionStorage.removeItem(STORAGE_KEY)
}
