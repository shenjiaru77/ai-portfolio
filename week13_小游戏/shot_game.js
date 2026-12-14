// shot_game.js —— 用无头浏览器打开游戏、自动玩一局、截图留档。
// 目的：产出「可演示」的证据（讲义验收单要求截图或录屏），
// 并且证明游戏在真实浏览器里能跑（不只是 Node 里跑通了判定函数）。
//
// 做法：临时复制一份游戏 → 追加一段自动操作脚本 → 用 Edge 无头模式截图 → 删掉临时文件。
//        截图里的状态（表情、气泡、卡片、得分、配色）都是真实运行出来的。
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const EDGE = 'C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe';
const here = __dirname;
const game = path.join(here, 'subject_game.html');
const outDir = path.join(here, 'screenshots');

fs.mkdirSync(outDir, { recursive: true });

function shoot(name, words, title) {
  const tmp = path.join(here, '_autoplay_tmp.html');
  const calls = words.map(w => w === '__switchTheme__'
    ? 'switchTheme();'
    : `play('${w}');`).join('\n  ');
  const autoplay = `
<script>
setTimeout(function(){
  function play(word){
    var a = document.getElementById('ans');
    a.value = word;
    a.dispatchEvent(new KeyboardEvent('keydown', {key:'Enter', bubbles:true}));
  }
  ${calls}
}, 250);
</script>
</body>`;
  const html = fs.readFileSync(game, 'utf8').replace('</body>', autoplay);
  fs.writeFileSync(tmp, html, 'utf8');
  const out = path.join(outDir, name);
  try {
    execFileSync(EDGE, [
      '--headless=new', '--disable-gpu', '--no-sandbox', '--hide-scrollbars',
      '--virtual-time-budget=8000',
      '--screenshot=' + out,
      '--window-size=1000,760',
      'file:///' + tmp.replace(/\\/g, '/')
    ], { stdio: 'ignore', timeout: 180000 });
    console.log('已生成 ' + out + '（' + fs.statSync(out).size + ' 字节）｜' + title);
  } finally {
    fs.unlinkSync(tmp);
  }
}

// 链：愚公移山 → 山高水长 → 长驱直入 → 入木三分 → 分秒必争 …
shoot('emotion_happy.png', ['山高水长', '长驱直入'], '答对 → 鼓励（happy）');
shoot('emotion_warn.png', ['山高水长', '长驱直入', '众志成城'], '首字不对 → 纠错（warn）');
shoot('emotion_think.png', ['山高水长', '山穷'], '长度不对 → 讲解（think）');
shoot('game_play.png', ['山高水长', '长驱直入', '入木三分', '分秒必争'], '完整一局（4 步接龙）');
// v3：夜灯配色（第 3 轮的氛围改动）
shoot('v3_night.png',
  ['山高水长', '长驱直入', '入木三分', '__switchTheme__'],
  'v3 夜灯配色 + 成语链 + 连击');
