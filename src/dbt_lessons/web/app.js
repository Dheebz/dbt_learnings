// DBT Learning Lab UI: tabs, quiz, hints, and streaming Check / Submit.
const $ = (s, el = document) => el.querySelector(s);
const $$ = (s, el = document) => [...el.querySelectorAll(s)];
const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);

// theme
$("#theme")?.addEventListener("click", () => {
  const t = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
  document.documentElement.dataset.theme = t;
  localStorage.setItem("theme", t);
});

// tabs (remembered per lesson, so a refresh keeps you on the activity)
const panel = $(".panel");
const lessonKey = panel?.dataset.lesson;
function showTab(name) {
  $$(".tab").forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
  $$(".tabpane").forEach((p) => (p.hidden = p.id !== `tab-${name}`));
  if (lessonKey) sessionStorage.setItem(`tab:${lessonKey}`, name);
}
$$(".tab").forEach((t) => t.addEventListener("click", () => showTab(t.dataset.tab)));
$$("[data-goto]").forEach((b) => b.addEventListener("click", () => { showTab(b.dataset.goto); $(".content").scrollTo(0, 0); }));
if (lessonKey && sessionStorage.getItem(`tab:${lessonKey}`)) showTab(sessionStorage.getItem(`tab:${lessonKey}`));

// copy buttons on code blocks
$$(".md pre").forEach((pre) => {
  const b = document.createElement("button");
  b.className = "copy";
  b.textContent = "copy";
  b.addEventListener("click", () => {
    const text = pre.querySelector("code").innerText.replace(/^\$ /gm, "");
    navigator.clipboard.writeText(text).then(() => { b.textContent = "copied"; setTimeout(() => (b.textContent = "copy"), 1200); });
  });
  pre.appendChild(b);
});

// knowledge check
$$(".q").forEach((q) => {
  $$(".opt", q).forEach((o) => o.addEventListener("click", () => {
    $$(".opt", q).forEach((x) => {
      x.disabled = true;
      if (x.dataset.correct === "1") x.classList.add("right");
    });
    if (o.dataset.correct !== "1") o.classList.add("wrong");
    $(".why", q).hidden = false;
  }));
});

// hints: revealed one at a time (and remembered server-side)
$("#btn-hint")?.addEventListener("click", async (ev) => {
  const btn = ev.currentTarget;
  const r = await fetch(`/api/hint/${lessonKey}`, { method: "POST" }).then((r) => r.json());
  $$(".hint").forEach((h, i) => (h.hidden = i >= r.seen));
  btn.textContent = r.seen >= r.total ? "No more hints" : "Next hint";
  btn.disabled = r.seen >= r.total;
});

// ── check / submit ─────────────────────────────────────────────────────
const MARK = { pass: "✓", fail: "✗", skip: "○", running: "…" };
function setCheck(i, status, res = {}) {
  const li = $(`.chk[data-i="${i}"]`);
  if (!li) return;
  li.className = `chk ${status}`;
  $(".st", li).textContent = MARK[status] ?? "○";
  const d = $(".detail", li);
  d.innerHTML = status === "fail"
    ? `<pre>${esc(res.message)}</pre>${res.fix ? `<p class="fix">${esc(res.fix)}</p>` : ""}`
    : "";
  if (status === "fail") li.scrollIntoView({ block: "nearest", behavior: "smooth" });
}

async function grade(mode) {
  const buttons = [$("#btn-check"), $("#btn-submit")];
  buttons.forEach((b) => (b.disabled = true));
  const verdict = $("#verdict");
  verdict.className = "";
  verdict.innerHTML = `<span class="muted">${mode === "submit" ? "Copying your project to a fresh warehouse and building it…" : "Running static checks…"}</span>`;
  $$(".chk").forEach((li) => {
    if (mode === "check" && li.dataset.stage === "submit") { li.className = "chk"; $(".st", li).textContent = "○"; $(".detail", li).innerHTML = ""; }
    else setCheck(li.dataset.i, "");
  });
  $("#score").textContent = "0";
  let passed = 0, end = null, recorded = null, errorMsg = null;
  try {
    const resp = await fetch(`/api/${mode}/${lessonKey}`, { method: "POST" });
    if (!resp.ok) throw new Error((await resp.json()).error || resp.statusText);
    const reader = resp.body.getReader();
    const dec = new TextDecoder();
    let buf = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buf += dec.decode(value, { stream: true });
      let nl;
      while ((nl = buf.indexOf("\n")) >= 0) {
        const line = buf.slice(0, nl); buf = buf.slice(nl + 1);
        if (!line.trim()) continue;
        const ev = JSON.parse(line);
        if (ev.event === "running") setCheck(ev.index, "running");
        else if (ev.event === "result") { setCheck(ev.index, ev.status, ev); if (ev.status === "pass") $("#score").textContent = ++passed; }
        else if (ev.event === "end") end = ev;
        else if (ev.event === "recorded") recorded = ev;
        else if (ev.event === "error") errorMsg = ev.message;
      }
    }
  } catch (e) {
    errorMsg = e.message;
  }
  buttons.forEach((b) => (b.disabled = false));

  if (errorMsg || !end) {
    verdict.className = "bad";
    verdict.innerHTML = `<b>Something went wrong running the checks.</b><p>${esc(errorMsg || "The grader stopped unexpectedly. Check the terminal running `mise run lab`.")}</p>`;
  } else if (!end.ok) {
    verdict.className = "bad";
    verdict.innerHTML = `<b>${end.passed}/${end.total} checks passed.</b><p>Fix the first ✗ above and try again. Stuck? Take a hint.</p>`;
  } else if (mode === "check") {
    verdict.className = "ok";
    const n = $$('.chk[data-stage="submit"]').length;
    verdict.innerHTML = `<b>✓ All static checks pass.</b><p>${n ? `Submit runs ${n} more check${n > 1 ? "s" : ""} against a fresh build of your project.` : ""} Ready? Hit <b>Submit</b>.</p>`;
  } else if (recorded?.passed) {
    verdict.className = "ok";
    const next = recorded.next;
    verdict.innerHTML = `<span class="big">★ LESSON COMPLETE ★</span><p>${esc(recorded.summary)}</p>` +
      (next ? `<a class="btn primary" href="/lesson/${next.key}">Next: ${esc(next.key)} · ${esc(next.title)} →</a>`
            : `<p><b>That's every lesson written so far. 🏆</b></p>`);
    refreshProgress();
  }
}
$("#btn-check")?.addEventListener("click", () => grade("check"));
$("#btn-submit")?.addEventListener("click", () => grade("submit"));

async function refreshProgress() {
  const p = await fetch("/api/progress").then((r) => r.json());
  const s = p.stats;
  $(".course-progress .bar i").style.width = `${s.pct}%`;
  $(".course-progress span").innerHTML = `<b>${s.done}</b>/${s.total} lessons · ${s.pct}%`;
  const a = $(`.lesson.active`);
  if (a) { a.classList.remove("started"); a.classList.add("passed"); $(".mark", a).textContent = "●"; }
  const badge = $(".title-row .badge");
  if (badge) { badge.className = "badge ok"; badge.textContent = "● passed"; }
  // unlock the next lesson in the sidebar and refresh module counters
  if (p.current) {
    const nxt = $(`.lesson[href="/lesson/${p.current}"]`);
    if (nxt?.classList.contains("locked")) { nxt.classList.remove("locked"); $(".mark", nxt).textContent = "○"; }
  }
  $$(".module").forEach((m) => {
    const ls = $$(".lesson[href]", m);
    if (!ls.length) return;
    const done = ls.filter((l) => l.classList.contains("passed")).length;
    $(".mcount", m).textContent = `${done}/${ls.length}`;
    $(".mbar i", m).style.width = `${Math.round((100 * done) / ls.length)}%`;
  });
}

// Starting a lesson copies its starter files. Do it when the page opens.
if (panel && !$(".badge.ok") && !$(".badge.wip")) fetch(`/api/start/${lessonKey}`, { method: "POST" });
