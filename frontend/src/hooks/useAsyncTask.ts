import { useCallback, useEffect, useMemo, useRef, useState } from 'react'

export type AsyncState<T> =
  | { status: 'idle' }
  | { status: 'loading' }
  | { status: 'success'; data: T }
  | { status: 'error'; error: string }

export type AsyncTask<T> = (signal: AbortSignal) => Promise<T>

function toMessage(error: unknown): string {
  return error instanceof Error ? error.message : 'Something went wrong.'
}

export function useAsyncTask<T>() {
  const [state, setState] = useState<AsyncState<T>>({ status: 'idle' })
  const controllerRef = useRef<AbortController | null>(null)

  const run = useCallback(async (task: AsyncTask<T>): Promise<T | null> => {
    controllerRef.current?.abort()
    const controller = new AbortController()
    controllerRef.current = controller
    setState({ status: 'loading' })

    try {
      const data = await task(controller.signal)
      if (controller.signal.aborted) return null
      setState({ status: 'success', data })
      return data
    } catch (error) {
      if (controller.signal.aborted) return null
      setState({ status: 'error', error: toMessage(error) })
      return null
    }
  }, [])

  const reset = useCallback(() => {
    controllerRef.current?.abort()
    controllerRef.current = null
    setState({ status: 'idle' })
  }, [])

  useEffect(() => () => controllerRef.current?.abort(), [])

  return useMemo(() => ({ state, run, reset }), [state, run, reset])
}
