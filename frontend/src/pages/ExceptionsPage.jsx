import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'

import { exportExceptions, listExceptions } from '../api/exceptions'
import { listRuns } from '../api/runs'
import DataTable from '../components/DataTable'
import ErrorMessage from '../components/ErrorMessage'
import LoadingSpinner from '../components/LoadingSpinner'
import Pagination from '../components/Pagination'
import { downloadBlob, formatDateTime } from '../utils/format'

export default function ExceptionsPage() {
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [exceptions, setExceptions] = useState([])
  const [runs, setRuns] = useState([])
  const [filters, setFilters] = useState({ run_id: '', exception_type: '', severity: '', rejection_criteria: '' })
  const [currentPage, setCurrentPage] = useState(0)

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)

    try {
      const [exceptionsData, runsData] = await Promise.all([
        listExceptions({
          skip: 0,
          limit: 800,
          run_id: filters.run_id || undefined,
          exception_type: filters.exception_type || undefined,
          severity: filters.severity || undefined,
          rejection_criteria: filters.rejection_criteria || undefined,
        }),
        listRuns({ skip: 0, limit: 300, status: 'completed' }),
      ])

      setExceptions(Array.isArray(exceptionsData) ? exceptionsData : [])
      setRuns(Array.isArray(runsData) ? runsData : [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load exceptions.')
    } finally {
      setLoading(false)
    }
  }, [filters])

  useEffect(() => {
    load()
  }, [load])

  const exceptionTypes = useMemo(() => Array.from(new Set(exceptions.map((item) => item.exception_type).filter(Boolean))), [exceptions])

  const columns = [
    {
      key: 'run_id',
      label: 'Run ID',
      sortable: true,
      render: (row) => (row.run_id ? <Link to={`/runs/${row.run_id}`}>{row.run_id}</Link> : '-'),
    },
    { key: 'seller_loan_number', label: 'Loan Number', sortable: true },
    { key: 'exception_type', label: 'Type', sortable: true },
    { key: 'exception_category', label: 'Category', sortable: true },
    { key: 'severity', label: 'Severity', sortable: true },
    { key: 'message', label: 'Message', sortable: false },
    { key: 'rejection_criteria', label: 'Rejection Criteria', sortable: true },
    { key: 'created_at', label: 'Created At', sortable: true, render: (row) => formatDateTime(row.created_at) },
  ]

  const limit = 25
  const paged = exceptions.slice(currentPage * limit, (currentPage + 1) * limit)

  const onExport = async (format) => {
    const response = await exportExceptions({
      format,
      run_id: filters.run_id || undefined,
      exception_type: filters.exception_type || undefined,
      severity: filters.severity || undefined,
    })
    downloadBlob(response, `exceptions.${format}`)
  }

  return (
    <section>
      <div className="page-header">
        <h1>Exceptions</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          <button type="button" className="btn btn-secondary" onClick={() => onExport('csv')}>Export CSV</button>
          <button type="button" className="btn btn-secondary" onClick={() => onExport('xlsx')}>Export Excel</button>
        </div>
      </div>

      <div className="filter-row">
        <div>
          <label htmlFor="run-id">Run ID</label>
          <select id="run-id" value={filters.run_id} onChange={(event) => { setFilters((prev) => ({ ...prev, run_id: event.target.value })); setCurrentPage(0) }}>
            <option value="">All runs</option>
            {runs.map((run) => <option key={run.run_id} value={run.run_id}>{run.run_id}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="type">Exception Type</label>
          <select id="type" value={filters.exception_type} onChange={(event) => { setFilters((prev) => ({ ...prev, exception_type: event.target.value })); setCurrentPage(0) }}>
            <option value="">All types</option>
            {exceptionTypes.map((type) => <option key={type} value={type}>{type}</option>)}
          </select>
        </div>
        <div>
          <label htmlFor="severity">Severity</label>
          <select id="severity" value={filters.severity} onChange={(event) => { setFilters((prev) => ({ ...prev, severity: event.target.value })); setCurrentPage(0) }}>
            <option value="">All</option>
            <option value="hard">Hard</option>
            <option value="soft">Soft</option>
          </select>
        </div>
        <div>
          <label htmlFor="rejection">Rejection Criteria</label>
          <input
            id="rejection"
            value={filters.rejection_criteria}
            onChange={(event) => { setFilters((prev) => ({ ...prev, rejection_criteria: event.target.value })); setCurrentPage(0) }}
            placeholder="Search text"
          />
        </div>
      </div>

      <ErrorMessage message={error} onRetry={load} />
      {loading ? <LoadingSpinner message="Loading exceptions..." /> : null}
      {!loading ? (
        <>
          <DataTable columns={columns} data={paged} />
          <Pagination currentPage={currentPage} totalItems={exceptions.length} limit={limit} onPageChange={setCurrentPage} />
        </>
      ) : null}
    </section>
  )
}
