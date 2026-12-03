import { useCallback, useEffect, useState } from "react";
import { api } from "../api.js";
import TaskCard from "./TaskCard.jsx";
import TaskForm from "./TaskForm.jsx";

const STAT_ITEMS = [
  ["todo", "To do"],
  ["in_progress", "In progress"],
  ["in_review", "In review"],
  ["done", "Done"],
];

export default function Dashboard({ onLogout }) {
  const [tasks, setTasks] = useState({ items: [], total: 0, page: 1, page_size: 6 });
  const [stats, setStats] = useState(null);
  const [statusFilter, setStatusFilter] = useState("");
  const [searchInput, setSearchInput] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  // Wait 300 ms after the user stops typing before searching.
  useEffect(() => {
    const timer = setTimeout(() => {
      setSearch(searchInput);
      setPage(1);
    }, 300);
    return () => clearTimeout(timer);
  }, [searchInput]);

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const [taskPage, taskStats] = await Promise.all([
        api.listTasks({ status: statusFilter, q: search, page }),
        api.stats(),
      ]);
      setTasks(taskPage);
      setStats(taskStats);
    } catch (err) {
      if (err.status === 401) onLogout();
      else setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [statusFilter, search, page, onLogout]);

  useEffect(() => {
    load();
  }, [load]);

  async function handleCreate(task) {
    await api.createTask(task);
    setPage(1);
    await load();
  }

  async function handleChangeStatus(id, status, note) {
    try {
      await api.changeStatus(id, status, note);
      await load();
    } catch (err) {
      setError(err.message);
    }
  }

  async function handleDelete(id) {
    try {
      await api.deleteTask(id);
      // If that was the last task on this page, go back one page.
      if (tasks.items.length === 1 && page > 1) setPage(page - 1);
      else await load();
    } catch (err) {
      setError(err.message);
    }
  }

  const totalPages = Math.max(1, Math.ceil(tasks.total / tasks.page_size));

  return (
    <div className="dashboard">
      {stats && (
        <section className="stats">
          {STAT_ITEMS.map(([key, label]) => (
            <div className="card stat" key={key}>
              <strong>{stats[key]}</strong>
              <span>{label}</span>
            </div>
          ))}
        </section>
      )}

      <TaskForm onCreate={handleCreate} />

      <section className="filters">
        <input
          placeholder="Search by title"
          value={searchInput}
          onChange={(e) => setSearchInput(e.target.value)}
          aria-label="Search tasks"
        />
        <select
          value={statusFilter}
          onChange={(e) => {
            setStatusFilter(e.target.value);
            setPage(1);
          }}
          aria-label="Filter by status"
        >
          <option value="">All statuses</option>
          {STAT_ITEMS.map(([key, label]) => (
            <option key={key} value={key}>{label}</option>
          ))}
        </select>
      </section>

      {error && <p className="error">{error}</p>}
      {loading && <p className="center-note">Loading tasks...</p>}
      {!loading && tasks.items.length === 0 && <p className="center-note">No tasks found.</p>}

      <ul className="task-list">
        {tasks.items.map((task) => (
          <TaskCard key={task.id} task={task} onChangeStatus={handleChangeStatus} onDelete={handleDelete} />
        ))}
      </ul>

      <nav className="pager">
        <button className="btn btn-small" disabled={page <= 1} onClick={() => setPage(page - 1)}>
          Previous
        </button>
        <span>Page {page} of {totalPages}</span>
        <button className="btn btn-small" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>
          Next
        </button>
      </nav>
    </div>
  );
}
