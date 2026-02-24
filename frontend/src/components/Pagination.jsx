export default function Pagination({ currentPage, totalItems, limit, onPageChange }) {
  const start = totalItems === 0 ? 0 : currentPage * limit + 1
  const end = Math.min((currentPage + 1) * limit, totalItems)
  const hasPrev = currentPage > 0
  const hasNext = end < totalItems

  return (
    <div className="pagination">
      <span className="pagination-text">Showing {start}-{end} of {totalItems}</span>
      <div className="pagination-controls">
        <button type="button" className="btn btn-secondary" onClick={() => onPageChange(currentPage - 1)} disabled={!hasPrev}>
          Previous
        </button>
        <span className="pagination-page">Page {currentPage + 1}</span>
        <button type="button" className="btn btn-secondary" onClick={() => onPageChange(currentPage + 1)} disabled={!hasNext}>
          Next
        </button>
      </div>
    </div>
  )
}
