const invoke = window.__TAURI__.core.invoke;
const listen = window.__TAURI__.event.listen;
const $ = id => document.getElementById(id);
let library = [], current = null, diagText = "";

function toast(msg){ const t=$("toast"); t.textContent=msg; t.style.display="block";
  setTimeout(()=>t.style.display="none", 3200); }
function show(p){ document.querySelectorAll(".page").forEach(e=>e.classList.toggle("on",e.id===p));
  document.querySelectorAll("nav button[data-p]").forEach(b=>b.classList.toggle("on",b.dataset.p===p));
  if(p==="home"||p==="library") loadLib(); }
document.querySelectorAll("nav button[data-p]").forEach(b=>b.onclick=()=>show(b.dataset.p));
document.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>show(b.dataset.go));
document.addEventListener("keydown",e=>{
  if(e.key==="Escape") $("wizard").style.display="none";
  if(e.key==="Enter" && !/INPUT|SELECT|TEXTAREA/.test(document.activeElement.tagName)){
    const page=document.querySelector(".page.on .btn.primary"); if(page) page.click(); }});

// Theme: auto (OS) / dark / light, persisted locally
function applyTheme(mode){
  const dark = mode==="dark" || (mode==="auto" && matchMedia("(prefers-color-scheme: dark)").matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  $("themeBtn").textContent = "Theme: " + mode[0].toUpperCase()+mode.slice(1);
  localStorage.setItem("theme", mode); $("themeSel").value = mode; }
$("themeSel").onchange = e=>applyTheme(e.target.value);
$("themeBtn").onclick = ()=>{ const order=["auto","dark","light"];
  applyTheme(order[(order.indexOf(localStorage.getItem("theme")||"auto")+1)%3]); };
applyTheme(localStorage.getItem("theme")||"auto");

const esc = s => String(s).replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function card(i){ return `<div class="card"><h3 class="truncate" title="${esc(i.path)}">${esc(i.name)}</h3>
<p><small>${i.shots} shots · ${esc(i.verdict||"")}</small></p>
<button class="btn" data-open="${esc(i.path)}">Open</button></div>`; }
async function loadLib(){
  try{ library = await invoke("list_library"); }catch(e){ library=[]; }
  const empty = `<div class="card"><h3>No breakdowns yet</h3>
    <p><small>Your first breakdown will appear here.</small></p>
    <button class="btn primary" data-go="new">New breakdown</button></div>`;
  $("homeGrid").innerHTML = library.length ? library.slice(0,6).map(card).join("") : empty;
  renderLib(); bindOpen(); bindGo(); }
function renderLib(){
  const q = ($("search").value||"").toLowerCase();
  let items = library.filter(i=>i.name.toLowerCase().includes(q));
  if($("sort").value==="shots") items.sort((a,b)=>b.shots-a.shots);
  else items.sort((a,b)=>a.name.localeCompare(b.name));
  $("libGrid").innerHTML = items.length ? items.map(card).join("")
    : `<div class="card"><h3>Nothing matches</h3><p><small>Try another search.</small></p></div>`;
  bindOpen(); }
$("search").oninput = renderLib; $("sort").onchange = renderLib;
function bindGo(){ document.querySelectorAll("[data-go]").forEach(b=>b.onclick=()=>show(b.dataset.go)); }
function bindOpen(){ document.querySelectorAll("[data-open]").forEach(b=>b.onclick=()=>openResult(b.dataset.open)); }

async function openResult(path){
  current = path; show("result");
  $("resTitle").textContent = path.split(/[\\/]/).pop();
  try{
    const data = JSON.parse(await invoke("read_breakdown",{path}));
    const shots = data.shots||[];
    $("resMeta").textContent = `${shots.length} shots · ${data.verdict||""}`;
    const total = shots.reduce((a,s)=>a+((s.end||0)-(s.start||0)||1),0)||1;
    $("timeline").innerHTML = shots.map(s=>{
      const w = Math.max(1,(((s.end||0)-(s.start||0)||1)/total)*100);
      const c = {filmed:"var(--filmed)",ai:"var(--ai)",coded:"var(--coded)"}[s.bucket]||"var(--uncertain)";
      return `<div style="width:${w}%;background:${c}" title="${esc(s.id||"shot")}"></div>`;}).join("");
    $("tabBody").textContent = JSON.stringify(data,null,2).slice(0,6000);
  }catch(e){ $("tabBody").textContent = "Could not read breakdown: "+e; } }
document.querySelectorAll(".tabs button").forEach(b=>b.onclick=async()=>{
  document.querySelectorAll(".tabs button").forEach(x=>x.classList.toggle("on",x===b));
  if(!current) return;
  const file = {report:"report.md",videomd:"VIDEO.md",packaging:"packaging.md"}[b.dataset.tab];
  try{ $("tabBody").textContent = await invoke("read_text_file",{path:current+"\\"+file}); }
  catch(e){ $("tabBody").textContent = file+" not present in this breakdown."; } });
$("openReport").onclick = ()=>current && invoke("open_path",{path:current+"\\report.html"});
$("openFolder").onclick = ()=>current && invoke("open_path",{path:current});

function dryCmd(){ const v=$("video").value||"<video>";
  $("dryCmd").textContent = `rea-engine.exe --engine decompose "${v}" -o "Documents\\rea-video-breakdowns\\<name>" --lang ${$("lang").value}`+
  ($("vlm").checked?" --vlm":" --no-vlm")+($("noStems").checked?" --no-stems":"")+
  ($("noPackaging").checked?" --no-packaging":""); }
["video","lang","vlm","noStems","noPackaging"].forEach(id=>$(id).addEventListener("input",dryCmd));
dryCmd();
$("copyCmd").onclick = ()=>{ navigator.clipboard.writeText($("dryCmd").textContent); toast("Command copied"); };

const drop=$("drop");
drop.onclick = async()=>{ try{
  const f = await window.__TAURI__.dialog.open({multiple:false,
    filters:[{name:"Video",extensions:["mp4","mov","mkv","webm"]}]});
  if(f){ $("video").value=f; $("video").title=f; dryCmd(); } }catch(e){ toast("File dialog unavailable: "+e); } };
$("browse").onclick = ()=>drop.click();
["dragover","dragleave","drop"].forEach(ev=>drop.addEventListener(ev,e=>{ e.preventDefault();
  drop.classList.toggle("over",ev==="dragover");
  if(ev==="drop"){ const f=e.dataTransfer.files[0];
    if(f && /\.(mp4|mov|mkv|webm)$/i.test(f.name)){ $("video").value=f.name; dryCmd(); }
    else { drop.classList.add("rejected"); toast("Unsupported format — use mp4, mov, mkv or webm"); } } }));

async function preflight(target){
  const c = await invoke("preflight");
  const html = c.map(x=>`<p><span class="badge ${x.ok?"pass":"fail"}">${x.ok?"PASS":"FAIL"}</span>
    ${esc(x.name)} <small>${esc(x.detail)}</small></p>`).join("");
  $(target).innerHTML = html; return c; }
$("checkBtn").onclick = ()=>preflight("checks");

listen("engine-log",e=>{ const log=$("log"); log.textContent+=e.payload+"\n";
  log.scrollTop=log.scrollHeight;
  const steps=document.querySelectorAll("#stepper .step");
  if(/shots|detected/.test(e.payload)){ steps[1].className="step done"; steps[2].className="step on"; }
  if(/done in/.test(e.payload)){ steps[2].className="step done"; steps[3].className="step on"; } });
$("run").onclick = async()=>{
  if(!$("video").value){ toast("Choose a video first"); return; }
  show("running"); $("log").textContent=""; $("runState").textContent="Running…";
  document.querySelectorAll("#stepper .step").forEach((s,i)=>s.className="step"+(i===0?" on":""));
  try{
    const out = await invoke("run_breakdown",{video:$("video").value,lang:$("lang").value,
      vlm:$("vlm").checked,noStems:$("noStems").checked,noPackaging:$("noPackaging").checked});
    $("runState").textContent="Done"; toast("Breakdown complete"); openResult(out);
  }catch(e){ $("runState").innerHTML=`<span class="badge fail">FAIL</span> ${esc(e)} — check the log, fix the cause, run again.`; } };
$("cancel").onclick = async()=>{ await invoke("cancel_run"); $("runState").textContent="Cancelling…"; };

$("saveKey").onclick = async()=>{
  if(!$("key").value){ toast("Paste a key first"); return; }
  await invoke("save_api_key",{provider:"gemini",key:$("key").value});
  $("key").value=""; $("keyState").innerHTML="<small>Stored in Windows Credential Manager.</small>";
  toast("Key stored"); };
invoke("has_api_key",{provider:"gemini"}).then(h=>{
  $("keyState").innerHTML = `<small>${h?"Stored in Windows Credential Manager.":"Not set"}</small>`; });

$("diagBtn").onclick = async()=>{
  const c = await preflight("diagBody");
  diagText = "rea-video Studio 0.5.0 diagnostics\n" +
    c.map(x=>`${x.ok?"PASS":"FAIL"} ${x.name}: ${x.detail}`).join("\n") +
    "\nUnsigned build. No secrets included."; };
$("copyDiag").onclick = ()=>{ navigator.clipboard.writeText(diagText||"Run checks first"); toast("Report copied"); };

if(!localStorage.getItem("wizardDone")){
  $("wizard").style.display="flex"; preflight("wizChecks").catch(()=>{}); }
$("wizDone").onclick = $("wizSkip").onclick = ()=>{
  localStorage.setItem("wizardDone","1"); $("wizard").style.display="none"; };
loadLib();
