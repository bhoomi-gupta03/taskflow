// Which status buttons to show for each status. This mirrors the backend rules.
// The backend is still the one that enforces them.
const ACTIONS = {
  todo: [{ to: "in_progress", label: "Start" }],
  in_progress: [
    { to: "in_review", label: "Submit for review" },
    { to: "todo", label: "Move back" },
  ],
  in_review: [
    { to: "done", label: "Approve" },
    { to: "in_progress", label: "Send back", needsNote: true },
  ],
  done: [],
};

const STATUS_LABELS = {
  todo: "To do",
  in_progress: "In progress",
  in_review: "In review",
  done: "Done",
};

export default function TaskCard({ task, onChangeStatus, onDelete }) {
  function handleAction(action) {
    let note = null;
    if (action.needsNote) {
      note = window.prompt("Why is this being sent back? (required)");
      if (!note || !note.trim()) return;
    }
    onChangeStatus(task.id, action.to, note ? note.trim() : null);
  }

  return (
    <li className="card task-card">
      <div className="task-head">
        <h3>{task.title}</h3>
        <span className={`badge priority-${task.priority}`}>{task.priority}</span>
      </div>
      <span className={`badge status-${task.status}`}>{STATUS_LABELS[task.status]}</span>
      {task.description && <p className="task-desc">{task.description}</p>}
      {task.review_note && <p className="review-note">Review note: {task.review_note}</p>}
      <div className="row task-actions">
        {ACTIONS[task.status].map((action) => (
          <button key={action.to} className="btn btn-small" onClick={() => handleAction(action)}>
            {action.label}
          </button>
        ))}
        <button
          className="btn btn-small btn-danger"
          onClick={() => window.confirm("Delete this task?") && onDelete(task.id)}
        >
          Delete
        </button>
      </div>
    </li>
  );
}
