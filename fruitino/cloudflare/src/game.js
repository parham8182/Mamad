export const FRUITS = [
  ["توت‌فرنگی فسقلی", "🍓", "معمولی", 12, 22],
  ["گیلاس دوقلو", "🍒", "معمولی", 12, 22],
  ["سیب رئیس", "🍎", "معمولی", 12, 22],
  ["گوجه قهرکرده", "🍅", "معمولی", 12, 22],
  ["فلفل آتیشی", "🌶️", "معمولی", 12, 22],
  ["هندونه شکمو", "🍉", "معمولی", 12, 22],
  ["هلو مخملی", "🍑", "معمولی", 12, 22],
  ["پرتقال توپولی", "🍊", "معمولی", 12, 22],
  ["هویج فضول", "🥕", "معمولی", 12, 22],
  ["گلابی کج‌وکوله", "🍐", "معمولی", 12, 22],
  ["انبه لاکچری", "🥭", "نایاب", 35, 12],
  ["خربزه خجالتی", "🍈", "نایاب", 35, 12],
  ["آناناس تاجدار", "🍍", "نایاب", 35, 12],
  ["لیمو اخمو", "🍋", "نایاب", 35, 12],
  ["موز موزی", "🍌", "نایاب", 35, 12],
  ["ذرت دندون‌طلایی", "🌽", "نایاب", 35, 12],
  ["کاهو خواب‌آلود", "🥬", "نایاب", 35, 12],
  ["بادمجون فیلسوف", "🍆", "خیلی کمیاب", 90, 5],
  ["سیب سبز بداخلاق", "🍏", "خیلی کمیاب", 90, 5],
  ["انگور خوشه‌ای", "🍇", "خیلی کمیاب", 90, 5],
  ["کیوی پشمالو", "🥝", "خیلی کمیاب", 90, 5],
  ["خیار خونسرد", "🥒", "خیلی کمیاب", 90, 5],
  ["آووکادو پولدار", "🥑", "خیلی کمیاب", 90, 5],
  ["بروکلی رئیس‌جمهور", "🥦", "خیلی کمیاب", 90, 5],
  ["سیر خون‌آشام", "🧄", "افسانه‌ای", 300, 1],
  ["انگور کهکشانی", "🍇", "افسانه‌ای", 1000, 0.5]
].map(([name, emoji, rarity, price, weight]) => ({
  name, emoji, rarity, price, weight
}));

export const RARITY_ORDER = {
  "معمولی": 0,
  "نایاب": 1,
  "خیلی کمیاب": 2,
  "افسانه‌ای": 3
};

export function normalizeName(value) {
  return String(value ?? "")
    .replaceAll("ي", "ی")
    .replaceAll("ك", "ک")
    .trim()
    .replace(/\s+/g, " ")
    .toLocaleLowerCase("fa");
}

export function findFruit(name) {
  const target = normalizeName(name);
  return FRUITS.find(fruit => normalizeName(fruit.name) === target) ?? null;
}

export function parseCommand(text) {
  const value = String(text ?? "").trim();
  if (!value.startsWith("/")) return null;
  const [head, ...rest] = value.split(/\s+/);
  const command = head.split("@", 1)[0].toLocaleLowerCase("fa");
  return { command, argument: rest.join(" ").trim() };
}

export function chooseFruit(random = Math.random) {
  const total = FRUITS.reduce((sum, fruit) => sum + fruit.weight, 0);
  let roll = random() * total;
  for (const fruit of FRUITS) {
    roll -= fruit.weight;
    if (roll < 0) return fruit;
  }
  return FRUITS[FRUITS.length - 1];
}

export function describeFruit(fruit) {
  return `${fruit.emoji} **${fruit.name}** · ${fruit.rarity} · فروش: ${fruit.price} سکه`;
}
