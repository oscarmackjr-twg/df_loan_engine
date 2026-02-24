import { useCallback, useEffect, useMemo, useState } from 'react'

import { deleteFile, downloadFile, getFileUrl, listFiles, makeDirectory, uploadFile } from '../api/files'
import DataTable from '../components/DataTable'
import ErrorMessage from '../components/ErrorMessage'
import FileUploader from '../components/FileUploader'
import LoadingSpinner from '../components/LoadingSpinner'
import Modal from '../components/Modal'
import { downloadBlob, formatDateTime, formatFileSize } from '../utils/format'

const areas = [
  { key: 'inputs', label: 'Inputs' },
  { key: 'outputs', label: 'Outputs' },
  { key: 'output_share', label: 'Output Share' },
]

function joinPath(base, name) {
  if (!base) {
    return name
  }
  return `${base}/${name}`
}

export default function FilesPage() {
  const [area, setArea] = useState('inputs')
  const [path, setPath] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)
  const [listing, setListing] = useState([])
  const [showUploader, setShowUploader] = useState(false)
  const [urlData, setUrlData] = useState(null)
  const [deleteTarget, setDeleteTarget] = useState(null)

  const loadFiles = useCallback(async () => {
    setLoading(true)
    setError(null)

    try {
      const response = await listFiles({ area, path, recursive: false })
      setListing(Array.isArray(response?.files) ? response.files : [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Unable to load files.')
    } finally {
      setLoading(false)
    }
  }, [area, path])

  useEffect(() => {
    loadFiles()
  }, [loadFiles])

  const crumbs = useMemo(() => {
    const segments = path ? path.split('/').filter(Boolean) : []
    return [''].concat(segments.map((_, index) => segments.slice(0, index + 1).join('/')))
  }, [path])

  const createFolder = async () => {
    const name = window.prompt('New folder name')
    if (!name) {
      return
    }

    await makeDirectory(joinPath(path, name), area)
    await loadFiles()
  }

  const columns = [
    {
      key: 'name',
      label: 'Name',
      sortable: true,
      render: (row) => `${row.type === 'directory' ? '📁' : '📄'} ${row.name}`,
    },
    { key: 'size', label: 'Size', sortable: true, render: (row) => (row.type === 'directory' ? '-' : formatFileSize(row.size)) },
    { key: 'last_modified', label: 'Last Modified', sortable: true, render: (row) => formatDateTime(row.last_modified) },
    {
      key: 'actions',
      label: 'Actions',
      sortable: false,
      render: (row) => row.type === 'directory' ? '-' : (
        <div style={{ display: 'flex', gap: 6 }}>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={async (event) => {
              event.stopPropagation()
              const response = await downloadFile(joinPath(path, row.name), area)
              downloadBlob(response, row.name)
            }}
          >
            Download
          </button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={async (event) => {
              event.stopPropagation()
              const data = await getFileUrl(joinPath(path, row.name), area)
              setUrlData(data)
            }}
          >
            URL
          </button>
          <button
            type="button"
            className="btn btn-danger"
            onClick={(event) => {
              event.stopPropagation()
              setDeleteTarget(joinPath(path, row.name))
            }}
          >
            Delete
          </button>
        </div>
      ),
    },
  ]

  return (
    <section>
      <div className="page-header">
        <h1>Files</h1>
        <div style={{ display: 'flex', gap: 8 }}>
          <button type="button" className="btn btn-primary" onClick={() => setShowUploader((value) => !value)}>Upload File</button>
          <button type="button" className="btn btn-secondary" onClick={createFolder}>New Folder</button>
          <button type="button" className="btn btn-secondary" onClick={loadFiles}>Refresh</button>
        </div>
      </div>

      <div className="filter-row">
        {areas.map((item) => (
          <button
            key={item.key}
            type="button"
            className={`btn tab ${area === item.key ? 'active' : ''}`}
            onClick={() => {
              setArea(item.key)
              setPath('')
              setListing([])
            }}
          >
            {item.label}
          </button>
        ))}
      </div>

      <div className="card" style={{ marginBottom: 10 }}>
        <div className="breadcrumb">
          {crumbs.map((crumb, index) => (
            <span key={crumb || 'root'}>
              {index > 0 ? ' / ' : null}
              <button type="button" className="link-btn" onClick={() => setPath(crumb)}>
                {crumb || area}
              </button>
            </span>
          ))}
        </div>
      </div>

      {showUploader ? (
        <div className="card" style={{ marginBottom: 10 }}>
          <FileUploader
            area={area}
            path={path}
            onUpload={async (file, onProgress) => {
              await uploadFile(file, path, area, onProgress)
              await loadFiles()
            }}
          />
        </div>
      ) : null}

      <ErrorMessage message={error} onRetry={loadFiles} />
      {loading ? <LoadingSpinner message="Loading files..." /> : null}
      {!loading ? (
        <DataTable
          columns={columns}
          data={listing}
          onRowClick={(row) => {
            if (row.type === 'directory') {
              setPath(joinPath(path, row.name))
            }
          }}
        />
      ) : null}

      <Modal
        isOpen={Boolean(urlData)}
        onClose={() => setUrlData(null)}
        title="File URL"
        footer={<button type="button" className="btn btn-secondary" onClick={() => setUrlData(null)}>Close</button>}
      >
        <p>{urlData?.url || '-'}</p>
        <button
          type="button"
          className="btn btn-primary"
          style={{ marginTop: 10 }}
          onClick={async () => {
            if (urlData?.url) {
              await navigator.clipboard.writeText(urlData.url)
            }
          }}
        >
          Copy URL
        </button>
      </Modal>

      <Modal
        isOpen={Boolean(deleteTarget)}
        onClose={() => setDeleteTarget(null)}
        title="Confirm delete"
        footer={
          <>
            <button type="button" className="btn btn-secondary" onClick={() => setDeleteTarget(null)}>Cancel</button>
            <button
              type="button"
              className="btn btn-danger"
              onClick={async () => {
                await deleteFile(deleteTarget, area)
                setDeleteTarget(null)
                await loadFiles()
              }}
            >
              Delete
            </button>
          </>
        }
      >
        <p>Delete {deleteTarget}?</p>
      </Modal>
    </section>
  )
}
