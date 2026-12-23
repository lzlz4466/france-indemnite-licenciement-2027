import { BAREMES, OLD_REGIME_CAP_PASS, QUOTIENT_DIVISOR, TAX_BRACKETS_2027 } from './baremes.js';
import { toAmount } from './montants.js';

/** Mode de rupture du contrat de travail. / Type of termination. */
export type RuptureType = 'licenciement' | 'rupture_conventionnelle' | 'pse';

/**
 * Impôt brut du foyer au barème 2027, avant décote, réductions et crédits d'impôt,
 * et sans plafonnement des effets du quotient familial.
 *
 * EN: gross household income tax, before rebates, credits and the family quotient cap.
 */
export function computeIncomeTax(taxableIncome: number, parts = 1): number {
  const shares = Math.max(1, toAmount(parts));
  const perShare = toAmount(taxableIncome) / shares;
  let tax = 0;
  TAX_BRACKETS_2027.forEach(({ from, rate }, i) => {
    const upper = TAX_BRACKETS_2027[i + 1]?.from ?? Infinity;
    if (perShare > from) tax += (Math.min(perShare, upper) - from) * rate;
  });
  return tax * shares;
}

export interface ExceptionalIncomeTax {
  /** Supplément d'impôt au barème ordinaire. / Extra tax without case 0XX. */
  standard: number;
  /** Supplément d'impôt avec le système du quotient. / Extra tax with case 0XX. */
  quotient: number;
  /** Économie procurée par la case 0XX, jamais négative. / Tax saved by case 0XX. */
  saving: number;
}

/**
 * Supplément d'impôt dû sur un revenu exceptionnel, avec et sans case 0XX
 * (formulaire 2042 C, CGI art. 163-0 A) : `4 × (IR(R + I/4) - IR(R))`.
 *
 * La fonction ne vérifie pas les conditions d'accès au système du quotient.
 *
 * EN: extra tax on a one-off income, with and without the quotient system. Eligibility is not checked.
 *
 * @param household R, revenu net imposable ordinaire du foyer.
 * @param exceptional I, fraction imposable de l'indemnité.
 */
export function computeExceptionalIncomeTax(household: number, exceptional: number, parts = 1): ExceptionalIncomeTax {
  const income = toAmount(household);
  const extra = toAmount(exceptional);
  const base = computeIncomeTax(income, parts);
  const standard = computeIncomeTax(income + extra, parts) - base;
  const quotient = QUOTIENT_DIVISOR * (computeIncomeTax(income + extra / QUOTIENT_DIVISOR, parts) - base);
  return { standard, quotient, saving: Math.max(0, standard - quotient) };
}

export interface OldRegimeInput {
  type: RuptureType;
  /** Indemnité totale brute. / Total gross indemnity. */
  total: number;
  /** Rémunération brute de l'année civile précédente. / Previous year gross pay. */
  annualSalary: number;
  /** Montant légal ou conventionnel. / Statutory or collective agreement amount. */
  legalAmount: number;
  /** Valeur du PASS applicable. */
  pass: number;
}

/**
 * Fraction exonérée d'impôt sous l'ancien régime (CGI art. 80 duodecies) : la plus élevée
 * de trois limites, dont deux bornées à 6 PASS. Un PSE est exonéré en totalité.
 *
 * EN: income tax exemption under the pre-2027-budget rules.
 */
export function computeOldRegimeExemption({ type, total, annualSalary, legalAmount, pass }: OldRegimeInput): number {
  const rules = BAREMES.exoneration_impot.ancien_regime;
  if (type === 'pse' && rules.pse_exonere_en_totalite) return total;
  const cap = OLD_REGIME_CAP_PASS * pass;
  const bySalary = Math.min(rules.multiple_remuneration_annuelle * annualSalary, cap);
  const byShare = Math.min(rules.fraction_indemnite_totale * total, cap);
  return Math.min(total, Math.max(legalAmount, bySalary, byShare));
}
