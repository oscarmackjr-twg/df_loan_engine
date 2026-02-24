import { useCallback, useEffect, useState } from 'react'

import { listUsers, registerUser, updateUser } from '../api/auth'
import { getSalesTeams } from '../api/runs'
import DataTable from '../components/DataTable'
import ErrorMessage from '../components/ErrorMessage'
import LoadingSpinner from '../components/LoadingSpinner'
import Modal from '../components/Modal'
import { useAuth } from '../hooks/useAuth'

const defaultForm = {
  email: '',
  username: '',
  full_name: '',
  password: '',
  role: 'analyst',
  sales_team_id: '',
  is_active: true,
}

function validate(form, isEdit = false) {
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) {
    return 'Enter a valid email address.'
  }

  if (form.username.length < 3 || form.username.length > 50) {
    return 'Username must be 3 to 50 characters.'
  }

  if (!isEdit && form.password.length < 8) {
    return 'Password must be at least 8 characters.'
  }

  if (isEdit && form.password && form.password.length < 8) {
    return 'Password must be at least 8 characters.'
  }

  return null
}

export default function UsersPage() {
  const { isAdmin } = useAuth()
  const [users, setUsers] = useState([])
  const [salesTeams, setSalesTeams] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [isModalOpen, setIsModalOpen] = useState(false)
  const [editingUser, setEditingUser] = useState(null)
  const [form, setForm] = useState(defaultForm)
  const [submitting, setSubmitting] = useState(false)

  const load = useCallback(async () => {
    if (!isAdmin) {
      setLoading(false)
      return
    }

    setLoading(true)
    setError(null)

    try {
      const [usersData, teams] = await Promise.all([listUsers({ skip: 0, limit: 500 }), getSalesTeams()])
      setUsers(Array.isArray(usersData) ? usersData : [])
      setSalesTeams(Array.isArray(teams) ? teams : [])
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load users.')
    } finally {
      setLoading(false)
    }
  }, [isAdmin])

  useEffect(() => {
    load()
  }, [load])

  if (!isAdmin) {
    return (
      <section className="card">
        <h1>Users</h1>
        <p>Access restricted to administrators.</p>
      </section>
    )
  }

  const openCreate = () => {
    setEditingUser(null)
    setForm({ ...defaultForm })
    setIsModalOpen(true)
  }

  const openEdit = (user) => {
    setEditingUser(user)
    setForm({
      email: user.email || '',
      username: user.username || '',
      full_name: user.full_name || '',
      password: '',
      role: user.role || 'analyst',
      sales_team_id: user.sales_team_id || '',
      is_active: Boolean(user.is_active),
    })
    setIsModalOpen(true)
  }

  const submit = async (event) => {
    event.preventDefault()

    const validationError = validate(form, Boolean(editingUser))
    if (validationError) {
      setError(validationError)
      return
    }

    setSubmitting(true)
    setError(null)

    const payload = {
      email: form.email,
      username: form.username,
      full_name: form.full_name || null,
      role: form.role,
      sales_team_id: form.role === 'sales_team' && form.sales_team_id ? Number(form.sales_team_id) : null,
      is_active: form.is_active,
    }

    if (form.password) {
      payload.password = form.password
    }

    try {
      if (editingUser) {
        await updateUser(editingUser.id, payload)
      } else {
        if (!payload.password) {
          payload.password = form.password
        }
        await registerUser(payload)
      }
      setIsModalOpen(false)
      setEditingUser(null)
      setForm({ ...defaultForm })
      await load()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save user.')
    } finally {
      setSubmitting(false)
    }
  }

  const columns = [
    { key: 'username', label: 'Username', sortable: true },
    { key: 'email', label: 'Email', sortable: true },
    { key: 'full_name', label: 'Full Name', sortable: true },
    { key: 'role', label: 'Role', sortable: true, render: (row) => <span className="role-badge">{row.role}</span> },
    {
      key: 'sales_team_id',
      label: 'Sales Team',
      sortable: true,
      render: (row) => salesTeams.find((team) => team.id === row.sales_team_id)?.name || '-',
    },
    {
      key: 'is_active',
      label: 'Active',
      sortable: true,
      render: (row) => <span className={row.is_active ? 'text-success' : 'text-error'}>{row.is_active ? 'Active' : 'Inactive'}</span>,
    },
    {
      key: 'actions',
      label: 'Actions',
      sortable: false,
      render: (row) => (
        <div style={{ display: 'flex', gap: 6 }}>
          <button type="button" className="btn btn-secondary" onClick={() => openEdit(row)}>Edit</button>
          <button
            type="button"
            className="btn btn-secondary"
            onClick={async () => {
              await updateUser(row.id, {
                email: row.email,
                username: row.username,
                full_name: row.full_name,
                role: row.role,
                sales_team_id: row.sales_team_id,
                is_active: !row.is_active,
              })
              await load()
            }}
          >
            Toggle Active
          </button>
        </div>
      ),
    },
  ]

  return (
    <section>
      <div className="page-header">
        <h1>Users</h1>
        <button type="button" className="btn btn-primary" onClick={openCreate}>Add User</button>
      </div>

      <ErrorMessage message={error} onRetry={load} />
      {loading ? <LoadingSpinner message="Loading users..." /> : <DataTable columns={columns} data={users} />}

      <Modal
        isOpen={isModalOpen}
        onClose={() => {
          setIsModalOpen(false)
          setEditingUser(null)
          setForm({ ...defaultForm })
        }}
        title={editingUser ? 'Edit User' : 'Add User'}
        footer={
          <>
            <button
              type="button"
              className="btn btn-secondary"
              onClick={() => {
                setIsModalOpen(false)
                setEditingUser(null)
                setForm({ ...defaultForm })
              }}
            >
              Cancel
            </button>
            <button type="submit" form="user-form" className="btn btn-primary" disabled={submitting}>
              {submitting ? 'Saving...' : 'Save'}
            </button>
          </>
        }
      >
        <form id="user-form" className="form-grid two" onSubmit={submit}>
          <div>
            <label htmlFor="user-email">Email</label>
            <input id="user-email" type="email" value={form.email} onChange={(event) => setForm((prev) => ({ ...prev, email: event.target.value }))} required />
          </div>
          <div>
            <label htmlFor="user-username">Username</label>
            <input id="user-username" value={form.username} onChange={(event) => setForm((prev) => ({ ...prev, username: event.target.value }))} required />
          </div>
          <div>
            <label htmlFor="user-full-name">Full Name</label>
            <input id="user-full-name" value={form.full_name} onChange={(event) => setForm((prev) => ({ ...prev, full_name: event.target.value }))} />
          </div>
          <div>
            <label htmlFor="user-password">Password {editingUser ? '(optional)' : ''}</label>
            <input id="user-password" type="password" value={form.password} onChange={(event) => setForm((prev) => ({ ...prev, password: event.target.value }))} />
          </div>
          <div>
            <label htmlFor="user-role">Role</label>
            <select id="user-role" value={form.role} onChange={(event) => setForm((prev) => ({ ...prev, role: event.target.value }))}>
              <option value="admin">Admin</option>
              <option value="analyst">Analyst</option>
              <option value="sales_team">Sales Team</option>
            </select>
          </div>
          <div>
            <label htmlFor="user-team">Sales Team</label>
            <select
              id="user-team"
              value={form.sales_team_id}
              onChange={(event) => setForm((prev) => ({ ...prev, sales_team_id: event.target.value }))}
              disabled={form.role !== 'sales_team'}
            >
              <option value="">None</option>
              {salesTeams.map((team) => <option key={team.id} value={team.id}>{team.name}</option>)}
            </select>
          </div>
          <div>
            <label htmlFor="user-active">Active</label>
            <input
              id="user-active"
              type="checkbox"
              checked={form.is_active}
              onChange={(event) => setForm((prev) => ({ ...prev, is_active: event.target.checked }))}
            />
          </div>
        </form>
      </Modal>
    </section>
  )
}
