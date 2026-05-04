import { useState, useEffect, useRef, useCallback } from 'react';
import './App.css';

const API_KEY  = import.meta.env.VITE_API_KEY  || 'J3YMOgU17l-Jk8qJHau2aCzhG4ISLvFALfZDb9wLHVk';
const API_BASE = import.meta.env.VITE_API_BASE || '';

const sanitizeInput = (v) => {
  if (!v || typeof v !== 'string') return '';
  return v.replace(/javascript:/gi, '').substring(0, 10000).trim();
};

const validateSessionId = (id) => {
  if (!id || !/^[a-zA-Z0-9_-]+$/.test(id) || id.length > 64)
    return `user_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
  return id;
};

// ── SVG Icons ──────────────────────────────────────────────────────────────
const IconLeaf = () => (
  <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10z"/>
    <path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12"/>
  </svg>
);
const IconSend = () => (
  <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
    <line x1="22" y1="2" x2="11" y2="13"/><polygon points="22 2 15 22 11 13 2 9 22 2"/>
  </svg>
);
const IconBot = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <rect x="3" y="11" width="18" height="11" rx="2"/>
    <path d="M7 11V7a5 5 0 0 1 10 0v4"/>
    <circle cx="9" cy="16" r="1" fill="currentColor"/><circle cx="15" cy="16" r="1" fill="currentColor"/>
  </svg>
);
const IconUser = () => (
  <svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2"/><circle cx="12" cy="7" r="4"/>
  </svg>
);
const IconGraph = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/>
    <line x1="8.59" y1="13.51" x2="15.42" y2="17.49"/><line x1="15.41" y1="6.51" x2="8.59" y2="10.49"/>
  </svg>
);
const IconZap = () => (
  <svg width="12" height="12" viewBox="0 0 24 24" fill="currentColor" stroke="none">
    <polygon points="13 2 3 14 12 14 11 22 21 10 12 10 13 2"/>
  </svg>
);
const IconUpload = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/>
    <polyline points="17 8 12 3 7 8"/><line x1="12" y1="3" x2="12" y2="15"/>
  </svg>
);
const IconFile = () => (
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>
    <polyline points="14 2 14 8 20 8"/>
  </svg>
);
const IconCheck = () => (
  <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
    <polyline points="20 6 9 17 4 12"/>
  </svg>
);
const IconCloud = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M18 10h-1.26A8 8 0 1 0 9 20h9a5 5 0 0 0 0-10z"/>
  </svg>
);
const IconGlobe = () => (
  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <circle cx="12" cy="12" r="10"/>
    <line x1="2" y1="12" x2="22" y2="12"/>
    <path d="M12 2a15.3 15.3 0 0 1 4 10 15.3 15.3 0 0 1-4 10 15.3 15.3 0 0 1-4-10 15.3 15.3 0 0 1 4-10z"/>
  </svg>
);

const WX_EMOJI = {
  0:'☀️', 1:'🌤️', 2:'⛅', 3:'☁️',
  45:'🌫️', 48:'🌫️',
  51:'🌦️', 53:'🌦️', 55:'🌧️',
  61:'🌧️', 63:'🌧️', 65:'🌧️',
  71:'🌨️', 73:'🌨️', 75:'❄️', 77:'❄️',
  80:'🌦️', 81:'🌧️', 82:'⛈️',
  85:'🌨️', 86:'❄️',
  95:'⛈️', 96:'⛈️', 99:'⛈️',
};

// ── Markdown formatter (runs only on completed messages) ──────────────────
const esc = (s) => s.replace(/&/g,'&amp;').replace(/</g,'&lt;').replace(/>/g,'&gt;');

const toHtml = (raw) => {
  if (!raw) return '';

  // Extract fenced code blocks first so inner content isn't transformed
  const blocks = [];
  let text = raw.replace(/```(\w*)\n?([\s\S]*?)```/g, (_, lang, code) => {
    blocks.push(`<pre><code class="lang-${lang||'text'}">${esc(code.trim())}</code></pre>`);
    return `\x00BLK${blocks.length - 1}\x00`;
  });

  // Escape remaining HTML, then apply inline formatting
  text = esc(text)
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*([^*\n]+)\*/g,  '<em>$1</em>')
    .replace(/`([^`]+)`/g,      '<code>$1</code>')
    .replace(/^### (.+)$/gm,    '<h3>$1</h3>')
    .replace(/^## (.+)$/gm,     '<h2>$1</h2>')
    .replace(/^# (.+)$/gm,      '<h1>$1</h1>')
    .replace(/^[-•✓✗] (.+)$/gm, '<li>$1</li>')
    .replace(/^(\d+)\. (.+)$/gm,'<li class="num"><span>$1.</span> $2</li>');

  // Wrap consecutive <li> in <ul>
  text = text.replace(/(<li[\s\S]*?<\/li>\n?)+/g, m => `<ul>${m}</ul>`);

  // Paragraphs
  text = text.replace(/\n\n+/g, '</p><p>').replace(/\n/g, '<br>');
  if (!/^<[hpuol]/.test(text.trimStart())) text = `<p>${text}</p>`;

  // Restore code blocks
  text = text.replace(/\x00BLK(\d+)\x00/g, (_, i) => `</p>${blocks[+i]}<p>`);

  return text.replace(/<p>\s*<\/p>/g, '');
};

// ── FormattedMessage ──────────────────────────────────────────────────────
// During streaming: render raw text (fast, no regex churn, no markdown artifacts)
// After done:       render full markdown HTML
const FormattedMessage = ({ content, streaming }) => {
  const html = streaming
    ? `<span class="stream-raw">${esc(content)}</span>`
    : toHtml(content);

  return (
    <div className={`fmt-msg${streaming ? '' : ' fmt-done'}`}>
      <div dangerouslySetInnerHTML={{ __html: html }} />
      {streaming && <span className="cursor" />}
    </div>
  );
};

// ── ElapsedTimer — self-contained, no global state re-renders ────────────
const ElapsedTimer = () => {
  const [ms, setMs] = useState(0);
  const start = useRef(Date.now());
  useEffect(() => {
    const t = setInterval(() => setMs(Date.now() - start.current), 100);
    return () => clearInterval(t);
  }, []);
  return (
    <span className="elapsed-live">
      {(ms / 1000).toFixed(1)}s
    </span>
  );
};

// ── TimingBar — shown once streaming is done ──────────────────────────────
const fmt = ms => ms == null ? '—' : ms >= 1000 ? `${(ms / 1000).toFixed(2)}s` : `${ms}ms`;

const TimingBar = ({ timing }) => {
  if (!timing) return null;
  return (
    <div className="timing-bar">
      <span className="t-item">
        <span className="t-label t-rag">RAG</span>
        <span className="t-val">{fmt(timing.rag_ms)}</span>
      </span>
      <span className="t-dot" />
      <span className="t-item">
        <span className="t-label t-ttft">TTFT</span>
        <span className="t-val">{fmt(timing.ttft_ms)}</span>
      </span>
      <span className="t-dot" />
      <span className="t-item">
        <span className="t-label t-gen">Gen</span>
        <span className="t-val">{fmt(timing.gen_ms)}</span>
      </span>
      <span className="t-dot" />
      <span className="t-item">
        <span className="t-label t-total">Total</span>
        <span className="t-val t-total-val">{fmt(timing.total_ms)}</span>
      </span>
    </div>
  );
};

// ── Quick questions ───────────────────────────────────────────────────────
const QUICK = [
  { e: '🌾', text: 'Soil health tips',            cat: 'Agronomy'   },
  { e: '🌍', text: 'What is ecology',             cat: 'Science'    },
  { e: '🌿', text: 'Tell me about Amaranthus',    cat: 'Botany'     },
  { e: '🐛', text: 'Pest control methods',        cat: 'Protection' },
  { e: '♻️', text: 'Composting guide',            cat: 'Organic'    },
  { e: '💧', text: 'Water management in farming', cat: 'Irrigation' },
];

// ── App ───────────────────────────────────────────────────────────────────
export default function App() {
  const [messages,      setMessages]      = useState([]);
  const [input,         setInput]         = useState('');
  const [loading,       setLoading]       = useState(false);
  const [activeNodes,   setActiveNodes]   = useState([]);
  const [error,         setError]         = useState(null);
  const [systemStatus,  setSystemStatus]  = useState({ rag: false, ollama: false });
  const [isTyping,      setIsTyping]      = useState(false);
  const [rateLimitWarn, setRateLimitWarn] = useState(false);
  const [sessionId] = useState(() => {
    const stored = localStorage.getItem('agribot_session_id');
    if (stored && /^[a-zA-Z0-9_-]+$/.test(stored) && stored.length <= 64) return stored;
    const fresh = `user_${Date.now()}_${Math.random().toString(36).slice(2, 9)}`;
    localStorage.setItem('agribot_session_id', fresh);
    return fresh;
  });

  // Upload state
  const [uploadFiles,  setUploadFiles]  = useState([]);
  const [uploading,    setUploading]    = useState(false);
  const [uploadResult, setUploadResult] = useState(null);
  const uploadInputRef = useRef(null);

  // Weather state
  const [locationInput,  setLocationInput]  = useState('');
  const [location,       setLocation]       = useState('');
  const [weather,        setWeather]        = useState(null);
  const [weatherLoading, setWeatherLoading] = useState(false);
  const [weatherError,   setWeatherError]   = useState(null);

  // Web search toggle
  const [webSearchOn, setWebSearchOn] = useState(false);

  // CRM state
  const [crmProfile,     setCrmProfile]     = useState(null);
  const [crmHistory,     setCrmHistory]     = useState([]);
  const [crmName,        setCrmName]        = useState('');
  const [crmFarmingType, setCrmFarmingType] = useState('');
  const [showHistory,    setShowHistory]    = useState(false);

  const endRef   = useRef(null);
  const inputRef = useRef(null);
  const abortRef = useRef(null);

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const healthyRef = useRef(false);
  useEffect(() => {
    checkHealth();
    // Poll every 3s until both services report healthy, then every 60s
    const t = setInterval(
      () => { if (!healthyRef.current) checkHealth(); },
      3_000,
    );
    const slow = setInterval(checkHealth, 60_000);
    return () => { clearInterval(t); clearInterval(slow); };
  }, []);

  // ── Health check ──────────────────────────────────────────────────────────
  const checkHealth = async () => {
    try {
      const res = await fetch(`${API_BASE}/api/health`, {
        headers: { Authorization: `Bearer ${API_KEY}` },
        signal: AbortSignal.timeout(5_000),
      });
      if (res.status === 429) {
        setRateLimitWarn(true);
        setTimeout(() => setRateLimitWarn(false), 5_000);
        return;
      }
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const d = await res.json();
      const both = d.rag_initialized && d.ollama_available;
      healthyRef.current = both;
      setSystemStatus({ rag: d.rag_initialized, ollama: d.ollama_available });
      if (d.rag_initialized) setError(null);
    } catch {
      healthyRef.current = false;
      setSystemStatus({ rag: false, ollama: false });
    }
  };

  // ── CRM ──────────────────────────────────────────────────────────────────
  const loadCRM = useCallback(async () => {
    try {
      const [pRes, hRes] = await Promise.all([
        fetch(`${API_BASE}/api/crm/profile/${sessionId}`, {
          headers: { Authorization: `Bearer ${API_KEY}` },
          signal: AbortSignal.timeout(5_000),
        }),
        fetch(`${API_BASE}/api/crm/history/${sessionId}?limit=8`, {
          headers: { Authorization: `Bearer ${API_KEY}` },
          signal: AbortSignal.timeout(5_000),
        }),
      ]);
      if (pRes.ok) {
        const p = await pRes.json();
        setCrmProfile(p);
        setCrmName(p.name || '');
        setCrmFarmingType(p.farming_type || '');
      }
      if (hRes.ok) {
        const h = await hRes.json();
        setCrmHistory(h.history || []);
      }
    } catch { /* non-fatal */ }
  }, [sessionId]);

  const saveProfile = useCallback(async (updates) => {
    try {
      const res = await fetch(`${API_BASE}/api/crm/profile/${sessionId}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${API_KEY}` },
        body: JSON.stringify(updates),
        signal: AbortSignal.timeout(5_000),
      });
      if (res.ok) {
        const p = await res.json();
        setCrmProfile(p);
      }
    } catch { /* non-fatal */ }
  }, [sessionId]);

  const clearCRMHistory = useCallback(async () => {
    try {
      await fetch(`${API_BASE}/api/crm/history/${sessionId}`, {
        method: 'DELETE',
        headers: { Authorization: `Bearer ${API_KEY}` },
        signal: AbortSignal.timeout(5_000),
      });
      setCrmHistory([]);
      setCrmProfile(prev => prev ? { ...prev, total_queries: 0, preferred_topics: [] } : null);
    } catch { /* non-fatal */ }
  }, [sessionId]);

  useEffect(() => { loadCRM(); }, [loadCRM]);

  // ── Auto-resize textarea ─────────────────────────────────────────────────
  const handleInputChange = (e) => {
    const ta = e.target;
    if (ta.value.length > 10000) return;
    setInput(ta.value);
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 150) + 'px';
  };

  // ── Core send function (accepts text directly) ────────────────────────────
  const send = useCallback(async (rawText) => {
    const q = sanitizeInput(rawText);
    if (!q || loading) return;

    // Cancel any in-flight request
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    setMessages(p => [...p, { role: 'user', content: q, ts: Date.now() }]);
    setInput('');
    if (inputRef.current) { inputRef.current.style.height = 'auto'; }
    setLoading(true);
    setIsTyping(true);
    setError(null);

    const msgId  = Date.now() + 1;
    const t_start = Date.now();

    // Declare outside try so catch/finally can access them
    let buf         = '';
    let content     = '';
    let sources     = [];
    let bubbleAdded = false;

    // Timing accumulators
    let t_rag_ms    = null;   // RAG retrieval (from backend)
    let t_ttft_ms   = null;   // time to first token
    let t_gen_start = null;   // timestamp of first token
    let timing      = null;   // final breakdown stored in message

    const ensureBubble = () => {
      if (bubbleAdded) return;
      bubbleAdded = true;
      setMessages(p => [...p, {
        id: msgId, role: 'assistant', content: '', sources: [],
        ts: Date.now(), streaming: true,
      }]);
    };

    try {
      const res = await fetch(`${API_BASE}/api/chat/stream`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${API_KEY}` },
        body:    JSON.stringify({ text: q, session_id: sessionId, ...(location && { location }), force_web_search: webSearchOn }),
        signal:  controller.signal,
      });

      if (res.status === 429) {
        setRateLimitWarn(true);
        setTimeout(() => setRateLimitWarn(false), 10_000);
        throw new Error('Rate limit — please wait a moment.');
      }
      if (res.status === 401) throw new Error('Authentication failed. Check VITE_API_KEY.');
      if (!res.ok) throw new Error(`Server error: ${res.status}`);

      const reader  = res.body.getReader();
      const decoder = new TextDecoder();

      // Yield helper — forces React to flush renders between token updates
      const yieldFrame = () => new Promise(r => setTimeout(r, 0));

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buf += decoder.decode(value, { stream: true });
        const lines = buf.split('\n');
        buf = lines.pop() ?? '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          let d;
          try { d = JSON.parse(line.slice(6)); } catch { continue; }

          if (d.type === 'ack') {
            ensureBubble();

          } else if (d.type === 'metadata') {
            ensureBubble();
            sources = (d.sources || []).filter(Boolean);
            t_rag_ms = d.query_time != null ? Math.round(d.query_time * 1000) : null;
            setActiveNodes((d.graph_nodes || []).map(n => String(n).slice(0, 50)).filter(Boolean));
            if (d.web_searched) {
              setMessages(p => p.map(m =>
                m.id === msgId ? { ...m, web_searched: true } : m
              ));
            }

          } else if (d.type === 'token') {
            ensureBubble();
            if (!content) {
              setIsTyping(false);
              t_ttft_ms   = Date.now() - t_start;
              t_gen_start = Date.now();
            }
            content += d.content ?? '';
            // Snapshot content NOW — closures capture the variable reference, not the
            // value, so without a snapshot all batched updaters would read the final value
            const snap = content;
            setMessages(p => p.map(m =>
              m.id === msgId ? { ...m, content: snap, sources, streaming: true } : m
            ));
            // Yield to the event loop so React flushes this render before the next token
            await yieldFrame();

          } else if (d.type === 'done') {
            content = d.full_content || content;
            timing = {
              rag_ms:   t_rag_ms,
              ttft_ms:  t_ttft_ms,
              gen_ms:   t_gen_start ? Date.now() - t_gen_start : null,
              total_ms: Date.now() - t_start,
            };
            const finalContent = content;
            const finalTiming  = timing;
            setMessages(p => p.map(m =>
              m.id === msgId
                ? { ...m, content: finalContent, sources, timing: finalTiming, streaming: false }
                : m
            ));
            setIsTyping(false);
            setLoading(false);
            setTimeout(loadCRM, 400);
            return;

          } else if (d.type === 'error') {
            throw new Error(d.message || 'Stream error from server');
          }
        }
      }

      // Stream closed without a done event — mark complete with whatever was received
      ensureBubble();
      setMessages(p => p.map(m => m.id === msgId ? { ...m, streaming: false } : m));

    } catch (e) {
      if (e.name === 'AbortError') return;

      setError(e.message);

      if (!content) {
        // Stream failed before any tokens — remove empty bubble and fallback to plain JSON
        setMessages(p => p.filter(m => m.id !== msgId));
        try {
          const res = await fetch(`${API_BASE}/api/chat`, {
            method:  'POST',
            headers: { 'Content-Type': 'application/json', Authorization: `Bearer ${API_KEY}` },
            body:    JSON.stringify({ text: q, session_id: sessionId, ...(location && { location }), force_web_search: webSearchOn }),
            signal:  AbortSignal.timeout(90_000),
          });
          if (!res.ok) throw new Error(`HTTP ${res.status}`);
          const d = await res.json();
          setMessages(p => [...p, {
            role: 'assistant',
            content:     d.content || 'No response received.',
            sources:     (d.sources || []).filter(Boolean),
            web_searched: !!d.web_searched,
            ts:          Date.now(), streaming: false,
          }]);
          setActiveNodes((d.graph_nodes || []).filter(Boolean));
          setError(null);
        } catch {
          setMessages(p => [...p, {
            role: 'assistant', error: true, streaming: false,
            content: 'Unable to reach the backend. Make sure it is running.',
            ts: Date.now(),
          }]);
        }
      }
    } finally {
      setIsTyping(false);
      setLoading(false);
    }
  }, [loading, sessionId, loadCRM]);

  const handleSend = () => send(input);

  const quickAsk = (text) => {
    setInput(text);
    send(text);
  };

  const onKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
  };

  // ── Document upload ──────────────────────────────────────────────────────
  const handleFileChange = (e) => {
    const picked = Array.from(e.target.files || []);
    if (picked.length > 50) {
      setUploadResult({ error: 'Maximum 50 files per upload.' });
      return;
    }
    setUploadFiles(picked);
    setUploadResult(null);
  };

  const handleUpload = async () => {
    if (!uploadFiles.length || uploading) return;
    setUploading(true);
    setUploadResult(null);

    const form = new FormData();
    for (const f of uploadFiles) form.append('files', f);

    try {
      const res = await fetch(`${API_BASE}/api/documents/upload`, {
        method:  'POST',
        headers: { Authorization: `Bearer ${API_KEY}` },
        body:    form,
        signal:  AbortSignal.timeout(120_000),
      });
      if (res.status === 401) throw new Error('Authentication failed.');
      if (res.status === 429) throw new Error('Rate limit — wait a moment.');
      if (!res.ok) throw new Error(`Server error ${res.status}`);
      const d = await res.json();
      setUploadResult(d);
      setUploadFiles([]);
      if (uploadInputRef.current) uploadInputRef.current.value = '';
      if (d.reloaded) checkHealth();
    } catch (e) {
      setUploadResult({ error: e.message });
    } finally {
      setUploading(false);
    }
  };

  const removeUploadFile = (idx) =>
    setUploadFiles(prev => prev.filter((_, i) => i !== idx));

  // ── Weather fetch ────────────────────────────────────────────────────────
  const fetchWeather = async (loc) => {
    const q = loc.trim();
    if (!q || weatherLoading) return;
    setWeatherLoading(true);
    setWeatherError(null);
    try {
      const res = await fetch(
        `${API_BASE}/api/weather?location=${encodeURIComponent(q)}`,
        { headers: { Authorization: `Bearer ${API_KEY}` }, signal: AbortSignal.timeout(10_000) }
      );
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        const detail = body.detail ?? '';
        if (res.status === 404 && detail.toLowerCase().includes('location'))
          throw new Error('Location not found.');
        throw new Error('Weather service unavailable. Check backend is running.');
      }
      const d = await res.json();
      setWeather(d);
      setLocation(q);
    } catch (e) {
      setWeatherError(e.message);
    } finally {
      setWeatherLoading(false);
    }
  };

  const questionCount = messages.filter(m => m.role === 'user').length;

  return (
    <div className="app">
      <div className="bg-glow" />

      {/* ── Header ── */}
      <header className="hdr">
        <div className="hdr-inner">
          <div className="brand">
            <span className="brand-icon"><IconLeaf /></span>
            <span className="brand-name">AgriBot</span>
            <span className="brand-badge">AI</span>
          </div>
          <div className="status-row">
            <span className={`spill ${systemStatus.rag ? 'up' : 'dn'}`}>
              <span className="spill-dot" /> RAG
            </span>
            <span className={`spill ${systemStatus.ollama ? 'up' : 'dn'}`}>
              <span className="spill-dot" /> LLM
            </span>
          </div>
        </div>
      </header>

      {/* ── Banners ── */}
      {error && (
        <div className="toast toast-err">
          <span>⚠ {error}</span>
          <div className="toast-actions">
            <button onClick={() => { setError(null); checkHealth(); }}>Retry</button>
            <button onClick={() => setError(null)}>✕</button>
          </div>
        </div>
      )}
      {rateLimitWarn && (
        <div className="toast toast-warn">
          <span>⏱ Rate limit reached — please wait a moment.</span>
          <button onClick={() => setRateLimitWarn(false)}>✕</button>
        </div>
      )}

      {/* ── Layout ── */}
      <div className="layout">

        {/* Chat panel */}
        <main className="chat">
          <div className="msgs">

            {messages.length === 0 && (
              <div className="welcome">
                <div className="wlc-icon"><IconLeaf /></div>
                <h1>AgriBot</h1>
                <p>Your agricultural intelligence assistant — powered by a local knowledge base of 1900+ documents.</p>
                <div className="wlc-grid">
                  {QUICK.slice(0, 4).map((q, i) => (
                    <button key={i} className="wlc-card" onClick={() => quickAsk(q.text)}>
                      <span className="wlc-emoji">{q.e}</span>
                      <span>{q.text}</span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {messages.map((m, i) => (
              <div key={i} className={`row ${m.role}`}>
                <div className={`ava ${m.role}`}>
                  {m.role === 'user' ? <IconUser /> : <IconBot />}
                </div>
                <div className={`bub ${m.role}${m.error ? ' bub-err' : ''}${m.streaming ? ' bub-stream' : ''}`}>
                  {m.role === 'assistant'
                    ? <FormattedMessage content={m.content} streaming={!!m.streaming} />
                    : <span>{m.content}</span>}

                  {(m.sources?.length > 0 || m.web_searched) && (
                    <div className="src-block">
                      <span className="src-lbl">
                        Sources
                        {m.web_searched && <span className="web-badge">🌐 Web</span>}
                      </span>
                      <div className="src-chips">
                        {(m.sources || []).slice(0, 4).map((s, j) => (
                          <span key={j} className="src-chip">
                            <span className="src-num">{j + 1}</span>
                            {typeof s === 'string' ? s : 'Source'}
                          </span>
                        ))}
                      </div>
                    </div>
                  )}

                  {m.role === 'assistant' && m.streaming && (
                    <div className="timing-live-row">
                      <span className="timing-live-dot" />
                      Generating <ElapsedTimer />
                    </div>
                  )}

                  {m.role === 'assistant' && !m.streaming && m.timing && (
                    <TimingBar timing={m.timing} />
                  )}

                  <time>{new Date(m.ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</time>
                </div>
              </div>
            ))}

            {isTyping && (
              <div className="row assistant">
                <div className="ava assistant"><IconBot /></div>
                <div className="typing-bub"><span /><span /><span /></div>
              </div>
            )}

            <div ref={endRef} />
          </div>

          {/* Input */}
          <div className="inp-bar">
            <div className="inp-tools">
              <button
                className={`ws-toggle${webSearchOn ? ' ws-on' : ''}`}
                onClick={() => setWebSearchOn(v => !v)}
                title={webSearchOn ? 'Web search ON — click to disable' : 'Web search OFF — click to enable'}
              >
                <IconGlobe />
                <span>{webSearchOn ? 'Web Search ON' : 'Web Search'}</span>
              </button>
            </div>
            <div className="inp-wrap">
              <textarea
                ref={inputRef}
                value={input}
                onChange={handleInputChange}
                onKeyDown={onKey}
                placeholder="Ask about agriculture, farming, soil, crops…"
                disabled={loading}
                rows="1"
              />
              <button
                className={`send ${loading ? 'sending' : ''}`}
                onClick={handleSend}
                disabled={loading || !input.trim()}
              >
                {loading ? <span className="spin" /> : <IconSend />}
              </button>
            </div>
            <p className="inp-hint">Enter to send · Shift+Enter for newline · {input.length}/10000</p>
          </div>
        </main>

        {/* Sidebar */}
        <aside className="sidebar">

          {/* ── CRM Profile ── */}
          <div className="scard">
            <p className="scard-ttl"><IconUser /> My Profile</p>

            <div className="crm-form">
              <input
                className="crm-input"
                placeholder="Your name or farm name…"
                value={crmName}
                onChange={e => setCrmName(e.target.value)}
                onBlur={() => { if (crmName !== (crmProfile?.name || '')) saveProfile({ name: crmName }); }}
              />
              <select
                className="crm-select"
                value={crmFarmingType}
                onChange={e => { setCrmFarmingType(e.target.value); saveProfile({ farming_type: e.target.value }); }}
              >
                <option value="">Farming type…</option>
                {['Organic', 'Conventional', 'Mixed', 'Subsistence', 'Commercial', 'Hydroponic'].map(t => (
                  <option key={t} value={t}>{t}</option>
                ))}
              </select>
            </div>

            <div className="crm-stats">
              <div className="crm-stat">
                <span className="crm-stat-val">{crmProfile?.total_queries ?? 0}</span>
                <span className="crm-stat-lbl">Questions</span>
              </div>
              {crmProfile?.created_at && (
                <div className="crm-stat">
                  <span className="crm-stat-val">
                    {new Date(crmProfile.created_at).toLocaleDateString('en', { month: 'short', day: 'numeric' })}
                  </span>
                  <span className="crm-stat-lbl">Since</span>
                </div>
              )}
            </div>

            {crmProfile?.preferred_topics?.length > 0 && (
              <div className="crm-topics">
                <span className="crm-topics-lbl">Top Topics</span>
                <div className="crm-topic-chips">
                  {crmProfile.preferred_topics.map(t => (
                    <span key={t} className="crm-topic-chip">{t}</span>
                  ))}
                </div>
              </div>
            )}

            {crmHistory.length > 0 && (
              <>
                <button className="crm-history-toggle" onClick={() => setShowHistory(v => !v)}>
                  {showHistory ? '▲' : '▼'} Recent Activity ({crmHistory.length})
                </button>
                {showHistory && (
                  <div className="crm-history">
                    {[...crmHistory].reverse().map((h, i) => (
                      <div key={i} className="crm-hist-item">
                        <span className="crm-hist-ts">
                          {new Date(h.ts).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                        </span>
                        <span className="crm-hist-q">
                          {h.query.length > 65 ? h.query.slice(0, 65) + '…' : h.query}
                        </span>
                        {h.topics?.length > 0 && (
                          <div className="crm-hist-tags">
                            {h.topics.slice(0, 3).map(t => (
                              <span key={t} className="crm-hist-tag">{t}</span>
                            ))}
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </>
            )}

            <button className="crm-clear-btn" onClick={clearCRMHistory}>Clear History</button>
          </div>

          <div className="scard">
            <p className="scard-ttl">System Status</p>
            <div className="srow-list">
              <div className="srow">
                <span>Knowledge Base</span>
                <span className={`badge ${systemStatus.rag ? 'green' : 'red'}`}>
                  {systemStatus.rag ? 'Online' : 'Offline'}
                </span>
              </div>
              <div className="srow">
                <span>Language Model</span>
                <span className={`badge ${systemStatus.ollama ? 'green' : 'red'}`}>
                  {systemStatus.ollama ? 'Online' : 'Offline'}
                </span>
              </div>
              <div className="srow">
                <span>Questions Asked</span>
                <span className="badge-count">{questionCount}</span>
              </div>
            </div>
          </div>

          {/* ── Weather ── */}
          <div className="scard">
            <p className="scard-ttl"><IconCloud /> Weather</p>
            <div className="wx-search">
              <input
                className="wx-input"
                placeholder="City or location…"
                value={locationInput}
                onChange={e => setLocationInput(e.target.value)}
                onKeyDown={e => e.key === 'Enter' && fetchWeather(locationInput)}
              />
              <button
                className="wx-go"
                onClick={() => fetchWeather(locationInput)}
                disabled={weatherLoading}
              >
                {weatherLoading ? <span className="spin" /> : '→'}
              </button>
            </div>

            {weatherError && <p className="wx-err">{weatherError}</p>}

            {weather && (
              <div className="wx-card">
                <div className="wx-main">
                  <span className="wx-emoji">{WX_EMOJI[weather.current.code] ?? '🌡️'}</span>
                  <div>
                    <div className="wx-temp">{weather.current.temperature}°C</div>
                    <div className="wx-cond">{weather.current.condition}</div>
                    <div className="wx-loc">{weather.location}</div>
                  </div>
                </div>
                <div className="wx-meta">
                  <span>💧 {weather.current.humidity}%</span>
                  <span>💨 {weather.current.wind_speed} km/h</span>
                  <span>🌧 {weather.current.precipitation} mm</span>
                </div>
                <div className="wx-forecast">
                  {weather.forecast.slice(0, 7).map((d, i) => (
                    <div key={i} className="wx-day">
                      <span className="wx-day-name">
                        {new Date(d.date + 'T12:00:00').toLocaleDateString('en', { weekday: 'short' })}
                      </span>
                      <span className="wx-day-icon">{WX_EMOJI[d.code] ?? '🌡️'}</span>
                      <span className="wx-day-temp">{d.max}°</span>
                      {d.rain > 0 && <span className="wx-day-rain">{d.rain}mm</span>}
                    </div>
                  ))}
                </div>
              </div>
            )}

            {!weather && !weatherError && (
              <p className="wx-hint">Set a location to get real-time weather context in your answers.</p>
            )}
          </div>

          {/* ── Upload Documents ── */}
          <div className="scard">
            <p className="scard-ttl"><IconUpload /> Upload Documents</p>

            <div
              className="upload-drop"
              onClick={() => uploadInputRef.current?.click()}
              onDragOver={e => e.preventDefault()}
              onDrop={e => {
                e.preventDefault();
                const dropped = Array.from(e.dataTransfer.files);
                if (dropped.length > 50) { setUploadResult({ error: 'Max 50 files.' }); return; }
                setUploadFiles(dropped); setUploadResult(null);
              }}
            >
              <IconUpload />
              <span>{uploadFiles.length ? `${uploadFiles.length} file${uploadFiles.length > 1 ? 's' : ''} selected` : 'Click or drag files here'}</span>
              <span className="upload-hint">PDF · TXT · MD — up to 50 files, 30 MB each</span>
            </div>

            <input
              ref={uploadInputRef}
              type="file"
              accept=".pdf,.txt,.md"
              multiple
              style={{ display: 'none' }}
              onChange={handleFileChange}
            />

            {uploadFiles.length > 0 && (
              <ul className="upload-file-list">
                {uploadFiles.slice(0, 8).map((f, i) => (
                  <li key={i} className="upload-file-item">
                    <IconFile />
                    <span className="upload-fname" title={f.name}>{f.name}</span>
                    <button className="upload-remove" onClick={() => removeUploadFile(i)}>✕</button>
                  </li>
                ))}
                {uploadFiles.length > 8 && (
                  <li className="upload-more">+{uploadFiles.length - 8} more</li>
                )}
              </ul>
            )}

            {uploadFiles.length > 0 && (
              <button
                className={`upload-btn${uploading ? ' uploading' : ''}`}
                onClick={handleUpload}
                disabled={uploading}
              >
                {uploading
                  ? <><span className="spin" /> Indexing {uploadFiles.length} file{uploadFiles.length > 1 ? 's' : ''}…</>
                  : <><IconUpload /> Index {uploadFiles.length} file{uploadFiles.length > 1 ? 's' : ''}</>}
              </button>
            )}

            {uploadResult && !uploadResult.error && (
              <div className="upload-result ok">
                <IconCheck />
                <div>
                  <strong>{uploadResult.total_chunks} chunks</strong> indexed from {uploadResult.indexed?.length} file{uploadResult.indexed?.length !== 1 ? 's' : ''}
                  {uploadResult.errors?.length > 0 && (
                    <div className="upload-errs">
                      {uploadResult.errors.map((e, i) => (
                        <span key={i} title={e.error}>⚠ {e.file}</span>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            )}

            {uploadResult?.error && (
              <div className="upload-result err">⚠ {uploadResult.error}</div>
            )}
          </div>

          {activeNodes.length > 0 && (
            <div className="scard">
              <p className="scard-ttl"><IconGraph /> Knowledge Nodes</p>
              <div className="node-chips">
                {activeNodes.slice(0, 6).map((n, i) => (
                  <span key={i} className="node-chip">{n.replace(/_/g, ' ')}</span>
                ))}
              </div>
            </div>
          )}

          <div className="scard">
            <p className="scard-ttl"><IconZap /> Quick Questions</p>
            <div className="qlist">
              {QUICK.map((q, i) => (
                <button key={i} className="qrow" onClick={() => quickAsk(q.text)}>
                  <span className="qrow-e">{q.e}</span>
                  <div>
                    <div className="qrow-txt">{q.text}</div>
                    <div className="qrow-cat">{q.cat}</div>
                  </div>
                </button>
              ))}
            </div>
          </div>

        </aside>
      </div>
    </div>
  );
}
