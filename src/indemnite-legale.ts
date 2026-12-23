import { BAREMES } from './baremes.js';
import { MAX_AMOUNT, toAmount } from './montants.js';

const { anciennete_minimale_mois, seuil_annees, fraction_jusqu_au_seuil, fraction_au_dela_du_seuil } =
  BAREMES.indemnite_legale;

const MAX_YEARS = 60;
const MAX_EXTRA_MONTHS = 11;

export interface LegalIndemnityInput {
  /** Salaire mensuel brut moyen des 12 derniers mois. / 12-month average gross salary. */
  salary12: number;
  /** Salaire mensuel brut moyen des 3 derniers mois, primes proratisées. / 3-month average. */
  salary3?: number;
  /** Années complètes d'ancienneté. / Full years of service. */
  years: number;
  /** Mois complets au-delà des années (0 à 11). / Extra full months. */
  months?: number;
}

export interface LegalIndemnityResult {
  /** Faux si l'ancienneté est inférieure à 8 mois. */
  eligible: boolean;
  totalMonths: number;
  /** Salaire retenu : la plus favorable des deux moyennes (art. R1234-4). */
  referenceSalary: number;
  /** Indemnité légale brute minimale, en euros. */
  amount: number;
}

/**
 * Indemnité légale de licenciement (Code du travail, art. L1234-9, R1234-1, R1234-2, R1234-4) :
 * 1/4 de mois de salaire par année jusqu'à 10 ans, 1/3 au-delà, prorata des mois complets.
 *
 * EN: French statutory severance pay, before tax and social levies.
 *
 * @example computeLegalIndemnity({ salary12: 4500, years: 12 }).amount // 14250
 */
export function computeLegalIndemnity(input: LegalIndemnityInput): LegalIndemnityResult {
  const referenceSalary = Math.max(toAmount(input.salary12, MAX_AMOUNT), toAmount(input.salary3, MAX_AMOUNT));
  const totalMonths =
    Math.floor(toAmount(input.years, MAX_YEARS)) * 12 + Math.floor(toAmount(input.months, MAX_EXTRA_MONTHS));
  const eligible = totalMonths >= anciennete_minimale_mois;

  const monthsBelow = Math.min(totalMonths, seuil_annees * 12);
  const monthsAbove = totalMonths - monthsBelow;
  const monthsOfSalary =
    ((monthsBelow * fraction_jusqu_au_seuil.numerateur) / fraction_jusqu_au_seuil.denominateur +
      (monthsAbove * fraction_au_dela_du_seuil.numerateur) / fraction_au_dela_du_seuil.denominateur) /
    12;

  return {
    eligible,
    totalMonths,
    referenceSalary,
    amount: eligible ? Math.min(MAX_AMOUNT, referenceSalary * monthsOfSalary) : 0,
  };
}
