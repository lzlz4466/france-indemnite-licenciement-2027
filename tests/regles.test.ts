/** Règles fiscales et sociales, seuils et robustesse des saisies. */
import { describe, expect, it } from 'vitest';
import {
  REFERENCE_CASE,
  compareRetroactivity,
  computeExceptionalIncomeTax,
  computeIncomeTax,
  computeOldRegimeExemption,
  simulate,
  toAmount,
  type PassYear,
  type SimulationInput,
} from '../src/index.js';

const PASS = 48_060;
const run = (total: number, change: Partial<SimulationInput> = {}) => simulate({ ...REFERENCE_CASE, ...change, total });

describe('plafond de 1 PASS', () => {
  it.each([
    [2026, 48_060],
    [2027, 48_900],
  ] as const)('en %i, exonère %i € et impose le premier euro au-delà', (year, pass) => {
    expect(run(pass, { year }).taxable).toBe(0);
    expect(run(pass + 1, { year }).taxable).toBe(1);
  });

  it("ne dépend pas du scénario de censure pour un versement de 2027", () => {
    expect(run(100_000, { year: 2027, scenario: 'censure_2026' }).net).toBe(run(100_000, { year: 2027 }).net);
  });
});

describe('PSE', () => {
  it("passe d'une exonération totale à 1 PASS", () => {
    const { upheld, censored, netGain } = compareRetroactivity({ ...REFERENCE_CASE, type: 'pse', total: 400_000 });
    expect(censored).toMatchObject({ exemption: 400_000, taxable: 0 });
    expect(censored.tax.quotient).toBe(0);
    expect(upheld).toMatchObject({ exemption: 48_060, taxable: 351_940 });
    expect(netGain).toBeCloseTo(upheld.tax.quotient, 6);
  });
});

describe('ancien régime (CGI art. 80 duodecies)', () => {
  const exempt = (total: number, annualSalary: number, legalAmount: number) =>
    computeOldRegimeExemption({ type: 'licenciement', total, annualSalary, legalAmount, pass: PASS });

  it('retient la plus élevée des trois limites', () => {
    expect(exempt(100_000, 30_000, 20_000)).toBe(60_000); // 2 × salaire annuel
    expect(exempt(100_000, 20_000, 20_000)).toBe(50_000); // 50 % de l'indemnité
    expect(exempt(100_000, 20_000, 70_000)).toBe(70_000); // légale ou conventionnelle
  });

  it('borne à 6 PASS les deux premières limites, pas le montant légal', () => {
    expect(exempt(700_000, 200_000, 20_000)).toBe(288_360);
    expect(exempt(700_000, 10_000, 20_000)).toBe(288_360);
    expect(exempt(700_000, 200_000, 300_000)).toBe(300_000);
  });

  it('ne dépasse jamais le montant versé', () => {
    expect(exempt(30_000, 55_000, 50_000)).toBe(30_000);
  });
});

describe('barème 2027 et système du quotient', () => {
  it.each([
    [11_855, 0],
    [30_230, 2_021.25],
    [86_438, 18_883.65],
    [185_919, 59_670.86],
    [200_000, 66_007.31],
  ])('impôt sur %i € = %d €', (income, tax) => {
    expect(computeIncomeTax(income)).toBeCloseTo(tax, 6);
  });

  it('applique le quotient familial', () => {
    expect(computeIncomeTax(90_000, 2)).toBeCloseTo(2 * computeIncomeTax(45_000), 6);
  });

  it('réduit l\'impôt quand l\'indemnité franchit une tranche', () => {
    expect(computeExceptionalIncomeTax(25_000, 40_000).saving).toBeCloseTo(2_981.1, 6);
  });
});

describe('CSG/CRDS et seuils sociaux', () => {
  it('prélève 9,70 % sans abattement de 1,75 %', () => {
    expect(run(65_000).social.csgBase).toBe(50_000);
    expect(run(65_000).social.csgAmount).toBeCloseTo(4_850, 6);
  });

  it('limite la part exclue à 2 PASS', () => {
    expect(run(150_000, { legalAmount: 120_000 }).social).toMatchObject({ csgExemption: 96_120, csgBase: 53_880 });
  });

  it('signale le dépassement de 2 PASS, pas 2 PASS pile', () => {
    expect(run(2 * PASS).social.alert).toBe('aucune');
    expect(run(2 * PASS + 1).social).toMatchObject({ alert: 'plus_2_pass', amountBeyondSocialCap: 1 });
  });

  it('assujettit tout dès le premier euro au-delà de 10 PASS', () => {
    expect(run(10 * PASS).social.fullLiability).toBe(false);
    expect(run(10 * PASS + 1).social).toMatchObject({ alert: 'plus_10_pass', csgExemption: 0, csgBase: 480_601 });
  });

  it('abaisse ce seuil à 5 PASS pour un mandataire social', () => {
    const total = 5 * PASS + 1;
    expect(run(5 * PASS, { isExecutive: true }).social.fullLiability).toBe(false);
    expect(run(total, { isExecutive: true }).social).toMatchObject({ alert: 'plus_5_pass_mandataire', csgBase: total });
    expect(run(total).social.fullLiability).toBe(false);
  });
});

describe('contribution patronale de 40 %', () => {
  const contribution = (total: number, type: SimulationInput['type'] = 'rupture_conventionnelle') =>
    run(total, { type }).employerContribution;

  it('porte sur la part exclue des cotisations, dans la limite de 2 PASS', () => {
    expect(contribution(30_000).amount).toBeCloseTo(12_000, 6);
    expect(contribution(150_000).base).toBe(96_120);
    expect(contribution(500_000).amount).toBe(0);
  });

  it('ne vise que la rupture conventionnelle et ne réduit pas le net du salarié', () => {
    expect(contribution(65_000, 'licenciement').amount).toBe(0);
    expect(contribution(65_000, 'pse').amount).toBe(0);
    expect(run(65_000, { type: 'rupture_conventionnelle' }).net).toBe(run(65_000).net);
  });
});

describe('robustesse des saisies', () => {
  it('ramène à 0 toute valeur invalide', () => {
    expect(['', 'abc', -5, NaN, Infinity, null, undefined].map((v) => toAmount(v))).toEqual([0, 0, 0, 0, 0, 0, 0]);
    expect(toAmount('12.5')).toBe(12.5);
    expect(toAmount(500, 100)).toBe(100);
  });

  it('ne produit jamais de NaN ni de net négatif', () => {
    for (const bad of [NaN, -1, Infinity]) {
      const sim = simulate({ ...REFERENCE_CASE, total: bad, annualSalary: bad, legalAmount: bad, householdIncome: bad, parts: bad });
      expect(sim.net).toBe(0);
      expect(sim.input.parts).toBe(1);
    }
  });

  it('refuse une année hors barème', () => {
    expect(() => run(65_000, { year: 2025 as PassYear })).toThrow(RangeError);
  });
});
