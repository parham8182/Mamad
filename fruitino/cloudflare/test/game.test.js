import test from "node:test";
import worker from "../src/index.js";
import assert from "node:assert/strict";
import {
  FRUITS,
  chooseFruit,
  findFruit,
  normalizeName,
  parseCommand
} from "../src/game.js";

test("the wheel contains all 26 fruit entries", () => {
  assert.equal(FRUITS.length, 26);
  assert.equal(new Set(FRUITS.map(f => f.name)).size, 26);
});

test("galactic grape is legendary and has highest sell value", () => {
  const fruit = findFruit("انگور کهکشانی");
  assert.ok(fruit);
  assert.equal(fruit.rarity, "افسانه‌ای");
  assert.equal(fruit.price, 1000);
});

test("Persian and Arabic keyboard variants are normalized", () => {
  assert.equal(normalizeName("موز موزی"), normalizeName("موز موزی"));
  assert.equal(normalizeName("كيــوی"), normalizeName("کیــوی"));
});

test("commands support bot mentions and Persian arguments", () => {
  assert.deepEqual(parseCommand("/فروش@FruitinoBot موز موزی"), {
    command: "/فروش",
    argument: "موز موزی"
  });
});

test("wheel selection always returns one of the defined fruits", () => {
  assert.ok(FRUITS.includes(chooseFruit(() => 0)));
  assert.ok(FRUITS.includes(chooseFruit(() => 0.999999)));
});


test("health endpoint reports a missing Bale token without exposing secrets", async () => {
  const db = {
    prepare() {
      return { first: async () => ({ name: "players" }) };
    }
  };
  const response = await worker.fetch(
    new Request("https://fruitino.example/health"),
    { DB: db }
  );
  const body = await response.json();
  assert.equal(response.status, 503);
  assert.deepEqual(body, {
    ok: false,
    worker: "online",
    baleBotTokenConfigured: false,
    d1Bound: true,
    databaseReady: true
  });
  assert.equal(JSON.stringify(body).includes("test-secret"), false);
});

test("health endpoint is successful only when token and database are configured", async () => {
  const db = {
    prepare() {
      return { first: async () => ({ name: "players" }) };
    }
  };
  const response = await worker.fetch(
    new Request("https://fruitino.example/health"),
    { BALE_BOT_TOKEN: "test-secret", DB: db }
  );
  const body = await response.json();
  assert.equal(response.status, 200);
  assert.equal(body.ok, true);
  assert.equal(body.baleBotTokenConfigured, true);
  assert.equal(body.databaseReady, true);
  assert.equal(JSON.stringify(body).includes("test-secret"), false);
});
