/** Tableaux comparatifs dans le terminal : `pnpm run example`. */
import { REFERENCE_CASE, compareRetroactivity, simulate, type SimulationInput } from '../src/index.js';

const AMOUNTS = [30_000, 48_900, 65_000, 100_000, 150_000];

const integer = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR', maximumFractionDigits: 0 });
const cents = new Intl.NumberFormat('fr-FR', { style: 'currency', currency: 'EUR' });
/** Centimes affichés seulement s'il y en a. */
const eur = (n: number): string => (Math.abs(n - Math.round(n)) < 0.005 ? integer : cents).format(n);

const HEADERS = ['Indemnité', 'Imposable', 'IR ordinaire', 'IR case 0XX', 'Gain 0XX', 'CSG/CRDS', 'Net (avec 0XX)'];

function printTable(title: string, headers: string[], rows: string[][]): void {
  const widths = headers.map((h, i) => Math.max(h.length, ...rows.map((r) => r[i]?.length ?? 0)));
  const line = (cells: string[]) => cells.map((c, i) => c.padStart(widths[i] ?? 0)).join(' │ ');
  console.log(`\n${title}`);
  console.log(line(headers));
  console.log(widths.map((w) => '─'.repeat(w)).join('─┼─'));
  for (const row of rows) console.log(line(row));
}

function scenarioRows(change: Partial<SimulationInput>): string[][] {
  return AMOUNTS.map((total) => {
    const { taxable, tax, social, net } = simulate({ ...REFERENCE_CASE, ...change, total });
    const flag = social.amountBeyondSocialCap > 0 ? ' *' : '';
    return [total, taxable, tax.standard, tax.quotient, tax.saving, social.csgAmount, net].map((n, i) =>
      i === 6 ? eur(n) + flag : eur(n),
    );
  });
}

console.log('Indemnités de rupture : 2026 et 2027 comparés');
console.log(
  `Hypothèses : licenciement, salaire brut N-1 ${eur(REFERENCE_CASE.annualSalary)}, ` +
    `revenu net imposable ${eur(REFERENCE_CASE.householdIncome)}, ${REFERENCE_CASE.parts} part, ` +
    `indemnité légale ${eur(REFERENCE_CASE.legalAmount)}.`,
);

printTable('① Versée en 2026, budget 2027 appliqué (1 PASS = 48 060 €)', HEADERS, scenarioRows({}));
printTable('② Versée en 2026, rétroactivité censurée (ancien régime)', HEADERS, scenarioRows({ scenario: 'censure_2026' }));
printTable('③ Versée en 2027 (1 PASS = 48 900 €)', HEADERS, scenarioRows({ year: 2027 }));
printTable(
  '④ Enjeu de la décision 2026-919 DC pour une indemnité versée en 2026',
  ['Indemnité', 'Net si validée', 'Net si censurée', 'Écart'],
  AMOUNTS.map((total) => {
    const { upheld, censored, netGain } = compareRetroactivity({ ...REFERENCE_CASE, total });
    return [total, upheld.net, censored.net, netGain].map(eur);
  }),
);

console.log('\n* Au-delà de 2 PASS, des cotisations sociales s\'ajoutent : elles ne sont pas déduites ici.');
console.log('CSG/CRDS : régime des ruptures prenant effet au plus tard le 31 décembre 2026.');
console.log('Estimation indépendante, sans valeur de conseil fiscal ou juridique.');
