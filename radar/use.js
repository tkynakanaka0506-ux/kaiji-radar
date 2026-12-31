// 使われ方の計測(index.html と guide.html が読む)。機能の名前だけを /hit へ送る。名前・住所・端末の番号は送らない
// 「初めて/2回目以降」は、最後に来た日付をこの端末に残して見分ける。stats.html で「数えない」を選んだ端末は何も送らない
// 止まっても画面に影響しないこと。呼ぶ側は window.tally?.() と書く
window.tally = (...names) => {
  try { if (!localStorage.getItem('radar.mute')) navigator.sendBeacon('hit', names.join(' ')); } catch {}
};
(() => {
  const names = [], today = new Date().toLocaleDateString('sv');
  if (/\/guide(\.html)?$/.test(location.pathname)) names.push('guide');
  else if (!/^#(c\/|i\b|b$|x$)/.test(location.hash)) names.push('top'); // 会社や残り枠を直接開いたときは、index.html の側で数える
  try {
    const last = localStorage.getItem('radar.seen');
    if (last !== today) {
      localStorage.setItem('radar.seen', today);
      let host = ''; try { host = new URL(document.referrer).hostname; } catch {}
      names.push(last ? 'again' : 'new', 'from-' + (!host || host === location.hostname ? 'none' : /(^|\.)(t\.co|x\.com|twitter\.com)$/.test(host) ? 'x' : /(^|\.)(google|bing|yahoo|duckduckgo)\./.test(host) ? 'search' : 'other'));
    }
  } catch {}
  if (names.length) window.tally(...names);
})();
