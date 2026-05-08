// ============================================
// MedCheck AI — dashboard.js (Flask API version)
// ============================================

let currentUser   = null;
let selectedSymptoms = [];

// ── INIT (Combined for better performance) ───────────────────
document.addEventListener("DOMContentLoaded", async () => {
  // 1. Verify session with backend
  try {
    const res  = await fetch("/api/auth/me", { credentials: "include" });
    if (!res.ok) { window.location.href = "/login"; return; }
    const data = await res.json();
    currentUser = data.user;
  } catch {
    window.location.href = "/login";
    return;
  }

  // 2. Set UI Elements
  document.getElementById("sidebarAvatar").textContent = currentUser.role === "admin" ? "🏥" : "👤";
  document.getElementById("sidebarName").textContent   = currentUser.username;
  document.getElementById("sidebarRole").textContent   = currentUser.role === "admin" ? "Administrator" : "Patient";
  document.getElementById("topbarName").textContent    = currentUser.username;
  document.getElementById("currentDate").textContent   = new Date().toLocaleDateString("en-US", {
    weekday:"short", month:"short", day:"numeric", year:"numeric"
  });

  if (currentUser.role === "admin") {
    document.getElementById("adminNavItem").classList.remove("hidden");
  }

  // 3. Kickoff Functions
  buildSymptomGrid();
  setupPhotoUpload(); 
  await loadStats();
  await loadRecentActivity();
  navigateTo("dashboard");
});

// ── UPDATED LOGOUT ────────────────────────────────────────────
function handleLogout() {
  if (!confirm("Log out of MedCheck AI?")) return;
  // Redirects directly to your Flask logout route
  window.location.href = "/logout"; 
}

// ── NAVIGATION ────────────────────────────────────────────────
function navigateTo(page) {
  document.querySelectorAll(".page-section").forEach(s => s.classList.remove("active"));
  document.querySelectorAll(".nav-item").forEach(n => n.classList.remove("active"));
  const section = document.getElementById("page-" + page);
  if (section) section.classList.add("active");
  const navEl = document.getElementById("nav-" + page);
  if (navEl) navEl.classList.add("active");

  const titles = {
    dashboard: ["Dashboard",       "Overview & Quick Stats"],
    checker:   ["Symptom Checker", "AI-Powered Diagnosis"],
    history:   ["Medical History", "Past Diagnoses"],
    admin:     ["Admin Panel",     "System Management"],
  };
  const [title, sub] = titles[page] || ["MedCheck", ""];
  document.getElementById("pageTitle").textContent     = title;
  document.getElementById("pageSubtitle").textContent = sub;

  if (page === "history") loadHistory();
  if (page === "admin")   loadAdminPanel();
}

// ── STATS ─────────────────────────────────────────────────────
async function loadStats() {
  try {
    const res  = await fetch("/api/stats", { credentials: "include" });
    const data = await res.json();
    document.getElementById("statChecks").textContent  = data.total_checks  ?? 0;
    document.getElementById("statToday").textContent   = data.today          ?? 0;
    document.getElementById("statHighRisk").textContent= data.high_risk      ?? 0;
  } catch { /* silently fail */ }
}

// ── RECENT ACTIVITY ───────────────────────────────────────────
async function loadRecentActivity() {
  try {
    const res     = await fetch("/api/history", { credentials: "include" });
    const data    = await res.json();
    const history = (data.history || []).slice(0, 5);
    const el       = document.getElementById("recentActivity");

    if (!history.length) {
      el.innerHTML = '<p style="font-family:var(--font-body);font-size:13px;color:rgba(0,48,73,.4);padding:16px 0">No recent activity yet.</p>';
      return;
    }

    const dotColor = s => (s === "critical" || s === "high") ? "red" : s === "medium" ? "blue" : "green";
    el.innerHTML = history.map(h => `
      <div class="activity-item">
        <div class="activity-dot activity-dot-${dotColor(h.severity)}"></div>
        <div>
          <div class="activity-text">${h.diagnosis}</div>
          <div class="activity-time">${new Date(h.created_at).toLocaleString()} · ${h.confidence}% confidence · <em>${h.source}</em></div>
        </div>
      </div>`).join("");
  } catch { /* silently fail */ }
}

// ── SYMPTOM GRID ──────────────────────────────────────────────
const SYMPTOMS_LIST = [
  { id:"fever",             label:"🌡 Fever"             },
  { id:"cough",             label:"🫁 Cough"             },
  { id:"sore_throat",       label:"😮 Sore Throat"       },
  { id:"runny_nose",        label:"🤧 Runny Nose"        },
  { id:"headache",          label:"🤕 Headache"          },
  { id:"fatigue",           label:"😴 Fatigue"           },
  { id:"body_aches",        label:"💪 Body Aches"        },
  { id:"chills",            label:"🥶 Chills"            },
  { id:"nausea",            label:"🤢 Nausea"            },
  { id:"vomiting",          label:"🤮 Vomiting"          },
  { id:"diarrhea",          label:"🚽 Diarrhea"          },
  { id:"stomach_pain",      label:"🫃 Stomach Pain"      },
  { id:"chest_pain",        label:"💔 Chest Pain"        },
  { id:"shortness_breath",  label:"😮‍💨 Short Breath"   },
  { id:"dizziness",         label:"😵 Dizziness"         },
  { id:"rash",              label:"🔴 Skin Rash"         },
  { id:"itching",           label:"🖐 Itching"           },
  { id:"swollen_lymph",     label:"🫀 Swollen Lymph"     },
  { id:"loss_taste_smell",  label:"👃 Loss Taste/Smell"  },
  { id:"eye_redness",       label:"👁 Red Eyes"           },
  { id:"ear_pain",          label:"👂 Ear Pain"          },
  { id:"joint_pain",        label:"🦴 Joint Pain"        },
  { id:"muscle_cramp",      label:"🦵 Muscle Cramp"      },
  { id:"back_pain",         label:"🔙 Back Pain"         },
  { id:"frequent_urination",label:"🚾 Frequent Urination"},
  { id:"painful_urination", label:"⚡ Painful Urination" },
  { id:"dark_urine",        label:"💧 Dark Urine"        },
  { id:"jaundice",          label:"🟡 Jaundice"          },
  { id:"confusion",         label:"😕 Confusion"         },
  { id:"stiff_neck",        label:"😤 Stiff Neck"        },
  { id:"sensitivity_light", label:"☀ Light Sensitivity" },
  { id:"seizure",           label:"⚡ Seizure"           },
];

function buildSymptomGrid() {
  document.getElementById("symptomGrid").innerHTML = SYMPTOMS_LIST.map(s => `
    <div class="symptom-chip" id="chip-${s.id}" onclick="toggleSymptom('${s.id}', this)">${s.label}</div>
  `).join("");
  updateSelectedTags();
}

function toggleSymptom(id, el) {
  if (selectedSymptoms.includes(id)) {
    selectedSymptoms = selectedSymptoms.filter(s => s !== id);
    el.classList.remove("selected");
  } else {
    selectedSymptoms.push(id);
    el.classList.add("selected");
  }
  updateSelectedTags();
}

function updateSelectedTags() {
  const el = document.getElementById("selectedTags");
  if (!selectedSymptoms.length) {
    el.innerHTML = '<span style="font-family:var(--font-body);font-size:12px;color:rgba(0,48,73,.35);font-weight:600">No symptoms selected</span>';
    return;
  }
  el.innerHTML = selectedSymptoms.map(id => {
    const s = SYMPTOMS_LIST.find(x => x.id === id);
    return `<span class="tag tag-blue">${s ? s.label : id}</span>`;
  }).join("");
}

function clearSymptoms() {
  selectedSymptoms = [];
  document.querySelectorAll(".symptom-chip").forEach(c => c.classList.remove("selected"));
  updateSelectedTags();
  document.getElementById("resultArea").innerHTML = `
    <div class="result-placeholder">
      <div class="result-placeholder-icon">🩺</div>
      <span>Select symptoms and click Analyze</span>
    </div>`;
}

// ── PHOTO UPLOAD ──────────────────────────────────────────────
function setupPhotoUpload() {
  const drop    = document.getElementById("photoDrop");
  const input   = document.getElementById("photoInput");
  const preview = document.getElementById("photoPreview");
  const img     = document.getElementById("previewImg");

  if (!drop || !input) return;

  drop.addEventListener("click", () => input.click());
  drop.addEventListener("dragover",  e => { e.preventDefault(); drop.classList.add("drag-over"); });
  drop.addEventListener("dragleave", () => drop.classList.remove("drag-over"));
  drop.addEventListener("drop", e => {
    e.preventDefault(); drop.classList.remove("drag-over");
    const file = e.dataTransfer.files[0];
    if (file && file.type.startsWith("image/")) handlePhoto(file, img, preview);
  });
  input.addEventListener("change", () => {
    if (input.files[0]) handlePhoto(input.files[0], img, preview);
  });
}

function handlePhoto(file, img, preview) {
  const reader = new FileReader();
  reader.onload = e => {
    img.src = e.target.result;
    preview.style.display = "block";
    window._uploadedPhotoBase64 = e.target.result;
  };
  reader.readAsDataURL(file);
}

// ── DIAGNOSIS ─────────────────────────────────────────────────
async function runDiagnosis() {
  if (!selectedSymptoms.length) { alert("Please select at least one symptom."); return; }

  const resultArea = document.getElementById("resultArea");
  resultArea.innerHTML = `
    <div class="ai-thinking">
      <div class="thinking-dots">
        <div class="thinking-dot"></div><div class="thinking-dot"></div><div class="thinking-dot"></div>
      </div>
      <span>Analyzing with AI...</span>
    </div>`;

  try {
    const res  = await fetch("/api/analyze/symptoms", {
      method: "POST",
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ symptoms: selectedSymptoms }),
    });
    const data = await res.json();

    if (!data.success) {
      resultArea.innerHTML = `<div class="result-placeholder"><div class="result-placeholder-icon">⚠️</div><span>${data.error || "Analysis failed."}</span></div>`;
      return;
    }

    renderResult(data.result);
    await loadStats();
    await loadRecentActivity();

  } catch (err) {
    resultArea.innerHTML = `<div class="result-placeholder"><div class="result-placeholder-icon">❌</div><span>Network error. Is the Flask server running?</span></div>`;
  }
}

function renderResult(r) {
  const resultArea     = document.getElementById("resultArea");
  const sevColor       = { low:"tag-green", medium:"tag-orange", high:"tag-red", critical:"tag-red" };
  const emergencyBanner = r.emergency
    ? `<div style="background:rgba(193,18,31,.1);border:1.5px solid var(--red-mid);border-radius:10px;padding:12px 16px;margin-bottom:14px;font-family:var(--font-body);font-size:13px;font-weight:700;color:var(--red-dark)">
        🚨 <strong>EMERGENCY:</strong> These symptoms may be life-threatening. Call emergency services immediately.
       </div>` : "";

  const sourceLabel = r.source === "knowledge_base"
    ? '<span class="tag tag-green" style="font-size:10px">⚡ Knowledge Base</span>'
    : '<span class="tag tag-blue" style="font-size:10px">🤖 Groq AI</span>';

  resultArea.innerHTML = `
    <div class="diagnosis-result">
      ${emergencyBanner}
      <div style="display:flex;align-items:flex-start;justify-content:space-between;gap:10px;margin-bottom:12px;flex-wrap:wrap">
        <div class="diagnosis-name">${r.primary_diagnosis || r.possible_conditions?.[0] || "Analysis Complete"}</div>
        <div style="display:flex;gap:6px;flex-wrap:wrap">
          <span class="tag ${sevColor[r.severity] || 'tag-blue'}">${r.severity}</span>
          ${sourceLabel}
        </div>
      </div>
      <p style="font-family:var(--font-body);font-size:14px;font-weight:500;color:var(--text-dark);margin-bottom:12px;line-height:1.65">${r.description || r.visual_findings || ""}</p>

      <div class="confidence-label">
        <span>AI Confidence</span><span>${r.confidence}%</span>
      </div>
      <div class="confidence-bar">
        <div class="confidence-fill" style="width:0%" id="confFill"></div>
      </div>

      ${(r.recommendations || []).length ? `
        <div class="diagnosis-section-title">RECOMMENDATIONS</div>
        <ul class="diagnosis-list">
          ${(r.recommendations).map(rec => `<li>${rec}</li>`).join("")}
        </ul>` : ""}

      ${(r.alternatives || r.possible_conditions || []).length ? `
        <div class="diagnosis-section-title">OTHER POSSIBILITIES</div>
        <div class="alternatives-list">
          ${(r.alternatives || r.possible_conditions).map(a => `<span class="tag tag-blue">${a}</span>`).join("")}
        </div>` : ""}

      ${r.see_doctor ? `
        <div style="margin-top:16px;padding:12px 16px;background:rgba(0,48,73,.06);border-radius:10px;font-family:var(--font-body);font-size:12px;font-weight:700;color:var(--blue-deep);border-left:3px solid var(--blue-mid)">
          👨‍⚕️ <strong>Doctor visit recommended.</strong> This requires professional evaluation.
        </div>` : ""}

      <p style="font-family:var(--font-body);font-size:11px;font-weight:500;color:rgba(0,48,73,.45);margin-top:14px">${r.disclaimer || "For informational purposes only. Always consult a licensed medical professional."}</p>
    </div>`;

  setTimeout(() => {
    const fill = document.getElementById("confFill");
    if (fill) fill.style.width = r.confidence + "%";
  }, 100);
}

// ── HISTORY ───────────────────────────────────────────────────
async function loadHistory() {
  try {
    const res     = await fetch("/api/history", { credentials: "include" });
    const data    = await res.json();
    const history = data.history || [];
    const tbody   = document.getElementById("historyTableBody");
    const empty   = document.getElementById("historyEmpty");

    if (!history.length) {
      tbody.innerHTML = "";
      empty?.classList.remove("hidden");
      return;
    }
    empty?.classList.add("hidden");

    const svColors = { low:"tag-green", medium:"tag-orange", high:"tag-red", critical:"tag-red" };
    tbody.innerHTML = history.map(h => `
      <tr>
        <td style="font-family:var(--font-mono);font-size:11px;color:var(--blue-mid)">${new Date(h.created_at).toLocaleString()}</td>
        <td><strong>${h.diagnosis}</strong></td>
        <td style="font-size:13px">${JSON.parse(h.symptoms || "[]").slice(0,3).join(", ")}</td>
        <td><span class="tag ${svColors[h.severity] || "tag-blue"}">${h.severity}</span></td>
        <td style="font-family:var(--font-mono);font-size:12px">${h.confidence}%</td>
        <td><span class="tag tag-blue" style="font-size:10px">${h.source}</span></td>
        <td><button class="btn btn-ghost btn-sm" onclick="deleteRecord(${h.id})">🗑</button></td>
      </tr>`).join("");
  } catch { /* silently fail */ }
}

async function deleteRecord(id) {
  if (!confirm("Delete this record?")) return;
  await fetch(`/api/history/${id}`, { method: "DELETE", credentials: "include" });
  loadHistory();
}

async function clearHistory() {
  if (!confirm("Clear all your medical history?")) return;
  const records = await (await fetch("/api/history", { credentials: "include" })).json();
  for (const r of (records.history || [])) {
    await fetch(`/api/history/${r.id}`, { method: "DELETE", credentials: "include" });
  }
  loadHistory();
  loadStats();
}

// ── ADMIN PANEL ────────────────────────────────────────────────
async function loadAdminPanel() {
  if (currentUser.role !== "admin") return;

  try {
    const [statsRes, logsRes, usersRes] = await Promise.all([
      fetch("/admin/stats",    { credentials: "include" }),
      fetch("/admin/logs",     { credentials: "include" }),
      fetch("/admin/users",    { credentials: "include" }),
    ]);

    const stats = await statsRes.json();
    const logs  = await logsRes.json();
    const users = await usersRes.json();

    document.getElementById("adminTotalDiagnoses").textContent = stats.total_diagnoses ?? 0;
    document.getElementById("adminCritical").textContent       = stats.critical_cases  ?? 0;
    document.getElementById("adminHighRisk").textContent       = stats.high_risk       ?? 0;

    // Breakdown chart
    const breakdown = document.getElementById("diagnosisBreakdown");
    const maxCount  = Math.max(...(stats.breakdown || []).map(b => b.count), 1);
    breakdown.innerHTML = (stats.breakdown || []).map(b => `
      <div style="display:flex;align-items:center;gap:10px;margin-bottom:10px">
        <div style="flex:1;font-family:var(--font-body);font-size:14px;font-weight:600;color:var(--text-dark)">${b.diagnosis}</div>
        <div style="font-family:var(--font-mono);font-size:12px;color:var(--blue-mid);min-width:24px;text-align:right">${b.count}</div>
        <div style="width:100px;height:7px;background:rgba(102,155,188,.2);border-radius:4px;overflow:hidden">
          <div style="height:100%;width:${(b.count/maxCount)*100}%;background:var(--blue-mid);border-radius:4px;transition:width .6s ease"></div>
        </div>
      </div>`).join("") || '<p style="font-family:var(--font-body);font-size:13px;color:rgba(0,48,73,.4)">No data yet.</p>';

    // Login logs
    const logsEl = document.getElementById("loginLogsTable");
    if (logsEl) {
      logsEl.innerHTML = (logs.logs || []).slice(0, 20).map(l => `
        <tr>
          <td style="font-family:var(--font-mono);font-size:11px;color:var(--blue-mid)">${new Date(l.timestamp).toLocaleString()}</td>
          <td><strong>${l.username}</strong></td>
          <td style="font-family:var(--font-mono);font-size:11px">${l.ip_address}</td>
          <td>${l.success ? '<span class="tag tag-green">✓ OK</span>' : '<span class="tag tag-red">✗ Failed</span>'}</td>
        </tr>`).join("");
    }

  } catch (err) { console.error("Admin panel error:", err); }
}

async function adminClearAll() {
  if (!confirm("Clear ALL diagnostic history? Cannot be undone.")) return;
  await fetch("/admin/clear-history", { method: "DELETE", credentials: "include" });
  loadAdminPanel();
  loadStats();
}