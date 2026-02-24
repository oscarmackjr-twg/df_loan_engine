import { useCallback, useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { exportExceptions, listExceptions } from '../api/exceptions'
import { listLoans } from '../api/loans'
import {
  downloadArchiveFile,
  downloadNotebookOutput,
  getRun,
  getRunSummary,
  listNotebookOutputs,
  listRunArchive,
} from '../api/runs'
import DataTable from '../components/DataTable'
import ErrorMessage from '../components/ErrorMessage'
import LoadingSpinner from '../components/LoadingSpinner'
import Pagination from '../components/Pagination'
import StatusBadge from '../components/StatusBadge'
import {
  downloadBlob,
  formatCurrency,
  formatDateTime,
  formatDuration,
  formatFileSize,
  formatNumber,
} from '../utils/format'

const tabs = ['summary', 'loans', 'exceptions', 'outputs', 'archive']

function toTitle(value) {
  return String(value || '').replace(/_/g, ' ').replace(/\b\w/g, (m) => m.toUpperCase())
}

function getDispositionValue(loan) {
  const direct = loan.disposition || loan.Disposition || loan.loan_disposition
  return String(direct || '').toLowerCase()
}

export default function RunDetailPage() {
  const { runId } = useParams()
  const [activeTab, setActiveTab] = useState('summary')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [run, setRun] = useState(null)
  const [summary, setSummary] = useState(null)
  const [loans, setLoans] = useState([])
  const [exceptions, setExceptions] = useState([])
  const [outputs, setOutputs] = useState([])
  const [archive, setArchive] = useState({ input: [], output: [] })
  const [disposition, setDisposition] = useState('all')
  const [severity, setSeverity] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [loanPage, setLoanPage] = useState(0)
  const [exceptionPage, setExceptionPage] = useState(0)

  const loadData = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [runData, summaryData, loansData, exceptionsData, outputsData, archiveData] = await Promise.all([
        getRun(runId),
        getRunSummary(runId),
        listLoans({ run_id: runId, skip: 0, limit: 500 }),
        listExceptions({ run_id: runId, skip: 0, limit: 500 }),
        listNotebookOutputs(runId),
        listRunArchive(runId),
      ])

      setRun(runData)
      setSummary(summaryData)
      setLoans(Array.isArray(loansData) ? loansData : [])
      setExceptions(Array.isArray(exceptionsData) ? exceptionsData : [])
      setOutputs(Array.isArray(outputsData) ? outputsData : [])
      setArchive({
        input: Array.isArray(archiveData?.input) ? archiveData.input : [],
        output: Array.isArray(archiveData?.output) ? archiveData.output : [],
      })
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load run details.')
    } finally {
      setLoading(false)
    }
  }, [runId])

  useEffect(() => {
    loadData()
  }, [loadData])

  const filteredLoans = useMemo(() => {
    if (disposition === 'all') {
      return loans
    }

    return loans.filter((loan) => getDispositionValue(loan).includes(disposition))
  }, [loans, disposition])

  const filteredExceptions = useMemo(() => {
    return exceptions.filter((item) => {
      const matchesSeverity = !severity || item.severity === severity
      const matchesType = !typeFilter || item.exception_type === typeFilter
      return matchesSeverity && matchesType
    })
  }, [exceptions, severity, typeFilter])

  const loanColumns = useMemo(() => {
    const sample = filteredLoans[0]
    if (!sample) {
      return []
    }

    return Object.keys(sample).slice(0, 8).map((key) => ({ key, label: toTitle(key), sortable: true }))
  }, [filteredLoans])

  const exceptionColumns = [
    { key: 'seller_loan_number', label: 'Loan Number', sortable: true },
    { key: 'exception_type', label: 'Type', sortable: true },
    { key: 'exception_category', label: 'Category', sortable: true },
    { key: 'severity', label: 'Severity', sortable: true },
    { key: 'message', label: 'Message', sortable: false },
    { key: 'rejection_criteria', label: 'Rejection Criteria', sortable: true },
  ]

  const loanLimit = 25
  const exceptionLimit = 25
  const pagedLoans = filteredLoans.slice(loanPage * loanLimit, (loanPage + 1) * loanLimit)
  const pagedExceptions = filteredExceptions.slice(exceptionPage * exceptionLimit, (exceptionPage + 1) * exceptionLimit)

  const exceptionTypes = Array.from(new Set(exceptions.map((item) => item.exception_type).filter(Boolean)))

  const exportData = async (format) => {
    const response = await exportExceptions({ format, run_id: runId, severity: severity || undefined, exception_type: typeFilter || undefined })
    downloadBlob(response, `run-${runId}-exceptions.${format}`)
  }

  if (loading) {
    return <LoadingSpinner message="Loading run details..." />
  }

  return (
    <section>
      <div className="page-header">
        <div>
          <Link to="/dashboard">← Runs</Link>
          <h1 style={{ marginTop: 8 }}>{run?.run_id || runId}</h1>
        </div>
        <StatusBadge status={run?.status || 'pending'} />
      </div>

      <ErrorMessage message={error} onRetry={loadData} />

      <div className="card-grid" style={{ marginBottom: 10 }}>
        <div className="card"><h3>Total Loans</h3><p className="metric">{formatNumber(run?.total_loans)}</p></div>
        <div className="card"><h3>Total Balance</h3><p className="metric">{formatCurrency(run?.total_balance)}</p></div>
        <div className="card"><h3>Exceptions</h3><p className="metric">{formatNumber(run?.exceptions_count)}</p></div>
        <div className="card"><h3>Duration</h3><p className="metric">{formatDuration(run?.started_at || run?.created_at, run?.completed_at || run?.created_at)}</p></div>
      </div>

      <div className="tabs">
        {tabs.map((tab) => (
          <button key={tab} type="button" className={`btn tab ${activeTab === tab ? 'active' : ''}`} onClick={() => setActiveTab(tab)}>
            {toTitle(tab)}
          </button>
        ))}
      </div>

      {activeTab === 'summary' ? (
        <div className="card">
          <h3>Eligibility Checks</h3>
          <div className="card-grid" style={{ marginTop: 10 }}>
            <div className="card"><h3>Total Loans</h3><p className="metric">{formatNumber(summary?.eligibility_checks?.total_loans)}</p></div>
            <div className="card"><h3>Eligible</h3><p className="metric">{formatNumber(summary?.eligibility_checks?.eligible)}</p></div>
            <div className="card"><h3>Rejected</h3><p className="metric">{formatNumber(summary?.eligibility_checks?.rejected)}</p></div>
            <div className="card"><h3>Projected</h3><p className="metric">{formatNumber(summary?.eligibility_checks?.projected)}</p></div>
          </div>
          <div className="form-grid two" style={{ marginTop: 12 }}>
            <div className="card">
              <h3>Exceptions by Type</h3>
              <div className="list" style={{ marginTop: 8 }}>
                {Object.entries(summary?.eligibility_checks?.exceptions_by_type || {}).map(([key, value]) => (
                  <div key={key} className="list-item"><span>{key}</span><strong>{formatNumber(value)}</strong></div>
                ))}
              </div>
            </div>
            <div className="card">
              <h3>Exceptions by Severity</h3>
              <div className="list" style={{ marginTop: 8 }}>
                {Object.entries(summary?.eligibility_checks?.exceptions_by_severity || {}).map(([key, value]) => (
                  <div key={key} className="list-item"><span>{key}</span><strong>{formatNumber(value)}</strong></div>
                ))}
              </div>
            </div>
          </div>
        </div>
      ) : null}

      {activeTab === 'loans' ? (
        <div className="card">
          <div className="filter-row">
            {['all', 'purchase', 'projected', 'rejected'].map((value) => (
              <button key={value} type="button" className={`btn tab ${disposition === value ? 'active' : ''}`} onClick={() => { setDisposition(value); setLoanPage(0) }}>
                {toTitle(value)}
              </button>
            ))}
          </div>
          <DataTable columns={loanColumns} data={pagedLoans} emptyMessage="No loans found for this run." />
          <Pagination currentPage={loanPage} totalItems={filteredLoans.length} limit={loanLimit} onPageChange={setLoanPage} />
        </div>
      ) : null}

      {activeTab === 'exceptions' ? (
        <div className="card">
          <div className="filter-row">
            <div>
              <label htmlFor="severity">Severity</label>
              <select id="severity" value={severity} onChange={(event) => { setSeverity(event.target.value); setExceptionPage(0) }}>
                <option value="">All</option>
                <option value="hard">Hard</option>
                <option value="soft">Soft</option>
              </select>
            </div>
            <div>
              <label htmlFor="type">Type</label>
              <select id="type" value={typeFilter} onChange={(event) => { setTypeFilter(event.target.value); setExceptionPage(0) }}>
                <option value="">All</option>
                {exceptionTypes.map((type) => <option key={type} value={type}>{type}</option>)}
              </select>
            </div>
            <div style={{ alignSelf: 'end', display: 'flex', gap: 8 }}>
              <button type="button" className="btn btn-secondary" onClick={() => exportData('csv')}>Export CSV</button>
              <button type="button" className="btn btn-secondary" onClick={() => exportData('xlsx')}>Export Excel</button>
            </div>
          </div>
          <DataTable columns={exceptionColumns} data={pagedExceptions} emptyMessage="No exceptions found." />
          <Pagination currentPage={exceptionPage} totalItems={filteredExceptions.length} limit={exceptionLimit} onPageChange={setExceptionPage} />
        </div>
      ) : null}

      {activeTab === 'outputs' ? (
        <div className="card list">
          {outputs.map((file) => (
            <div key={file.path} className="list-item">
              <div>
                <strong>{file.name}</strong>
                <p>{formatFileSize(file.size)}</p>
              </div>
              <button
                type="button"
                className="btn btn-primary"
                onClick={async () => {
                  const response = await downloadNotebookOutput(runId, file.path)
                  downloadBlob(response, file.name)
                }}
              >
                Download
              </button>
            </div>
          ))}
        </div>
      ) : null}

      {activeTab === 'archive' ? (
        <div className="form-grid two">
          {['input', 'output'].map((group) => (
            <div key={group} className="card">
              <h3>{toTitle(group)} Files</h3>
              <div className="list" style={{ marginTop: 8 }}>
                {archive[group].map((file) => (
                  <div key={file.path || file.name} className="list-item">
                    <div>
                      <strong>{file.name || file.path}</strong>
                      <p>{formatFileSize(file.size)}</p>
                    </div>
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={async () => {
                        const response = await downloadArchiveFile(runId, file.path)
                        downloadBlob(response, file.name || 'archive-file')
                      }}
                    >
                      Download
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      ) : null}

      <p style={{ marginTop: 12, color: 'var(--color-text-light)' }}>Created {formatDateTime(run?.created_at)}</p>
    </section>
  )
}
