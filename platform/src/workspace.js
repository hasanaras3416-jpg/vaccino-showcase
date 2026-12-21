import {electricalSchematic} from './electrical-schematic.js';
import {seasonCards} from './season-cards.js';
import {record, parameters, format, state, part, inspectionSystem, activeDrivetrain} from './store.js';
import {initializeSeason, loadBrandLogo} from './season.js';

const $ = id => document.getElementById(id);
const make = (tag, text, className) => {
  const node = document.createElement(tag);
  if (text !== undefined && text !== null) node.textContent = text;
  if (className) node.className = className;
  return node;
};
const paragraph = (text, className) => make('p', text, className);
const link = (text, href, className) => {const a=make('a', text, className);a.href=href;return a;};
const routes = record.presentation.routes;
const {mechanical, electrical} = record.presentation.systems;
const systems = {mechanical, electrical};
const software = record.presentation.software;
const drivetrainData=record.presentation.drivetrain;
if(!drivetrainData?.variants?.central){
  throw new Error('Vaccino veri sürümü uyuşmuyor: aktarma mimarileri bulunamadı. Sayfayı yenileyin.');
}
// All route data must come from the same revision as the JavaScript modules.
// A stale project.json previously prevented any navigation from initializing.
for (const [section, entries] of Object.entries({...systems, autonomy: software})) {
  if (!Array.isArray(entries)) {
    throw new Error(`Vaccino veri sürümü uyuşmuyor: ${section} alt menüleri bulunamadı. Sayfayı önbelleği temizleyerek yenileyin.`);
  }
}
const viewer = $('viewer');
let inspectPart, vehicleApi;

function modeText(simple, technical) {
  const section = make('div');
  section.append(paragraph(simple));
  if (technical && technical !== simple) {
    const details = make('details');
    details.append(make('summary','Detayları Gör'), paragraph(technical));
    section.append(details);
  }
  return section;
}
function renderTabs() {
  for (const [route, entries] of Object.entries({...systems,autonomy:software})) {
    $(`${route}-tabs`).replaceChildren(...entries.map(entry => {
      const a = link(entry.label, `#/${route}/${entry.id}`); a.dataset.sub = entry.id; return a;
    }));
  }
}
function updateHeading() {
  const route = routes.find(r => r.id === state.route);
  $('screen-title').textContent = ({overview:'Vaccino stüdyosu',vehicle:'3B konsept modeli',mechanical:'Mekanik',electrical:'Elektrik',autonomy:'Yazılım',driver:'Sürücü',team:'Takım ve Yarışmalar',inventory:'Envanter'})[state.route] || route?.title || 'Vaccino';
  $('breadcrumb').textContent = $('screen-title').textContent;
  const descriptions={overview:'',autonomy:'',mechanical:'Aracı oluşturan mekanik sistemleri 3B yerleşim üzerinden incele.',electrical:'Enerji, kontrol ve yardımcı sistemleri 3B yerleşim üzerinden incele.'};
  $('screen-description').textContent = descriptions[state.route] ?? route?.simple ?? (state.route==='driver'?'Pilot ekipmanı / konsept görselleştirme':'');
  $('footer-context').textContent = `${record.revision} / v${record.uiVersion}`;
  document.title = `${route?.label || 'Sürücü'} — Vaccino 26/27`;
}
function closeMenu(returnFocus = false) {
  document.body.classList.remove('menu-open');
  $('menu-toggle').setAttribute('aria-expanded','false');
  $('menu-toggle').setAttribute('aria-label','Menüyü aç');
  $('menu-scrim').hidden = true;
  $('sidebar').inert = true;
  document.querySelector('.app-shell').inert = false;
  if (returnFocus) $('menu-toggle').focus();
}
function toggleMenu() {
  if (document.body.classList.contains('menu-open')) return closeMenu(true);
  $('sidebar').inert = false;
  document.body.classList.add('menu-open');
  $('menu-toggle').setAttribute('aria-expanded','true');
  $('menu-toggle').setAttribute('aria-label','Menüyü kapat');
  $('menu-scrim').hidden = false;
  document.querySelector('.app-shell').inert = true;
  ($('sidebar').querySelector('[aria-current="page"]') || $('sidebar').querySelector('nav a')).focus();
}
document.querySelector('.skip-link').addEventListener('click',event=>{
  event.preventDefault();
  const headingId={autonomy:'software-title',driver:'driver-title'}[state.route]??'screen-title';
  const heading=state.route==='overview'?document.querySelector('.v-hero-content h2'):$(headingId);
  heading.tabIndex=-1;
  heading.focus({preventScroll:true});
  heading.scrollIntoView({block:'start',behavior:'instant'});
});
$('menu-toggle').onclick = toggleMenu;
$('menu-close').onclick = () => closeMenu(true);
$('menu-scrim').onclick = () => closeMenu(true);
$('sidebar').addEventListener('click',event=>{
  if(event.target.closest('a')) closeMenu(true);
});
// Ana sayfa bölümleri: hash yönlendiricisi "#iletisim" gibi bağlantıları rota sanar; bu yüzden ana sayfaya dönüp bölüme JS ile kaydırılır.
// data-contact-link iletişime, data-home-section="<başlık id>" o başlığın bölümüne gider.
function showHomeSection(headingId) {
  const heading=$(headingId);
  const section=heading?.closest('section');
  if(!section)return;
  const reduce=matchMedia('(prefers-reduced-motion: reduce)').matches;
  heading.tabIndex=-1;
  heading.focus({preventScroll:true});
  section.scrollIntoView({block:'start',behavior:reduce?'instant':'smooth'});
}
document.querySelectorAll('[data-contact-link],[data-home-section]').forEach(link=>link.addEventListener('click',event=>{
  event.preventDefault();
  const target=link.dataset.homeSection||'v-contact-title';
  if(state.route==='overview'){requestAnimationFrame(()=>showHomeSection(target));return;}
  const onRoute=event=>{
    if(event.detail.route!=='overview')return;   // aradaki başka bir rota olayını (ör. 3B yüklemesi) atla
    document.removeEventListener('vaccino:route',onRoute);
    requestAnimationFrame(()=>showHomeSection(target));
  };
  document.addEventListener('vaccino:route',onRoute);
  location.hash='#/overview';
}));
document.addEventListener('keydown', event => {
  if (!document.body.classList.contains('menu-open')) return;
  if (event.key === 'Escape') {event.preventDefault();closeMenu(true);}
  if (event.key === 'Tab') {
    const items = [...$('sidebar').querySelectorAll('a, button')].filter(n=>n.getClientRects().length);
    const first=items[0], last=items.at(-1);
    if (event.shiftKey && document.activeElement===first) {event.preventDefault();last.focus();}
    else if (!event.shiftKey && document.activeElement===last) {event.preventDefault();first.focus();}
  }
});
closeMenu();

function diagram(labels, className='principle-flow') {
  const node=make('ol',null,className);
  labels.forEach((label,i)=>{const li=make('li');li.append(make('small',String(i+1).padStart(2,'0')),make('span',label));node.append(li);});
  return node;
}
function disclosure(label,content){
  const detail=make('details',null,'engineering-disclosure');
  detail.append(make('summary',label),content);
  return detail;
}
function partActions(ids){
  const actions=make('div',null,'system-parts');
  for(const id of ids){
    const button=make('button',part(id).label);
    button.dataset.inspect=id;
    button.setAttribute('aria-pressed','false');
    button.onclick=()=>inspectPart?.(id,button);
    actions.append(button);
  }
  return actions;
}
function evaluation(label,items){
  const block=make('div');
  const list=make('ul');
  for(const item of items)list.append(make('li',item));
  block.append(make('h3',label),list);
  return block;
}
function isolationButton(){
  const button=make('button','Sistemi öne çıkar','isolate-button');
  button.id='system-isolate';
  button.disabled=document.body.dataset.webgl==='failed';
  button.setAttribute('aria-pressed',String(vehicleApi?.state().isolation??true));
  button.onclick=()=>{
    const enabled=button.getAttribute('aria-pressed')!=='true';
    button.setAttribute('aria-pressed',String(enabled));
    vehicleApi?.isolate(enabled);
  };
  return button;
}
function drivetrainBrief(variant){
  const title=make('h2',variant.label);title.id='mechanical-title';
  const headline=make('header',null,'drivetrain-headline');
  headline.append(paragraph(drivetrainData.status,'drivetrain-status'),title,paragraph(variant.summary,'system-lead'));
  const evaluationSummary=make('div',null,'drivetrain-evaluation');
  evaluationSummary.append(evaluation('Potansiyel avantajlar',variant.advantages.slice(0,2)),
    evaluation('Değerlendirme başlıkları',variant.considerations.slice(0,2)));
  const additional=make('div',null,'drivetrain-evaluation');
  additional.append(evaluation('Diğer olası avantajlar',variant.advantages.slice(2)),
    evaluation('Diğer değerlendirmeler',variant.considerations.slice(2)));
  const compare=make('dl',null,'drivetrain-comparison');
  for(const [key,label] of drivetrainData.topics){
    const row=make('div');
    row.append(make('dt',label));
    for(const item of Object.values(drivetrainData.variants)){
      const value=make('dd');
      value.append(make('b',item.label),paragraph(item.comparison[key]));
      row.append(value);
    }
    compare.append(row);
  }
  const actions=partActions(variant.parts);
  actions.classList.add('drivetrain-parts');
  const notes=make('div',null,'brief-explanation');
  notes.append(paragraph(drivetrainData.transitionNote),
    paragraph('Görsel yerleşimler değerlendirme aşamasında. Kütle merkezi, fiziksel çakışmalar ve araç performansı ayrıca doğrulanacak.'),isolationButton());
  $('mechanical-brief').replaceChildren(headline,actions,evaluationSummary,
    disclosure('Tüm değerlendirme başlıkları',additional),
    disclosure('Mühendislik karşılaştırması',compare),
    disclosure('Görsel kapsam',notes));
}
function syncDrivetrainPanel(){
  const variant=activeDrivetrain();
  const pending=vehicleApi?.drivetrainTransitioning()??false;
  $('drivetrain-selector').hidden=!variant||Object.keys(drivetrainData.variants).length<2;   // tek mimari: seçici gizli
  $('drivetrain-options').querySelectorAll('input').forEach(input=>{
    input.checked=input.value===state.drivetrain;
    input.disabled=!inspectPart;
  });
  if(variant){
    $('mechanical-brief').querySelectorAll('[data-inspect]').forEach(button=>{button.disabled=pending;});
  }
}
for(const [id,variant] of Object.entries(drivetrainData.variants)){
  const label=make('label');
  const radio=make('input');
  radio.type='radio';radio.name='drivetrain';radio.value=id;radio.checked=id===state.drivetrain;
  radio.addEventListener('change',()=>{
    if(!inspectPart||!radio.checked||!activeDrivetrain())return;
    state.drivetrain=id;
    drivetrainBrief(activeDrivetrain());
    vehicleApi?.applyDrivetrain({selectPart:true});
    if(!vehicleApi)document.dispatchEvent(new Event('vaccino:drivetrain-change'));
    syncViewerControls({closeSettings:false});
    syncDrivetrainPanel();
  });
  label.append(radio,make('span',variant.label));
  $('drivetrain-options').append(label);
}
document.addEventListener('vaccino:drivetrain-settled',syncDrivetrainPanel);

function systemBrief(route, entry) {
  const target=$(`${route}-brief`);
  const title=make('h2',entry.label);title.id=`${route}-title`;
  const actions=partActions(entry.parts);

  const focus=isolationButton();
  const explanation=make('div',null,'brief-explanation');
  const source=make('div',null,'brief-source technical-only');
  source.append(make('small','KAYNAK VE DOĞRULAMA'),paragraph(`${record.source} · ${record.revision}`),paragraph('Gerçek CAD, montaj açıklıkları ve test sonuçları bekleniyor.'));
  explanation.append(paragraph(part(entry.parts[0]).desc),diagram(entry.flow),source,focus);

  if(entry.id==='braking'){
    const flow=make('button','Fren akışını göster');
    flow.id='brake-flow';
    flow.setAttribute('aria-pressed','false');
    flow.onclick=()=>flow.setAttribute('aria-pressed',String(vehicleApi?.toggleBrakeFlow()||false));
    actions.append(flow);
    explanation.append(paragraph('Ön devre mavi, arka devre bakır renkle gösterilir. Yerleşim ve akış temsilidir. Montaj, hareket açıklığı ve donanım seçimi mühendislik doğrulaması gerektirir.'));
  }
  target.replaceChildren(title,paragraph(entry.summary,'system-lead'),actions,
    disclosure(route==='electrical'?'Teknik detaylar':'Çalışma prensibi ve kaynaklar',explanation));
  if(entry.id==='battery'){
    const calc=make('div',null,'calculation-strip');
    const b=parameters.battery;
    calc.append(make('span','HEDEF PARAMETRELERDEN HESAP','eyebrow'),make('strong',`${format(b.nominalV)} V × ${format(b.capacityAh)} Ah = ${format(b.nominalWh)} Wh`),paragraph(`Nominal enerji hesabıdır; kullanılabilir enerji ölçümü değildir. ${b.series} × ${format(b.cellFullV)} V = ${format(b.fullV)} V tam dolu gerilim varsayımı. Hücre/BMS doğrulaması bekleniyor.`));
    target.append(disclosure('Hesaplamalar',calc));
  }
  if(route==='electrical'){
    const flow=make('button','Elektrik akışını göster');
    flow.id='elec-flow';
    flow.setAttribute('aria-pressed','false');
    flow.onclick=()=>flow.setAttribute('aria-pressed',String(vehicleApi?.toggleElecFlow?.()||false));
    actions.append(flow);
    const yer=document.getElementById('electrical-flow');
    if(yer&&!yer.querySelector('.elec-schematic'))yer.append(electricalSchematic());
  }
}
function applySceneFocus() {
  const api=vehicleApi;
  if(!api){
    if(document.body.dataset.webgl==='failed'){
      for(const id of ['system-isolate','brake-flow']) if($(id)) $(id).disabled=true;
    }
    return;
  }
  const entry=inspectionSystem();
  if(entry) api.focusSystem(entry.focus,entry.parts);
  else if(state.route==='vehicle')api.resetVehicleView();
  else api.clearFocus(state.route==='overview');
}
function mediaFrame(items, className=''){
  const frame=make('div',null,`engineering-media ${className}`);
  if(!items.length){
    frame.classList.add('media-empty');
    frame.append(paragraph('İçerik eklenecek'));
  }
  for(const item of items){
    const figure=make('figure');
    const media=make(item.type==='video'?'video':'img');
    media.src=item.src;
    if(item.type==='video'){
      media.controls=true;
      media.preload='metadata';
      media.setAttribute('aria-label',item.alt);
      if(item.captions){
        const track=make('track');
        track.kind='captions';track.src=item.captions;track.srclang='tr';track.label='Türkçe';
        media.append(track);
      }
    }else{
      media.alt=item.alt;media.loading='lazy';
    }
    figure.append(media);
    if(item.caption) figure.append(make('figcaption',item.caption));
    frame.append(figure);
  }
  return frame;
}
function renderSoftware(entry){
  const title=make('header',null,'software-heading');
  const heading=make('h2',entry.label);heading.id='software-title';
  title.append(make('p','Yazılım','eyebrow'),heading,paragraph(entry.description));
  const notes=make('section',null,'engineering-notes');
  const list=make('dl');
  for(const [key,label] of [['purpose','Amaç'],['method','Yöntem'],['result','Sonuç'],['next','Sıradaki adım']]){
    const row=make('div');
    row.append(make('dt',label),make('dd',entry.notes[key]));
    list.append(row);
  }
  notes.append(make('h3','Mühendislik notları'),list);
  if(entry.id==='simulation') notes.append(link('2B simülasyon ve 3B pist','#/experience/track','text-link'));
  const parts=[title,mediaFrame(entry.media,'software-media'),notes];
  if(entry.status?.length){
    const board=make('section',null,'software-status');board.setAttribute('aria-labelledby','software-status-title');
    const head=make('h3','Yol haritası');head.id='software-status-title';
    const labels={ok:'Tamamlandı',doing:'Üzerinde çalışılıyor',next:'Sıradaki'};
    const cols=make('div',null,'software-status-grid');
    for(const key of ['ok','doing','next']){
      const items=entry.status.filter(item=>item.s===key);
      const col=make('div',null,`status-col status-${key}`);
      const ul=make('ul');
      for(const item of items)ul.append(make('li',item.t));
      col.append(make('h4',`${labels[key]} · ${items.length}`),ul);cols.append(col);
    }
    board.append(head,cols);parts.splice(2,0,board);
  }
  $('software-showcase').replaceChildren(...parts);
}
const settings=$('viewer-settings');
document.addEventListener('click',event=>{
  if(settings.open&&!settings.contains(event.target))settings.open=false;
});
settings.addEventListener('keydown',event=>{
  if(event.key==='Escape'&&settings.open){
    event.preventDefault();
    event.stopPropagation();
    settings.open=false;
    settings.querySelector('summary').focus();
  }
});
function syncViewerControls({closeSettings=true}={}){
  const scoped=!!inspectionSystem();
  const transmission=state.route==='mechanical'&&state.sub==='transmission';
  const central=transmission&&state.drivetrain==='central';
  $('engage').hidden=!central;
  const suspension=state.route==='mechanical'&&state.sub==='suspension';
  $('play').hidden=scoped&&!transmission&&!suspension;   // süspansiyon sekmesinde yaylanma + direksiyon animasyonu
  $('part-open').hidden=scoped;
  viewer.querySelectorAll('[data-general-view]').forEach(button=>{button.hidden=scoped;});
  viewer.querySelectorAll('[data-transmission-view]').forEach(button=>{button.hidden=scoped&&!central;});
  if(closeSettings)settings.open=false;
}
function navigate({focusHeading=false}={}) {
  document.dispatchEvent(new Event('vaccino:inspector-close'));
  if(document.body.classList.contains('presentation-active'))document.dispatchEvent(new Event('vaccino:presentation-exit'));
  const raw=location.hash.replace(/^#\/?/,'').split('/');
  const alias={competitions:['team','goals'],sensors:['autonomy','sensors'],files:['team','files'],'vehicle-section':['vehicle']};
  const path=alias[raw[0]]||raw;
  state.route=(path[0]==='driver'||routes.some(r=>r.id===path[0]))?path[0]:'overview';
  const entries=state.route==='autonomy'?software:systems[state.route];
  const legacySoftware={perception:'vision',sensors:'vision',interfaces:'vision'};
  const requested=state.route==='autonomy'?(legacySoftware[path[1]]??path[1]):path[1];
  state.sub=entries?(entries.some(s=>s.id===requested)?requested:entries[0].id):state.route==='team'&&path[1]==='files'?'files':state.route==='team'?'goals':'';
  if(state.route==='experience')state.sub=['showroom','workshop','track'].includes(path[1])?path[1]:'showroom';
  if(state.route!=='mechanical'||state.sub!=='transmission')state.drivetrain='central';
  document.body.dataset.route=state.route;document.body.dataset.sub=state.sub;
  document.querySelectorAll('[data-screen]').forEach(screen=>{screen.hidden=screen.dataset.screen!==state.route;});
  const menuRoute=['vehicle','driver'].includes(state.route)||(state.route==='experience'&&state.sub==='showroom')?'garage':['mechanical','electrical','autonomy','experience'].includes(state.route)?'engineering':state.route;
  document.querySelectorAll('.primary-nav a').forEach(a=>{if(a.dataset.route===menuRoute)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
  document.querySelectorAll('.subnav a').forEach(a=>{if(a.closest('[data-screen]')?.dataset.screen===state.route&&a.dataset.sub===state.sub)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
  const slot=document.querySelector(`[data-slot="${state.route}"]`);
  if(slot){slot.insertBefore(viewer,state.route==='overview'?$('v-hero-restore'):null);viewer.hidden=false;viewer.dataset.context=state.route;}
  else viewer.hidden=true;
  if(entries){
    const entry=entries.find(item=>item.id===state.sub);
    const variant=activeDrivetrain();
    if(state.route==='autonomy')renderSoftware(entry);
    else if(variant)drivetrainBrief(variant);
    else systemBrief(state.route,entry);
  }
  $('team-goals').hidden=state.sub==='files';$('files').hidden=state.sub!=='files';
  const softwareRoute=state.route==='autonomy';
  $('software-resources').open=softwareRoute&&['sensors','interfaces'].includes(path[1]);
  document.querySelector('.interface-disclosure').open=softwareRoute&&path[1]==='interfaces';
  vehicleApi?.applyDrivetrain({immediate:true});
  syncViewerControls();syncDrivetrainPanel();
  updateHeading();applySceneFocus();closeMenu();
  window.scrollTo({top:0,behavior:'instant'});
  if(focusHeading){
    const tab=document.querySelector('[data-screen]:not([hidden]) .subnav a[aria-current]');
    const heading=$(state.route==='driver'?'driver-title':'screen-title');
    (state.route==='overview'?$('menu-toggle'):tab??heading).focus({preventScroll:true});
  }
  document.dispatchEvent(new CustomEvent('vaccino:route',{detail:{route:state.route,sub:state.sub}}));
  document.dispatchEvent(new Event('vaccino:resize'));
}
function decisions() {
  const filter=$('decision-filter').value;
  const rows=record.decisions.filter(d=>filter==='Tümü'?d.team!=='Tarihçe':d.team===filter);
  $('decision-list').replaceChildren(...rows.map((d,i)=>{
    const row=make('details',null,'decision-row');if(i===0)row.open=true;
    const summary=make('summary');summary.append(make('span',String(i+1).padStart(2,'0'),'row-number'),make('span',d.title,'row-title'),make('span',d.team,'row-team'),make('span',d.status,'badge'),make('span','+','expand-symbol'));
    const body=make('div',null,'decision-body');body.append(modeText(d.simple,d.reason),make('h4','Sıradaki doğrulama'),modeText(d.nextSimple||d.next,d.next),make('small',`${d.date} · ${d.source}`,'technical-only'));
    row.append(summary,body);return row;
  }));
}
function table(id,sheet,rows) {
  const keys=Object.keys(sheet.rows[3]);const head=make('thead'), tr=make('tr');
  keys.forEach(k=>{const th=make('th',sheet.rows[3][k]);th.scope='col';tr.append(th);});head.append(tr);
  const body=make('tbody');rows.forEach(row=>{const tr=make('tr');keys.forEach(k=>{const td=make('td');if(k==='L'&&row[k]?.startsWith('https://')){const a=link('Üretici referansı ↗',row[k]);a.target='_blank';a.rel='noopener noreferrer';td.append(a);}else td.textContent=row[k]||'—';tr.append(td);});body.append(tr);});$(id).replaceChildren(head,body);
}
function sensors() {
  const sheet=record.inventory[0], query=$('sensor-search').value.toLocaleLowerCase('tr'), stage=$('sensor-filter').value;
  const rows=sheet.rows.slice(4).filter(r=>(stage==='Tümü'||r.B===stage)&&Object.values(r).join(' ').toLocaleLowerCase('tr').includes(query));
  table('sensor-table',sheet,rows);$('sensor-count').textContent=`${rows.length} / ${sheet.rows.length-4} kalem`;
  $('sensor-summary').replaceChildren(...rows.map(row=>{
    const item=make('details'), summary=make('summary');summary.append(make('span',row.A,'row-number'),make('b',row.C),make('span',row.J,'badge'));
    const body=make('div');body.append(paragraph(row.D),paragraph(row.I),make('small',`${row.B} · ${row.K}`));item.append(summary,body);return item;
  }));
  if(!rows.length)$('sensor-summary').append(paragraph('Bu aramayla eşleşen sensör bulunamadı.','empty-state'));
}
function tests() {
  $('test-total').textContent=String(record.tests.length).padStart(2,'0');
  $('test-list').replaceChildren(...record.tests.map((test,i)=>{
    const node=make('details',null,'test-step');const summary=make('summary');
    const title=make('span',null,'test-step-title');title.append(make('small',test.team.toLocaleUpperCase('tr')),make('b',test.title));
    summary.append(make('span',String(i+1).padStart(2,'0'),'step-index'),title,make('span',test.status,'badge'),make('span','+','expand-symbol'));
    const content=make('div',null,'test-method');content.append(paragraph(test.method),make('span',test.result,'result-pending'));node.append(summary,content);return node;
  }));
}
function filesAndTeam() {
  $('file-list').replaceChildren(...record.presentation.files.map(file=>{
    const a=link('',file.path);a.download='';const name=make('span');name.append(make('b',file.name),make('small',file.note));a.append(make('span',file.type,'file-type'),name,make('span','↗','file-arrow'));return a;
  }));
  // Takım fotoğrafları: dosyalar assets/team/ altına, kayıtlar project.json › presentation.competitionMedia listesine eklenir.
  // Liste boşken bölüm hiç gösterilmez (boş çerçeve veya "içerik eklenecek" yazısı yok).
  const teamPhotos=record.presentation.competitionMedia??[];
  $('competition-gallery').hidden=!teamPhotos.length;
  if(teamPhotos.length)$('competition-media').replaceChildren(mediaFrame(teamPhotos,'gallery-media'));
  const rules='https://www.shellecomarathon.com/about/global-rules.html';
  const goals=$('team-goals');
  if(goals&&!goals.querySelector('.season'))goals.prepend(seasonCards());   // Wrapped tarzı sezon kartları; ayrıntılı kayıt altta kalır
  // "Biz kimiz" ve tasarım yolculuğu: tek kaynak ana sayfadaki bölüm; Takım sayfasına kopyası konur.
  const story=document.querySelector('.v-story-body');
  if(goals&&story&&!goals.querySelector('.team-story')){
    const copy=story.cloneNode(true);
    copy.className='team-story';
    copy.querySelectorAll('[id]').forEach(node=>node.removeAttribute('id'));
    const sub=copy.querySelector('.v-timeline-title');
    if(sub){const h3=make('h3',sub.textContent,sub.className);sub.replaceWith(h3);}
    copy.prepend(make('h2','Biz kimiz','team-story-title'));
    goals.prepend(copy);
  }
  const competitions=[
    ['TEKNOFEST','Robotaksi','Özgün Araç Yarışması','Özgün araçlarda otonom sürüşü sınamak.','Vaccino V12 üzerinde algılama, karar ve araç kontrolünü birleştirmek.','ZED 2i ve Hesai JT128, Jetson AGX Orin, motorlu fren ve step motorlu direksiyon.','https://www.teknofest.org/tr/yarismalar/robotaksi-binek-otonom-arac-yarismasi/'],
    ['Shell Eco-marathon','Autonomous Driving Competition','','Kapalı parkurda otonom sürüş görevlerini tamamlamak.','Parkur takibi ve araç kontrolünü demo ortamından araç testine taşımak.','Algılama, şerit takibi ve kontrol.',rules],
    ['Shell Eco-marathon','Mileage Challenge','','Pist üzerinde enerji verimliliğini karşılaştırmak.','Aktarma ve enerji tüketimi varsayımlarını ölçümle sınamak.','Diferansiyelli 48 V motor, SEM-G4 sürücü, 15s3p LFP batarya ve enerji modeli.',rules]
  ];
  const organizerLogos={'TEKNOFEST':'teknofest-logo.png','Shell Eco-marathon':'shell-logo.png'};
  $('competition-record').replaceChildren(...competitions.map(([organizer,title,category,purpose,goal,systems,url])=>{
    const detail=make('details'), summary=make('summary');
    const heading=make('div');
    heading.append(make('h2',title));
    if(category) heading.append(make('p',category));
    const identity=make('span',null,'competition-brand');
    identity.textContent=organizer;
    const logo=make('img');
    logo.alt=organizer;
    logo.addEventListener('load',()=>identity.replaceChildren(logo),{once:true});
    logo.src=`assets/branding/${organizerLogos[organizer]}`;
    summary.append(identity,heading);
    const body=make('div',null,'competition-detail');
    const facts=make('dl');
    for(const [label,value] of [['Amaç',purpose],['Vaccino’nun hedefi',goal],['Temel sistemler',systems],['Hazırlık durumu','Tasarım ve demo çalışmaları mevcut. Başvuru, kabul ve teknik uygunluk doğrulanmayı bekliyor.']]){
      facts.append(make('dt',label),make('dd',value));
    }
    body.append(facts,link('Resmî yarışma gereksinimleri',url,'text-link'));
    detail.append(summary,body);
    return detail;
  }));
}
document.addEventListener('vaccino:part',event=>{
  document.querySelectorAll('[data-inspect]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.inspect===event.detail)));
});
$('decision-filter').onchange=decisions;$('sensor-search').oninput=sensors;$('sensor-filter').onchange=sensors;
renderTabs();decisions();sensors();tests();filesAndTeam();
table('interface-table',record.inventory[1],record.inventory[1].rows.slice(4));$('interface-count').textContent=`${record.inventory[1].rows.length-4} arayüz`;
const interfaceSummary=make('div',null,'sensor-list simple-only');interfaceSummary.id='interface-summary';
for(const row of record.inventory[1].rows.slice(4)){
  const item=make('details'),summary=make('summary');summary.append(make('span',row.A,'row-number'),make('b',record.presentation.interfaceSummaries[row.A]||row.B));
  const body=make('div');body.append(paragraph(row.C),paragraph(row.F));item.append(summary,body);interfaceSummary.append(item);
}
const interfaceSection=document.querySelector('.interface-disclosure');interfaceSection.insertBefore(interfaceSummary,interfaceSection.querySelector('p'));

navigate();
window.addEventListener('hashchange',()=>navigate({focusHeading:true}));
document.body.dataset.data='ready';
const logo=loadBrandLogo();
const finishSeasonSetup=initializeSeason(logo);
// 3B araç görüntüleyicisi (WebGL + 3,7 MB CAD GLB) yalnız onu kullanan bir sayfada yüklenir.
// Ana sayfanın ilk ekranı V12 render'ıdır; ziyaretçi 3B sayfaya ya da sunuma geçtiğinde görüntüleyici bir kez başlatılır.
const viewerRoutes=new Set(['vehicle','mechanical','electrical','experience']);
let vehicleLoading=null;
function reportViewerFailure(error){
  console.error(error);
  if(document.querySelector('[data-viewer-error]'))return;
  const message=paragraph('3B görüntüleyici açılamadı. Sayfayı yenileyin.','noscript');
  message.setAttribute('role','alert');message.dataset.viewerError='';
  document.querySelector('.app-shell').before(message);
}
function loadVehicle(){
  vehicleLoading??=(async()=>{
    const vehicle=await import('./vehicle.js');
    if(!Object.hasOwn(vehicle,'vehicleApi')||
      (document.body.dataset.webgl==='ready'&&
        (typeof vehicle.vehicleApi?.applyDrivetrain!=='function'||typeof vehicle.vehicleApi?.drivetrainTransitioning!=='function'))){
      throw new Error(`Vaccino 3B görüntüleyici sürümü uyuşmuyor: ${import.meta.url}`);
    }
    ({inspect:inspectPart,vehicleApi}=vehicle);
    vehicleApi?.applyDrivetrain({immediate:true});
    syncViewerControls({closeSettings:false});
    syncDrivetrainPanel();
    applySceneFocus();
    const {initializePresentation}=await import('./presentation.js');initializePresentation();
    const brandLogo=await logo;
    if(brandLogo)document.querySelector('.presentation-brand')?.prepend(brandLogo.cloneNode());
    // Görüntüleyiciden önce kurulan dinleyiciler (deneyim ortamı, parça listesi) güncel rotayı yeniden alsın.
    document.dispatchEvent(new CustomEvent('vaccino:route',{detail:{route:state.route,sub:state.sub}}));
    document.dispatchEvent(new Event('vaccino:resize'));
  })();
  return vehicleLoading;
}
// Sunum 3B sahneyi kullanır: görüntüleyici henüz yoksa önce yüklenir, sonra sunum açılır.
// initializePresentation bu düğmeye kendi işleyicisini bağlar; bu işleyici yalnız ilk tıklama içindir.
$('presentation-enter').onclick=()=>loadVehicle().then(()=>window.vaccinoPresentation?.start()).catch(reportViewerFailure);
if(viewerRoutes.has(state.route))await loadVehicle();
document.addEventListener('vaccino:route',event=>{
  if(viewerRoutes.has(event.detail.route)&&!vehicleLoading)loadVehicle().catch(reportViewerFailure);
});
const {initializeExperienceUI}=await import('./experience-ui.js');initializeExperienceUI();
await finishSeasonSetup();
document.body.dataset.app='ready';
document.body.dataset.readyMs=String(performance.now());
