/** Fige les valeurs officielles et vérifie que le code expose bien celles du JSON. */
import { readFileSync } from 'node:fs';
import { describe, expect, it } from 'vitest';
import * as engine from '../src/index.js';

const raw = readFileSync(new URL('../data/baremes-2026-2027.json', import.meta.url), 'utf8');
const data = JSON.parse(raw) as typeof engine.BAREMES;

const OFFICIAL_HOSTS = [
  'legifrance.gouv.fr',
  'impots.gouv.fr',
  'urssaf.fr',
  'assemblee-nationale.fr',
  'conseil-constitutionnel.fr',
];

describe('data/baremes-2026-2027.json', () => {
  it('alimente toutes les constantes du moteur', () => {
    expect(engine.BAREMES).toEqual(data);
    expect(engine.PASS_BY_YEAR).toEqual({ 2026: 48_060, 2027: 48_900 });
    expect(engine.TAX_BRACKETS_2027).toEqual([
      { from: 0, rate: 0 },
      { from: 11_855, rate: 0.11 },
      { from: 30_230, rate: 0.3 },
      { from: 86_438, rate: 0.41 },
      { from: 185_919, rate: 0.45 },
    ]);
    expect(engine).toMatchObject({
      CSG_CRDS_RATE: 0.097,
      EMPLOYER_CONTRIBUTION_RATE: 0.4,
      QUOTIENT_DIVISOR: 4,
      NEW_REGIME_CAP_PASS: 1,
      OLD_REGIME_CAP_PASS: 6,
      SOCIAL_EXEMPTION_PASS: 2,
      EXECUTIVE_FULL_LIABILITY_PASS: 5,
      FULL_LIABILITY_PASS: 10,
    });
  });

  it('reste cohérent : PASS = 12 mensualités, CSG + CRDS = taux global', () => {
    for (const { annuel, mensuel } of Object.values(data.pass)) expect(annuel).toBe(12 * mensuel);
    const { taux, taux_csg, taux_crds } = data.social.csg_crds;
    expect(taux_csg + taux_crds).toBeCloseTo(taux, 10);
  });

  it('ne cite que des sites officiels', () => {
    const hosts = [...raw.matchAll(/https:\/\/([^/"]+)/g)].map((m) => m[1] ?? '');
    expect(hosts.length).toBeGreaterThan(10);
    for (const host of hosts) expect(OFFICIAL_HOSTS.some((o) => host === o || host.endsWith(`.${o}`)), host).toBe(true);
  });

  it("n'annonce aucune date de décision tant que l'affaire 2026-919 DC est en instance", () => {
    expect(data.etat_legislatif.plf_2027).toMatchObject({ statut_affaire: 'en instance', date_decision: null });
    expect(data.systeme_du_quotient.periode_declaration).toBe('avril 2027');
  });
});
