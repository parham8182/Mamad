import test from "node:test";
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
