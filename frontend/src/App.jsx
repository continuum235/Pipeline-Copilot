import { useEffect, useMemo, useState } from "react";

const API_URL = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const response = await fetch(`${API_URL}${path}`, {
    headers: { "Content-Type": "application/json", ...options.headers },
    ...options,
  });

  if (!response.ok) {
    const detail = await response.text();
    throw new Error(detail || `Request failed with status ${response.status}`);
  }

  return response.status === 204 ? null : response.json();
}

function App() {
  const [tasks, setTasks] = useState([]);
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [filter, setFilter] = useState("all");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function loadTasks() {
    try {
      setError("");
      setTasks(await request("/tasks"));
    } catch (loadError) {
      setError(`Could not load tasks: ${loadError.message}`);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadTasks();
  }, []);

  async function addTask(event) {
    event.preventDefault();
    if (!title.trim()) return;

    try {
      setError("");
      const newTask = await request("/tasks", {
        method: "POST",
        body: JSON.stringify({
          title: title.trim(),
          description: description.trim() || null,
        }),
      });
      setTasks((currentTasks) => [...currentTasks, newTask]);
      setTitle("");
      setDescription("");
    } catch (taskError) {
      setError(`Could not create task: ${taskError.message}`);
    }
  }

  async function toggleTask(task) {
    try {
      const updatedTask = await request(`/tasks/${task.id}`, {
        method: "PUT",
        body: JSON.stringify({ done: !task.done }),
      });
      setTasks((currentTasks) =>
        currentTasks.map((currentTask) =>
          currentTask.id === updatedTask.id ? updatedTask : currentTask,
        ),
      );
    } catch (taskError) {
      setError(`Could not update task: ${taskError.message}`);
    }
  }

  async function deleteTask(taskId) {
    try {
      await request(`/tasks/${taskId}`, { method: "DELETE" });
      setTasks((currentTasks) => currentTasks.filter((task) => task.id !== taskId));
    } catch (taskError) {
      setError(`Could not delete task: ${taskError.message}`);
    }
  }

  const visibleTasks = useMemo(() => {
    if (filter === "active") return tasks.filter((task) => !task.done);
    if (filter === "completed") return tasks.filter((task) => task.done);
    return tasks;
  }, [filter, tasks]);

  const completedCount = tasks.filter((task) => task.done).length;

  return (
    <main className="page-shell">
      <section className="hero">
        <div>
          <p className="eyebrow">TASK TRACKER</p>
          <h1>Make progress visible.</h1>
          <p className="hero-copy">
            A focused workspace for turning today&apos;s priorities into finished work.
          </p>
        </div>
        <div className="progress-card">
          <span>{completedCount} completed</span>
          <strong>{tasks.length ? Math.round((completedCount / tasks.length) * 100) : 0}%</strong>
          <div className="progress-track">
            <div
              className="progress-value"
              style={{ width: `${tasks.length ? (completedCount / tasks.length) * 100 : 0}%` }}
            />
          </div>
        </div>
      </section>

      <section className="content-grid">
        <form className="task-form panel" onSubmit={addTask}>
          <div className="section-heading">
            <div>
              <p className="eyebrow">NEW TASK</p>
              <h2>What needs doing?</h2>
            </div>
            <span className="plus-mark">+</span>
          </div>
          <label>
            Title
            <input
              value={title}
              onChange={(event) => setTitle(event.target.value)}
              placeholder="e.g. Review deployment logs"
              maxLength={200}
              required
            />
          </label>
          <label>
            Description <span className="optional">Optional</span>
            <textarea
              value={description}
              onChange={(event) => setDescription(event.target.value)}
              placeholder="Add a little context..."
              rows="4"
            />
          </label>
          <button className="primary-button" type="submit">Add task <span>→</span></button>
        </form>

        <section className="tasks-panel panel">
          <div className="section-heading task-heading">
            <div>
              <p className="eyebrow">YOUR WORK</p>
              <h2>Tasks <span className="count-pill">{tasks.length}</span></h2>
            </div>
            <div className="filters" aria-label="Filter tasks">
              {[["all", "All"], ["active", "Active"], ["completed", "Done"]].map(([value, label]) => (
                <button
                  className={filter === value ? "filter-button selected" : "filter-button"}
                  key={value}
                  onClick={() => setFilter(value)}
                  type="button"
                >
                  {label}
                </button>
              ))}
            </div>
          </div>

          {error && <div className="error-message">{error}</div>}
          {loading && <p className="empty-state">Loading your tasks...</p>}
          {!loading && !visibleTasks.length && (
            <div className="empty-state">
              <span className="empty-icon">✦</span>
              <strong>{tasks.length ? "Nothing in this view" : "Your list is clear"}</strong>
              <span>{tasks.length ? "Try another filter." : "Add your first task to get moving."}</span>
            </div>
          )}
          <div className="task-list">
            {visibleTasks.map((task) => (
              <article className={task.done ? "task-row completed" : "task-row"} key={task.id}>
                <button
                  aria-label={task.done ? `Mark ${task.title} active` : `Complete ${task.title}`}
                  className="check-button"
                  onClick={() => toggleTask(task)}
                  type="button"
                >
                  {task.done ? "✓" : ""}
                </button>
                <div className="task-copy">
                  <h3>{task.title}</h3>
                  {task.description && <p>{task.description}</p>}
                </div>
                <button
                  aria-label={`Delete ${task.title}`}
                  className="delete-button"
                  onClick={() => deleteTask(task.id)}
                  type="button"
                >
                  ×
                </button>
              </article>
            ))}
          </div>
        </section>
      </section>
      <footer>Connected to FastAPI <span>•</span> Neon PostgreSQL</footer>
    </main>
  );
}

export default App;
