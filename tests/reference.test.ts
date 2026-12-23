/** Cas chiffrés publiés dans le README, au centime près. */
import { describe, expect, it } from 'vitest';
import { REFERENCE_CASE, compareRetroactivity, computeLegalIndemnity, simulate } from '../src/index.js';

describe('65 000 € versés en 2026', () => {
  const { upheld, censored, netGain } = compareRetroactivity({ ...REFERENCE_CASE, total: 65_000 });

  it('laisse 55 068 € si le budget 2027 est validé', () => {
    expect(upheld.taxable).toBe(16_940);
    expect(upheld.social.csgAmount).toBeCloseTo(4_850, 6);
    expect(upheld.tax.quotient).toBeCloseTo(5_082, 6);
    expect(upheld.net).toBeCloseTo(55_068, 6);
  });

  it('laisse 60 150 € si la rétroactivité est censurée, soit 5 082 € de plus', () => {
    expect(censored.taxable).toBe(0);
    expect(censored.net).toBeCloseTo(60_150, 6);
    expect(netGain).toBeCloseTo(5_082, 6);
  });

  it('ne tire aucun gain de la case 0XX : tout reste dans la tranche à 30 %', () => {
    expect(upheld.tax.saving).toBeCloseTo(0, 6);
  });
});

describe('100 000 €', () => {
  it('versés en 2026 : la case 0XX économise 1 155,22 €', () => {
    const { taxable, tax, social, net, netStandard } = simulate({ ...REFERENCE_CASE, total: 100_000 });
    expect(taxable).toBe(51_940);
    expect(tax.standard).toBeCloseTo(16_737.22, 6);
    expect(tax.quotient).toBeCloseTo(15_582, 6);
    expect(tax.saving).toBeCloseTo(1_155.22, 6);
    expect(social.csgAmount).toBeCloseTo(8_245, 6);
    expect(net).toBeCloseTo(76_173, 6);
    expect(net - netStandard).toBeCloseTo(1_155.22, 6);
  });

  it('versés en 2027 : 76 425 € net, dont 1 062,82 € (1 063 € arrondis) grâce à la case 0XX', () => {
    const { taxable, tax, net } = simulate({ ...REFERENCE_CASE, year: 2027, total: 100_000 });
    expect(taxable).toBe(51_100);
    expect(net).toBeCloseTo(76_425, 6);
    expect(tax.saving).toBeCloseTo(1_062.82, 6);
    expect(Math.round(tax.saving)).toBe(1_063);
  });
});

describe('indemnité légale (art. R1234-1 et R1234-2)', () => {
  const amount = (years: number, months = 0, salary12 = 3_000, salary3 = 0) =>
    computeLegalIndemnity({ salary12, salary3, years, months }).amount;

  it('est nulle à 7 mois et due à partir de 8 mois', () => {
    expect(computeLegalIndemnity({ salary12: 4_500, years: 0, months: 7 })).toMatchObject({ eligible: false, amount: 0 });
    expect(amount(0, 8)).toBeCloseTo(500, 6);
  });

  it('atteint 14 250 € pour 12 ans à 4 500 €', () => {
    expect(amount(12, 0, 4_500)).toBeCloseTo(14_250, 6);
  });

  it('passe de 1/4 à 1/3 de mois au-delà de 10 ans, au prorata des mois', () => {
    expect(amount(10)).toBeCloseTo(7_500, 6);
    expect(amount(9, 6)).toBeCloseTo(7_125, 6);
    expect(amount(10, 6)).toBeCloseTo(8_000, 6);
  });

  it('retient la moyenne de salaire la plus favorable', () => {
    expect(amount(10, 0, 3_000, 3_600)).toBeCloseTo(9_000, 6);
    expect(amount(10, 0, 3_000, 2_400)).toBeCloseTo(7_500, 6);
  });
});
