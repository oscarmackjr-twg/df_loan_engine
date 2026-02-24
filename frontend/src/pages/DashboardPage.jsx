import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'

import { createRun, listRuns } from '../api/runs'
import DataTable from '../components/DataTable'
import ErrorMessage from '../components/ErrorMessage'
import LoadingSpinner from '../components/LoadingSpinner'
import Modal from '../components/Modal'
import Pagination from '../components/Pagination'
import StatusBadge from '../components/StatusBadge'
import { formatCurrency, formatDate, formatDateTime, formatDuration, formatNumber } from '../utils/format'

const weekdays = [
  { value: '', label: 'All weekdays' },
  { value: '1', label: 'Monday' },
  { value: '2', label: 'Tuesday' },
  { value: '3', label: 'Wednesday' },
  { value: '4', label: 'Thursday' },
  { value: '5', label: 'Friday' },
  { value: '6', label: 'Saturday' },
  { value: '7', label: 'Sunday' },
]

export default function DashboardPage() {
  const navigate = useNavigate()
  const [runs, setRuns] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [status, setStatus] = useState('')
  const [weekday, setWeekday] = useState('')
  const [sortKey, setSortKey] = useState('created_at')
  const [sortDir, setSortDir] = useState('desc')
  const [currentPage, setCurrentPage] = useState(0)
  const [showModal, setShowModal] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [runForm, setRunForm] = useState({ pdate: '', irr_target: 8.05, folder: '' })

  const loadRuns = useCallback(async () => {
    setLoading(true)
    setError(null)

    try {
      const data = await listRuns({
        skip: 0,
        limit: 300,
        status: status || undefined,
        run_weekday: weekday || undefined,
      })
      setRuns(Array.isArray(data) ? data : [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load runs.')
    } finally {
      setLoading(false)
    }
  }, [status, weekday])

  useEffect(() => {
    loadRuns()
  }, [loadRuns])

  useEffect(() => {
    const hasRunning = runs.some((run) => run.status === 'running')
    if (!hasRunning) {
      return undefined
    }

    const id = window.setInterval(() => {
      loadRuns()
    }, 10000)

    return () => window.clearInterval(id)
  }, [runs, loadRuns])

  const onSort = (key) => {
    if (sortKey === key) {
      setSortDir((value) => (value === 'asc' ? 'desc' : 'asc'))
    } else {
      setSortKey(key)
      setSortDir('asc')
    }
  }

  const sortedRuns = useMemo(() => {
    const clone = [...runs]
    clone.sort((a, b) => {
      const aValue = a[sortKey]
      const bValue = b[sortKey]
      if (aValue == null && bValue == null) return 0
      if (aValue == null) return 1
      if (bValue == null) return -1
      const cmp = String(aValue).localeCompare(String(bValue), undefined, { numeric: true })
      return sortDir === 'asc' ? cmp : -cmp
    })
    return clone
  }, [runs, sortKey, sortDir])

  const limit = 25
  const totalItems = sortedRuns.length
  const pagedRuns = sortedRuns.slice(currentPage * limit, (currentPage + 1) * limit)

  const columns = [
    { key: 'status', label: 'Status', sortable: true, render: (row) => <StatusBadge status={row.status} /> },
    {
      key: 'run_id',
      label: 'Run ID',
      sortable: true,
      render: (row) => (
        <Link to={`/runs/${row.run_id}`} onClick={(event) => event.stopPropagation()}>
          {row.run_id}
        </Link>
      ),
    },
    { key: 'pdate', label: 'Purchase Date', sortable: true, render: (row) => formatDate(row.pdate) },
    { key: 'total_loans', label: 'Total Loans', sortable: true, render: (row) => formatNumber(row.total_loans) },
    { key: 'total_balance', label: 'Total Balance', sortable: true, render: (row) => formatCurrency(row.total_balance) },
    { key: 'exceptions_count', label: 'Exceptions', sortable: true, render: (row) => formatNumber(row.exceptions_count) },
    {
      key: 'duration',
      label: 'Duration',
      sortable: false,
      render: (row) => formatDuration(row.started_at || row.created_at, row.completed_at || row.created_at),
    },
    { key: 'created_at', label: 'Created At', sortable: true, render: (row) => formatDateTime(row.created_at) },
  ]

  const submitRun = async (event) => {
    event.preventDefault()
    setSubmitting(true)
    setError(null)

    try {
      await createRun({
        pdate: runForm.pdate || undefined,
        irr_target: Number(runForm.irr_target),
        folder: runForm.folder || undefined,
      })
      setShowModal(false)
      setRunForm({ pdate: '', irr_target: 8.05, folder: '' })
      setCurrentPage(0)
      await loadRuns()
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to create run.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section>
      <div className="page-header">
        <h1>Pipeline Runs</h1>
        <button type="button" className="btn btn-primary" onClick={() => setShowModal(true)}>
          New Run
        </button>
      </div>

      <div className="filter-row">
        <div>
          <label htmlFor="status-filter">Status</label>
          <select id="status-filter" value={status} onChange={(event) => { setStatus(event.target.value); setCurrentPage(0) }}>
            <option value="">All statuses</option>
            <option value="pending">Pending</option>
            <option value="running">Running</option>
            <option value="completed">Completed</option>
            <option value="failed">Failed</option>
          </select>
        </div>
        <div>
          <label htmlFor="weekday-filter">Weekday</label>
          <select id="weekday-filter" value={weekday} onChange={(event) => { setWeekday(event.target.value); setCurrentPage(0) }}>
            {weekdays.map((day) => <option key={day.value || 'all'} value={day.value}>{day.label}</option>)}
          </select>
        </div>
      </div>

      <ErrorMessage message={error} onRetry={loadRuns} />
      {loading ? <LoadingSpinner message="Loading runs..." /> : null}

      {!loading ? (
        <>
          <DataTable
            columns={columns}
            data={pagedRuns}
            onSort={onSort}
            sortKey={sortKey}
            sortDir={sortDir}
            onRowClick={(row) => navigate(`/runs/${row.run_id}`)}
          />
          <Pagination currentPage={currentPage} totalItems={totalItems} limit={limit} onPageChange={setCurrentPage} />
        </>
      ) : null}

      <Modal
        isOpen={showModal}
        onClose={() => setShowModal(false)}
        title="Create Pipeline Run"
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)} disabled={submitting}>Cancel</button>
            <button type="submit" form="new-run-form" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Submitting...' : 'Start Run'}
            </button>
          </>
        }
      >
        <form id="new-run-form" className="form-grid" onSubmit={submitRun}>
          <div>
            <label htmlFor="run-pdate">Purchase Date</label>
            <input id="run-pdate" value={runForm.pdate} onChange={(event) => setRunForm((prev) => ({ ...prev, pdate: event.target.value }))} />
          </div>
          <div>
            <label htmlFor="run-irr">IRR Target</label>
            <input
              id="run-irr"
              type="number"
              step="0.01"
              value={runForm.irr_target}
              onChange={(event) => setRunForm((prev) => ({ ...prev, irr_target: event.target.value }))}
            />
          </div>
          <div>
            <label htmlFor="run-folder">Folder (optional)</label>
            <input id="run-folder" value={runForm.folder} onChange={(event) => setRunForm((prev) => ({ ...prev, folder: event.target.value }))} />
          </div>
        </form>
      </Modal>
    </section>
  )
}
