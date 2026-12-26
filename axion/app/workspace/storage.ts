import type { Project } from './model'

const DB = 'axion-workspace-v1'
function openStore() {
  return new Promise<IDBDatabase>((resolve, reject) => {
    const req = indexedDB.open(DB, 1)
    req.onupgradeneeded = () => {
      req.result.createObjectStore('projects', { keyPath: 'id' })
      req.result.createObjectStore('files')
    }
    req.onsuccess = () => resolve(req.result)
    req.onerror = () => reject(req.error)
  })
}

async function read<T>(store: string, key?: string): Promise<T> {
  const db = await openStore()
  try {
    return await new Promise<T>((resolve, reject) => {
      const table = db.transaction(store).objectStore(store)
      const request = key ? table.get(key) : table.getAll()
      request.onsuccess = () => resolve(request.result)
      request.onerror = () => reject(request.error)
    })
  } finally {
    db.close()
  }
}

export const projects = () => read<Project[]>('projects')
export const original = (id: string, hash: string) => read<Blob | undefined>('files', id + '/' + hash)
export type Upload = { hash: string; file: File }

export async function commit(p: Project, uploads: Upload[] = [], remove = false) {
  const db = await openStore()
  try {
    await new Promise<void>((resolve, reject) => {
      const tx = db.transaction(['projects', 'files'], 'readwrite')
      const table = tx.objectStore('projects')
      const files = tx.objectStore('files')
      tx.oncomplete = () => resolve()
      tx.onabort = () => reject(new Error('Save failed. Check available browser storage and try again.'))
      const current = table.get(p.id)
      current.onsuccess = () => {
        if ((current.result?.revision ?? 0) !== p.revision - 1) {
          reject(
            new Error(
              'This project changed in another tab. Copy unsaved text and reload before editing.',
            ),
          )
          tx.abort()
          return
        }
        if (remove) {
          for (const paper of p.papers) files.delete(p.id + '/' + paper.hash)
          table.delete(p.id)
        } else {
          table.put(p)
          for (const { hash, file } of uploads) files.put(file, p.id + '/' + hash)
        }
      }
    })
  } finally {
    db.close()
  }
}
