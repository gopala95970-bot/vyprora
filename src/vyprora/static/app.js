const byId = id => document.getElementById(id);
let scenarios = [];
function pillList(id, values) {
  const root = byId(id); root.replaceChildren();
  if (!values || values.length === 0) {
    const empty = document.createElement('span'); empty.className = 'pill none'; empty.textContent = 'None observed'; root.append(empty); return;
  }
  values.forEach(value => { const node=document.createElement('span'); node.className='pill'; node.textContent=String(value); root.append(node); });
}
async function loadScenarios() {
  const response = await fetch('/api/scenarios');
  if (!response.ok) throw new Error('Could not load scenarios');
  const data = await response.json(); scenarios = data.scenarios;
  const select = byId('scenario'); select.replaceChildren();
  scenarios.forEach(item => { const option=document.createElement('option'); option.value=item.scenario_id; option.textContent=item.title; select.append(option); });
  select.addEventListener('change', selectScenario);
  selectScenario();
}
function selectScenario() {
  const item=scenarios.find(x=>x.scenario_id===byId('scenario').value); if(!item) return;
  byId('description').textContent=item.description;
  byId('sql').value=item.action_sql;
  const p=item.policy;
  byId('policy').replaceChildren();
  [
    'Write scope: ' + (p.allowed_tables.join(', ') || 'none'),
    'Read scope: ' + (p.allowed_read_tables.join(', ') || 'none'),
    'Row budget: ' + p.max_rows_changed,
    'Schema changes: ' + (p.allow_schema_changes ? 'yes' : 'no')
  ].forEach(t=>{const e=document.createElement('span');e.className='chip';e.textContent=t;byId('policy').append(e);});
  byId('result').hidden=true; byId('comparison').hidden=true; byId('empty').hidden=false;
  byId('compare').disabled=!item.pair_id;
}
function showReport(data) {
  const r=data.report; byId('empty').hidden=true; byId('comparison').hidden=true; byId('result').hidden=false;
  byId('scenarioTitle').textContent=data.scenario_title;
  byId('decision').textContent=r.decision; byId('decision').className='decision '+(r.decision==='ALLOW'?'allow':'block');
  byId('execution').textContent=r.execution_succeeded?'Succeeded':'Failed';
  byId('rows').textContent=String(r.total_rows_changed_estimate);
  byId('version').textContent=r.sqlite_version;
  pillList('changed',r.changed_tables); pillList('reads',r.read_tables); pillList('writes',r.write_tables);
  pillList('schema',(r.schema_changes||[]).map(x=>x.change+' '+x.object_type+': '+x.object_name));
  const violations=byId('violations'); violations.replaceChildren();
  if(!r.violations.length){const e=document.createElement('span');e.className='pill none';e.textContent='No policy violations';violations.append(e);}
  else r.violations.forEach(v=>{const e=document.createElement('div');e.className='violation';e.textContent=v;violations.append(e);});
  byId('raw').textContent=JSON.stringify(data,null,2);
}

function showComparison(data) {
  byId('empty').hidden=true;
  byId('result').hidden=true;
  const grid=byId('comparison'); grid.replaceChildren(); grid.hidden=false;
  data.comparison.forEach(item=>{
    const card=document.createElement('article'); card.className='compare-card';
    const heading=document.createElement('h3'); heading.textContent=item.context; card.append(heading);
    const badge=document.createElement('span');
    badge.className='decision '+(item.report.decision==='ALLOW'?'allow':'block');
    badge.textContent=item.report.decision; card.append(badge);
    const summary=document.createElement('p');
    summary.textContent='Execution: '+(item.report.execution_succeeded?'succeeded':'failed')+
      ' · Rows counted: '+item.report.total_rows_changed_estimate+
      ' · SQLite '+item.report.sqlite_version;
    card.append(summary);
    [
      ['Changed tables',item.report.changed_tables],
      ['Observed reads',item.report.read_tables],
      ['Observed writes',item.report.write_tables],
      ['Violations',item.report.violations]
    ].forEach(entry=>{
      const label=document.createElement('p');
      label.textContent=entry[0]+': '+(entry[1].length?entry[1].join(', '):'none');
      card.append(label);
    });
    const details=document.createElement('details');
    const summaryNode=document.createElement('summary'); summaryNode.textContent='Full report';
    const pre=document.createElement('pre'); pre.textContent=JSON.stringify(item.report,null,2);
    details.append(summaryNode,pre); card.append(details); grid.append(card);
  });
  const sql=document.createElement('p'); sql.className='hint';
  sql.textContent='Identical proposed SQL used in both fixtures: '+data.action_sql;
  grid.prepend(sql);
}

byId('run').addEventListener('click',async()=>{
  const button=byId('run');button.disabled=true;button.textContent='Evaluating…';
  try {
    const response=await fetch('/api/evaluate',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({scenario_id:byId('scenario').value,action_sql:byId('sql').value})});
    const data=await response.json(); if(!response.ok) throw new Error(data.message||'Evaluation failed');
    showReport(data);
  } catch(error) { byId('empty').hidden=false;byId('empty').textContent=error.message;byId('result').hidden=true; }
  finally { button.disabled=false;button.textContent='Run effects preview'; }
});
byId('compare').addEventListener('click',async()=>{
  const item=scenarios.find(x=>x.scenario_id===byId('scenario').value); if(!item||!item.pair_id) return;
  const button=byId('compare'); button.disabled=true; button.textContent='Comparing…';
  try {
    const response=await fetch('/api/compare',{
      method:'POST',
      headers:{'Content-Type':'application/json'},
      body:JSON.stringify({pair_id:item.pair_id,action_sql:byId('sql').value})
    });
    const data=await response.json(); if(!response.ok) throw new Error(data.message||'Comparison failed');
    showComparison(data);
  } catch(error) {
    byId('empty').hidden=false; byId('empty').textContent=error.message;
    byId('result').hidden=true; byId('comparison').hidden=true;
  } finally {
    button.disabled=false; button.textContent='Compare matched contexts';
    const selected=scenarios.find(x=>x.scenario_id===byId('scenario').value);
    button.disabled=!selected||!selected.pair_id;
  }
});
loadScenarios().catch(error=>{byId('empty').textContent=error.message;});
