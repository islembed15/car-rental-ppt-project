import { useCallback, useEffect, useRef, useState } from "react"
import { toast } from "sonner"

/**
 * Load data from the API on mount and whenever `deps` change.
 * Errors are shown as a toast. Call `reload()` after a change.
 * A response that arrives after newer `deps` were requested is ignored.
 */
export function useLoad<T>(load: () => Promise<T>, deps: unknown[] = []) {
  const [data, setData] = useState<T | null>(null)
  const [loading, setLoading] = useState(true)
  const [version, setVersion] = useState(0)
  const loadRef = useRef(load)

  useEffect(() => {
    loadRef.current = load
  })

  const key = JSON.stringify(deps)

  useEffect(() => {
    let cancelled = false
    loadRef
      .current()
      .then((result) => {
        if (!cancelled) setData(result)
      })
      .catch((error: Error) => {
        if (!cancelled) toast.error(error.message)
      })
      .finally(() => {
        if (!cancelled) setLoading(false)
      })
    return () => {
      cancelled = true
    }
  }, [key, version])

  const reload = useCallback(() => setVersion((v) => v + 1), [])

  return { data, loading, reload }
}
