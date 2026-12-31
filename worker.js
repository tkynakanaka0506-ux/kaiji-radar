// 使われ方の計測。画面は radar/ をそのまま出し、ここを通るのは /hit(数える)と /stats.json(回数を見る)だけ
// 残すのは「日付・機能の名前・回数」だけ。だれが・どの端末か・住所(IP)・閲覧の順番は受け取っても残さない
const NAMES = /^(?:new|again|from-(?:x|search|other|none)|top|guide|b|x|i|copy|csv|rss|fav|search|edinet|c\/[0-9A-Z]{4}|i\/E\d{5})$/;
// いたずらで保存先がふくらまないための上限(1日あたり)。無料枠の10万回より手前で止める
const HITS = 50000, KINDS = 5000, DAYS = 90;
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
      const names = [...new Set((await request.text()).slice(0, 200).split(" "))];
      if (!names.length || !names.every(name => NAMES.test(name))) return reply(400);
      return counter().fetch("https://counter/", { method: "POST", body: names.join(" ") });
    }
    if (url.pathname === "/stats.json") return request.method === "GET" ? counter().fetch("https://counter/") : reply(405);
    return env.ASSETS.fetch(request);
  },
};
