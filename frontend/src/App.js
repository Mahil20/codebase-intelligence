import { useState } from "react";

const API = "http://127.0.0.1:8000";

function formatMarkdown(text) {
  return text
    .replace(/### (.*)/g, '<h3 style="color:#7c83fd;margin:16px 0 8px">$1</h3>')
    .replace(/## (.*)/g, '<h2 style="color:#7c83fd;margin:16px 0 8px">$1</h2>')
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/`(.*?)`/g, '<code style="background:#2a2d3e;padding:2px 6px;border-radius:4px;font-size:13px">$1</code>')
    .replace(/```[\w]*\n([\s\S]*?)```/g, '<pre style="background:#2a2d3e;padding:12px;border-radius:8px;overflow-x:auto;font-size:13px;margin:8px 0">$1</pre>')
    .replace(/\n\* (.*)/g, '<li style="margin:4px 0;margin-left:16px">$1</li>')
    .replace(/\n/g, '<br/>');
}

export default function App() {
  const [token, setToken] = useState(localStorage.getItem("token") || null);
  const [repoId, setRepoId] = useState(localStorage.getItem("repoId") || null);

  // Grab token from URL if Google just redirected here
  const urlParams = new URLSearchParams(window.location.search);
  const urlToken = urlParams.get("token");
  if (urlToken && !token) {
    localStorage.setItem("token", urlToken);
    localStorage.removeItem("repoId"); // clear previous user's repo
    window.location.href = "http://localhost:3000";
  }

  if (!token) return <AuthPage setToken={setToken} setRepoId={setRepoId} />;
  return <MainApp token={token} setToken={setToken} repoId={repoId} setRepoId={setRepoId} />;
}

// ─── AUTH PAGE ───────────────────────────────────────────────
function AuthPage({ setToken, setRepoId }) {
  const [isLogin, setIsLogin] = useState(true);
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  async function handleSubmit() {
    setError(""); setSuccess("");
    if (!username || !password) { setError("Please fill in all fields."); return; }

    if (isLogin) {
      const res = await fetch(`${API}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: `username=${username}&password=${password}`
      });
      const data = await res.json();
      if (res.ok) {
        localStorage.setItem("token", data.access_token);
        localStorage.removeItem("repoId"); // clear previous user's repo
        setRepoId(null);
        setToken(data.access_token);
      } else {
        setError(data.detail || "Login failed.");
      }
    } else {
      const res = await fetch(`${API}/signup`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ username, password })
      });
      const data = await res.json();
      if (res.ok) {
        setSuccess("Account created! Please log in.");
        setIsLogin(true);
      } else {
        setError(data.detail || "Signup failed.");
      }
    }
  }

  return (
    <div style={styles.authWrap}>
      <div style={styles.authBox}>
        <h1 style={styles.logo}>🧠 Codebase Intelligence</h1>
        <p style={styles.subtitle}>Chat with any GitHub repository</p>
        <input style={styles.input} placeholder="Username" value={username} onChange={e => setUsername(e.target.value)} />
        <input style={styles.input} type="password" placeholder="Password" value={password} onChange={e => setPassword(e.target.value)} onKeyDown={e => e.key === "Enter" && handleSubmit()} />
        <button style={styles.btn} onClick={handleSubmit}>{isLogin ? "Login" : "Sign Up"}</button>
        {error && <p style={styles.error}>{error}</p>}
        {success && <p style={styles.success}>{success}</p>}
        <p style={styles.switchText}>
          {isLogin ? "No account? " : "Have an account? "}
          <span style={styles.link} onClick={() => setIsLogin(!isLogin)}>
            {isLogin ? "Sign up" : "Login"}
          </span>
        </p>
        <div style={styles.divider}>or</div>
        <button style={styles.googleBtn} onClick={() => window.location.href = "http://127.0.0.1:8000/auth/google/login"}>
          🔵 Continue with Google
        </button>
      </div>
    </div>
  );
}

// ─── MAIN APP ─────────────────────────────────────────────────
function MainApp({ token, setToken, repoId, setRepoId }) {
  const [repoUrl, setRepoUrl] = useState("");
  const [repoStatus, setRepoStatus] = useState("");
  const [messages, setMessages] = useState([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [scanResult, setScanResult] = useState("");

  function logout() {
    localStorage.removeItem("token");
    localStorage.removeItem("repoId");
    setToken(null);
    setRepoId(null);
  }

  async function scanRepo() {
  if (!repoId) { alert("Please add a repo first!"); return; }
  setScanResult("⏳ Scanning repository...");

  const res = await fetch(`${API}/repos/${repoId}/scan`, {
    method: "POST",
    headers: { "Authorization": `Bearer ${token}` }
  });
  const data = await res.json();

  if (res.ok) {
    setScanResult(data.scan_result);
  } else {
    setScanResult("❌ Scan failed. Try again.");
  }
}

  async function addRepo() {
    if (!repoUrl) return;
    setRepoStatus("⏳ Fetching repo files...");

    const res = await fetch(`${API}/repos`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": `Bearer ${token}` },
      body: JSON.stringify({ url: repoUrl })
    });
    const data = await res.json();

    if (!res.ok) { setRepoStatus(`❌ ${data.detail}`); return; }

    localStorage.setItem("repoId", data.repo_id);
    setRepoId(data.repo_id);

    if (data.already_exists) {
      setRepoStatus("✅ Repo already loaded! You can ask questions.");
      return;
    }

    setRepoStatus(`✅ Fetched ${data.files_fetched} files. Generating embeddings...`);

    const embedRes = await fetch(`${API}/repos/${data.repo_id}/embed`, {
      method: "POST",
      headers: { "Authorization": `Bearer ${token}` }
    });
    const embedData = await embedRes.json();

    if (embedRes.ok) {
      setRepoStatus(`✅ Ready! ${embedData.embedded} files embedded. Ask your first question!`);
    } else {
      setRepoStatus("❌ Embedding failed. Try again.");
    }
  }

  async function sendMessage() {
    if (!question.trim()) return;
    if (!repoId) { alert("Please add a repo first!"); return; }

    const userMsg = { role: "user", text: question };
    setMessages(prev => [...prev, userMsg]);
    setQuestion("");
    setLoading(true);

    const res = await fetch(`${API}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "Authorization": `Bearer ${token}` },
      body: JSON.stringify({ question: userMsg.text, repo_id: parseInt(repoId) })
    });
    const data = await res.json();
    setLoading(false);

    if (res.ok) {
      setMessages(prev => [...prev, { role: "assistant", text: data.answer, citations: data.citations }]);
    } else {
      setMessages(prev => [...prev, { role: "assistant", text: "Something went wrong. Try again." }]);
    }
  }
  {/* SCAN SECTION */}
<div style={styles.section}>
  <h3 style={styles.sectionTitle}>🔍 Code Review & Security Scan</h3>
  <button style={styles.btn} onClick={scanRepo}>Scan Repository</button>
  {scanResult && (
    <div style={{...styles.assistantBubble, marginTop: 16, whiteSpace: "pre-wrap"}}>
      {scanResult}
    </div>
  )}
</div>

async function refreshRepo() {
  if (!repoId) { alert("Please add a repo first!"); return; }
  setRepoStatus("⏳ Refreshing repo from GitHub...");

  const res = await fetch(`${API}/repos/${repoId}/refresh`, {
    method: "POST",
    headers: { "Authorization": `Bearer ${token}` }
  });
  const data = await res.json();

  if (!res.ok) { setRepoStatus(`❌ ${data.detail}`); return; }

  setRepoStatus(`✅ Fetched ${data.files_fetched} fresh files. Re-embedding...`);

  const embedRes = await fetch(`${API}/repos/${repoId}/embed`, {
    method: "POST",
    headers: { "Authorization": `Bearer ${token}` }
  });
  const embedData = await embedRes.json();

  if (embedRes.ok) {
    setRepoStatus(`✅ Refreshed! ${embedData.embedded} files re-embedded.`);
  } else {
    setRepoStatus("❌ Re-embedding failed. Try again.");
  }
}

 return (
    <div style={styles.appWrap}>
      <div style={styles.navbar}>
        <h2 style={styles.logo}>🧠 Codebase Intelligence</h2>
        <button style={styles.logoutBtn} onClick={logout}>Logout</button>
      </div>

      <div style={styles.container}>
        {/* REPO SECTION */}
        <div style={styles.section}>
          <h3 style={styles.sectionTitle}>📦 Add a GitHub Repo</h3>
          <div style={styles.row}>
            <input style={{...styles.input, marginBottom: 0}} placeholder="https://github.com/owner/repo" value={repoUrl} onChange={e => setRepoUrl(e.target.value)} />
            <button style={styles.btn} onClick={addRepo}>Fetch</button>
            <button style={{...styles.btn, background: "#2a2d3e"}} onClick={refreshRepo}>🔄 Refresh</button>
          </div>
          {repoStatus && <p style={styles.statusMsg}>{repoStatus}</p>}
        </div>

        {/* CHAT SECTION */}
        <div style={styles.section}>
          <h3 style={styles.sectionTitle}>💬 Ask a Question</h3>
          <div style={styles.chatBox}>
            {messages.length === 0 && <p style={styles.placeholder}>Add a repo above, then ask anything about the code!</p>}
            {messages.map((msg, i) => (
              <div key={i} style={msg.role === "user" ? styles.userMsg : styles.assistantMsg}>
                <div style={msg.role === "user" ? styles.userBubble : styles.assistantBubble}>
                  {msg.text}
                </div>
                {msg.citations && (
                  <div style={styles.citations}>
                    📁 {msg.citations.map((c, j) => <span key={j} style={styles.citation}>{c}</span>)}
                  </div>
                )}
              </div>
            ))}
            {loading && <div style={styles.assistantMsg}><div style={styles.assistantBubble}>Thinking...</div></div>}
          </div>
          <div style={styles.row}>
            <input style={{...styles.input, marginBottom: 0}} placeholder="Ask something about the codebase..." value={question} onChange={e => setQuestion(e.target.value)} onKeyDown={e => e.key === "Enter" && sendMessage()} />
            <button style={styles.btn} onClick={sendMessage}>Send</button>
          </div>
        </div>

        {/* SCAN SECTION */}
<div style={styles.section}>
  <h3 style={styles.sectionTitle}>🔍 Code Review & Security Scan</h3>
  <button style={styles.btn} onClick={scanRepo}>Scan Repository</button>
  {scanResult && (
    <div 
      style={{...styles.assistantBubble, marginTop: 16}}
      dangerouslySetInnerHTML={{ __html: formatMarkdown(scanResult) }}
    />
  )}
</div>

      </div>
    </div>
  );
}

// ─── STYLES ──────────────────────────────────────────────────
const styles = {
  authWrap: { display: "flex", justifyContent: "center", alignItems: "center", minHeight: "100vh", background: "#0f1117" },
  authBox: { background: "#1a1d2e", padding: 40, borderRadius: 12, width: "100%", maxWidth: 400 },
  logo: { color: "#7c83fd", fontSize: 22, marginBottom: 8 },
  subtitle: { color: "#888", fontSize: 14, marginBottom: 24 },
  input: { width: "100%", padding: 12, marginBottom: 16, background: "#0f1117", border: "1px solid #2a2d3e", borderRadius: 8, color: "#e0e0e0", fontSize: 14 },
  btn: { padding: "12px 20px", background: "#7c83fd", color: "white", border: "none", borderRadius: 8, fontSize: 14, cursor: "pointer", whiteSpace: "nowrap" },
  error: { color: "#f44336", fontSize: 13, marginTop: 8 },
  success: { color: "#4caf50", fontSize: 13, marginTop: 8 },
  switchText: { color: "#888", fontSize: 13, marginTop: 16, textAlign: "center" },
  link: { color: "#7c83fd", cursor: "pointer" },
  appWrap: { minHeight: "100vh", background: "#0f1117", color: "#e0e0e0" },
  navbar: { background: "#1a1d2e", padding: "16px 32px", display: "flex", justifyContent: "space-between", alignItems: "center", borderBottom: "1px solid #2a2d3e" },
  logoutBtn: { padding: "8px 16px", background: "#2a2d3e", color: "#e0e0e0", border: "none", borderRadius: 8, cursor: "pointer", fontSize: 13 },
  container: { maxWidth: 800, margin: "40px auto", padding: "0 20px" },
  section: { background: "#1a1d2e", padding: 24, borderRadius: 12, marginBottom: 24 },
  sectionTitle: { color: "#7c83fd", fontSize: 16, marginBottom: 16 },
  row: { display: "flex", gap: 8 },
  statusMsg: { marginTop: 12, fontSize: 13, color: "#888" },
  chatBox: { background: "#0f1117", borderRadius: 8, padding: 16, height: 350, overflowY: "auto", marginBottom: 16, border: "1px solid #2a2d3e" },
  placeholder: { color: "#444", fontSize: 14, textAlign: "center", marginTop: 120 },
  userMsg: { display: "flex", flexDirection: "column", alignItems: "flex-end", marginBottom: 16 },
  assistantMsg: { display: "flex", flexDirection: "column", alignItems: "flex-start", marginBottom: 16 },
  userBubble: { background: "#7c83fd", color: "white", padding: "10px 14px", borderRadius: "10px 10px 2px 10px", maxWidth: "80%", fontSize: 14 },
  assistantBubble: { background: "#1a1d2e", color: "#e0e0e0", padding: "10px 14px", borderRadius: "10px 10px 10px 2px", maxWidth: "90%", fontSize: 14, lineHeight: 1.6, border: "1px solid #2a2d3e" },
  citations: { marginTop: 6, fontSize: 12, color: "#888" },
  citation: { background: "#2a2d3e", padding: "2px 8px", borderRadius: 4, marginRight: 4, display: "inline-block", marginTop: 4 },
  divider: { textAlign: "center", color: "#444", margin: "12px 0", fontSize: 13 },
  googleBtn: { width: "100%", padding: 12, background: "#fff", color: "#333", border: "1px solid #ddd", borderRadius: 8, fontSize: 14, cursor: "pointer" },
};