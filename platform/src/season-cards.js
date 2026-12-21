// Yarışmalar: "Vaccino 2027 sezon paketi". Holografik paket kaydırılarak (ya da butonla) açılır; geri sayımlı kart destesi:
// her yarışma bir kart, son kart Vaccino'nun sezon kartı. Dokun / Enter: kartı çevir. Kaydır / Sonraki: sıradaki kart.
// Hareket azaltma tercihinde geçişler anlıktır.
const KARTLAR = [
  {sira: 3, kurum: 'TEKNOFEST', logo: 'teknofest-logo.png', ad: 'Robotaksi', alt: 'Binek otonom araç yarışması',
   stat: [['Görev', 'Otonom sürüş'], ['Parkur', 'Şehir senaryosu']],
   amac: 'Özgün araçlarda algılama, karar ve araç kontrolünü gerçek parkurda sınamak.',
   hedef: 'Vaccino V12 üzerinde ZED 2i ve Hesai JT128 ile algılama, Jetson AGX Orin ile planlama ve STM32 kartlarıyla gaz, fren, direksiyon kontrolü.',
   sistem: 'Kamera ve LiDAR, otonom bilgisayar, motorlu fren ve step motorlu direksiyon.',
   link: 'https://www.teknofest.org/tr/yarismalar/robotaksi-binek-otonom-arac-yarismasi/'},
  {sira: 2, kurum: 'Shell Eco-marathon', logo: 'shell-logo.png', ad: 'Autonomous Driving', alt: 'Otonom Sürüş Yarışması (ADC)',
   stat: [['Kategori', 'Urban Concept'], ['Enerji', 'Batarya elektrikli']],
   amac: 'Kapalı parkuru otonom olarak, en az enerjiyle tamamlamak; araç yalnız araç içi bilgisayarla yönetilir (Madde 411).',
   hedef: 'Emniyet sürücüsü varken iki el düzeneği, turuncu otonom lambası ve organizatör rölesiyle Bölüm IV koşullarını karşılamak.',
   sistem: 'Algılama, şerit takibi, hız ve fren kontrolü; Nextion ekranda otonom durum.',
   link: 'https://www.shellecomarathon.com/about/global-rules.html'},
  {sira: 1, kurum: 'Shell Eco-marathon', logo: 'shell-logo.png', ad: 'Mileage Challenge', alt: 'Enerji verimliliği yarışması',
   stat: [['Hedef', '≤ 7 Wh/km'], ['Paket', '864 Wh']],
   amac: 'Pistte belirli mesafeyi en az enerjiyle tamamlamak; bütün enerji joulemetreden ölçülür (Madde 56).',
   hedef: 'SEM-G4 sürücüsüyle pulse-and-glide sürüş: simülasyonda 2 km için 7,15 Wh/km. Süzülme kaybını ölçüp ayırıcı kararını vermek.',
   sistem: 'Diferansiyelli 48 V 1 kW motor, SEM-G4 sürücü, 15s3p LFP batarya, düşük sürtünmeli göbekler.',
   link: 'https://www.shellecomarathon.com/about/global-rules.html'},
];
const SEZON = {ad: 'Vaccino V12', alt: 'Sezon kartı', logo: 'vaccino-logo.png', kurum: 'Vaccino', zemin: '#000000', stat: [['Boş kütle', '167,9 kg'], ['Dingil', '2000 mm'], ['Şase', '≈ 25,7 kg'], ['Enerji', '864 Wh']]};

const az = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
function h(tag, cls, text) { const e = document.createElement(tag); if (cls) e.className = cls; if (text !== undefined) e.textContent = text; return e; }

function kartOn(k, i, toplam) {
  const on = h('div', 'sc-face sc-front');
  const sirt = h('div', 'sc-spine'); sirt.append(h('span', 'sc-spine-brand', 'VACCINO 2027'), h('span', 'sc-spine-no', `${i + 1}/${toplam}`));
  const govde = h('div', 'sc-body');
  if (k.logo) {                                   // logo kartın bütün görsel alanını kaplar; yazılar altta koyu geçişin üstünde
    govde.classList.add('has-art'); govde.style.setProperty('--art', k.zemin || '#ffffff');
    const sanat = h('div', 'sc-art'); const img = h('img'); img.alt = k.kurum; img.src = `assets/branding/${k.logo}`; img.decoding = 'async';
    sanat.append(img); govde.append(sanat);
  } else govde.append(h('span', 'sc-mark', 'V'));
  govde.append(h('h3', 'sc-title', k.ad), h('p', 'sc-sub', k.alt));
  const stats = h('dl', 'sc-stats');
  for (const [a, b] of k.stat) { const d = h('div'); d.append(h('dt', null, a), h('dd', null, b)); stats.append(d); }
  govde.append(stats);
  if (k.amac) govde.append(h('p', 'sc-hint', 'Çevirmek için dokun'));
  on.append(govde, sirt);
  return on;
}
function kartArka(k) {
  const arka = h('div', 'sc-face sc-back');
  arka.append(h('h3', 'sc-back-title', k.ad));
  const dl = h('dl', 'sc-facts');
  for (const [a, b] of [['Amaç', k.amac], ['Vaccino’nun hedefi', k.hedef], ['Temel sistemler', k.sistem]]) dl.append(h('dt', null, a), h('dd', null, b));
  const a = h('a', 'sc-link', 'Resmî gereksinimler'); a.href = k.link; a.target = '_blank'; a.rel = 'noopener';
  a.addEventListener('click', e => e.stopPropagation());
  arka.append(dl, a);
  return arka;
}

export function seasonCards() {
  const kok = h('section', 'season'); kok.setAttribute('aria-label', 'Vaccino 2027 yarışma kartları');
  const sahne = h('div', 'season-stage');
  const sayac = h('p', 'season-count'); sayac.setAttribute('aria-live', 'polite');
  const yonerge = h('p', 'season-help', 'Paketi açmak için yana kaydır');
  const kontrol = h('div', 'season-controls');
  const ac = h('button', 'season-btn season-primary', 'Paketi aç');
  const cevir = h('button', 'season-btn', 'Kartı çevir'); const sonraki = h('button', 'season-btn', 'Sonraki kart');
  const bastan = h('button', 'season-btn', 'Baştan izle');
  cevir.hidden = sonraki.hidden = bastan.hidden = true;
  kontrol.append(ac, cevir, sonraki, bastan);

  // paket
  const paket = h('div', 'season-pack'); paket.tabIndex = 0; paket.setAttribute('role', 'button'); paket.setAttribute('aria-label', 'Paketi aç');
  const serit = h('div', 'season-pack-strip');
  const yuz = h('div', 'season-pack-face');
  yuz.append(h('span', 'season-pack-year', '2027'), h('strong', 'season-pack-title', 'Yarışma kartları'), h('span', 'season-pack-team', 'Vaccino · Urban Concept'), h('span', 'season-pack-count', `${KARTLAR.length} yarışma, 1 sezon kartı`));
  paket.append(serit, yuz);

  // deste
  const deste = h('div', 'season-deck'); deste.hidden = true;
  const hepsi = [...KARTLAR, SEZON];
  const kartlar = hepsi.map((k, i) => {
    const kart = h('article', 'season-card' + (k === SEZON ? ' is-final' : ''));
    kart.tabIndex = -1; kart.setAttribute('aria-roledescription', 'kart');
    const ic = h('div', 'sc-inner');
    ic.append(kartOn(k, i, hepsi.length));
    if (k.amac) ic.append(kartArka(k));
    kart.append(ic);
    if (k === SEZON) { const p = h('div', 'sc-sparkles'); for (let s = 0; s < 7; s++) p.append(h('i')); kart.append(p); }
    deste.append(kart);
    return kart;
  });

  let aktif = -1;
  function yerlestir() {
    kartlar.forEach((k, i) => {
      const d = i - aktif;
      k.classList.toggle('is-active', d === 0); k.classList.toggle('is-gone', d < 0);
      k.style.setProperty('--d', Math.max(0, Math.min(d, 3)));
      k.style.zIndex = String(100 - i);
      k.setAttribute('aria-hidden', String(d !== 0));
      if (d !== 0) k.classList.remove('is-flipped');
    });
    const k = hepsi[aktif];
    sayac.textContent = k ? (k.sira ? String(k.sira) : 'Sezon kartı') : '';
    sayac.classList.toggle('is-final', !!k && !k.sira);
    cevir.hidden = !k || !k.amac; sonraki.hidden = aktif >= kartlar.length - 1; bastan.hidden = aktif < kartlar.length - 1;
    yonerge.textContent = !k ? '' : k.amac ? 'Çevirmek için dokun · sonraki için yana kaydır' : 'Vaccino 2027 sezonu';
    kartlar[aktif]?.focus({preventScroll: true});
  }
  function paketiAc() {
    if (!deste.hidden) return;
    paket.classList.add('is-open'); ac.hidden = true;
    const bitir = () => { paket.hidden = true; deste.hidden = false; aktif = 0; yerlestir(); };
    if (az()) bitir(); else setTimeout(bitir, 720);
  }
  const ileri = () => { if (aktif < kartlar.length - 1) { aktif++; yerlestir(); } };
  const geri = () => { if (aktif > 0) { aktif--; yerlestir(); } };
  const cevirKart = () => { const k = kartlar[aktif]; if (k && hepsi[aktif].amac) k.classList.toggle('is-flipped'); };

  ac.onclick = paketiAc; cevir.onclick = cevirKart; sonraki.onclick = ileri;
  bastan.onclick = () => { aktif = -1; deste.hidden = true; paket.hidden = false; paket.classList.remove('is-open'); ac.hidden = false; cevir.hidden = sonraki.hidden = bastan.hidden = true; sayac.textContent = ''; yonerge.textContent = 'Paketi açmak için yana kaydır'; };
  paket.addEventListener('keydown', e => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); paketiAc(); } });
  deste.addEventListener('keydown', e => {
    if (e.key === 'ArrowRight') { e.preventDefault(); ileri(); } else if (e.key === 'ArrowLeft') { e.preventDefault(); geri(); }
    else if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); cevirKart(); }
  });
  // kaydırma / dokunma
  let x0 = null, t0 = 0;
  const bas = e => { x0 = e.clientX; t0 = performance.now(); };
  const birak = (e, hedef) => {
    if (x0 === null) return; const dx = e.clientX - x0; x0 = null;
    if (hedef === 'paket') { if (Math.abs(dx) > 40 || performance.now() - t0 < 250) paketiAc(); return; }
    if (dx < -45) ileri(); else if (dx > 45) geri(); else cevirKart();
  };
  paket.addEventListener('pointerdown', bas); paket.addEventListener('pointerup', e => birak(e, 'paket'));
  deste.addEventListener('pointerdown', bas); deste.addEventListener('pointerup', e => birak(e, 'deste'));

  sahne.append(sayac, paket, deste);
  kok.append(sahne, yonerge, kontrol);
  return kok;
}
