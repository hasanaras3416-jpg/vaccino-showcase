import {experienceState,simulation,setEnvironment,startExperienceClock} from './animation-state.js';
import {state,parameters} from './store.js';
import {initializeSimulationUI} from './simulation-ui.js';
import {initializeInventoryUI} from './inventory-ui.js';
export function initializeExperienceUI(){
 const $=id=>document.getElementById(id);   // 3B görüntüleyici sonradan (ilk 3B sayfada) yüklenebilir; API her seferinde güncel okunur
 const simUI=initializeSimulationUI($('simulation-panel'));initializeInventoryUI($('engineering-inventory'));
 const labels={showroom:'SHOWROOM',workshop:'ATÖLYE',track:'PİST / DEMO'};
 function route(){
  const wasActive=experienceState.active,active=['experience','overview'].includes(state.route);experienceState.active=active;
  if(!active&&wasActive){simulation.pause();window.vaccino?.setShell('hidden',{immediate:true});window.vaccino?.setAnimating(false);}
  else if(active){
   const env=state.route==='overview'?'showroom':state.sub;
   if(experienceState.environment!==env||!window.vaccino?.experienceState().active){setEnvironment(env);}
   if(state.route==='experience')document.getElementById('reset').click();
   window.vaccino?.setShell('hidden',{immediate:true});
  }
  document.querySelectorAll('[data-environment]').forEach(a=>a.setAttribute('aria-current',a.dataset.environment===experienceState.environment?'page':'false'));
  $('workshop-controls').hidden=experienceState.environment!=='workshop';$('track-controls').hidden=experienceState.environment!=='track';$('simulation-panel').hidden=experienceState.environment!=='track';
  $('experience-limit').textContent=experienceState.environment==='workshop'?'Lift ve destekler görsel konsepttir. Kaldırma noktası ve taşıma kapasitesi doğrulanmadı.':experienceState.environment==='track'?'DEMO PARKUR · gerçek pist değildir. Boyuna model tahmini; CAN veya ölçülmüş telemetri yok.':'Araç takımın CAD montajından sadeleştirildi. Çakışma ve süspansiyon hareketi hesapla kontrol edildi; fiziksel test bekliyor.';
  $('lift-toggle').setAttribute('aria-pressed',String(experienceState.liftRaised));$('lift-toggle').textContent=experienceState.liftRaised?'Lifti indir':'Lifti Kaldır';
  updateView();status();
 }
 function updateView(){
  const track=experienceState.environment==='track';document.querySelector('[data-slot="experience"]').hidden=track&&experienceState.view==='2d';
  document.querySelectorAll('[data-track-view]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.trackView===experienceState.view)));
  $('sim-map-wrap').hidden=!track||experienceState.view!=='2d';simUI.update();document.dispatchEvent(new Event('vaccino:resize'));
 }
 $('lift-toggle').onclick=()=>{experienceState.liftRaised=!experienceState.liftRaised;$('lift-toggle').setAttribute('aria-pressed',String(experienceState.liftRaised));$('lift-toggle').textContent=experienceState.liftRaised?'Lifti indir':'Lifti Kaldır';};
 document.querySelectorAll('[data-workshop-focus]').forEach(b=>b.onclick=()=>{window.vaccino?.setShell('hidden',{immediate:true});if(b.dataset.workshopFocus==='under'){experienceState.liftRaised=true;$('lift-toggle').textContent='Lifti indir';$('lift-toggle').setAttribute('aria-pressed','true');window.vaccino?.moveCamera({az:-.9,el:-.16,rad:3.8,target:[0,.25,0]});}else window.vaccino?.focusSystem(b.dataset.workshopFocus);});
 document.querySelectorAll('[data-track-view]').forEach(b=>b.onclick=()=>{experienceState.view=b.dataset.trackView;updateView();});
 $('track-camera').onchange=event=>{experienceState.camera=event.target.value;document.dispatchEvent(new Event('vaccino:resize'));};
 function status(){if(state.route!=='experience')return;const s=simulation.snapshot(),core=window.vaccino?.state(),track=experienceState.active&&experienceState.environment==='track';
  $('vehicle-status-mode').textContent=labels[experienceState.environment]+' · '+(track?'SİMÜLASYON':'GÖRSEL DEMO')+' · DONANIM BAĞLI DEĞİL';
  $('status-speed').textContent=(track?s.speed*3.6:0).toLocaleString('tr-TR',{maximumFractionDigits:1})+' km/sa';$('status-drive').textContent=core?.engaged===false?'Ayrık':'Bağlı';
  $('status-motor').textContent=track?(s.powerW>0&&core?.engaged!==false?'Modelde güç veriliyor':'Modelde tork yok'):(core?.playing?'Prensip animasyonu':'Duruyor / demo');
  $('status-time').textContent=(track?s.time:0).toFixed(1)+' s';$('status-battery').textContent=`${parameters.battery.series}S${parameters.battery.parallel}P · ${parameters.battery.nominalV} V hedef`;
 }
 $('simulation-panel').addEventListener('click',status);
 $('sim-form').addEventListener('submit',status);
 document.addEventListener('vaccino:route',route);document.addEventListener('vaccino:simulation',status);startExperienceClock();route();
 window.vaccinoExperience={state:()=>({...experienceState,world:window.vaccino?.experienceState(),shell:window.vaccino?.shellState(),simulation:simulation.snapshot()}),environment(name){location.hash='#/experience/'+name;},update:status};
}
