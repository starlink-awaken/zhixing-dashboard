// Diagnostic first-click reproduction; maintained full acceptance is playwright-extended-check.cjs.
const fs = require('fs');
const {spawnSync} = require('child_process');
const root = require('os').homedir() + '/.local/share/zhixing-dashboard';
const session = 'zhixing-dashboard-qa-20260908';
const checks = [];
function cmd(...args) {
  const p = spawnSync('/opt/homebrew/bin/agent-browser', ['--session', session, '--json', ...args], {encoding:'utf8', timeout:30000});
  if (p.status !== 0) throw new Error(args[0] + ': ' + p.stderr + p.stdout);
  const v = JSON.parse(p.stdout); if (!v.success) throw new Error(JSON.stringify(v)); return v.data;
}
function val(code) { return cmd('eval', code).result; }
function check(name, expression) { let ok=expression; if(typeof expression==='string'){ok=false;for(let i=0;i<20&&!ok;i++){try{ok=val(expression);}catch{}if(!ok)pause(100);}} checks.push({name, ok:!!ok}); console.log((ok?'PASS ':'FAIL ') + name); if(!ok) throw new Error(name); }
function click(selector) {cmd('click', selector);}
function select(selector,value) {cmd('select',selector,value);}
function fill(selector,value) {cmd('fill',selector,value);}
function nav(id) {click('nav a[href="#'+id+'"]'); check('Navigate '+id, 'document.getElementById('+JSON.stringify(id)+').classList.contains("active")');}
function close() {click('dialog[open] .ext-close');}
function pause(ms) {Atomics.wait(new Int32Array(new SharedArrayBuffer(4)),0,0,ms);}
let error = null;
try {
  cmd('set','viewport','1440','1000');cmd('open','http://127.0.0.1:43191/#ledger');cmd('reload');cmd('wait','#ext-task-board');
  fill('#bet-search','');select('#bet-status','');select('#ext-bet-track','');
  check('11 available navigation panels', 'document.querySelectorAll("main .section").length===11');
  check('Task board has four columns', 'document.querySelectorAll("#ext-task-board .ext-column").length===4');
  check('BET list matches actual source', 'document.getElementById("bet-count").textContent.includes(String(JSON.parse(document.getElementById("snapshot").textContent).portfolio.bet_records.length))');
  select('#bet-status','blocked');check('BET status filtering', '[...document.querySelectorAll("#bet-rows tr")].every(x=>x.innerText.includes("blocked"))');
  select('#bet-status','');fill('#bet-search','BET-Y1Q3-T6-15');check('BET keyword includes target and dependents','document.querySelectorAll("#bet-rows [data-bet-index]").length>0 && document.getElementById("bet-rows").innerText.includes("BET-Y1Q3-T6-15")');
  click('#bet-rows [data-bet-index]');check('BET detail includes provenance','document.querySelector("dialog[open]").innerText.includes("Ledger SHA-256")');close();
  fill('#bet-search','');click('#ext-bet-pager [data-dir="1"]');check('BET pagination','document.getElementById("ext-bet-pager").innerText.includes("2 /")');
  select('#ext-gantt-lane','principal');check('Gantt lane filtering','document.querySelectorAll("#gantt [data-gantt]").length===2');
  click('#gantt [data-gantt]');check('Gantt conditional dates not actual promise','document.querySelector("dialog[open]").innerText.includes("条件性日期")');close();select('#ext-gantt-lane','');
  cmd('screenshot',root+'/extended-tasks-desktop.png');
  nav('atlas');
  for (const kind of ['layers','systems','sequence','workflow','topology','mof','objects']) {
    select('#ext-diagram-kind',kind);check('SVG '+kind+' rendered','document.querySelectorAll("#ext-diagram svg .ext-svg-node").length>0');
    click('#ext-diagram .ext-svg-node');check('SVG '+kind+' node detail','!!document.querySelector("dialog[open]")');close();
  }
  select('#ext-diagram-kind','systems');cmd('screenshot',root+'/extended-atlas-desktop.png');
  cmd('download','#ext-export-svg',root+'/extended-diagram.svg');
  check('SVG export is real vector document',fs.readFileSync(root+'/extended-diagram.svg','utf8').includes('<svg'));
  select('#ext-mof-level','M3');select('#ext-mof-family','relations');check('MOF M3 relationship filter','document.getElementById("ext-mof-count").textContent.includes("17")');
  fill('#ext-mof-search','IMPOSSIBLE-NO-MODEL');check('MOF empty search explicit','document.getElementById("ext-mof-rows").innerText.includes("没有")');fill('#ext-mof-search','');
  nav('capabilities');
  const kind=val('document.querySelector("#ext-cap-kind option[value]:not([value=\"\"])").value');select('#ext-cap-kind',kind);
  check('Capability kind filter', '[...document.querySelectorAll("#ext-cap-rows tr")].every(x=>x.innerText.includes('+JSON.stringify(kind)+'))');
  click('#ext-cap-rows [data-cap]');check('Capability online proof remains NOT_PROVEN','document.querySelector("dialog[open]").innerText.includes("NOT_PROVEN")');close();click('#ext-cap-clear');
  click('#ext-cap-pager [data-dir="1"]');check('Capability pagination','document.getElementById("ext-cap-pager").innerText.includes("2 /")');
  fill('#ext-bos-search','bos://');check('BOS canonical entries searchable','document.querySelectorAll("#ext-bos-rows [data-bos]").length>0');
  click('#ext-bos-rows [data-bos]');check('BOS detail has source','document.querySelector("dialog[open]").innerText.includes("SHA-256")');close();
  nav('logs');pause(700);
  check('Log endpoint connected','document.getElementById("ext-log-connection").textContent.includes("已连接")');
  check('All four source statuses visible','document.querySelectorAll("#ext-log-sources article").length===4');
  check('Native tool log gap explicit','document.getElementById("logs").innerText.includes("原生日志尚未接入")');
  const first=val('document.getElementById("ext-log-clock").textContent');pause(5600);
  check('5 second polling advances observation',val('document.getElementById("ext-log-clock").textContent')!==first);
  click('#ext-log-pause');pause(700);const stopped=val('document.getElementById("ext-log-clock").textContent');pause(5300);
  check('Pause stops polling',val('document.getElementById("ext-log-clock").textContent')===stopped);
  fill('#ext-log-search','NO-EVENT-MATCH');check('Log metadata search','document.getElementById("ext-log-count").textContent.includes("显示 0 /")');fill('#ext-log-search','');
  click('#ext-log-now');pause(500);check('Manual read while paused','document.getElementById("ext-log-connection").textContent.includes("暂停")');
  cmd('screenshot',root+'/extended-logs-desktop.png');
  check('Registered guide available same origin',val('(async()=>{const r=await fetch("/document?id=ZX-DOC-AGENT-OS-LIVE-GUIDE-001");return r.ok&&(await r.text()).includes("本机日志服务")})()'));
  cmd('set','viewport','390','844');
  for(const id of ['ledger','atlas','capabilities','logs']) {nav(id);check('No document overflow mobile '+id,'document.documentElement.scrollWidth<=innerWidth+1');cmd('screenshot',root+'/extended-'+id+'-mobile.png');}
  check('No browser runtime errors',JSON.stringify(cmd('errors')).includes('"errors":[]'));
} catch(e) {error=e.stack;console.error(error);} finally {
  fs.writeFileSync(root+'/extended-browser-qa.json',JSON.stringify({observed_at:new Date().toISOString(),url:'http://127.0.0.1:43191/',checks,error},null,2)+'\n');
}
if(error)process.exit(1);
