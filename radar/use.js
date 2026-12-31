// 使われ方の計測(index.html と guide.html が読む)。機能の名前だけを /hit へ送る。名前・住所・端末の番号は送らない
// 画面に触れる(指・マウス・キー)までは送らず、ためておく。画面を開くだけの自動巡回を、人の来訪として数えないため
// 「初めて/2回目以降」は、最後に来た日付をこの端末に残して見分ける。stats.html で「数えない」を選んだ端末は何も送らない
// 止まっても画面に影響しないこと。呼ぶ側は window.tally?.() と書く
(() => {
  let wait = [];
  const send = names => { try { if (names.length && !localStorage.getItem('radar.mute')) navigator.sendBeacon('hit', names.join(' ')); } catch {} };
  window.tally = (...names) => { wait ? wait.push(...names) : send(names); };
  if (/\/guide(\.html)?$/.test(location.pathname)) wait.push('guide');
  else if (!/^#(c\/|i\b|b$|x$)/.test(location.hash)) wait.push('top'); // 会社や残り枠を直接開いたときは、index.html の側で数える
  const signs = ['pointerdown', 'pointermove', 'touchstart', 'wheel', 'keydown'];
  const touched = () => {
    for (const s of signs) removeEventListener(s, touched);
    const names = wait; wait = null;
    if (navigator.webdriver) return void (window.tally = () => {}); // 自動操作のブラウザ
    try {
      const today = new Date().toLocaleDateString('sv'), last = localStorage.getItem('radar.seen');
      if (last !== today) {
        localStorage.setItem('radar.seen', today);
        let host = ''; try { host = new URL(document.referrer).hostname; } catch {}
        names.push(last ? 'again' : 'new', 'from-' + (!host || host === location.hostname ? 'none' : /(^|\.)(t\.co|x\.com|twitter\.com)$/.test(host) ? 'x' : /(^|\.)(google|bing|yahoo|duckduckgo)\./.test(host) ? 'search' : 'other'));
      }
    } catch {}
    send(names.slice(-12));
  };
  for (const s of signs) addEventListener(s, touched, { passive: true });
})();
