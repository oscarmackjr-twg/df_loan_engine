import { NavLink, Outlet } from 'react-router-dom'
import { useState } from 'react'

import { useAuth } from '../hooks/useAuth'

const navItems = [
  { to: '/dashboard', label: 'Pipeline Runs', icon: '▶' },
  { to: '/exceptions', label: 'Exceptions', icon: '!' },
  { to: '/files', label: 'Files', icon: '▣' },
]

export default function Layout() {
  const [open, setOpen] = useState(false)
  const { user, isAdmin, logout } = useAuth()

  return (
    <div className="app-shell">
      <aside className={`sidebar ${open ? 'open' : ''}`}>
        <div>
          <h1>Loan Engine</h1>
          <nav className="sidebar-nav" aria-label="Primary navigation">
            {navItems.map((item) => (
              <NavLink key={item.to} to={item.to} className={({ isActive }) => (isActive ? 'active' : undefined)} onClick={() => setOpen(false)}>
                <span>{item.icon}</span>
                <span>{item.label}</span>
              </NavLink>
            ))}
            {isAdmin ? (
              <NavLink to="/users" className={({ isActive }) => (isActive ? 'active' : undefined)} onClick={() => setOpen(false)}>
                <span>☰</span>
                <span>Users</span>
              </NavLink>
            ) : null}
          </nav>
        </div>
        <div className="sidebar-footer">v1.0.0</div>
      </aside>

      <div className="content-shell">
        <header className="topbar">
          <div className="topbar-left">
            <button type="button" className="btn btn-secondary mobile-menu" onClick={() => setOpen((value) => !value)}>
              Menu
            </button>
            <h2>Loan Engine</h2>
          </div>
          <div className="topbar-user">
            <span>{user?.username}</span>
            <span className="role-badge">{user?.role}</span>
            <button type="button" className="btn btn-danger" onClick={logout}>Logout</button>
          </div>
        </header>
        <main className="page-content">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
