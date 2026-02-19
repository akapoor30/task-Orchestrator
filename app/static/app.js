/**
 * Task Orchestrator — Frontend Application
 * Handles workflow submission, status polling, and live UI updates.
 */

// ── State ─────────────────────────────────────────────────
let activeWorkflowId = null;
let pollingInterval = null;
const POLL_MS = 2000;

// ── DOM Elements ──────────────────────────────────────────
const form = document.getElementById('workflow-form');
const textarea = document.getElementById('workflow-input');
const submitBtn = document.getElementById('submit-btn');
const pipelineSection = document.getElementById('pipeline-section');
const pipelineStages = document.getElementById('pipeline-stages');
const progressFill = document.getElementById('progress-fill');
const statsRow = document.getElementById('stats-row');
const taskList = document.getElementById('task-list');
const historyList = document.getElementById('history-list');
const toast = document.getElementById('toast');

// ── Pipeline stage order ──────────────────────────────────
const STAGES = ['pending', 'extracting', 'prioritizing', 'executing', 'completed'];

// ── Init ──────────────────────────────────────────────────
document.addEventListener('DOMContentLoaded', () => {
    loadHistory();
    form.addEventListener('submit', handleSubmit);
});

// ── Submit Workflow ───────────────────────────────────────
async function handleSubmit(e) {
    e.preventDefault();
    const rawInput = textarea.value.trim();
    if (!rawInput || rawInput.length < 10) return;

    submitBtn.disabled = true;
    submitBtn.innerHTML = '<span class="spinner"></span> Submitting…';

    try {
        const res = await fetch('/api/workflows/', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ raw_input: rawInput }),
        });

        if (!res.ok) {
            const err = await res.json();
            throw new Error(err.detail || 'Submission failed');
        }

        const data = await res.json();
        activeWorkflowId = data.workflow_id;
        textarea.value = '';
        showToast('Workflow submitted! Pipeline starting…', 'success');

        // Show pipeline & start polling
        pipelineSection.classList.add('active');
        resetPipeline();
        startPolling(activeWorkflowId);
        loadHistory();

    } catch (err) {
        showToast(err.message, 'error');
    } finally {
        submitBtn.disabled = false;
        submitBtn.innerHTML = `
      <svg xmlns="http://www.w3.org/2000/svg" fill="none" viewBox="0 0 24 24" stroke-width="2" stroke="currentColor" width="16" height="16">
        <path stroke-linecap="round" stroke-linejoin="round" d="M6 12L3.269 3.126A59.768 59.768 0 0121.485 12 59.77 59.77 0 013.27 20.876L5.999 12zm0 0h7.5" />
      </svg>
      Submit Workflow
    `;
    }
}

// ── Polling ───────────────────────────────────────────────
function startPolling(workflowId) {
    stopPolling();
    pollStatus(workflowId); // immediate first poll
    pollingInterval = setInterval(() => pollStatus(workflowId), POLL_MS);
}

function stopPolling() {
    if (pollingInterval) {
        clearInterval(pollingInterval);
        pollingInterval = null;
    }
}

async function pollStatus(workflowId) {
    try {
        const res = await fetch(`/api/workflows/${workflowId}/status`);
        if (!res.ok) return;

        const data = await res.json();
        updatePipeline(data.status);
        updateStats(data);
        updateTaskList(data.tasks || []);
        loadHistory();

        // Stop polling when done
        if (data.status === 'completed' || data.status === 'failed') {
            stopPolling();
            if (data.status === 'completed') {
                showToast('✅ Workflow completed successfully!', 'success');
            } else {
                showToast('❌ Workflow failed: ' + (data.error_message || 'Unknown error'), 'error');
            }
        }
    } catch (err) {
        console.error('Poll error:', err);
    }
}

// ── Pipeline UI ───────────────────────────────────────────
function resetPipeline() {
    const stages = pipelineStages.querySelectorAll('.pipeline__stage');
    const connectors = pipelineStages.querySelectorAll('.pipeline__connector');
    stages.forEach(s => s.classList.remove('active', 'completed', 'failed'));
    connectors.forEach(c => c.classList.remove('active', 'completed'));
    progressFill.style.width = '0%';
    statsRow.style.display = 'none';
}

function updatePipeline(status) {
    const stages = pipelineStages.querySelectorAll('.pipeline__stage');
    const connectors = pipelineStages.querySelectorAll('.pipeline__connector');
    const currentIdx = STAGES.indexOf(status);

    if (status === 'failed') {
        stages.forEach(s => {
            if (!s.classList.contains('completed')) {
                s.classList.add('failed');
            }
        });
        progressFill.style.width = '100%';
        progressFill.style.background = 'linear-gradient(135deg, #f43f5e, #e11d48)';
        return;
    }

    stages.forEach((stage, i) => {
        stage.classList.remove('active', 'completed', 'failed');
        if (i < currentIdx) {
            stage.classList.add('completed');
        } else if (i === currentIdx) {
            stage.classList.add('active');
        }
    });

    connectors.forEach((conn, i) => {
        conn.classList.remove('active', 'completed');
        if (i < currentIdx) {
            conn.classList.add('completed');
        } else if (i === currentIdx) {
            conn.classList.add('active');
        }
    });

    // Progress bar
    const progress = currentIdx >= 0 ? ((currentIdx + 1) / STAGES.length) * 100 : 0;
    progressFill.style.width = progress + '%';
    progressFill.style.background = 'var(--gradient-primary)';
}

// ── Stats ─────────────────────────────────────────────────
function updateStats(data) {
    if (data.total_tasks > 0) {
        statsRow.style.display = 'grid';
        document.getElementById('stat-total').textContent = data.total_tasks;
        document.getElementById('stat-completed').textContent = data.completed_tasks;

        const tasks = data.tasks || [];
        const running = tasks.filter(t => t.status === 'running').length;
        const pending = tasks.filter(t => t.status === 'pending').length;
        document.getElementById('stat-running').textContent = running;
        document.getElementById('stat-pending').textContent = pending;
    }
}

// ── Task List ─────────────────────────────────────────────
function updateTaskList(tasks) {
    if (!tasks.length) return;

    const priorityLabels = { 1: 'P1', 2: 'P2', 3: 'P3', 4: 'P4', 5: 'P5' };

    taskList.innerHTML = tasks.map(task => `
    <div class="task-item" style="animation-delay: ${tasks.indexOf(task) * 0.05}s">
      <div class="task-item__priority task-item__priority--${task.priority}">
        ${priorityLabels[task.priority] || 'P' + task.priority}
      </div>
      <div class="task-item__body">
        <div class="task-item__title">${escapeHtml(task.title)}</div>
        <div class="task-item__desc">${escapeHtml(task.description || '')}</div>
      </div>
      <div class="task-item__status task-item__status--${task.status}">
        ${task.status === 'running' ? '<span class="spinner"></span>' : ''}
        ${task.status}
      </div>
    </div>
  `).join('');
}

// ── History ───────────────────────────────────────────────
async function loadHistory() {
    try {
        const res = await fetch('/api/workflows/');
        if (!res.ok) return;

        const workflows = await res.json();

        if (!workflows.length) {
            historyList.innerHTML = `
        <div class="empty-state">
          <div class="empty-state__icon">🕐</div>
          <div class="empty-state__text">No workflows yet</div>
        </div>
      `;
            return;
        }

        historyList.innerHTML = workflows.map(wf => {
            const isActive = wf.id === activeWorkflowId;
            const timeAgo = formatTimeAgo(new Date(wf.created_at));
            const statusColors = {
                pending: 'rgba(100, 116, 139, 0.12)',
                extracting: 'rgba(99, 102, 241, 0.12)',
                prioritizing: 'rgba(139, 92, 246, 0.12)',
                executing: 'rgba(6, 182, 212, 0.12)',
                completed: 'rgba(16, 185, 129, 0.12)',
                failed: 'rgba(244, 63, 94, 0.12)',
            };

            return `
        <div class="history-item ${isActive ? 'active' : ''}" onclick="viewWorkflow(${wf.id})">
          <div class="history-item__status-dot history-item__status-dot--${wf.status}"></div>
          <div class="history-item__body">
            <div class="history-item__input">${escapeHtml(truncate(wf.raw_input, 60))}</div>
            <div class="history-item__meta">${timeAgo} · ${wf.task_count} tasks</div>
          </div>
          <span class="history-item__badge" style="background: ${statusColors[wf.status] || statusColors.pending}; color: var(--text-secondary)">
            ${wf.status}
          </span>
        </div>
      `;
        }).join('');

    } catch (err) {
        console.error('Failed to load history:', err);
    }
}

// ── View existing workflow ────────────────────────────────
async function viewWorkflow(id) {
    activeWorkflowId = id;
    pipelineSection.classList.add('active');
    resetPipeline();

    try {
        const res = await fetch(`/api/workflows/${id}/status`);
        if (!res.ok) return;
        const data = await res.json();

        updatePipeline(data.status);
        updateStats(data);
        updateTaskList(data.tasks || []);
        loadHistory();

        // Resume polling if still in-progress
        const inProgress = ['pending', 'extracting', 'prioritizing', 'executing'];
        if (inProgress.includes(data.status)) {
            startPolling(id);
        }
    } catch (err) {
        console.error('Failed to load workflow:', err);
    }
}

// ── Toast ─────────────────────────────────────────────────
function showToast(message, type = 'success') {
    toast.textContent = message;
    toast.className = `toast toast--${type} visible`;
    setTimeout(() => toast.classList.remove('visible'), 4000);
}

// ── Utilities ─────────────────────────────────────────────
function escapeHtml(str) {
    const div = document.createElement('div');
    div.textContent = str;
    return div.innerHTML;
}

function truncate(str, len) {
    return str.length > len ? str.slice(0, len) + '…' : str;
}

function formatTimeAgo(date) {
    const now = new Date();
    const seconds = Math.floor((now - date) / 1000);

    if (seconds < 60) return 'just now';
    if (seconds < 3600) return Math.floor(seconds / 60) + 'm ago';
    if (seconds < 86400) return Math.floor(seconds / 3600) + 'h ago';
    return Math.floor(seconds / 86400) + 'd ago';
}
