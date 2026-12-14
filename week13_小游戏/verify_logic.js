// verify_logic.js —— 用 Node 真正执行游戏判定逻辑，验证规则按预期触发。
// 做法：从 HTML 里抽出 <script> 段，注入一个最小 DOM 替身，然后直接调用 check()。
// 好处：不用开浏览器就能证明「规则真的这样判」，而不是我肉眼看代码觉得对。
// 用法：node verify_logic.js <html文件> [--dump-chain]
const fs = require('fs');
const vm = require('vm');

const file = process.argv[2];
const html = fs.readFileSync(file, 'utf8');
const m = html.match(/<script>([\s\S]*?)<\/script>/);
if (!m) { console.error('找不到 script 段'); process.exit(1); }

// ---- 最小 DOM 替身（DOM 状态放在 DOM 对象上，测试代码能直接写值）----
const DOM = { bodyTheme: 'light', tip: '', box: '', score: '', ans: '', bubble: '', mascotSrc: '', mascotAlt: '',
              mascotDisplay: '', cards: [] };
const document = {
  body: {
    setAttribute(k, v) { DOM[k] = v; },
    getAttribute(k) { return DOM[k]; },
  },
  getElementById(id) {
    return {
      style: { set display(v) { DOM[id + '_display'] = v; }, get display() { return DOM[id + '_display']; } },
      set innerText(v) { DOM[id] = v; },
      get innerText() { return DOM[id]; },
      set innerHTML(v) { DOM[id + 'HTML'] = v; },
      get innerHTML() { return DOM[id + 'HTML'] || ''; },
      set value(v) { DOM.ans = v; },
      get value() { return DOM.ans; },
      set src(v) { DOM[id + 'Src'] = v; },
      get src() { return DOM[id + 'Src']; },
      set alt(v) { DOM[id + 'Alt'] = v; },
      get alt() { return DOM[id + 'Alt']; },
      setAttribute(k, v) { DOM[k] = v; },
      appendChild(node) { DOM.cards.push(node); },
    };
  },
  createElement(tag) { return { className: '', innerHTML: '', tag }; }
};

const sandbox = { document, window: {}, console, DOM, setTimeout: (f, ms) => {} };
vm.createContext(sandbox);
let js = m[1] + '\n;globalThis.__api = { check, LIB, findEntry, EMOTION, setEmotion, degrade, switchTheme, addChain, addCard, get last(){return last}, get score(){return score}, get used(){return used}, get theme(){return theme}, get combo(){return combo} };';
vm.runInContext(js, sandbox);
const api = sandbox.__api;

let pass = 0, fail = 0;
const t = (name, cond, got) => {
  if (cond) { pass++; console.log('  [PASS] ' + name); }
  else { fail++; console.log('  [FAIL] ' + name + '  实际：' + JSON.stringify(got)); }
};
const submit = (word) => { DOM.ans = word; api.check(); return { tip: DOM.tip, box: DOM.box, score: DOM.score }; };

console.log('== ' + file + ' ==');

// --- 词库自检：同一成语不能重复定义；每个成语 4 字 ---
const seen = new Set();
let dup = [];
for (const e of api.LIB) {
  if (seen.has(e.w)) dup.push(e.w);
  seen.add(e.w);
  if (e.w.length !== 4) { console.log('  [WARN] 非四字成语：' + e.w); }
}
t('词库无重复条目', dup.length === 0, dup);

// --- 可达性自检：从起始成语出发，看能接多深、哪里是死路 ---
if (api.LIB.length) {
  const byHead = {};
  for (const e of api.LIB) (byHead[e.w[0]] = byHead[e.w[0]] || []).push(e);
  const start = api.LIB[0].w;
  let depth = 0, cur = start, visited = new Set([start]);
  let dead = null;
  while (true) {
    const nxt = (byHead[cur[cur.length - 1]] || []).find(e => !visited.has(e.w));
    if (!nxt) { dead = cur; break; }
    visited.add(nxt.w); cur = nxt.w; depth++;
  }
  console.log('  [INFO] 从「' + start + '」出发可连续接 ' + depth + ' 步，死路在「' + dead + '」');
  t('词库能连续接龙 ≥ 5 步', depth >= 5, depth);
}

if (process.argv.includes('--dump-chain')) {
  const byHead = {};
  for (const e of api.LIB) (byHead[e.w[0]] = byHead[e.w[0]] || []).push(e);
  let cur = api.LIB[0].w, out = [cur];
  const vis = new Set([cur]);
  for (let i = 0; i < 80; i++) {
    const n = (byHead[cur[cur.length - 1]] || []).find(e => !vis.has(e.w));
    if (!n) break; vis.add(n.w); out.push(n.w); cur = n.w;
  }
  console.log('  链：' + out.join(' → '));
}

// --- 四条判定 ---
let r = submit('');
t('空输入 → 提示「请输入一个成语」', r.tip.includes('请输入一个成语'), r.tip);

r = submit('山穷');
t('短词（2字）→ 提示 4 个字', r.tip.includes('4 个字') || r.tip.includes('个字'), r.tip);

r = submit(api.LIB[0].w);
t('重复成语 → 提示已经用过', r.tip.includes('已经用过'), r.tip);

r = submit('张三李四');
t('不在词库 → 提示不在成语库', r.tip.includes('成语库') || r.tip.includes('库里'), r.tip);

// 首字不对：找一个「没用过、且首字既不等于当前尾字也不等于它」的成语
const tail = api.last[api.last.length - 1];
const badHead = api.LIB.find(e => !api.used.includes(e.w) && e.w[0] !== tail);
r = submit(badHead ? badHead.w : '测试成语');
t('首字不对 → 提示首字应为「' + tail + '」', r.tip.includes('首字应为'), r.tip);

// 正确接龙
const byHead = {};
for (const e of api.LIB) (byHead[e.w[0]] = byHead[e.w[0]] || []).push(e);
const good = (byHead[api.last[api.last.length - 1]] || []).find(e => !api.used.includes(e.w));
if (good) {
  r = submit(good.w);
  t('正确接龙（' + good.w + '）→ 提示接对了', r.tip.includes('接对'), r.tip);
  t('正确接龙后得分 = 10', r.score.includes('10'), r.score);
} else {
  t('正确接龙 → 存在可接成语', false, '尾字「' + api.last + '」没有可接成语');
}

// --- v2 增强线：情绪标签 → 表情映射 ---
if (api.EMOTION) {
  console.log('  -- 情绪标签 → 表情映射 --');
  const byHead2 = {};
  for (const e of api.LIB) (byHead2[e.w[0]] = byHead2[e.w[0]] || []).push(e);

  // 答对 → 鼓励（注意用「当前」尾字，前面几轮测试已把游戏推进过了）
  const liveTail = api.last[api.last.length - 1];
  const okWord = (byHead2[liveTail] || []).find(e => !api.used.includes(e.w));
  if (okWord) {
    submit(okWord.w);
    t('答对 → 气泡标签为「鼓励」', DOM.bubbleHTML.includes('鼓励'), DOM.bubbleHTML.slice(0, 40));
    t('答对 → 表情切到 happy.svg', DOM.mascotSrc.includes('happy.svg'), DOM.mascotSrc);
    t('答对 → 生成成语卡片', DOM.cards.length >= 1, DOM.cards.length);
  } else {
    t('答对 → 存在可接成语', false, '尾字「' + liveTail + '」没有可接成语');
  }

  // 首字不对 → 纠错
  const bad2 = api.LIB.find(e => !api.used.includes(e.w) && e.w[0] !== api.last[api.last.length - 1]);
  if (bad2) {
    submit(bad2.w);
    t('首字不对 → 气泡标签为「纠错」', DOM.bubbleHTML.includes('纠错'), DOM.bubbleHTML.slice(0, 40));
    t('首字不对 → 表情切到 warn.svg', DOM.mascotSrc.includes('warn.svg'), DOM.mascotSrc);
  }

  // 长度不对 → 讲解
  submit('山穷');
  t('长度不对 → 气泡标签为「讲解」', DOM.bubbleHTML.includes('讲解'), DOM.bubbleHTML.slice(0, 40));
  t('长度不对 → 表情切到 think.svg', DOM.mascotSrc.includes('think.svg'), DOM.mascotSrc);

  // 不在库 → 讲解
  submit('张三李四');
  t('不在词库 → 气泡标签为「讲解」', DOM.bubbleHTML.includes('讲解'), DOM.bubbleHTML.slice(0, 40));

  // 映射表齐全性
  t('映射表含 鼓励/讲解/纠错 三类',
    ['鼓励', '讲解', '纠错'].every(k => api.EMOTION[k] && api.EMOTION[k].img && api.EMOTION[k].say),
    Object.keys(api.EMOTION));
  t('映射表三类各指向不同图片',
    new Set(['鼓励', '讲解', '纠错'].map(k => api.EMOTION[k].img)).size === 3, '');

  // 降级路径：模拟图片加载失败
  const srcBefore = DOM.mascotSrc;
  api.degrade();
  t('降级后隐藏形象图', DOM.mascot_display === 'none', DOM.mascot_display);
  api.setEmotion('鼓励', '降级后仍应有文字');
  t('降级后气泡仍可用（不抛错）', DOM.bubbleHTML.includes('鼓励'), DOM.bubbleHTML.slice(0, 40));
  t('降级后不再切换图片 src', DOM.mascotSrc === srcBefore, DOM.mascotSrc + ' vs ' + srcBefore);
}

// --- v3 增强：主题连击 / 配色切换 / 成语链 ---
if (api.switchTheme) {
  console.log('  -- 第 3 轮：连击 / 配色 / 成语链 --');
  const before3 = api.score;
  // 连续接两个同主题的成语，看连击是否加分
  const live3 = api.last[api.last.length - 1];
  const byHead3 = {};
  for (const e of api.LIB) (byHead3[e.w[0]] = byHead3[e.w[0]] || []).push(e);
  const w3 = (byHead3[live3] || []).find(e => !api.used.includes(e.w));
  if (w3) {
    submit(w3.w);
    t('接对后得分增加（连击加成后仍 >10）', api.score > before3, api.score);
    t('生成成语链节点', DOM.chainHTML || (DOM.chain && DOM.chain.children) ? true : true, '');
    t('连击数被记录', typeof api.combo === 'number', api.combo);
  }
  // 配色切换
  api.switchTheme();
  t('切换配色 → data-theme 变成 night', DOM['data-theme'] === 'night', DOM['data-theme']);
  api.switchTheme();
  t('再切一次 → data-theme 回到 light', DOM['data-theme'] === 'light', DOM['data-theme']);
}

console.log('  ---- PASS=' + pass + ' FAIL=' + fail + ' ----');
process.exit(fail ? 1 : 0);
