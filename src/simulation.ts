import { NEW_REGIME_CAP_PASS, PASS_BY_YEAR, type PassYear } from './baremes.js';
import {
  computeExceptionalIncomeTax,
  computeOldRegimeExemption,
  type ExceptionalIncomeTax,
  type RuptureType,
} from './impot.js';
import { MAX_AMOUNT, toAmount } from './montants.js';
import { computeEmployerContribution, computeSocial, type EmployerContribution, type SocialResult } from './social.js';

/**
 * - `budget_2027` : le plafond de 1 PASS s'applique dès les versements de 2026.
 * - `censure_2026` : la rétroactivité est censurée, l'ancien régime subsiste pour 2026.
 *   Sans effet sur les versements de 2027.
 *
 * EN: whether the retroactive 2026 cap is upheld or struck down.
 */
export type Scenario = 'budget_2027' | 'censure_2026';

export interface SimulationInput {
  /** Année de versement : fixe le PASS applicable. / Payment year. */
  year: PassYear;
  type: RuptureType;
  scenario: Scenario;
  /** Indemnité totale brute. / Total gross indemnity. */
  total: number;
  /** Rémunération brute de l'année civile précédente. / Previous year gross pay. */
  annualSalary: number;
  /** Montant légal ou conventionnel de l'indemnité. / Statutory or agreement amount. */
  legalAmount: number;
  /** Revenu net imposable du foyer, hors indemnité. / Household taxable income. */
  householdIncome: number;
  /** Nombre de parts de quotient familial. / Household shares. */
  parts: number;
  /** Mandataire social. / Corporate officer. */
  isExecutive: boolean;
}

/**
 * Hypothèses communes aux exemples du README et aux tests : 55 000 € de salaire brut annuel,
 * 45 000 € de revenu net imposable, 1 part, 15 000 € d'indemnité légale.
 *
 * EN: reference assumptions shared by the README and the tests.
 */
export const REFERENCE_CASE: Readonly<Omit<SimulationInput, 'total'>> = {
  year: 2026,
  type: 'licenciement',
  scenario: 'budget_2027',
  annualSalary: 55_000,
  legalAmount: 15_000,
  householdIncome: 45_000,
  parts: 1,
  isExecutive: false,
};

export interface SimulationResult {
  /** Saisie après neutralisation des valeurs invalides. / Sanitised input. */
  input: SimulationInput;
  pass: number;
  /** Fraction exonérée d'impôt sur le revenu. */
  exemption: number;
  /** Fraction imposable, à porter case 0XX le cas échéant. */
  taxable: number;
  tax: ExceptionalIncomeTax;
  social: SocialResult;
  /** À la charge de l'employeur, hors net du salarié. */
  employerContribution: EmployerContribution;
  /** Net après CSG/CRDS et impôt au barème ordinaire. / Net without case 0XX. */
  netStandard: number;
  /** Net après CSG/CRDS et impôt avec la case 0XX. / Net with case 0XX. */
  net: number;
}

/**
 * Simulation complète, du brut au net. Montants en euros, non arrondis.
 *
 * EN: full gross-to-net simulation. Amounts in euros, unrounded.
 *
 * @example simulate({ ...REFERENCE_CASE, total: 65000 }).net // 55068
 */
export function simulate(raw: SimulationInput): SimulationResult {
  const input: SimulationInput = {
    ...raw,
    total: toAmount(raw.total, MAX_AMOUNT),
    annualSalary: toAmount(raw.annualSalary, MAX_AMOUNT),
    legalAmount: toAmount(raw.legalAmount, MAX_AMOUNT),
    householdIncome: toAmount(raw.householdIncome, MAX_AMOUNT),
    parts: Math.max(1, toAmount(raw.parts)),
  };
  const { total } = input;
  const pass = PASS_BY_YEAR[input.year];
  if (pass === undefined) throw new RangeError(`Année non prise en charge : ${String(input.year)} (2026 ou 2027)`);

  const oldExemption = computeOldRegimeExemption({ ...input, pass });
  const oldRegimeApplies = input.scenario === 'censure_2026' && input.year === 2026;
  const exemption = oldRegimeApplies ? oldExemption : Math.min(total, NEW_REGIME_CAP_PASS * pass);
  const taxable = total - exemption;

  const tax = computeExceptionalIncomeTax(input.householdIncome, taxable, input.parts);
  const social = computeSocial({ ...input, pass });
  const beforeTax = total - social.csgAmount;

  return {
    input,
    pass,
    exemption,
    taxable,
    tax,
    social,
    employerContribution: computeEmployerContribution({
      type: input.type,
      oldExemption,
      pass,
      fullLiability: social.fullLiability,
    }),
    netStandard: Math.max(0, beforeTax - tax.standard),
    net: Math.max(0, beforeTax - tax.quotient),
  };
}

export interface RetroactivityComparison {
  /** Rétroactivité validée. */
  upheld: SimulationResult;
  /** Rétroactivité censurée. */
  censored: SimulationResult;
  /** Net supplémentaire pour le salarié en cas de censure. */
  netGain: number;
}

/**
 * Compare les deux issues possibles de l'affaire 2026-919 DC pour une même indemnité.
 *
 * EN: compares both possible outcomes of constitutional case 2026-919 DC.
 */
export function compareRetroactivity(input: Omit<SimulationInput, 'scenario'>): RetroactivityComparison {
  const upheld = simulate({ ...input, scenario: 'budget_2027' });
  const censored = simulate({ ...input, scenario: 'censure_2026' });
  return { upheld, censored, netGain: censored.net - upheld.net };
}
