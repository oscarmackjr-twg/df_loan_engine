import { useCallback, useState } from 'react'

export function usePagination(initialLimit = 25) {
  const [skip, setSkip] = useState(0)
  const [limit] = useState(initialLimit)

  const nextPage = useCallback(() => setSkip((prev) => prev + limit), [limit])
  const prevPage = useCallback(() => setSkip((prev) => Math.max(0, prev - limit)), [limit])
  const goToPage = useCallback((page) => setSkip(page * limit), [limit])
  const resetPage = useCallback(() => setSkip(0), [])

  const currentPage = Math.floor(skip / limit)

  return { skip, limit, currentPage, nextPage, prevPage, goToPage, resetPage }
}
