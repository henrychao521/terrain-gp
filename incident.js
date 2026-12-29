/* After a crash with a rider in the leisure mode (W.roam): what happened, why the distance was not enough, what the driver has to do and
   what the law says. For secondary school students, to be used with a teacher. roam.js calls TGPIncident.hit({ kind, kmh, rel, limit, light,
   x, z, brake, auto }) once per crash; game.js hands over what it owns in init(ctx), calls step(dt) in every driving frame after the input is
   read, and reset() at every start. The car is braked, 2 s later the world holds and the panel opens.
   phase: '' driving, 'hit' the 2 s after the crash, 'panel' the world holds, 'wait' closed and still at the scene.
   Every fact below has its source sentence in docs/incident_sources.md: change the two together. */
(function () {
  'use strict';
  const SHOW = 2, WAIT = 20, AWAY = 50; // s until the panel opens; s of standing at the scene that count as waiting for the police; m that count as leaving
  const REACT = 1.5, DECEL = 7, G = 9.8, READ = '2026-12-29'; // reaction time (s) and braking (m/s²) of an average driver and car on a dry road, Queensland Government
  let C = null, phase = '', info = null, t = 0, last = 0, stood = 0, restX = NaN, restZ = NaN, held = false, left = false, el = null, page = 0, note = null, noteT = 0;

  /* ================= the player's own way: a point every 3 m, the last 144 m ================= */
  const N = 48, STEP = 3, ring = new Float32Array(N * 4); let head = 0, count = 0, clock = 0;
  function record(c, dt) {
    clock += dt; const p = ((head + N - 1) % N) * 4, d = count ? Math.hypot(c.x - ring[p], c.z - ring[p + 1]) : STEP;
    if (d > 15) { count = 0; clock = 0; } else if (d < STEP) return; // put somewhere else: the way starts again
    const q = head * 4; ring[q] = c.x; ring[q + 1] = c.z; ring[q + 2] = c.psi; ring[q + 3] = clock; head = (head + 1) % N; if (count < N) count++;
  }
  function before() { // 60 to 80 m back along that way, and 5 s if they fit in; the oldest point if it is shorter
    if (!count) return null; let i = (head + N - 1) % N, d = 0; const now = clock;
    for (let n = 1; n < count; n++) { if (d >= 77 || d >= 60 && now - ring[i * 4 + 3] >= 5) break; const j = (i + N - 1) % N; d += Math.hypot(ring[i * 4] - ring[j * 4], ring[i * 4 + 1] - ring[j * 4 + 1]); i = j; }
    return { x: ring[i * 4], z: ring[i * 4 + 1], psi: ring[i * 4 + 2], d };
  }

  /* ================= numbers ================= */
  const num = (v, d) => { v = v === null || v === undefined ? NaN : Math.abs(Number(v)); return Number.isFinite(v) ? v : d; };
  function stop(kmh) { const v = kmh / 3.6, d1 = x => Math.round(x * 10) / 10, react = d1(v * REACT), brake = d1(v * v / (2 * DECEL)); return { react, brake, total: react + brake }; }
  function speedAt(kmh, d) { const v = kmh / 3.6, b = d - v * REACT; return b <= 0 ? kmh : Math.sqrt(Math.max(0, v * v - 2 * DECEL * b)) * 3.6; } // km/h left d metres after the danger showed

  /* ================= texts ================= */
  const LAW = 'https://law.moj.gov.tw/LawClass/LawSingle.aspx?pcode=', art = (p, n) => LAW + p + '&flno=' + n;
  const SOURCES = [
    ['道路交通管理處罰條例第62條', art('K0040012', '62')], ['中華民國刑法第185條之4', art('C0000001', '185-4')], ['中華民國刑法第284條', art('C0000001', '284')], ['中華民國刑法第276條', art('C0000001', '276')],
    ['道路交通安全規則第93條', art('K0040013', '93')], ['道路交通事故處理辦法第3條、第4條', 'https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=D0080090'], ['少年事件處理法第2條、第3條', 'https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=C0010011'],
    ['內政部消防署：119 報案要領', 'https://www.nfa.gov.tw/cht/index.php?code=list&ids=68'], ['內政部消防署：消防救護車使用指南', 'https://www.nfa.gov.tw/upload/cht/attachment/a8652c48d13ee8131af335a0e1179d28.pdf'],
    ['內政部警政署：110 報案', 'https://www.npa.gov.tw/ch/app/artwebsite/view?module=artwebsite&id=1048&serno=e3ad2889-4dee-41cf-aef8-9b9d26dc6950'],
    ['交通部道安資訊查詢網：30 日死亡人數', 'https://roadsafety.tw/Dashboard/Custom?type=30%E6%97%A5%E6%AD%BB%E4%BA%A1%E4%BA%BA%E6%95%B8'],
    ['臺北市政府交通局：臺北市114年交通事故分析報告', 'https://www-ws.gov.taipei/Download.ashx?u=LzAwMS9VcGxvYWQvNjExL3JlbGZpbGUvMjgxOTQvOTY2NjYyNy85MTEwZTBhZi03ZDliLTRjZDYtYTY0My1lNDExOGRlZTJlNTcucGRm&n=6Ie65YyX5biCMTE05bm05Lqk6YCa5LqL5pWF5YiG5p6Q5aCx5ZGKVjQucGRm'],
    ['世界衛生組織：Road traffic injuries', 'https://www.who.int/news-room/fact-sheets/detail/road-traffic-injuries'],
    ['澳洲昆士蘭州政府：Stopping distances', 'https://www.qld.gov.au/transport/safety/road-safety/driving-safely/stopping-distances'],
  ];
  const src = s => `<small class="inc-src">${s}</small>`, li = (b, s, c) => `<li><b>${b}</b>${s}${c ? src(c) : ''}</li>`;
  const LIGHT = ['紅燈', '黃燈', '綠燈'];
  const PAGES = [
    ['發生了什麼', () => {
      const i = info, over = i.limit && i.kmh > i.limit, row = (a, b, s) => `<div><dt>${a}</dt><dd>${b}${s ? `<small>${s}</small>` : ''}</dd></div>`;
      return `<dl class="inc-facts">${row('撞擊時的車速', `${i.kmh} km/h`, i.kmh < 3 ? '幾乎停著' : '')}${i.limit ? row('這條路的速限', `${i.limit} km/h`, over ? `超過 ${i.kmh - i.limit} km/h` : '沒有超過') : ''}${i.rel === null ? '' : row('與機車的相對速度', `${i.rel} km/h`)}${i.light === null ? '' : row('你這個方向的號誌', LIGHT[i.light])}${row('撞擊前的煞車', i.brake ? '有踩' : '沒有踩')}${row('駕駛方式', i.auto ? '自動巡航' : '手動駕駛')}</dl>
      <p class="inc-note">遊戲的物理是簡化的：撞擊、倒地和車子的反應都不是真實事故的重建，速限也是遊戲的設定。這些數字用來討論，不能推算真實事故的傷勢或責任。</p>`; }],
    ['為什麼來不及', () => {
      const v = info.kmh, L = info.limit, D30 = stop(30), rows = []; const add = (k, name) => { const r = rows.find(o => o.v === k); if (r) r.n += '、' + name; else rows.push({ v: k, n: name }); };
      if (v >= 3) add(v, '你的車速'); if (L) add(L, '速限'); add(30, '對照'); const max = Math.max(...rows.map(r => stop(r.v).total));
      const bars = rows.map(r => { const s = stop(r.v), w = x => (x / max * 100).toFixed(2); return `<li><div><span><b>${r.v} km/h</b>　${r.n}</span><b>${s.total.toFixed(1)} 公尺</b></div><svg viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><rect class="r" width="${w(s.react)}" height="10"/><rect class="k" x="${w(s.react)}" width="${w(s.brake)}" height="10"/></svg><small>反應 ${s.react.toFixed(1)} ＋ 煞車 ${s.brake.toFixed(1)} 公尺</small></li>`; }).join('');
      const rest = speedAt(v, D30.total), far = D30.total.toFixed(1);
      const say = v < 3 ? '撞擊時你的車幾乎停著，所以這裡只比較速限和 30 km/h。' : v > 30 ? `同樣的狀況，30 km/h 的車在 ${far} 公尺處停住；${v} km/h 的車到了 ${far} 公尺處，${rest === v ? '駕駛還在反應，沒有開始減速' : `車速還有 ${Math.round(rest)} km/h`}。${v} km/h 的動能是 30 km/h 的 ${(v * v / 900).toFixed(1)} 倍（動能與車速的平方成正比）。` : `這個車速從看到危險到停住，要 ${stop(v).total.toFixed(1)} 公尺。騎士出現在這段距離之內，踩了煞車也停不住。`;
      return `<p class="inc-key"><i class="r"></i>反應距離：看到危險到踩下煞車<br><i class="k"></i>煞車距離：踩下煞車到停住</p><ul class="inc-bars">${bars}</ul><p>${say}</p>
      <p class="inc-note">反應距離＝車速 × ${REACT} 秒；煞車距離＝車速² ÷（2 × ${DECEL} m/s²），車速以 m/s 計算。${REACT} 秒與 ${DECEL} m/s² 是澳洲昆士蘭州政府對一般駕駛、車況良好的車在乾燥路面的假設；換算成摩擦係數約 ${(DECEL / G).toFixed(1)}。路面潮濕時距離更長。遊戲裡的車另有煞車與抓地力的設定，和這個算式不同。</p>`; }],
    ['對騎士可能的後果', () => `<ul class="inc-list">
      ${li('臺灣', '115 年 1 到 10 月，道路事故 30 日內死亡 2,269 人，其中機車騎士 1,380 人，約 61%。', '交通部道安資訊查詢網')}
      ${li('臺北市', '114 年交通事故受傷 30,201 人，其中機車 22,799 人，占 75.5%。', '臺北市政府交通局')}
      ${li('車速', '道路的平均車速每增加 1%，致死車禍的風險增加 4%，嚴重車禍的風險增加 3%。', '世界衛生組織')}
      ${li('安全帽', '正確配戴時，車禍死亡的風險可降到六分之一以下，腦部受傷的風險最多降低 74%。', '世界衛生組織')}
      ${li('行人', '被車頭撞上時，65 km/h 的死亡風險是 50 km/h 的 4.5 倍。這是行人的數字，不是機車騎士的。', '世界衛生組織')}</ul>
      <p class="inc-note">這裡沒有寫這位騎士的傷勢：遊戲算不出來，我們也沒有找到可以引用的「撞擊車速與機車騎士傷勢」數字。</p>`],
    ['現在該做什麼', () => { const L = info.limit, d = L > 60 ? 80 : L > 50 ? 50 : 30, r = L > 60 ? '速限超過 60 km/h 的路段' : L > 50 ? '速限超過 50、不超過 60 km/h 的路段' : '速限 50 km/h 以下的路段';
      return `<ol class="inc-list">
      ${li('停車', '留在現場，不離開。', '處罰條例第62條')}
      ${li('警告後方來車', `在事故地點後方 ${d} 公尺處放車輛故障標誌或其他明顯的警告設施（${r}）。`, '事故處理辦法第3條、第4條')}
      ${li('救護傷者，打 119', '有人受傷，應迅速救護，並儘快通知消防機關。用手機報案時先說地點；值勤人員在電話中指導急救時，照著做。', '事故處理辦法第3條；消防署')}
      ${li('保持現場', '不任意移動車輛和現場痕跡。有人受傷時，要當事人都同意，並先標繪位置，才能把車移開。', '事故處理辦法第3條')}
      ${li('通知警察，打 110', '留在原地等候，配合必要的調查。', '事故處理辦法第3條；警政署')}</ol>
      <p class="inc-note">按「繼續」後，在原地停 ${WAIT} 秒，代表你留下來等候警察。真實的處理時間長得多。</p>`; }],
    ['法律責任', () => `<ul class="inc-list">
      ${li('沒有依規定處置', '肇事致人受傷或死亡，應立即救護、依規定處置並通知警察，不得任意移動肇事車輛和現場痕跡；違反者罰 3,000 到 9,000 元。', '道路交通管理處罰條例第62條第3項')}
      ${li('肇事逃逸：駕照', '致人受傷而逃逸，吊銷駕駛執照；致人重傷或死亡而逃逸，吊銷後不得再考領。', '道路交通管理處罰條例第62條第4項')}
      ${li('肇事逃逸：刑罰', '致人傷害而逃逸，處六月以上五年以下有期徒刑；致人於死或重傷而逃逸，處一年以上七年以下有期徒刑。對事故沒有過失的人，減輕或免除其刑。', '刑法第185條之4')}
      ${li('過失傷害', '處一年以下有期徒刑、拘役或十萬元以下罰金；致重傷，處三年以下有期徒刑、拘役或三十萬元以下罰金。', '刑法第284條')}
      ${li('過失致人於死', '處五年以下有期徒刑、拘役或五十萬元以下罰金。', '刑法第276條')}
      ${li('速限', '依標誌或標線。沒有標誌、標線時，時速不得超過 50 公里；在設有快慢車道分隔線的慢車道，不得超過 40 公里；沒有劃設車道線、行車分向線或分向限制線的道路，不得超過 30 公里。', '道路交通安全規則第93條第1項第1款')}
      ${li('12 歲以上、未滿 18 歲', '觸犯刑罰法律的行為，由少年法院依《少年事件處理法》處理。', '少年事件處理法第2條、第3條')}</ul>
      <p class="inc-note">這裡是條文的摘要，不是對個案的判斷。完整條文見「資料來源」。</p>`],
    ['討論', () => `<ol class="inc-list q">
      <li>${info.kmh > 30 ? `如果當時的車速是 30 km/h，不是 ${info.kmh} km/h，哪些事情會不一樣？用第 2 頁的距離說明。` : '車速不快，還是發生了碰撞。除了車速，還有哪些原因會讓駕駛來不及反應？'}</li>
      <li>自動巡航開著的時候，誰應該負責看路？為什麼？</li>
      <li>駕駛人、騎士和道路的設計，各可以改變什麼，讓這樣的事故少發生？</li></ol>`],
    ['資料來源', () => `<ul class="inc-links">${SOURCES.map(([n, u]) => `<li><a href="${u.replace(/&/g, '&amp;')}" target="_blank" rel="noopener noreferrer">${n}</a></li>`).join('')}</ul><p class="inc-note">讀取日期：${READ}。法規會修正，上課前請再查全國法規資料庫。摩擦係數與動能的倍數由本遊戲換算；61% 由網站的人數算出。</p>`],
  ];
  const TABS = ['發生了什麼', '為什麼來不及', '騎士的後果', '該做什麼', '法律責任', '討論', '資料來源'];

  /* ================= the panel ================= */
  const CSS = `
#incident{position:fixed;inset:0;z-index:12;background:rgba(5,7,10,.62);display:grid;place-items:center;padding:calc(var(--st) + 12px) max(12px,var(--sr)) calc(var(--sb) + 12px) max(12px,var(--sl));animation:inc-in .25s ease-out}
@keyframes inc-in{from{opacity:0}}
#incident .card{box-sizing:border-box;width:min(760px,100%);height:min(660px,100%);min-height:0;background:var(--panel-solid);border:1px solid var(--line);border-radius:10px;display:flex;flex-direction:column;overflow:hidden}
#incident header{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;padding:10px 10px 8px 16px;border-bottom:1px solid var(--line)}
#incident h2{flex:1;margin:0;font-size:19px;line-height:1.3;outline:none}
#incident .ibtn{flex:none;background:none}
#incident svg{fill:none}#incident .ibtn svg{width:22px;height:22px;stroke:currentColor;stroke-width:2;stroke-linecap:round}
#incident .tabs{flex:1 0 100%;order:3;display:grid;grid-template-columns:repeat(7,1fr);gap:4px;margin-right:6px}
#incident .tabs button{min-width:0;min-height:44px;padding:2px;background:var(--bg);border:1px solid var(--line);border-radius:8px;color:var(--muted);font-size:12px;line-height:1.3;cursor:pointer;touch-action:manipulation}
#incident .tabs b{display:block;font:600 14px var(--f-data)}#incident .tabs button.sel{border-color:var(--accent);background:rgba(87,196,255,.14);color:var(--accent)}
#incident .body{flex:1;min-height:0;overflow-y:auto;overflow-x:hidden;-webkit-overflow-scrolling:touch;touch-action:pan-y;overscroll-behavior:contain;padding:14px 16px;-webkit-user-select:text;user-select:text;font-size:15px;line-height:1.65;outline-offset:-3px}
#incident h3{margin:0 0 10px;font-size:18px;line-height:1.4}#incident p{margin:12px 0 0}#incident .inc-note{font-size:13px;color:var(--muted)}
#incident footer{display:grid;grid-template-columns:1fr 1fr;gap:8px;padding:10px 16px;border-top:1px solid var(--line)}
#incident footer .btn{font-size:15px;padding:8px 6px}#incident .btn.next{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}
#incident footer .btn:disabled{background:var(--raise);border-color:var(--line);color:var(--fg)}
.inc-facts{margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 24px}.inc-facts>div{display:flex;justify-content:space-between;gap:10px;padding:8px 0;border-bottom:1px solid var(--line-soft)}
.inc-facts dt{color:var(--muted);font-size:14px}.inc-facts dd{margin:0;text-align:right;font-weight:700;font-size:17px;line-height:1.4;font-variant-numeric:tabular-nums}.inc-facts small{display:block;font-weight:400;font-size:13px;color:var(--muted)}
#incident .inc-key{margin:0 0 10px;font-size:13px;color:#dfe6ee}.inc-key i{display:inline-block;width:14px;height:10px;margin-right:7px}.inc-key .r{background:var(--yellow)}.inc-key .k{background:var(--accent)}
.inc-bars{list-style:none;margin:0;padding:0;display:grid;gap:12px}.inc-bars div{display:flex;justify-content:space-between;gap:10px;font-variant-numeric:tabular-nums}.inc-bars svg{display:block;width:100%;height:16px;margin:2px 0;background:var(--bg)}.inc-bars .r{fill:var(--yellow)}.inc-bars .k{fill:var(--accent)}.inc-bars small{font-size:13px;color:var(--muted)}
.inc-list{margin:0;padding:0 0 0 22px;display:grid;gap:12px}ul.inc-list{list-style:none;padding:0}.inc-list b{display:block}.inc-list li::marker{color:var(--accent);font-weight:700}.inc-list.q{gap:18px;font-size:16px}
.inc-src{display:block;font-size:12px;color:var(--muted)}
.inc-links{list-style:none;margin:0;padding:0}.inc-links a{display:flex;align-items:center;min-height:44px;color:var(--accent);line-height:1.4;border-bottom:1px solid var(--line-soft)}
#incNote{position:fixed;z-index:9;box-sizing:border-box;left:50%;transform:translateX(-50%);top:calc(var(--st) + 62px);width:min(460px,calc(100% - 24px));padding:12px 14px;background:var(--panel-solid);border:1px solid var(--line);border-radius:10px;font-size:14px;line-height:1.6;display:flex;gap:12px;align-items:center}
#incNote b{display:block;font-size:16px}#incNote .btn{flex:none}
@media (max-width:640px){#incident .tabs span{display:none}.inc-facts{grid-template-columns:1fr}}
@media (min-width:641px){#incident footer{grid-template-columns:auto auto 1fr auto auto}#incident footer .btn{padding:8px 16px}#incident [data-a="retry"]{grid-column:4}}
@media (max-height:480px){#incident{padding-top:calc(var(--st) + 6px);padding-bottom:calc(var(--sb) + 6px)}#incident header{flex-wrap:nowrap;padding:5px 6px 5px 14px}#incident h2{flex:none;font-size:16px}#incident .tabs{flex:1;order:0;margin:0}#incident .tabs span{display:none}#incident .body{padding:10px 14px}#incident footer{padding:5px 14px}}
@media (max-height:480px) and (max-width:950px){#incNote{left:calc(var(--sl) + 348px);right:calc(var(--sr) + 124px);transform:none;width:auto;top:calc(var(--st) + 46px);padding:8px 10px;gap:8px;font-size:13px;line-height:1.5}} /* between the radio and the map */
@media (prefers-reduced-motion:reduce){#incident{animation:none}}`;
  const $ = s => el.querySelector(s);
  function build() {
    const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
    el = document.createElement('div'); el.id = 'incident'; el.hidden = true;
    el.innerHTML = `<div class="card" role="dialog" aria-modal="true" aria-labelledby="incTitle"><header><h2 id="incTitle" tabindex="-1">你的車和機車相撞</h2>
      <div class="tabs" role="tablist" aria-label="說明的頁次">${TABS.map((n, i) => `<button type="button" role="tab" id="incTab${i}" aria-controls="incBody" aria-label="${i + 1} ${PAGES[i][0]}"><b>${i + 1}</b><span>${n}</span></button>`).join('')}</div>
      <button class="ibtn" type="button" data-a="close" aria-label="關閉說明"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button></header>
      <div class="body" id="incBody" role="tabpanel" tabindex="0"></div>
      <footer><button class="btn" type="button" data-a="prev">上一頁</button><button class="btn next" type="button" data-a="next">下一頁</button><button class="btn" type="button" data-a="retry">回到撞擊前再試一次</button><button class="btn" type="button" data-a="go">繼續</button></footer></div>`;
    document.body.appendChild(el); const on = (a, f) => { $(`[data-a="${a}"]`).onclick = f; };
    on('close', close); on('go', close); on('retry', retry); on('prev', () => turn(page - 1)); on('next', () => turn(page + 1)); el.querySelectorAll('[role="tab"]').forEach((b, i) => { b.onclick = () => turn(i); });
    addEventListener('keydown', key, true); // before the game's own keys, which stay silent while the panel is open
  }
  function turn(i, quiet) {
    page = Math.max(0, Math.min(PAGES.length - 1, i)); const b = $('#incBody'); b.innerHTML = `<h3>${PAGES[page][0]}</h3>${PAGES[page][1]()}`; b.scrollTop = 0; b.setAttribute('aria-labelledby', 'incTab' + page);
    el.querySelectorAll('[role="tab"]').forEach((q, n) => { q.classList.toggle('sel', n === page); q.setAttribute('aria-selected', n === page); q.tabIndex = n === page ? 0 : -1; });
    const p = $('[data-a="prev"]'), n = $('[data-a="next"]'), was = document.activeElement; p.disabled = page === 0; n.disabled = page === PAGES.length - 1; if (!quiet && was && was.disabled) b.focus();
  }
  function key(e) {
    if (phase !== 'panel') return; e.stopPropagation(); const a = document.activeElement;
    if (e.code === 'Escape') { e.preventDefault(); if (!e.repeat) close(); return; }
    if (a && a.getAttribute('role') === 'tab') { const to = { ArrowRight: page + 1, ArrowLeft: page - 1, Home: 0, End: PAGES.length - 1 }[e.code]; if (to !== undefined) { e.preventDefault(); turn(to); $('#incTab' + page).focus(); return; } }
    if (e.code !== 'Tab') return; const L = [...el.querySelectorAll('button, a[href], [tabindex="0"]')].filter(o => !o.disabled && o.tabIndex >= 0), i = L.indexOf(a), inside = el.contains(a);
    if (!inside || i < 0 && e.shiftKey || (e.shiftKey ? i === 0 : i === L.length - 1)) { e.preventDefault(); L[e.shiftKey ? L.length - 1 : 0].focus(); }
  }
  function open() { if (!el) build(); hideNote(); phase = 'panel'; C.hold(true); turn(0, true); el.hidden = false; $('#incTitle').focus(); }
  function shut() { if (el && !el.hidden) { if (el.contains(document.activeElement)) document.activeElement.blur(); el.hidden = true; } }
  function close() { // and the car stays where it stands until the player drives on
    if (phase !== 'panel' && phase !== 'hit') return; const p = phase; shut(); phase = 'wait'; stood = 0; restX = restZ = NaN; held = true; if (p === 'panel') C.hold(false); if (C.autogas()) C.say('轉動方向盤才會開走', 'info');
  }
  function retry() { if (phase !== 'panel') return; const p = before(); shut(); phase = ''; held = false; C.hold(false); C.back(p, info); count = 0; clock = 0; }

  /* ================= leaving the scene ================= */
  function hideNote() { if (note) note.hidden = true; noteT = 0; }
  function drivenOff() {
    if (!note) { note = document.createElement('div'); note.id = 'incNote'; note.setAttribute('role', 'status'); document.body.appendChild(note); }
    note.innerHTML = '<div><b>你離開了事故現場</b>肇事致人受傷而離開，是肇事逃逸：吊銷駕駛執照（道路交通管理處罰條例第62條），處六月以上五年以下有期徒刑（刑法第185條之4）。</div><button class="btn" type="button">知道了</button>';
    note.querySelector('button').onclick = e => { e.currentTarget.blur(); hideNote(); }; note.hidden = false; noteT = 25; left = true; phase = '';
  }

  /* ================= the game's side ================= */
  function hit(o) {
    if (!C || phase === 'hit' || phase === 'panel') return; const c = C.car, r = v => v === null ? null : Math.round(v); o = o || {};
    info = { kind: o.kind || 'scooter', kmh: r(num(o.kmh, Math.hypot(c.vx, c.vy) * 3.6)), rel: r(num(o.rel, null)), limit: r(num(o.limit, 0)), light: o.light === 0 || o.light === 1 || o.light === 2 ? o.light : null, x: Number.isFinite(o.x) ? o.x : c.x, z: Number.isFinite(o.z) ? o.z : c.z, brake: !!o.brake, auto: !!o.auto };
    phase = 'hit'; t = 0; last = 0; left = false; held = false; hideNote();
  }
  function brake() { // reverse gear swaps the pedals, and a hard foot at a standstill would select it (gearLogic)
    const c = C.car, p = C.inp, v = Math.hypot(c.vx, c.vy); if (c.gear === -1 && c.vx < -0.6) { p.thr = 1; p.brk = 0; return; } if (c.gear === -1) c.gear = 1; p.thr = 0; p.brk = v > 1.5 ? 1 : 0.4;
  }
  function step(dt) {
    if (!C) return; const c = C.car; if (noteT > 0 && (noteT -= dt) <= 0) hideNote();
    if (phase === '') { record(c, dt); return; }
    if (phase === 'hit') { const now = performance.now(); if (last) t += Math.min(0.5, (now - last) / 1000); last = now; if (C.auto()) C.manual(); brake(); if (t >= SHOW) open(); return; }
    if (phase !== 'wait') return; if (held && C.want()) held = false; if (held) brake();
    const d = Math.hypot(c.x - info.x, c.z - info.z), v = Math.hypot(c.vx, c.vy); if (v < 0.5 && d < AWAY) { if (restX !== restX) { restX = c.x; restZ = c.z; } if (Math.hypot(c.x - restX, c.z - restZ) < 8) stood += dt; } // where it stopped, not at the next red light
    if (stood >= WAIT) { phase = ''; held = false; C.say('已等候警察處理，可以離開', 'info'); } else if (d > AWAY) drivenOff();
  }
  function reset() { shut(); hideNote(); phase = ''; info = null; left = false; held = false; count = 0; clock = 0; }

  window.TGPIncident = { init(ctx) { C = ctx; }, hit, step, close, retry, reset, stop, speedAt, before, SOURCES,
    get active() { return phase === 'hit' || phase === 'panel'; }, get hold() { return phase === 'panel'; }, get left() { return left; }, get phase() { return phase; }, get info() { return info; } };
})();
