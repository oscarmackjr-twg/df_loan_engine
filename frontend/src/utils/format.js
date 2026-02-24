export function formatCurrency(value) {
  if (value == null) {
    return '-'
  }

  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    minimumFractionDigits: 0,
    maximumFractionDigits: 0,
  }).format(value)
}

export function formatNumber(value, decimals = 0) {
  if (value == null) {
    return '-'
  }

  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(value)
}

export function formatPercent(value, decimals = 2) {
  if (value == null) {
    return '-'
  }

  return `${Number(value).toFixed(decimals)}%`
}

export function formatDate(isoString) {
  if (!isoString) {
    return '-'
  }

  return new Date(isoString).toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
  })
}

export function formatDateTime(isoString) {
  if (!isoString) {
    return '-'
  }

  return new Date(isoString).toLocaleString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  })
}

export function formatFileSize(bytes) {
  if (bytes == null || Number.isNaN(Number(bytes))) {
    return '-'
  }

  if (bytes === 0) {
    return '0 B'
  }

  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  const index = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1)
  const size = bytes / 1024 ** index
  return `${size.toFixed(index > 0 ? 1 : 0)} ${units[index]}`
}

export function formatDuration(startIso, endIso) {
  if (!startIso || !endIso) {
    return '-'
  }

  const diffMs = Math.max(0, new Date(endIso).getTime() - new Date(startIso).getTime())
  const seconds = Math.floor(diffMs / 1000)
  if (seconds < 60) {
    return `${seconds}s`
  }

  const minutes = Math.floor(seconds / 60)
  const remainingSeconds = seconds % 60
  return `${minutes}m ${remainingSeconds}s`
}

export function downloadBlob(response, defaultFilename = 'download') {
  const disposition = response.headers['content-disposition']
  let filename = defaultFilename

  if (disposition) {
    const match = disposition.match(/filename="?([^";]+)"?/i)
    if (match?.[1]) {
      filename = match[1]
    }
  }

  const url = window.URL.createObjectURL(new Blob([response.data]))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = filename
  document.body.appendChild(anchor)
  anchor.click()
  anchor.remove()
  window.URL.revokeObjectURL(url)
}
