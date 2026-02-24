export default function ErrorMessage({ message, onRetry }) {
  if (!message) {
    return null
  }

  return (
    <div className="error-message" role="alert">
      <span aria-hidden="true">⚠</span>
      <span>{message}</span>
      {onRetry ? (
        <button type="button" className="btn btn-danger" onClick={onRetry}>
          Retry
        </button>
      ) : null}
    </div>
  )
}
