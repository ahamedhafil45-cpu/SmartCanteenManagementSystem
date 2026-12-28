/* Workspace: preview controls, file explorer, CodeMirror editor, terminal, resizable panes. */
(function () {
  "use strict";
  const TOKEN = document.body.dataset.token;
  const $ = (id) => document.getElementById(id);
  const api = async (path, opts) => {
    opts = opts || {};
    const res = await fetch("/workspace/api/" + path, {
      method: opts.body ? "POST" : "GET",
      headers: { "Content-Type": "application/json", "X-Workspace-Token": TOKEN },
      body: opts.body ? JSON.stringify(opts.body) : undefined,
    });
    let data = {}; try { data = await res.json(); } catch (e) { /* not json */ }
    if (!res.ok && data.ok === undefined) data.ok = false;
    return data;
  };

  /* ---------------- preview ---------------- */
  const frame = $("pvFrame"), urlInput = $("pvUrl"), stage = $("stage");
  function syncUrl() {
    try { urlInput.value = frame.contentWindow.location.pathname + frame.contentWindow.location.search; } catch (e) {}
  }
  frame.addEventListener("load", syncUrl);
  $("pvForm").addEventListener("submit", (e) => { e.preventDefault(); let u = urlInput.value.trim() || "/"; if (!u.startsWith("/")) u = "/" + u; frame.src = u; });
  $("pvReload").addEventListener("click", reloadPreview);
  $("pvBack").addEventListener("click", () => { try { frame.contentWindow.history.back(); } catch (e) {} });
  $("pvFwd").addEventListener("click", () => { try { frame.contentWindow.history.forward(); } catch (e) {} });
  function reloadPreview() { try { frame.contentWindow.location.reload(); } catch (e) { frame.src = frame.src; } }
  async function reloadWhenUp(delay) {
    // Python edits restart the Flask dev server; wait until it answers again.
    await new Promise((r) => setTimeout(r, delay));
    for (let i = 0; i < 20; i++) {
      try { const r = await fetch("/static/css/style.css", { cache: "no-store" }); if (r.ok) break; } catch (e) {}
      await new Promise((r) => setTimeout(r, 400));
    }
    reloadPreview();
  }
  $("devices").addEventListener("click", (e) => {
    const b = e.target.closest("button"); if (!b) return;
    document.querySelectorAll("#devices button").forEach((x) => x.classList.toggle("on", x === b));
    frame.style.width = b.dataset.w; stage.classList.toggle("sized", b.dataset.w !== "100%");
  });

  /* ---------------- editor ---------------- */
  const MODES = { py: "python", js: "javascript", css: "css", html: "htmlmixed", xml: "xml", svg: "xml", sql: "sql", md: "markdown", json: { name: "javascript", json: true }, txt: null, sh: "shell", env: null };
  const cm = CodeMirror.fromTextArea($("editorArea"), { theme: "material-darker", lineNumbers: true, matchBrackets: true, autoCloseBrackets: true, styleActiveLine: true, indentUnit: 4, tabSize: 4, indentWithTabs: false, lineWrapping: false,
    extraKeys: { "Ctrl-S": () => save(), "Cmd-S": () => save(), Tab: (c) => c.somethingSelected() ? c.indentSelection("add") : c.replaceSelection("    ", "end") } });
  const docs = new Map();   // path -> {doc, clean, mode}
  let current = null;
  const ph = $("edPlaceholder");

  function modeFor(path) { const ext = path.split(".").pop().toLowerCase(); return MODES.hasOwnProperty(ext) ? MODES[ext] : null; }
  function renderTabs() {
    const bar = $("openTabs"); bar.innerHTML = "";
    if (!docs.size) { bar.innerHTML = '<span class="muted">Open a file from the explorer</span>'; return; }
    docs.forEach((d, path) => {
      const t = document.createElement("div"); t.className = "tab" + (path === current ? " on" : "");
      const dirty = d.doc.getValue() !== d.clean;
      t.innerHTML = '<span></span>' + (dirty ? '<span class="dot"></span>' : "") + '<span class="x" title="Close">&times;</span>';
      t.firstChild.textContent = path.split("/").pop(); t.title = path;
      t.addEventListener("click", (e) => { if (e.target.classList.contains("x")) closeFile(path); else openFile(path); });
      bar.appendChild(t);
    });
    $("saveBtn").classList.toggle("dirty", current && docs.get(current).doc.getValue() !== docs.get(current).clean);
  }
  async function openFile(path) {
    if (!docs.has(path)) {
      const data = await api("file?path=" + encodeURIComponent(path));
      if (!data.ok) return term("err", data.message || "Cannot open " + path);
      const doc = CodeMirror.Doc(data.content, modeFor(path));
      doc.on("change", renderTabs);
      docs.set(path, { doc, clean: data.content });
    }
    current = path; cm.swapDoc(docs.get(path).doc); ph.style.display = "none"; cm.refresh(); renderTabs(); markActive();
  }
  function closeFile(path) {
    const d = docs.get(path);
    if (d && d.doc.getValue() !== d.clean && !confirm("Close without saving " + path + "?")) return;
    docs.delete(path);
    if (current === path) { current = null; const next = [...docs.keys()].pop(); if (next) openFile(next); else { ph.style.display = ""; cm.swapDoc(CodeMirror.Doc("")); } }
    renderTabs(); markActive();
  }
  async function save() {
    if (!current) return;
    const d = docs.get(current), content = d.doc.getValue();
    const res = await api("file", { body: { path: current, content } });
    if (!res.ok) return term("err", res.message || "Save failed");
    d.clean = content; renderTabs(); term("ok", "Saved " + current);
    if (current.endsWith(".py")) { term("info", "Python file changed: the server restarts, preview reloads in a moment…"); reloadWhenUp(1500); }
    else reloadWhenUp(150);
  }
  $("saveBtn").addEventListener("click", save);
  document.addEventListener("keydown", (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "s") { e.preventDefault(); save(); } });
  window.addEventListener("beforeunload", (e) => { if ([...docs.values()].some((d) => d.doc.getValue() !== d.clean)) { e.preventDefault(); e.returnValue = ""; } });

  /* ---------------- explorer ---------------- */
  const treeEl = $("tree"), collapsed = new Set(JSON.parse(localStorage.getItem("ws-collapsed") || '["frontend/static/vendor","frontend/static/images"]'));
  async function loadTree() {
    const data = await api("tree"); if (!data.entries) return;
    treeEl.innerHTML = "";
    data.entries.forEach((e) => {
      const parts = e.path.split("/");
      if (parts.slice(0, -1).some((_, i) => collapsed.has(parts.slice(0, i + 1).join("/")))) return;
      const n = document.createElement("div"); n.className = "node " + e.type; n.dataset.path = e.path; n.style.paddingLeft = (0.6 + (parts.length - 1) * 0.9) + "rem";
      const open = e.type === "dir" && !collapsed.has(e.path);
      n.innerHTML = '<i class="fa-solid ' + (e.type === "dir" ? (open ? "fa-folder-open" : "fa-folder") : fileIcon(e.path)) + '"></i><span></span>';
      n.lastChild.textContent = parts[parts.length - 1];
      n.addEventListener("click", () => {
        if (e.type === "dir") { collapsed.has(e.path) ? collapsed.delete(e.path) : collapsed.add(e.path); localStorage.setItem("ws-collapsed", JSON.stringify([...collapsed])); loadTree(); }
        else openFile(e.path);
      });
      treeEl.appendChild(n);
    });
    markActive();
  }
  function fileIcon(p) { const x = p.split(".").pop(); return { py: "fa-file-code", html: "fa-file-code", css: "fa-file-code", js: "fa-file-code", sql: "fa-database", md: "fa-file-lines", svg: "fa-image", txt: "fa-file-lines" }[x] || "fa-file"; }
  function markActive() { treeEl.querySelectorAll(".node").forEach((n) => n.classList.toggle("active", n.dataset.path === current)); }
  async function create(type) {
    const name = prompt(type === "dir" ? "New folder path (relative to project):" : "New file path (relative to project):", current ? current.split("/").slice(0, -1).join("/") + "/" : "");
    if (!name) return;
    const res = await api("create", { body: { path: name, type } });
    if (!res.ok) return term("err", res.message || "Could not create it");
    await loadTree(); if (type === "file") openFile(name);
  }
  $("newFile").addEventListener("click", () => create("file")); $("newDir").addEventListener("click", () => create("dir")); $("refreshTree").addEventListener("click", loadTree);

  /* ---------------- terminal ---------------- */
  const out = $("termOut"), input = $("termInput"), prompt$ = $("termPrompt");
  let cwd = ".", history = [], hIdx = 0;
  function term(cls, text) { const d = document.createElement("div"); if (cls) d.className = cls; d.textContent = text; out.appendChild(d); out.scrollTop = out.scrollHeight; }
  function setPrompt() { prompt$.textContent = (cwd === "." ? "~" : "~/" + cwd) + " $"; }
  async function run(cmd, dir) {
    if (dir !== undefined) cwd = dir;
    term("cmd", prompt$.textContent + " " + cmd); setPrompt();
    if (cmd === "clear" || cmd === "cls") { out.innerHTML = ""; return; }
    input.disabled = true;
    const res = await api("run", { body: { cmd, cwd } });
    input.disabled = false; input.focus();
    if (res.output) term(res.exit_code ? "err" : "", res.output.replace(/\n$/, ""));
    if (res.cwd !== undefined) { cwd = res.cwd; setPrompt(); }
    if (res.ok === false) term("err", res.message || "Command was refused.");
    loadTree();
  }
  $("termForm").addEventListener("submit", (e) => { e.preventDefault(); const c = input.value.trim(); if (!c) return; history.push(c); hIdx = history.length; input.value = ""; run(c); });
  input.addEventListener("keydown", (e) => {
    if (e.key === "ArrowUp" && hIdx > 0) { input.value = history[--hIdx]; e.preventDefault(); }
    if (e.key === "ArrowDown") { hIdx = Math.min(hIdx + 1, history.length); input.value = history[hIdx] || ""; e.preventDefault(); }
  });
  document.querySelectorAll(".chipbtn").forEach((b) => b.addEventListener("click", () => run(b.dataset.cmd, b.dataset.cwd)));
  $("clearTerm").addEventListener("click", () => (out.innerHTML = ""));
  out.addEventListener("click", () => { if (!getSelection().toString()) input.focus(); });

  /* ---------------- resizable panes ---------------- */
  function drag(handle, onMove, key) {
    const start = (e) => { e.preventDefault(); document.body.classList.add("dragging"); handle.classList.add("drag"); const mv = (ev) => onMove(ev.touches ? ev.touches[0] : ev); const up = () => { document.body.classList.remove("dragging"); handle.classList.remove("drag"); removeEventListener("mousemove", mv); removeEventListener("mouseup", up); removeEventListener("touchmove", mv); removeEventListener("touchend", up); cm.refresh(); }; addEventListener("mousemove", mv); addEventListener("mouseup", up); addEventListener("touchmove", mv); addEventListener("touchend", up); };
    handle.addEventListener("mousedown", start); handle.addEventListener("touchstart", start, { passive: false });
  }
  const body = $("wsBody");
  drag($("divV"), (e) => { const r = body.getBoundingClientRect(); const pct = Math.min(75, Math.max(25, ((e.clientX - r.left) / r.width) * 100)); $("previewPane").style.width = pct + "%"; localStorage.setItem("ws-split", pct); });
  drag($("divH"), (e) => { const r = $("codePane").getBoundingClientRect(); const h = Math.min(r.height - 160, Math.max(110, r.bottom - e.clientY)); $("terminal").style.height = h + "px"; localStorage.setItem("ws-term", h); });
  const sp = localStorage.getItem("ws-split"); if (sp && innerWidth > 900) $("previewPane").style.width = sp + "%";
  const th = localStorage.getItem("ws-term"); if (th) $("terminal").style.height = th + "px";
  $("mobileTabs").addEventListener("click", (e) => { const b = e.target.closest("button"); if (!b) return; body.dataset.view = b.dataset.view; document.querySelectorAll("#mobileTabs button").forEach((x) => x.classList.toggle("on", x === b)); cm.refresh(); });

  /* ---------------- start ---------------- */
  setPrompt();
  term("info", "Smart Canteen workspace. Edit files on the right, the site on the left reloads when you save.");
  term("info", "Commands run in the project folder. Try:  python --version   or   dir / ls");
  loadTree().then(() => openFile("backend/app.py").catch(() => {}));
})();
