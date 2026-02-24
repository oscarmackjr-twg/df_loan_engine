export default function DataTable({
  columns,
  data,
  onSort,
  sortKey,
  sortDir,
  emptyMessage = 'No records found.',
  onRowClick,
}) {
  const rows = Array.isArray(data) ? data : []

  return (
    <div className="table-wrap">
      <table className="table">
        <thead>
          <tr>
            {columns.map((column) => {
              const sortable = Boolean(column.sortable)
              const isActive = sortKey === column.key
              const icon = isActive ? (sortDir === 'asc' ? '▲' : '▼') : ''

              return (
                <th key={column.key}>
                  {sortable ? (
                    <button
                      type="button"
                      className="table-sort"
                      onClick={() => onSort?.(column.key)}
                      aria-label={`Sort by ${column.label}`}
                    >
                      <span>{column.label}</span>
                      <span>{icon}</span>
                    </button>
                  ) : (
                    column.label
                  )}
                </th>
              )
            })}
          </tr>
        </thead>
        <tbody>
          {rows.length === 0 ? (
            <tr>
              <td colSpan={columns.length} className="table-empty">{emptyMessage}</td>
            </tr>
          ) : (
            rows.map((row, index) => (
              <tr key={row.id || row.run_id || index} className={onRowClick ? 'clickable-row' : ''} onClick={() => onRowClick?.(row)}>
                {columns.map((column) => (
                  <td key={column.key}>{column.render ? column.render(row) : row[column.key] ?? '-'}</td>
                ))}
              </tr>
            ))
          )}
        </tbody>
      </table>
    </div>
  )
}
