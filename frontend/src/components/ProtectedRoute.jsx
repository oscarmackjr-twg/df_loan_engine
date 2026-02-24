import { Navigate, Outlet, useLocation } from 'react-router-dom'

import { useAuth } from '../hooks/useAuth'
import LoadingSpinner from './LoadingSpinner'

export default function ProtectedRoute({ requireAdmin = false, children }) {
  const { loading, isAuthenticated, isAdmin } = useAuth()
  const location = useLocation()

  if (loading) {
    return <LoadingSpinner message="Checking session..." />
  }

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />
  }

  if (requireAdmin && !isAdmin) {
    return (
      <div className="card">
        <h2>Access denied</h2>
        <p>This page is restricted to administrators.</p>
      </div>
    )
  }

  if (children) {
    return children
  }

  return <Outlet />
}
