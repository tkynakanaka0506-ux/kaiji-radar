// worker.js(使われ方の計測)の確認。tests/test_radar.py が node で動かす
import assert from "node:assert/strict";
import worker, { Counter } from "../worker.js";

const saved = new Map(), storage = {
  get: async key => structuredClone(saved.get(key)), put: async (key, value) => void saved.set(key, structuredClone(value)),
  list: async ({ prefix, limit }) => new Map([...saved].filter(([k]) => k.startsWith(prefix)).sort().reverse().slice(0, limit)) };
let now = Date.parse("2027-01-04T14:59:00Z"); // 日本では 23:59
const counter = new Counter({ storage }, {}, () => now);
const env = { ASSETS: { fetch: async () => new Response("page") }, COUNTER: { idFromName: name => name, get: () => ({ fetch: (url, init) => counter.fetch(new Request(url, init)) }) } };
const at = "https://radar.example", hit = (body, headers = { Origin: at }, method = "POST") => worker.fetch(new Request(at + "/hit", { method, headers, ...(method === "POST" && { body }) }), env);
const stats = async () => (await (await worker.fetch(new Request(at + "/stats.json"), env)).json()).days;

assert.deepEqual(await stats(), {});
assert.equal((await hit("top new from-x")).status, 204);
assert.equal((await hit("c/7203")).status, 204);
assert.equal((await hit("top top")).status, 204); // 1回の中の重なりは1回
now += 2 * 6e4; // 日本の日付が変わる
assert.equal((await hit("i/E36104")).status, 204);
assert.deepEqual(await stats(), { "2027-01-05": { names: { "i/E36104": 1 }, full: false }, "2027-01-04": { names: { top: 2, new: 1, "from-x": 1, "c/7203": 1 }, full: false } });

const before = JSON.stringify(await stats());
for (const bad of ["", "unknown", "top <script>", "c/72", "__proto__", "constructor", "a".repeat(5000)]) assert.equal((await hit(bad)).status, 400, bad);
assert.equal((await hit("top", {})).status, 403); // ほかのサイトや、画面を通さない送り方
assert.equal((await hit("top", { Origin: "https://other.example" })).status, 403);
assert.equal((await hit("", { Origin: at }, "GET")).status, 405);
assert.equal(JSON.stringify(await stats()), before);

saved.set("d:2027-01-05", { total: 50000, names: { top: 50000 } }); // 上限に届いたら増やさず、届いたことを伝える
assert.equal((await hit("top")).status, 204);
assert.deepEqual((await stats())["2027-01-05"], { names: { top: 50000 }, full: true });
assert.equal(await (await worker.fetch(new Request(at + "/data.json"), env)).text(), "page"); // ほかの宛先は画面をそのまま出す
console.log("ok");
