// 使われ方の計測。画面は radar/ をそのまま出し、ここを通るのは /hit(数える)と /stats.json(回数を見る)だけ
// 残すのは「日付・機能の名前・回数」だけ。だれが・どの端末か・住所(IP)・閲覧の順番は受け取っても残さない
// 回数を見るには合言葉が要る。Cloudflareの管理画面で STATS_KEY という名前の Secret に入れる(このファイルには書かない)。無い間は、だれにも見せない
// 無料枠(1日10万回)を使い切ったとき止まるのは、この2つの宛先だけ。画面とデータはここを通らないので影響しない
const NAMES = /^(?:new|again|from-(?:x|search|other|none)|top|guide|b|x|i|copy|csv|rss|fav|search|edinet|c\/[0-9A-Z]{4}|i\/E\d{5})$/;
// いたずらで保存先がふくらまないための上限(1日あたり)。無料枠の10万回より手前で止める
const HITS = 50000, KINDS = 5000, DAYS = 90;
const KEY = 16; // 合言葉の最低の長さ。短いと、総当たりで当てられる
// 名乗っている自動巡回は数えない。名乗らないものは、use.js が「画面に触れるまで送らない」ことで外す
const ROBOT = /bot|crawl|spider|slurp|preview|scan|monitor|headless|lighthouse|python|curl|wget|axios|okhttp|go-http|java\/|facebookexternalhit/i;
const digest = async text => new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)));
async function same(a, b) { const [x, y] = await Promise.all([digest(a), digest(b)]); return x.reduce((d, v, i) => d | v ^ y[i], 0) === 0; } // 何文字目まで合ったかを、かかった時間から読まれない比べ方
const day = now => new Date(now + 9 * 36e5).toISOString().slice(0, 10); // 日本の日付
const reply = (status, body = null, type) => new Response(body, { status, headers: { "X-Content-Type-Options": "nosniff", "Cache-Control": "no-store", ...(type && { "Content-Type": type }) } });

export class Counter {
  constructor(ctx, env, now = Date.now) { this.storage = ctx.storage; this.now = now; }
  async fetch(request) {
    if (request.method === "POST") {
      const names = (await request.text()).split(" "), key = "d:" + day(this.now());
      const book = await this.storage.get(key) || { total: 0, names: {} };
      if (book.total >= HITS) return reply(204);
      for (const name of names) if (name in book.names || Object.keys(book.names).length < KINDS) book.names[name] = (book.names[name] || 0) + 1;
      book.total++;
      await this.storage.put(key, book);
      return reply(204);
    }
    const days = {};
    for (const [key, book] of await this.storage.list({ prefix: "d:", reverse: true, limit: DAYS })) days[key.slice(2)] = { names: book.names, full: book.total >= HITS };
    return reply(200, JSON.stringify({ days }), "application/json; charset=utf-8");
  }
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url), counter = () => env.COUNTER.get(env.COUNTER.idFromName("all"));
    if (url.pathname === "/hit") {
      if (request.method !== "POST") return reply(405);
      if (request.headers.get("Origin") !== url.origin) return reply(403); // ほかのサイトからは数えない
      const agent = request.headers.get("User-Agent");
      if (!agent || ROBOT.test(agent)) return reply(204);
      const names = [...new Set((await request.text()).slice(0, 200).split(" "))];
      if (!names.length || !names.every(name => NAMES.test(name))) return reply(400);
      return counter().fetch("https://counter/", { method: "POST", body: names.join(" ") });
    }
    if (url.pathname === "/stats.json") {
      if (request.method !== "GET") return reply(405);
      if ((env.STATS_KEY || "").length < KEY) return reply(503);
      return await same(request.headers.get("Authorization") || "", "Bearer " + encodeURIComponent(env.STATS_KEY.trim())) ? counter().fetch("https://counter/") : reply(401);
    }
    return env.ASSETS.fetch(request);
  },
};
