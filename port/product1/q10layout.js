'use strict';
'require baseclass';
const css = `
.q12 { --q-line:rgba(130,145,160,.26); --q-fill:rgba(133,146,163,.075); display:grid; grid-template-columns:minmax(0,1fr); gap:18px; max-width:1180px; margin:0 auto 38px; font-size:14px; line-height:1.6; overflow-wrap:anywhere; }
.q12 *, .q12 { min-width:0; box-sizing:border-box; }
.q12 .q-panel { display:grid; grid-template-columns:minmax(0,1fr); gap:16px; border-radius:13px; border:1px solid var(--q-line); background:var(--q-fill); padding:20px; }
.q12 .q-head,.q12 .q-tools,.q12 .q-row {display:flex;align-items:center;flex-wrap:wrap;gap:12px;}
.q12 .q-head {justify-content:space-between;}
.q12 .q-head strong,.q12 .q-sub {font-size:17px;font-weight:600;line-height:1.45;}
.q12 .q-note {font-size:13px;opacity:.82;white-space:pre-wrap;line-height:1.65;}
.q12 .q-note:empty,.q12 .q-output:empty {display:none;}
.q12 .q-head h2,.q12 .cbi-map h2 {padding:0!important;margin:0!important;line-height:1.5;}
.q12 .q-tools > button,.q12 .q-panel button,.q12 a.q-action,.q12 .cbi-value-field button {display:inline-flex!important;justify-content:center;align-items:center;position:static;float:none!important;width:auto;min-width:0;max-width:100%;height:auto!important;min-height:42px;line-height:1.35!important;padding:10px 17px!important;margin:0!important;white-space:normal;text-align:center;border-radius:8px;font-size:14px;cursor:pointer;text-decoration:none;}
.q12 a.q-action,.q12 button.q-neutral {border:1px solid var(--q-line)!important;background:var(--q-fill)!important;color:inherit!important;}
.q12 button.q-neutral:hover,.q12 a.q-action:hover {background:rgba(105,145,190,.2)!important}
.q12 button:disabled {cursor:default;opacity:.52;}
.q12 :focus-visible {outline:2px solid #448aff;outline-offset:3px;}
.q12 input:not([type=checkbox]),.q12 textarea,.q12 select {width:100%!important;max-width:100%!important;min-width:0!important;box-sizing:border-box!important;height:auto!important;min-height:44px;line-height:1.5;margin:0!important;font-size:15px;padding:10px 12px!important;}
.q12 textarea {resize:vertical;min-height:112px;}
.q12 .q-fields,.q12 .q-formline {display:grid;gap:10px;grid-template-columns:minmax(0,1fr);}
.q12 .q-formline {grid-template-columns:minmax(0,1fr) auto;align-items:center;}
.q12 .q-fields label,.q12 .q-fields span {line-height:1.5;margin:0;padding:0;float:none;width:auto;}
.q12 .q-fields label {display:grid;gap:7px;}
.q12 .q-fields {gap:16px;}
.q12 .q-rows {display:grid;grid-template-columns:minmax(0,1fr);}
.q12 .q-msg,.q12 .q-data {display:grid;align-items:start;gap:10px 16px;padding:15px 0;border-top:1px solid var(--q-line);text-align:left;}
.q12 .q-msg {grid-template-columns:minmax(130px,165px) minmax(0,1fr);}
.q12 .q-msg time {display:block;font-size:12px;opacity:.75;line-height:1.6;margin-top:2px;}
.q12 .q-body,.q12 .q-output {white-space:pre-wrap;overflow-wrap:anywhere;text-align:left;}
.q12 .q-output {font:14px/1.6 monospace;background:var(--q-fill);padding:14px;border-radius:8px;max-height:48vh;overflow:auto;}
.q12 .q-data {grid-template-columns:minmax(112px,22%) minmax(0,1fr);padding:12px 0;}
.q12 .q-data > :first-child {opacity:.78;}
.q12 .q-grid {display:grid;grid-template-columns:repeat(auto-fill,minmax(76px,1fr));gap:9px;}
.q12 .q-grid label {width:auto;display:flex!important;align-items:center;justify-content:center;gap:7px;padding:6px 3px!important;margin:0!important;min-height:44px;border:1px solid var(--q-line);border-radius:8px;line-height:1.4;cursor:pointer;font-size:14px;}
.q12 .q-grid label:has(input:checked) {background:rgba(68,138,255,.13);border-color:rgba(68,138,255,.6);}
.q12 .q-grid input[type=checkbox] {position:static!important;appearance:auto!important;width:16px!important;min-width:16px!important;height:16px!important;opacity:1!important;margin:0!important;padding:0!important;accent-color:#3479e8;}
.q12 .q-cell {display:grid;align-items:center;grid-template-columns:1.15fr .8fr .8fr 1.2fr 1.4fr 1.3fr minmax(118px,auto);gap:12px;border-top:1px solid var(--q-line);padding:12px 0;font-variant-numeric:tabular-nums;}
.q12 .q-cell small {display:none;}
.q12 .q-titles {font-size:13px;opacity:.78;border:0;}
.q12 .q-cell .q-lock {justify-self:stretch;}
.q12 .q-empty {text-align:center;padding:18px 8px;border-radius:8px;background:var(--q-fill);opacity:.8;}
.q12 .cbi-map,.q12 .cbi-section,.q12 .cbi-section-node {width:100%!important;max-width:100%;margin:0!important;}
.q12 .cbi-map-descr {padding:8px 0 16px!important;line-height:1.7;}
.q12 .cbi-value {display:grid!important;grid-template-columns: minmax(92px,22%) minmax(0,1fr);gap:12px;align-items:center;padding:13px 0!important;}
.q12 .cbi-value .cbi-value-title,.q12 .cbi-value .cbi-value-field {display:block;float:none!important;margin:0!important;width:100%!important;min-width:0!important;padding:0!important;text-align:left;line-height:1.6;}
.q12 .cbi-value-field > div:has(input[type=password]),.q12 .cbi-value-field > div:has(> button) {display:flex!important;align-items:center;gap:10px;}
.q12 .cbi-value-field button {flex:0 0 auto;}
.q12 .cbi-value-field .control-group {display:grid!important;grid-template-columns:minmax(0,1fr) auto!important;gap:10px!important;width:100%!important;align-items:center}
.q12 .cbi-value-field .control-group button {margin:0!important;min-width:44px!important;min-height:44px!important;}
.q12 .q-preset {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;}
@media(max-width:1000px){
 .q12 .q-cell {grid-template-columns:repeat(3,minmax(0,1fr));gap:13px;padding:16px 0;}
 .q12 .q-titles {display:none;}
 .q12 .q-cell small {display:block;font-size:12px;opacity:.7;line-height:1.5;margin-bottom:3px;}
 .q12 .q-cell .q-lock {grid-column:1/-1;}
}
@media(max-width:760px){
 .q12 {gap:14px;margin-bottom:84px;}
 .q12 .q-panel {padding:14px;gap:14px;}
 .q12 .q-grid {grid-template-columns:repeat(auto-fill,minmax(65px,1fr));gap:8px;}
 .q12 .q-tools {display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;}
 .q12 .q-tools > :only-child,.q12 .q-tools > :nth-child(odd):last-child {grid-column:1/-1;}
 .q12 .q-tools > button,.q12 .q-panel button,.q12 a.q-action {min-height:44px;padding:10px 6px!important;}
 .q12 .q-msg,.q12 .q-data,.q12 .cbi-value,.q12 .q-preset {grid-template-columns:minmax(0,1fr);gap:8px;}
 .q12 .q-msg time {display:inline;margin:0;}
 .q12 .q-msg > :first-child {display:flex;flex-wrap:wrap;justify-content:space-between;gap:5px;}
 .q12 .q-body {font-size:15px;line-height:1.65;}
 .q12 .q-data {gap:4px;}
 .q12 input:not([type=checkbox]),.q12 textarea,.q12 select {font-size:16px!important;}
 .q12 .q-formline button {min-width:65px;}
 .q12 .cbi-section {padding:14px!important;}
}
@media(max-width:375px){.q12 .q-cell {grid-template-columns:repeat(2,minmax(0,1fr));}.q12 .q-tools {grid-template-columns:1fr;}}
`;
return baseclass.extend({
 page: function(title, children) {
  if (!document.getElementById('q12-style')) document.head.appendChild(E('style',{id:'q12-style'},[css]));
  var el=E('div',{class:'q12'});
  if(title) el.appendChild(E('div',{class:'q-head'},E('h2',{},[title])));
  (children||[]).forEach(function(child){el.appendChild(child);});
  return el;
 },
 panel: function(title,children,action) {
  var head=E('div',{class:'q-head'},E('strong',{},[title]));
  if(action) head.appendChild(action);
  return E('div',{class:'q-panel'},[head].concat(children));
 },
 btn: function(text,fn,primary) {
  return E('button',{type:'button',class:'cbi-button '+(primary?'cbi-button-action':'q-neutral'),click:fn},[text]);
 },
 note: function(text){return E('div',{class:'q-note'},[text||'']);},
 tools: function(items){return E('div',{class:'q-tools'},items);},
 empty: function(text){return E('div',{class:'q-empty'},[text]);}
});
