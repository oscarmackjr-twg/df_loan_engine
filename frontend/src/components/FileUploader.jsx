import { useMemo, useRef, useState } from 'react'

import { formatFileSize } from '../utils/format'

const allowedExtensions = ['.csv', '.xlsx', '.xls', '.json', '.txt', '.pdf', '.zip']

export default function FileUploader({ onUpload, accept = allowedExtensions.join(','), area, path }) {
  const [selectedFile, setSelectedFile] = useState(null)
  const [isDragging, setIsDragging] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [progress, setProgress] = useState(0)
  const [feedback, setFeedback] = useState(null)
  const inputRef = useRef(null)

  const acceptedSet = useMemo(() => new Set(allowedExtensions), [])

  const validateFile = (file) => {
    const extIndex = file.name.lastIndexOf('.')
    const ext = extIndex > -1 ? file.name.slice(extIndex).toLowerCase() : ''
    return acceptedSet.has(ext)
  }

  const handleFile = (file) => {
    if (!file) {
      return
    }

    if (!validateFile(file)) {
      setFeedback({ type: 'error', message: 'File type is not allowed.' })
      return
    }

    setSelectedFile(file)
    setFeedback(null)
  }

  const onSubmit = async () => {
    if (!selectedFile || !onUpload) {
      return
    }

    try {
      setUploading(true)
      setProgress(0)
      await onUpload(selectedFile, setProgress)
      setFeedback({ type: 'success', message: `Uploaded ${selectedFile.name} to ${area}/${path || ''}` })
      setSelectedFile(null)
    } catch (error) {
      setFeedback({ type: 'error', message: error.response?.data?.detail || 'Upload failed.' })
    } finally {
      setUploading(false)
    }
  }

  const onDrop = (event) => {
    event.preventDefault()
    setIsDragging(false)
    handleFile(event.dataTransfer.files?.[0])
  }

  return (
    <div className="uploader">
      <div
        className={`dropzone ${isDragging ? 'dragging' : ''}`}
        onDragOver={(event) => {
          event.preventDefault()
          setIsDragging(true)
        }}
        onDragLeave={() => setIsDragging(false)}
        onDrop={onDrop}
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(event) => {
          if (event.key === 'Enter' || event.key === ' ') {
            event.preventDefault()
            inputRef.current?.click()
          }
        }}
      >
        <p>Drag a file here, or click to select one.</p>
        <small>Allowed: {allowedExtensions.join(', ')}</small>
        <input
          ref={inputRef}
          type="file"
          accept={accept}
          onChange={(event) => handleFile(event.target.files?.[0])}
          hidden
        />
      </div>

      {selectedFile ? <p>{selectedFile.name} ({formatFileSize(selectedFile.size)})</p> : null}

      {uploading ? (
        <div className="progress-wrap">
          <div className="progress-bar" style={{ width: `${progress}%` }} />
        </div>
      ) : null}

      <button type="button" className="btn btn-primary" onClick={onSubmit} disabled={!selectedFile || uploading}>
        {uploading ? 'Uploading...' : 'Start Upload'}
      </button>

      {feedback ? <p className={feedback.type === 'error' ? 'text-error' : 'text-success'}>{feedback.message}</p> : null}
    </div>
  )
}
