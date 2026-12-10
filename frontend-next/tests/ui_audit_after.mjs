import { chromium } from 'playwright';
import fs from 'node:fs';

const browser = await chromium.launch({ headless: true });
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
const errors = [];
page.on('console', msg => { if (msg.type() === 'error') errors.push(`console: ${msg.text()}`); });
page.on('pageerror', err => errors.push(`pageerror: ${err.message}`));

await page.goto('http://localhost:3000/login', { waitUntil: 'domcontentloaded', timeout: 120000 });
await page.getByLabel(/usuário|usuario/i).fill('admin');
await page.getByRole('textbox', { name: /senha/i }).fill('admin123');
await page.getByRole('button', { name: /entrar/i }).click();
await page.waitForTimeout(10000);

const routes = [
  ['detalhes', '/detalhes?id=COLH-01'],
  ['can-corte', '/can/COLH-01/corte'],
  ['can-transbordo', '/can/COLH-01/transbordo'],
  ['can-picador', '/can/COLH-01/picador'],
  ['prescricao-normal', '/maquinas/COLH-01/prescricao'],
  ['decisoes', '/decisoes'],
];
for (const [name, path] of routes) {
  await page.goto(`http://localhost:3000${path}`, { waitUntil: 'domcontentloaded', timeout: 120000 });
  await page.waitForTimeout(5000);
  const text = await page.locator('body').innerText();
  fs.writeFileSync(`../artifacts/${name}-authenticated.txt`, text);
  await page.screenshot({ path: `../artifacts/${name}-authenticated.png`, fullPage: true });
  console.log(JSON.stringify({ name, path, title: await page.title(), hasUnavailable: /em breve|indisponível/i.test(text), hasNormal: /normal/i.test(text), chars: text.length }));
}

const prescription = await page.evaluate(async () => (await fetch('/api/prescricoes/COLH-01/')).json());
console.log(JSON.stringify({ prescription: { status: prescription.status, metricas: prescription.metricas, motivos: prescription.motivos } }));
console.log(JSON.stringify({ errors }));
await browser.close();
