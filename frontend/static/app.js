const state = { mode: 'image', timer: null };
const $ = (selector) => document.querySelector(selector);

function escapeHtml(value) {
  return String(value ?? '').replace(/[&<>'"]/g, (char) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&#039;', '"': '&quot;' }[char]));
}

function setNotice(message, kind = '') {
  const notice = $('#notice');
  notice.textContent = message;
  notice.className = `notice ${kind}`;
}

function artifactUrl(output) {
  const normalized = String(output).replaceAll('\\\\', '/').replace(/^([A-Za-z]):\\//, '');
  const projectRoot = '/vercel/share/v0-project/';
  return `/preview/${normalized.startsWith(projectRoot) ? normalized.slice(projectRoot.length) : normalized}`;
}

function renderJobs(jobs) {
  $('#job-count').textContent = jobs.length;
  $('#job-list').innerHTML = jobs.length ? jobs.map((job) => `
    <article class="job">
      <div class="job-top"><div class="job-title">${escapeHtml(job.mode)} / ${escapeHtml(job.scene)}</div><span class="badge ${escapeHtml(job.status)}">${escapeHtml(job.status)}</span></div>
      <div class="job-meta">${escapeHtml(job.account)}${job.panel ? ` · ${escapeHtml(job.panel)}` : ''} · ${new Date(job.created_at).toLocaleTimeString()}</div>
      <div class="progress"><i style="width:${Math.max(2, job.progress)}%"></i></div>
      <div class="job-message">${escapeHtml(job.message)} · ${job.progress}%</div>
      ${job.error ? `<div class="job-error">${escapeHtml(job.error)}</div>` : ''}
      ${job.status === 'succeeded' ? `<a class="artifact" href="${artifactUrl(job.output)}" target="_blank" rel="noreferrer">Open artifact ↗</a>` : ''}
    </article>`).join('') : '<div class="empty">No runs yet.<br>Start a workflow to inspect its trace.</div>';
}

async function refreshJobs() {
  try {
    const response = await fetch('/api/jobs', { cache: 'no-store' });
    if (!response.ok) throw new Error('API unavailable');
    const data = await response.json();
    renderJobs(data.jobs);
    if (data.jobs.some((job) => job.status === 'queued' || job.status === 'running')) {
      if (!state.timer) state.timer = setTimeout(() => { state.timer = null; refreshJobs(); }, 1500);
    }
  } catch (error) {
    setNotice('Cannot reach the orchestration API.', 'error');
  }
}

document.querySelectorAll('.segment').forEach((button) => button.addEventListener('click', () => {
  state.mode = button.dataset.mode;
  $('#mode').value = state.mode;
  document.querySelectorAll('.segment').forEach((item) => item.classList.toggle('active', item === button));
  $('#panel-field').style.display = state.mode === 'video' ? 'flex' : 'none';
}));

$('#job-form').addEventListener('submit', async (event) => {
  event.preventDefault();
  const button = event.currentTarget.querySelector('.run-button');
  button.disabled = true;
  setNotice('Submitting workflow to the queue...');
  const payload = { mode: $('#mode').value, account: $('#account').value, scene: $('#scene').value, panel: $('#panel').value, output: $('#output').value || null };
  try {
    const response = await fetch('/api/jobs', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
    const data = await response.json();
    if (!response.ok) throw new Error(data.detail || 'Unable to create job');
    setNotice(`Job ${data.job.id.slice(0, 8)} queued. Track progress in the active jobs rail.`, 'success');
    refreshJobs();
  } catch (error) {
    setNotice(error.message, 'error');
  } finally {
    button.disabled = false;
  }
});

$('#panel-field').style.display = 'none';
refreshJobs();
