"""Vision Agent HTML UI — simple single-page interface."""
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

app = FastAPI()

UI_HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Vision Agent</title>
<style>
* { box-sizing: border-box; margin: 0; padding: 0; }
body { font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif; background: #0d1117; color: #c9d1d9; }
.header { background: #161b22; border-bottom: 1px solid #30363d; padding: 16px 24px; }
.header h1 { font-size: 20px; color: #58a6ff; }
.header span { font-size: 12px; color: #8b949e; }
.container { max-width: 1200px; margin: 0 auto; padding: 24px; display: grid; grid-template-columns: 1fr 1fr; gap: 24px; }
.panel { background: #161b22; border: 1px solid #30363d; border-radius: 8px; padding: 20px; }
.panel h2 { font-size: 16px; margin-bottom: 16px; color: #f0f6fc; border-bottom: 1px solid #21262d; padding-bottom: 8px; }
textarea, input { width: 100%; background: #0d1117; border: 1px solid #30363d; border-radius: 6px; color: #c9d1d9; padding: 12px; font-size: 14px; font-family: inherit; }
textarea { min-height: 80px; resize: vertical; }
input[type="file"] { padding: 8px; }
.image-preview { max-width: 100%; max-height: 300px; border-radius: 6px; margin: 12px 0; display: none; }
.btn { background: #238636; color: white; border: none; padding: 10px 24px; border-radius: 6px; font-size: 14px; cursor: pointer; width: 100%; margin-top: 12px; }
.btn:hover { background: #2ea043; }
.btn:disabled { background: #30363d; cursor: not-allowed; }
.report { grid-column: 1 / -1; min-height: 400px; white-space: pre-wrap; font-family: monospace; font-size: 13px; line-height: 1.6; background: #0d1117; padding: 16px; border-radius: 6px; border: 1px solid #21262d; overflow-x: auto; }
.report h1, .report h2, .report h3 { color: #58a6ff; margin: 12px 0 8px; }
.report code { background: #21262d; padding: 2px 6px; border-radius: 3px; }
.status { font-size: 12px; color: #8b949e; margin-top: 8px; }
.trace { margin-top: 12px; font-size: 12px; color: #8b949e; }
.trace-item { padding: 4px 0; border-bottom: 1px solid #21262d; }
.error { color: #f85149; background: #1f1618; border: 1px solid #3d1f1f; padding: 12px; border-radius: 6px; }
.success { color: #3fb950; }
</style>
</head>
<body>
<div class="header">
  <h1>Vision Agent</h1>
  <span>Multi-Expert Analysis System | 多专家视觉分析系统</span>
</div>
<div class="container">
  <div class="panel">
    <h2>Input</h2>
    <label>Goal / Question:</label>
    <textarea id="goal" placeholder="e.g. 描述这张图片，分析场景、物体和氛围"></textarea>
    <label style="display:block; margin-top:12px;">Image:</label>
    <input type="file" id="image" accept="image/*">
    <img id="preview" class="image-preview">
    <button class="btn" id="analyzeBtn">Analyze</button>
    <div class="status" id="status">Ready</div>
  </div>
  <div class="panel">
    <h2>Pipeline Status</h2>
    <div id="trace">Waiting for analysis...</div>
  </div>
  <div class="panel report" id="report">
    <em>Upload an image and enter a question, then click "Analyze".</em>
  </div>
</div>
<script>
const API = '/analyze';
const img = document.getElementById('image');
const preview = document.getElementById('preview');
img.onchange = () => {
  const f = img.files[0];
  if (f) { const r = new FileReader(); r.onload = e => { preview.src = e.target.result; preview.style.display = 'block'; }; r.readAsDataURL(f); }
};
document.getElementById('analyzeBtn').onclick = async () => {
  const btn = document.getElementById('analyzeBtn');
  const status = document.getElementById('status');
  const report = document.getElementById('report');
  const trace = document.getElementById('trace');
  btn.disabled = true; status.textContent = 'Analyzing...';
  trace.innerHTML = '<div>🚀 Starting pipeline...</div>';
  report.innerHTML = '<em>Processing...</em>';
  try {
    const form = new FormData();
    form.append('goal', document.getElementById('goal').value || 'Describe this image');
    if (img.files[0]) form.append('image', img.files[0]);
    const resp = await fetch(API, { method: 'POST', body: form });
    const data = await resp.json();
    if (!resp.ok) { throw new Error(data.error || data.detail || `HTTP ${resp.status}`); }
    let planHtml = '<div><strong>Plan:</strong></div>';
    (data.plan || []).forEach(p => { planHtml += `<div class="trace-item">👁 <b>${p.expert}</b>: ${p.prompt}</div>`; });
    planHtml += '<br><div><strong>Experts:</strong></div>';
    const outputs = data.expert_outputs || {};
    Object.keys(outputs).forEach(name => {
      const out = outputs[name];
      planHtml += `<div class="trace-item">✅ <b>${name}</b>: ${(out.description || out.summary || JSON.stringify(out)).substring(0, 120)}...</div>`;
    });
    if (data.verification) {
      const v = data.verification;
      planHtml += `<br><div><strong>Verification:</strong> ${v.pass ? '<span class="success">✅ PASS</span>' : '<span class="error">❌ ISSUES FOUND</span>'} (${(v.overall_confidence||0).toFixed(2)})</div>`;
    }
    if (data.correction_count > 0) planHtml += `<div>🔄 Corrections: ${data.correction_count} round(s)</div>`;
    trace.innerHTML = planHtml;
    report.innerHTML = data.final_report || 'No report generated.';
    status.textContent = `✅ Done (trace: ${data.trace_id})`;
  } catch(e) {
    report.innerHTML = `<div class="error">Error: ${e.message}</div>`;
    status.textContent = '❌ Failed';
  }
  btn.disabled = false;
};
</script>
</body>
</html>"""
