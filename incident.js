/* After a crash with somebody on a scooter or on foot in the leisure mode (W.roam). For secondary school students, to be used with a teacher.
   Nothing opens at once. The car is braked to a stop, the player stays or drives away, people stop and look, one of them telephones the police (police.js), and
   when an officer stands beside the car the panel opens: what happened, why the distance was not enough, what the driver has to do, what the law says.
     hit({ kind 'scooter'|'person', kmh, rel, limit, light, x, z, brake, auto, riders, street })   roam.js, once for each crash. Another one before the panel belongs to the same case
     caught({ how 'stayed'|'left', took })   police.js, once: opens the panel. Without police.js it opens when the car has stood 20 s at the scene, or anywhere once it has left
     say(text, secs)   one line at the bottom of the screen: the telephone call, what an officer says
   game.js hands over what it owns in init(ctx), calls step(dt) in every driving frame after the input is read, and reset() at every start.
   In a menu the game is paused: step() is not called, the streets hold (game.js), and nothing opens.
   phase: '' driving, 'scene' from the crash to the panel (the game goes on), 'panel' the world holds, 'wait' closed, the car stands until the player drives on.
   Every fact below has its source sentence in docs/incident_sources.md: change the two together. */
(function () {
  'use strict';
  const AWAY = 50, LOOK = 25, CALL = 60, TALK = 8, WAIT = 20, ROLL = 1, NOBODY = 45; // m that count as leaving; m within which people stop and look, and from which somebody telephones; s the call takes; s of standing without police.js; m/s below which a car stands, as in police.js
  const REACT = 1.5, DECEL = 7, G = 9.8, READ = '2026-12-30'; // reaction time (s) and braking (m/s²) of an average driver and car on a dry road, Queensland Government
  let C = null, phase = '', info = null, cs = null, held = false, fresh = false, kept = 0, el = null, page = 0; // cs: the case; held: the car stands until the player wants to go

  /* ================= the player's own way: a point every 3 m, the last 144 m ================= */
  const N = 48, STEP = 3, ring = new Float32Array(N * 4); let head = 0, count = 0, clock = 0;
  function record(c, dt) {
    clock += dt; const p = ((head + N - 1) % N) * 4, d = count ? Math.hypot(c.x - ring[p], c.z - ring[p + 1]) : STEP;
    if (d > 15) { count = 0; clock = 0; fast.length = 0; } else if (d < STEP) return; // put somewhere else: the way starts again
    const q = head * 4; ring[q] = c.x; ring[q + 1] = c.z; ring[q + 2] = c.psi; ring[q + 3] = clock; head = (head + 1) % N; if (count < N) count++;
  }
  const PAST = 5, fast = []; // [time, km/h] of the last 5 s, falling: the first one is the highest
  function pace(v, dt) { const t = (fast.t = (fast.t || 0) + dt); while (fast.length && fast[fast.length - 1][1] <= v) fast.pop(); fast.push([t, v]); while (fast[0][0] < t - PAST) fast.shift(); }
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
    ['道路交通管理處罰條例第44條', art('K0040012', '44')], ['道路交通管理處罰條例第45條', art('K0040012', '45')], ['道路交通管理處罰條例第86條', art('K0040012', '86')], ['道路交通安全規則第93條', art('K0040013', '93')], ['道路交通安全規則第94條', art('K0040013', '94')], ['道路交通安全規則第103條', art('K0040013', '103')], ['道路交通事故處理辦法第3條、第4條', 'https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=D0080090'], ['少年事件處理法第2條、第3條', 'https://law.moj.gov.tw/LawClass/LawAll.aspx?pcode=C0010011'],
    ['內政部消防署：119 報案要領', 'https://www.nfa.gov.tw/cht/index.php?code=list&ids=68'], ['內政部消防署：消防救護車使用指南', 'https://www.nfa.gov.tw/upload/cht/attachment/a8652c48d13ee8131af335a0e1179d28.pdf'],
    ['內政部警政署：110 報案', 'https://www.npa.gov.tw/ch/app/artwebsite/view?module=artwebsite&id=1048&serno=e3ad2889-4dee-41cf-aef8-9b9d26dc6950'],
    ['交通部道安資訊查詢網：30 日死亡人數', 'https://roadsafety.tw/Dashboard/Custom?type=30%E6%97%A5%E6%AD%BB%E4%BA%A1%E4%BA%BA%E6%95%B8'],
    ['臺北市政府交通局：臺北市114年交通事故分析報告', 'https://www-ws.gov.taipei/Download.ashx?u=LzAwMS9VcGxvYWQvNjExL3JlbGZpbGUvMjgxOTQvOTY2NjYyNy85MTEwZTBhZi03ZDliLTRjZDYtYTY0My1lNDExOGRlZTJlNTcucGRm&n=6Ie65YyX5biCMTE05bm05Lqk6YCa5LqL5pWF5YiG5p6Q5aCx5ZGKVjQucGRm'],
    ['世界衛生組織：Road traffic injuries', 'https://www.who.int/news-room/fact-sheets/detail/road-traffic-injuries'],
    ['澳洲昆士蘭州政府：Stopping distances', 'https://www.qld.gov.au/transport/safety/road-safety/driving-safely/stopping-distances'],
  ];
  const src = s => `<small class="inc-src">${s}</small>`, li = (b, s, c) => `<li><b>${b}</b>${s}${c ? src(c) : ''}</li>`;
  const LIGHT = ['紅燈', '黃燈', '綠燈'], walker = () => info.kind === 'person', who = () => walker() ? '行人' : '騎士', span = s => s < 60 ? `${Math.max(0, Math.round(s))} 秒` : `${Math.floor(Math.round(s) / 60)} 分 ${Math.round(s) % 60} 秒`, far = m => m < 1000 ? `${Math.round(m / 10) * 10} 公尺` : `${(m / 1000).toFixed(1)} 公里`;
  const PAGES = [
    ['發生了什麼', () => {
      const i = info, slower = i.top > i.kmh, over = i.limit && i.top > i.limit, on = walker() ? '行人' : '機車', row = (a, b, s) => `<div><dt>${a}</dt><dd>${b}${s ? `<small>${s}</small>` : ''}</dd></div>`;
      const off = walker() && !i.road, speed = !i.limit ? '' : off ? row('旁邊車道的速限', `${i.limit} km/h`, `${over ? `${slower ? '撞擊前' : ''}超過 ${i.top - i.limit} km/h。` : ''}撞擊地點不在車道上，問題不只是車速`) : row('這條路的速限', `${i.limit} km/h`, over ? `${slower ? '撞擊前' : ''}超過 ${i.top - i.limit} km/h` : '沒有超過');
      return `<dl class="inc-facts">${off ? row('撞擊地點', '不在車道上', i.via ? '人行道或廣場' : '你的車開上了人行道或廣場') : ''}${slower ? row('撞擊前的車速', `${i.top} km/h`, `撞擊前 ${PAST} 秒內最快的時候`) : ''}${row(i.via ? '撞上那輛車時的車速' : '撞擊時的車速', `${i.kmh} km/h`, i.kmh < 3 ? '幾乎停著' : '')}${speed}${i.rel === null ? '' : row(i.via ? `那輛車與${on}的相對速度` : `與${on}的相對速度`, `${i.rel} km/h`)}${i.light === null || off ? '' : row('你這個方向的號誌', LIGHT[i.light])}${row('撞擊前的煞車', i.brake ? '有踩' : '沒有踩')}${row('駕駛方式', i.auto ? '自動巡航' : '手動駕駛')}${row('被撞的人', `${people()} 人`, cs.hits.length > 1 ? `共 ${cs.hits.length} 次碰撞，這裡的數字是第一次的` : '')}${cs.left ? row('撞擊之後', '離開現場', `從撞擊算起：${span(cs.secs)}後${cs.roll ? '警察找到你' : '停車'}，開了 ${far(cs.metres)}${cs.back ? '，最後回到現場' : ''}`) : cs.met ? row('撞擊之後', '去找警察', `警察到不了現場，你到警車旁邊，離現場 ${far(dist(C.car, info))}。這是遊戲的限制：真實事故要留在現場等警察來，不可以把車開走`) : row('撞擊之後', '留在現場', cs.halt === null ? '' : `撞擊後 ${span(cs.halt)}停車`)}${cs.called !== null ? row('誰報案', cs.by, `撞擊後 ${span(cs.called)}講完電話`) : cs.took === null ? row('報案', '還沒有人報案') : ''}${cs.took === null ? '' : cs.took < 1 ? row('警察到場', '已經在現場', '撞擊時，警察就在附近') : row('警察到場', span(cs.took), cs.met ? '從報案後算起，到最近的街道' : '從報案後算起')}</dl>
      <p class="inc-note">遊戲的物理是簡化的：撞擊、倒地和車子的反應都不是真實事故的重建，速限也是遊戲的設定。這些數字用來討論，不能推算真實事故的傷勢或責任。</p>
      ${i.race ? '<p class="inc-note">這是賽車模式：有人受傷，比賽就中止。遊戲沒有做賽會的救護人員和警察。後面幾頁的法律責任講的是一般道路，封閉道路的比賽怎麼認定，這裡沒有查證。</p>' : `<p class="inc-note">遊戲裡的警車照號誌和速限行駛，沒有開警鳴器。真實的警備車執行任務時，得不受行車速度的限制；開啟警示燈及警鳴器執行緊急任務時，得不受標誌、標線及號誌指示的限制（道路交通安全規則第93條第2項）。</p>`}`; }],
    ['為什麼來不及', () => {
      const off = walker() && !info.road, v = info.top, slower = v > info.kmh, L = info.limit, D30 = stop(30), rows = []; const add = (k, name) => { const r = rows.find(o => o.v === k); if (r) r.n += '、' + name; else rows.push({ v: k, n: name }); };
      if (v >= 3) add(v, slower ? '你撞擊前的車速' : '你的車速'); if (L) add(L, '速限'); add(30, '對照'); const max = Math.max(...rows.map(r => stop(r.v).total));
      const bars = rows.map(r => { const s = stop(r.v), w = x => (x / max * 100).toFixed(2); return `<li><div><span><b>${r.v} km/h</b>　${r.n}</span><b>${s.total.toFixed(1)} 公尺</b></div><svg viewBox="0 0 100 10" preserveAspectRatio="none" aria-hidden="true"><rect class="r" width="${w(s.react)}" height="10"/><rect class="k" x="${w(s.react)}" width="${w(s.brake)}" height="10"/></svg><small>反應 ${s.react.toFixed(1)} ＋ 煞車 ${s.brake.toFixed(1)} 公尺</small></li>`; }).join('');
      const rest = speedAt(v, D30.total), far = D30.total.toFixed(1);
      const say = v < 3 ? '撞擊時你的車幾乎停著，所以這裡只比較速限和 30 km/h。' : v > 30 ? `同樣的狀況，30 km/h 的車在 ${far} 公尺處停住；${v} km/h 的車到了 ${far} 公尺處，${rest === v ? '駕駛還在反應，沒有開始減速' : `車速還有 ${Math.round(rest)} km/h`}。${v} km/h 的動能是 30 km/h 的 ${(v * v / 900).toFixed(1)} 倍（動能與車速的平方成正比）。` : `這個車速從看到危險到停住，要 ${stop(v).total.toFixed(1)} 公尺。${who()}出現在這段距離之內，踩了煞車也停不住。`;
      return `${off ? `<p style="margin:0 0 12px"><b>主要的原因：${info.via ? '撞擊的地點不在車道上，在人行道或廣場。' : '車子離開了車道，開上人行道或廣場。'}</b>車子留在車道上，就不會在這裡撞到人。車速是第二個原因：開得越快，停住要的距離越長。</p>` : ''}<p class="inc-key"><i class="r"></i>反應距離：看到危險到踩下煞車<br><i class="k"></i>煞車距離：踩下煞車到停住</p><ul class="inc-bars">${bars}</ul>${slower ? `<p>撞擊時你的車速是 ${info.kmh} km/h，因為撞擊前已經減速。能不能停住，要看發現危險時的車速，所以這裡用撞擊前 ${PAST} 秒內最快的 ${v} km/h 計算。</p>` : ''}<p>${say}</p>
      <p class="inc-note">反應距離＝車速 × ${REACT} 秒；煞車距離＝車速² ÷（2 × ${DECEL} m/s²），車速以 m/s 計算。${REACT} 秒與 ${DECEL} m/s² 是澳洲昆士蘭州政府對一般駕駛、車況良好的車在乾燥路面的假設；換算成摩擦係數約 ${(DECEL / G).toFixed(1)}。路面潮濕時距離更長。遊戲裡的車另有煞車與抓地力的設定，和這個算式不同。</p>`; }],
    [() => `對${who()}可能的後果`, () => walker() ? `<ul class="inc-list">
      ${li('臺北市：死亡', '114 年交通事故 30 日內死亡 114 人，其中行人 29 人，約 25%；這 29 人裡，65 歲以上有 22 人。', '臺北市政府交通局')}
      ${li('臺北市：受傷', '114 年交通事故受傷 30,201 人，其中行人 1,703 人，占 5.6%。', '臺北市政府交通局')}
      ${li('車速', '行人被車頭撞上時，65 km/h 的死亡風險是 50 km/h 的 4.5 倍。', '世界衛生組織')}
      ${li('整條路的車速', '道路的平均車速每增加 1%，致死車禍的風險增加 4%，嚴重車禍的風險增加 3%。', '世界衛生組織')}
      ${li('全世界', '道路交通的死者，一半以上是行人、自行車騎士和機車騎士。', '世界衛生組織')}</ul>
      <p class="inc-note">這裡沒有寫這位行人的傷勢：遊戲算不出來。上面是全體的統計，不能推算一個人的傷勢。</p>` : `<ul class="inc-list">
      ${li('臺灣', '115 年 1 到 10 月，道路事故 30 日內死亡 2,269 人，其中機車騎士 1,380 人，約 61%。', '交通部道安資訊查詢網')}
      ${li('臺北市', '114 年交通事故受傷 30,201 人，其中機車 22,799 人，占 75.5%。', '臺北市政府交通局')}
      ${li('車速', '道路的平均車速每增加 1%，致死車禍的風險增加 4%，嚴重車禍的風險增加 3%。', '世界衛生組織')}
      ${li('安全帽', '正確配戴時，車禍死亡的風險可降到六分之一以下，腦部受傷的風險最多降低 74%。', '世界衛生組織')}
      ${li('行人', '被車頭撞上時，65 km/h 的死亡風險是 50 km/h 的 4.5 倍。這是行人的數字，不是機車騎士的。', '世界衛生組織')}</ul>
      <p class="inc-note">這裡沒有寫這位騎士的傷勢：遊戲算不出來，我們也沒有找到可以引用的「撞擊車速與機車騎士傷勢」數字。</p>`],
    ['現在該做什麼', () => { const L = info.limit, d = L > 60 ? 80 : L > 50 ? 50 : 30, r = L > 60 ? '速限超過 60 km/h 的路段' : L > 50 ? '速限超過 50、不超過 60 km/h 的路段' : '速限 50 km/h 以下的路段';
      return `<ol class="inc-list">
      ${li('停車', '留在現場，不離開。', '處罰條例第62條')}
      ${li('警告後方來車', `在事故地點後方 ${d} 公尺處放車輛故障標誌或其他明顯的警告設施（${r}）。下雨、起霧看不清楚時，距離要再增加；雙向通車的路，前方或周邊也要放。`, '事故處理辦法第3條、第4條')}
      ${li('救護傷者，打 119', '有人受傷，應迅速救護，並儘快通知消防機關。用手機報案時先說地點；值勤人員在電話中指導急救時，照著做。', '事故處理辦法第3條；消防署')}
      ${li('保持現場', '不任意移動車輛和現場痕跡。有人受傷時，要當事人都同意，並先標繪位置，才能把車移開。', '事故處理辦法第3條')}
      ${li('通知警察，打 110', '留在原地等候，配合必要的調查。', '事故處理辦法第3條；警政署')}</ol>
      <p class="inc-note">遊戲裡，你能做的是停車、留在現場；打電話的是路人。真實的事故裡，這些事是駕駛人自己要做的。</p>
      <p class="inc-note">遊戲沒有畫出救護車，也沒有打 119 的過程，這是遊戲省略的。真實的事故有人受傷時，一定要做：「有受傷者，應迅予救護，並儘速通知消防機關。」（道路交通事故處理辦法第3條第1項第2款）</p>`; }],
    ['法律責任', () => { const more = () => li('刑責可以加重', '「行駛人行道、行近行人穿越道或其他依法可供行人穿越之交岔路口不依規定讓行人優先通行」，因而致人受傷或死亡，依法應負刑事責任的人，得加重其刑至二分之一。', '道路交通管理處罰條例第86條第1項第5款'); const F = { // whoever left reads about leaving first
      duty: () => li('沒有依規定處置', '肇事致人受傷或死亡，應立即救護、依規定處置並通知警察，不得任意移動肇事車輛和現場痕跡；違反者罰 3,000 到 9,000 元。', '道路交通管理處罰條例第62條第3項'),
      flee: () => li('肇事逃逸：駕照', '致人受傷而逃逸，吊銷駕駛執照；致人重傷或死亡而逃逸，吊銷後不得再考領。', '道路交通管理處罰條例第62條第4項') + li('肇事逃逸：刑罰', '致人傷害而逃逸，處六月以上五年以下有期徒刑；致人於死或重傷而逃逸，處一年以上七年以下有期徒刑。對事故沒有過失的人，減輕或免除其刑。', '刑法第185條之4'),
      harm: () => li('過失傷害', '處一年以下有期徒刑、拘役或十萬元以下罰金；致重傷，處三年以下有期徒刑、拘役或三十萬元以下罰金。', '刑法第284條') + li('過失致人於死', '處五年以下有期徒刑、拘役或五十萬元以下罰金。', '刑法第276條'),
      cross: () => !walker() ? '' : !info.road ? li('汽車開上人行道', '「駕車行駛人行道」，處 600 到 1,800 元罰鍰。', '道路交通管理處罰條例第45條第1項第6款') + more() : !info.cross ? li('注意車前狀況', '「汽車行駛時，駕駛人應注意車前狀況及兩車並行之間隔，並隨時採取必要之安全措施」。', '道路交通安全規則第94條第3項') : li('行人穿越道', '汽車行近行人穿越道，遇有行人穿越時，無論有沒有交通指揮人員或號誌，都應暫停，讓行人先行通過。', '道路交通安全規則第103條第2項') + li('沒有停讓行人', '行近行人穿越道，有行人穿越時不暫停讓行人先行通過，處 1,200 到 6,000 元罰鍰。因而肇事致人受傷，處 18,000 到 36,000 元罰鍰，吊扣駕駛執照一年到二年；致人重傷或死亡，處 36,000 元罰鍰，吊銷駕駛執照。', '道路交通管理處罰條例第44條第2項、第4項') + more(),
      limit: () => li('速限', '依標誌或標線。沒有標誌、標線時，時速不得超過 50 公里；在設有快慢車道分隔線的慢車道，不得超過 40 公里；沒有劃設車道線、行車分向線或分向限制線的道路，不得超過 30 公里。', '道路交通安全規則第93條第1項第1款'),
      young: () => li('12 歲以上、未滿 18 歲', '觸犯刑罰法律的行為，由少年法院依《少年事件處理法》處理。', '少年事件處理法第2條、第3條') };
      return `<ul class="inc-list">${(cs.left ? ['flee', 'duty', 'harm', 'cross', 'limit', 'young'] : ['duty', 'cross', 'harm', 'flee', 'limit', 'young']).map(k => F[k]()).join('')}</ul>
      <p class="inc-note">這裡是條文的摘要，不是對個案的判斷。${!walker() ? '' : !info.road ? '這次的撞擊地點不在車道上，所以列出人行道的規定。' : info.cross ? '行人穿越道的規定，適用在行人穿越道和其他可以穿越的路口。' : '這次的撞擊地點附近沒有行人穿越道或路口，所以沒有列出行人穿越道的規定。'}${cs.left ? '條文罰的是「逃逸」；離開現場算不算逃逸，要看個案的事實，遊戲只記錄車子開了多遠。' : ''}完整條文見「資料來源」。</p>`; }],
    ['討論', () => `<ol class="inc-list q">
      <li>${info.top > 30 ? `如果${info.top > info.kmh ? '撞擊前' : '當時'}的車速是 30 km/h，不是 ${info.top} km/h，哪些事情會不一樣？用第 2 頁的距離說明。` : '車速不快，還是發生了碰撞。除了車速，還有哪些原因會讓駕駛來不及反應？'}</li>
      <li>自動巡航開著的時候，誰應該負責看路？為什麼？</li>
      <li>${cs.called === null ? '如果有路人經過，他打電話報案時，要先說清楚哪些事？為什麼？' : `${cs.by}在電話裡說了什麼？如果你是${cs.by === '路人' ? '這位路人' : '在場的人'}，還會補充哪些資訊，讓救護車和警察更快找到地方？`}</li>
      <li>${cs.left ? '這次車子離開了現場。' : cs.met ? '這次警察到不了現場，車子開到警車旁邊。' : '這次車子留在現場。'}留下來和離開，對倒在路上的人、對處理事故的人、對駕駛自己，各有什麼不同？</li>
      <li>駕駛人、${who()}和道路的設計，各可以改變什麼，讓這樣的事故少發生？</li></ol>`],
    ['資料來源', () => `<ul class="inc-links">${SOURCES.map(([n, u]) => `<li><a href="${u.replace(/&/g, '&amp;')}" target="_blank" rel="noopener noreferrer">${n}</a></li>`).join('')}</ul><p class="inc-note">讀取日期：${READ}。法規會修正，上課前請再查全國法規資料庫。摩擦係數與動能的倍數由本遊戲換算；${walker() ? '25% 由報告的人數算出' : '61% 由網站的人數算出'}。</p>`],
  ];
  const TABS = ['發生了什麼', '為什麼來不及', '後果', '該做什麼', '法律責任', '討論', '資料來源'], name = i => typeof PAGES[i][0] === 'string' ? PAGES[i][0] : PAGES[i][0]();
  const people = () => cs ? cs.hits.reduce((n, o) => n + (o.riders > 0 ? o.riders : 1), 0) : 0; // roam.js counts on in the same object while others go down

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
#incident footer .btn{font-size:15px;padding:8px 6px}#incident.pad [data-a="go"]::before{content:"A　";opacity:.7}#incident.pad [data-a="retry"]::before{content:"X　";opacity:.7}#incident.pad [data-a="prev"]::before{content:"LB　";opacity:.7}#incident.pad [data-a="next"]::before{content:"RB　";opacity:.7}#incident .btn.next{background:var(--accent);border-color:var(--accent);color:var(--accent-ink);font-weight:700}
#incident footer .btn:disabled{background:var(--raise);border-color:var(--line);color:var(--fg)}
.inc-facts{margin:0;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:0 24px}.inc-facts>div{display:flex;justify-content:space-between;gap:10px;padding:8px 0;border-bottom:1px solid var(--line-soft)}
.inc-facts dt{flex:none;color:var(--muted);font-size:14px}.inc-facts dd{margin:0;text-align:right;font-weight:700;font-size:17px;line-height:1.4;font-variant-numeric:tabular-nums}.inc-facts small{display:block;font-weight:400;font-size:13px;color:var(--muted)}
#incident .inc-key{margin:0 0 10px;font-size:13px;color:#dfe6ee}.inc-key i{display:inline-block;width:14px;height:10px;margin-right:7px}.inc-key .r{background:var(--yellow)}.inc-key .k{background:var(--accent)}
.inc-bars{list-style:none;margin:0;padding:0;display:grid;gap:12px}.inc-bars div{display:flex;justify-content:space-between;gap:10px;font-variant-numeric:tabular-nums}.inc-bars svg{display:block;width:100%;height:16px;margin:2px 0;background:var(--bg)}.inc-bars .r{fill:var(--yellow)}.inc-bars .k{fill:var(--accent)}.inc-bars small{font-size:13px;color:var(--muted)}
.inc-list{margin:0;padding:0 0 0 22px;display:grid;gap:12px}ul.inc-list{list-style:none;padding:0}.inc-list b{display:block}.inc-list li::marker{color:var(--accent);font-weight:700}.inc-list.q{gap:18px;font-size:16px}
div#polLine{width:0;min-width:100%}div#polLine b:empty{display:none} /* the line of police.js under the small map wraps: the box keeps its width */
.inc-src{display:block;font-size:12px;color:var(--muted)}
.inc-links{list-style:none;margin:0;padding:0}.inc-links a{display:flex;align-items:center;min-height:44px;color:var(--accent);line-height:1.4;border-bottom:1px solid var(--line-soft)}
#incSay{position:fixed;z-index:4;box-sizing:border-box;left:50%;transform:translateX(-50%);bottom:calc(var(--sb) + 128px);width:max-content;max-width:min(620px,calc(100% - 24px));padding:7px 14px;background:rgba(10,14,20,.82);border-radius:8px;color:#fff;font-size:17px;line-height:1.5;text-align:center;text-wrap:balance;word-break:keep-all;overflow-wrap:anywhere;pointer-events:none}body.cz-in #incSay{bottom:calc(var(--sb) + 34px)}
@media (max-width:640px){#incident .tabs span{display:none}.inc-facts{grid-template-columns:1fr}}
@media (min-width:641px){#incident footer{grid-template-columns:auto auto 1fr auto auto}#incident footer .btn{padding:8px 16px}#incident [data-a="retry"]{grid-column:4}}
@media (max-height:480px){#incident{padding-top:calc(var(--st) + 6px);padding-bottom:calc(var(--sb) + 6px)}#incident header{flex-wrap:nowrap;padding:5px 6px 5px 14px}#incident h2{flex:none;font-size:16px}#incident .tabs{flex:1;order:0;margin:0}#incident .tabs span{display:none}#incident .body{padding:10px 14px}#incident footer{padding:5px 14px}}
@media (orientation:portrait) and (max-width:700px){#incSay,body.cz-in #incSay{bottom:calc(var(--sb) + 210px);font-size:15px;padding:6px 10px}} /* above the pedals */
@media (max-height:480px){#incSay{bottom:calc(var(--sb) + 128px);font-size:14px;line-height:1.45;padding:5px 10px;max-width:min(460px,calc(100% - var(--sl) - var(--sr) - 420px));min-width:260px}body.touch #incSay{bottom:calc(var(--sb) + 16px)}body.touch:not(.cz-in) #incSay{bottom:calc(var(--sb) + 104px)}}
@media (prefers-reduced-motion:reduce){#incident{animation:none}}`;
  const $ = s => el.querySelector(s);
  function build() {
    const st = document.createElement('style'); st.textContent = CSS; document.head.appendChild(st);
    el = document.createElement('div'); el.id = 'incident'; el.hidden = true;
    el.innerHTML = `<div class="card" role="dialog" aria-modal="true" aria-labelledby="incTitle"><header><h2 id="incTitle" tabindex="-1"></h2>
      <div class="tabs" role="tablist" aria-label="說明的頁次">${TABS.map((n, i) => `<button type="button" role="tab" id="incTab${i}" aria-controls="incBody"><b>${i + 1}</b><span>${n}</span></button>`).join('')}</div>
      <button class="ibtn" type="button" data-a="close" aria-label="關閉說明"><svg viewBox="0 0 24 24"><path d="M6 6l12 12M18 6L6 18"/></svg></button></header>
      <div class="body" id="incBody" role="tabpanel" tabindex="0"></div>
      <footer><button class="btn" type="button" data-a="prev">上一頁</button><button class="btn next" type="button" data-a="next">下一頁</button><button class="btn" type="button" data-a="retry">回到撞擊前再試一次</button><button class="btn" type="button" data-a="go">繼續</button></footer></div>`;
    document.body.appendChild(el); for (const t of ['pointerdown', 'click']) el.addEventListener(t, guard, true); const on = (a, f) => { $(`[data-a="${a}"]`).onclick = f; };
    on('close', close); on('go', close); on('retry', retry); on('prev', () => turn(page - 1)); on('next', () => turn(page + 1)); el.querySelectorAll('[role="tab"]').forEach((b, i) => { b.onclick = () => turn(i); });
    addEventListener('keydown', key, true); // before the game's own keys, which stay silent while the panel is open
  }
  function turn(i, quiet) {
    page = Math.max(0, Math.min(PAGES.length - 1, i)); const b = $('#incBody'); b.innerHTML = `<h3>${name(page)}</h3>${PAGES[page][1]()}`; b.scrollTop = 0; b.setAttribute('aria-labelledby', 'incTab' + page);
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
  // A thumb that lay on a pedal when the panel came up must not press what is now under it: only a touch that began on the panel, at least QUIET ms after it opened, counts
  const QUIET = 500; let openAt = 0, armed = false;
  function guard(e) { if (e.type === 'pointerdown') { armed = performance.now() - openAt > QUIET; return; } if (performance.now() - openAt < QUIET || e.detail > 0 && !armed) { e.preventDefault(); e.stopPropagation(); } }
  // the gamepad: A goes on, X tries again, the shoulder buttons turn the pages, the left stick or the cross scrolls. On release, so that the game does not hear the same press
  const PAD = { 0: () => close(), 2: () => retry(), 4: () => turn(page - 1), 5: () => turn(page + 1) }; let pads = null, padT = 0;
  function pad(now) {
    if (phase !== 'panel') { pads = null; return; } const l = navigator.getGamepads ? [...navigator.getGamepads()].filter(Boolean) : [], dt = Math.min(0.05, (now - padT) / 1000 || 0), first = !pads; padT = now; pads = pads || {}; el.classList.toggle('pad', l.length > 0);
    for (const p of l) { const y = (Math.abs(p.axes[1]) > 0.25 ? p.axes[1] : 0) + (p.buttons[13] && p.buttons[13].pressed ? 1 : 0) - (p.buttons[12] && p.buttons[12].pressed ? 1 : 0); if (y) $('#incBody').scrollTop += y * 700 * dt; for (const i in PAD) { const k = p.index + ':' + i, on = !!(p.buttons[i] && p.buttons[i].pressed); if (first && on) pads[k] = 'old'; else if (on) pads[k] = pads[k] || 'new'; else { const was = pads[k]; pads[k] = ''; if (was === 'new') { PAD[i](); if (phase !== 'panel') { pads = null; return; } } } } }
    requestAnimationFrame(pad);
  }
  function open() { if (!el) build(); hush(); phase = 'panel'; C.hold(true); $('[data-a="retry"]').textContent = info.race ? '重新起跑' : '回到撞擊前再試一次'; $('[data-a="retry"]').hidden = info.race && !C.canAgain(); $('[data-a="go"]').textContent = info.race ? '回到選單' : '繼續'; $('#incTitle').textContent = info.via ? `你撞上別的車，那輛車再撞上${walker() ? '行人' : '機車'}` : walker() ? '你的車撞到行人' : '你的車和機車相撞'; el.querySelectorAll('[role="tab"]').forEach((b, i) => b.setAttribute('aria-label', `${i + 1} ${name(i)}`)); turn(0, true); el.hidden = false; $('#incTitle').focus(); openAt = performance.now(); armed = false; pads = null; requestAnimationFrame(pad); }
  function shut() { if (el && !el.hidden) { if (el.contains(document.activeElement)) document.activeElement.blur(); el.hidden = true; } }
  function close() { // the scene is cleared; the car stays where it stands until the player drives on
    if (phase !== 'panel') return; shut(); over(false); if (window.TGPRoam && TGPRoam.clearScene) TGPRoam.clearScene(); if (info.race) { quit(false); return; } phase = 'wait'; stay(); C.hold(false);
  }
  function quit(again) { shut(); phase = ''; held = false; if (window.TGPLife && TGPLife.clear) TGPLife.clear(true); count = 0; clock = 0; fast.length = 0; C.hold(false); C.ended(again); } // the race is over
  function retry() { if (phase !== 'panel') return; if (info.race) { if (C.canAgain()) { over(true); if (window.TGPRoam && TGPRoam.clearScene) TGPRoam.clearScene(); quit(true); } return; } const p = cs.before; shut(); over(true); phase = ''; held = false; C.hold(false); C.back(p, info); if (window.TGPLife && TGPLife.clear) TGPLife.clear(true); count = 0; clock = 0; fast.length = 0; }
  function over(back) { // the people go on; the police as well, unless the game sets them back itself
    if (cs) letGo(); if (!back && window.TGPPolice && TGPPolice.clear) TGPPolice.clear(); cs = cs && { ...cs, done: true };
  }

  /* ================= the scene ================= */
  let line = null, lineT = 0;
  function say(s, secs = 4) { if (!line) { if (!el) build(); line = document.createElement('div'); line.id = 'incSay'; line.setAttribute('role', 'status'); line.setAttribute('aria-live', 'polite'); document.body.appendChild(line); } line.hidden = false; line.textContent = s; lineT = secs; }
  function hush() { if (line) { line.hidden = true; line.textContent = ''; } lineT = 0; }
  const L = () => window.TGPLife && TGPLife.around ? TGPLife : null, dist = (a, b) => Math.hypot(a.x - b.x, a.z - b.z);
  function lying() { const D = window.TGPRoam && TGPRoam.down; let b = info, bd = 40; if (D) for (const q of D) if (q.part !== 'scooter' && dist(q, info) < bd) { bd = dist(q, info); b = q; } return b; } // what they look at
  // whoever is within LOOK stops and looks, one after the other, a dozen at most; the nearest one within CALL takes out a telephone after 2 to 4 s. If nobody is on foot
  // there, it is somebody who had to stop behind the accident, and if there is nobody at all, whoever comes by first
  function crowd(dt) {
    if ((cs.look -= dt) > 0) return; cs.look = 0.4; const Q = L(), at = lying(); if (Q) for (const p of Q.around(info.x, info.z, LOOK)) { if (cs.crowd.length >= 12) break; if (cs.crowd.includes(p) || p === cs.caller || p.act && p.act !== 'watch') continue; const w = Math.abs(p.x * 5.1 + p.z * 2.7) % 1.8; if (cs.t > 0.7 + w && Q.hold(p, 'look', at)) cs.crowd.push(p); } // some see it later than others
    cs.crowd = cs.crowd.filter(p => p.stop);
    if (cs.called !== null || cs.caller || cs.t < cs.ring || window.TGPPolice && TGPPolice.case && TGPPolice.state === 'there') return; /* nor does anybody phone the police who stand there already */ const near = Q && Q.around(info.x, info.z, CALL).find(p => !p.act || p.act === 'watch' || p.stop);
    if (near && Q.hold(near, 'phone', at)) { cs.crowd = cs.crowd.filter(p => p !== near); talk(near, '路人', true); return; }
    const TR = window.TGPRoam && TGPRoam.traffic; if (!TR) return; let b = null, bd = CALL; for (const l of [TR.cars, TR.rid]) for (const o of l) if (o.on && !o.cop && !o.kin && (o.held || cs.t > 12)) { const d = dist(o, info); if (d < bd) { bd = d; b = o; } } if (b) talk(b, TR.rid.includes(b) ? '騎士' : '駕駛', false); else if (cs.t > NOBODY) talk({ on: true }, '路過的人', false); /* by a river or on a fast road nobody ever came near, and nobody ever phoned: somebody who passes unseen */
  }
  function talk(p, by, foot) { cs.caller = p; cs.foot = foot; cs.by = by; cs.talk = 0; cs.told = false; cs.street = info.street; say(`${by}：110 嗎？${info.street ? info.street + '，' : '這裡'}有汽車撞到${walker() ? '行人' : '機車騎士'}，有人倒在${walker() && !info.road ? '地' : '路'}上。`, TALK); }
  const HUE = [[20, '紅色'], [45, '橘色'], [70, '黃色'], [160, '綠色'], [195, '藍綠色'], [260, '藍色'], [330, '紫色'], [361, '紅色']];
  function colour(v) { if (typeof v === 'number') v = '#' + v.toString(16).padStart(6, '0'); const m = /^#([0-9a-f]{2})([0-9a-f]{2})([0-9a-f]{2})$/i.exec(v || ''); if (!m) return ''; const [r, g, b] = m.slice(1).map(x => parseInt(x, 16)), a = Math.max(r, g, b), i = Math.min(r, g, b); if (a - i < Math.max(32, a * 0.22)) return a > 215 ? '白色' : a > 160 ? '銀色' : a > 70 ? '灰色' : '黑色'; const h = ((a === r ? (g - b) / (a - i) : a === g ? 2 + (b - r) / (a - i) : 4 + (r - g) / (a - i)) * 60 + 360) % 360; return HUE.find(q => h < q[0])[1]; }
  function gone() { cs.told = true; const c = C.car, S = window.TGPRoam && TGPRoam.street && TGPRoam.street(c.x, c.z, Math.cos(c.psi), -Math.sin(c.psi)), n = S && S.r.n, k = colour(C.colour && C.colour()), dx = c.x - info.x, dz = c.z - info.z; say(`${cs.by}：撞到人的${k ? k + '汽車' : '車'}開走了${n ? `，沿${n}` : '，'}往${Math.abs(dx) > Math.abs(dz) ? dx > 0 ? '東' : '西' : dz > 0 ? '南' : '北'}。`, TALK / 2 + 1); } // what a witness sees of a car that drives off
  function call(dt) { // the call: at its end the police know. A car that has driven off is part of it
    const p = cs.caller, foot = cs.foot; if (foot ? p.down || p.gone || !p.stop : !p.on) { cs.caller = null; cs.ring = cs.t + 2; hush(); return; } cs.talk += dt;
    if (!cs.told && cs.talk > TALK / 2 && dist(C.car, info) > LOOK && Math.hypot(C.car.vx, C.car.vy) > 2) gone();
    if (cs.talk < TALK) return; cs.called = cs.t; cs.caller = null; if (foot) { L().hold(p, 'look', lying()); cs.crowd.push(p); }
    if (info.race) say('賽會：有人受傷，比賽中止。', 3); else if (window.TGPPolice && TGPPolice.call) try { TGPPolice.call({ x: info.x, z: info.z, person: foot ? p : null, street: info.street, kind: info.kind, gone: cs.told }); } catch (e) { console.warn('police', e); }
  }
  function letGo() { const Q = L(); if (Q) { if (cs.caller && cs.caller.stop) Q.release(cs.caller); for (const p of cs.crowd) Q.release(p); } cs.crowd = []; cs.caller = null; }

  /* ================= the game's side ================= */
  function stay() { held = true; fresh = false; kept = 0; if (C.autogas() && !(info && info.race)) C.say('轉動方向盤才會開走', 'info'); }
  function hit(o) {
    if (!C || phase === 'panel') return; const c = C.car, r = v => v === null ? null : Math.round(v); o = o || {}; if (phase === 'scene') { cs.hits.push(o); cs.braking = 0; held = false; return; }
    const x = Number.isFinite(o.x) ? o.x : c.x, z = Number.isFinite(o.z) ? o.z : c.z, R = window.TGPRoam; let street = ''; try { street = R && R.place ? R.place(x, z, Math.cos(c.psi), -Math.sin(c.psi)) : ''; } catch (e) { console.warn('place', e); }
    info = { kind: o.kind === 'person' ? 'person' : 'scooter', kmh: r(num(o.kmh, Math.hypot(c.vx, c.vy) * 3.6)), rel: r(num(o.rel, null)), limit: r(num(o.limit, 0)), light: o.light === 0 || o.light === 1 || o.light === 2 ? o.light : null, x, z, brake: !!o.brake, auto: !!o.auto, via: o.via === 'car', street, race: !!o.race, road: !R || !R.onRoad || R.onRoad(x, z, 0), cross: !!R && !!R.atCrossing && R.atCrossing(x, z) };
    info.top = Math.max(info.kmh, fast.length ? Math.round(fast[0][1]) : 0); if (info.top < info.kmh + 3) info.top = info.kmh; // the speed at which the danger was met: braking before the crash must not hide it
    cs = { t: 0, hits: [o], before: before(), braking: 0, halt: null, left: false, back: false, metres: 0, secs: 0, roll: false, late: null, px: c.x, pz: c.z, look: 0, crowd: [], ring: 2 + Math.random() * 2, caller: null, by: '', talk: 0, told: false, called: null, took: null, stood: 0, rx: NaN, rz: NaN }; phase = 'scene'; held = false;
  }
  function caught(o) { // an officer stands beside the car
    if (phase !== 'scene') return false; o = o || {}; if (C.paused && C.paused()) { cs.late = o; return true; } /* over a menu nothing opens: as soon as the game goes on */ if (o.how === 'left') cs.left = true; if (cs.took === null) cs.took = Number.isFinite(o.took) && o.took >= 0 ? o.took : null; cs.roll = Math.hypot(C.car.vx, C.car.vy) > ROLL; cs.back = cs.left && dist(C.car, info) < AWAY; cs.met = !cs.left && !!o.met; open(); return true;
  }
  function brake() { // reverse gear swaps the pedals, and a hard foot at a standstill would select it (gearLogic)
    const c = C.car, p = C.inp, v = Math.hypot(c.vx, c.vy); if (c.gear === -1 && c.vx < -0.6) { p.thr = 1; p.brk = 0; return; } if (c.gear === -1) c.gear = 1; p.thr = 0; p.brk = v > 1.5 ? 1 : 0.4;
  }
  function hold(dt) { // the car stands until the player wants to go on: a pedal or key still down from before the crash counts after 1.5 s only. In a race it stands until the panel comes
    if (phase === 'scene' && info.race) { brake(); return; }
    const w = C.want(); if (!w) fresh = true; kept = w ? kept + dt : 0; if (w && (fresh || kept > 1.5)) held = false; else brake();
  }
  function step(dt) {
    if (!C) return; const c = C.car; if (lineT > 0 && (lineT -= dt) <= 0) hush(); if (phase === '') { record(c, dt); pace(Math.hypot(c.vx, c.vy) * 3.6, dt); return; } if (phase === 'wait') { if (held) hold(dt); if (!held) phase = ''; return; } if (phase !== 'scene') return; if (cs.late) { caught(cs.late); return; }
    const v = Math.hypot(c.vx, c.vy), d = dist(c, info); cs.t += dt; if (cs.braking !== null) { if (C.auto()) C.manual(); brake(); cs.braking += dt; if (v < 0.3 && cs.braking > 0.2 || cs.braking > 8) { cs.braking = null; if (cs.halt === null) cs.halt = cs.t; stay(); } } else if (held) hold(dt);
    cs.metres += Math.min(5, Math.hypot(c.x - cs.px, c.z - cs.pz)); cs.px = c.x; cs.pz = c.z; if (v > ROLL) cs.secs = cs.t; // the way since the crash, and when the car last moved: both count from the crash
    if (!cs.left && d > AWAY && !(window.TGPPolice && TGPPolice.meets && TGPPolice.meets(c.x, c.z)) /* the way to the police who cannot get here (police.js) */) { cs.left = true; if (cs.called !== null && !cs.told && cs.took === null) gone(); } // with the police there nobody has to tell them
    if (cs.caller) call(dt); crowd(dt);
    if (info.race) { if (cs.halt !== null && v < 0.5 && (cs.called !== null && cs.t - cs.called > 2.5 || cs.t - cs.halt > WAIT)) caught({}); return; } // a race has no police: it is over once the car stands and somebody has telephoned
    if (window.TGPPolice) { if (cs.took === null && TGPPolice.state === 'there') cs.took = cs.called === null ? 0 : cs.t - cs.called; return; } /* there without a call: they saw it themselves */ // without the police: whoever stands there long enough has waited
    if (v < 0.5 && (cs.left || d < AWAY)) { if (!(Math.hypot(c.x - cs.rx, c.z - cs.rz) < 8)) { cs.rx = c.x; cs.rz = c.z; cs.stood = 0; } cs.stood += dt; } if (cs.stood >= WAIT) caught({});
  }
  function reset() { shut(); hush(); if (cs) { if (!cs.done) letGo(); if (window.TGPPolice && TGPPolice.clear && !cs.done) TGPPolice.clear(); if (window.TGPRoam && TGPRoam.clearScene) TGPRoam.clearScene(); /* first: a body that is still in its list would lay its person down again */ if (window.TGPLife && TGPLife.clear) TGPLife.clear(true); } phase = ''; info = null; cs = null; held = false; count = 0; clock = 0; fast.length = 0; }

  window.TGPIncident = { init(ctx) { C = ctx; }, hit, caught, say, step, close, retry, reset, stop, speedAt, before, SOURCES, sought: '警方正在尋找肇事車輛', // all that whoever has driven off reads of the search (police.js)
    get active() { return phase === 'scene' || phase === 'panel'; }, get hold() { return phase === 'panel'; }, get left() { return !!cs && cs.left; }, get case() { return cs; }, get people() { return people(); }, get phase() { return phase; }, get info() { return info; } };
})();
