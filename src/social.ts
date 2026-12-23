import {
  CSG_CRDS_RATE,
  EMPLOYER_CONTRIBUTION_RATE,
  EXECUTIVE_FULL_LIABILITY_PASS,
  FULL_LIABILITY_PASS,
  SOCIAL_EXEMPTION_PASS,
} from './baremes.js';
import type { RuptureType } from './impot.js';

/** Seuil social franchi, du moins au plus lourd. / Social threshold crossed. */
export type SocialAlert = 'aucune' | 'plus_2_pass' | 'plus_5_pass_mandataire' | 'plus_10_pass';

export interface SocialInput {
  /** Indemnité totale brute. */
  total: number;
  /** Montant légal ou conventionnel, exclu de l'assiette de CSG/CRDS. */
  legalAmount: number;
  /** Valeur du PASS applicable. */
  pass: number;
  /** Mandataire social : le seuil d'assujettissement intégral tombe de 10 à 5 PASS. */
  isExecutive: boolean;
}

export interface SocialResult {
  alert: SocialAlert;
  /** Vrai si l'indemnité est assujettie dès le premier euro. / Liable from the first euro. */
  fullLiability: boolean;
  csgExemption: number;
  csgBase: number;
  /** CSG/CRDS à 9,70 %, en euros. */
  csgAmount: number;
  /**
   * Fraction au-delà de 2 PASS, soumise en plus aux cotisations sociales.
   * Ces cotisations ne sont PAS calculées par ce moteur.
   */
  amountBeyondSocialCap: number;
}

/**
 * CSG/CRDS et seuils sociaux, selon le régime applicable aux ruptures prenant effet
 * au plus tard le 31 décembre 2026.
 *
 * EN: CSG/CRDS levies and social thresholds, under the rules for terminations effective by 31 Dec 2026.
 */
export function computeSocial({ total, legalAmount, pass, isExecutive }: SocialInput): SocialResult {
  const socialCap = SOCIAL_EXEMPTION_PASS * pass;
  const fullLiability = total > (isExecutive ? EXECUTIVE_FULL_LIABILITY_PASS : FULL_LIABILITY_PASS) * pass;
  const csgExemption = fullLiability ? 0 : Math.min(total, legalAmount, socialCap);
  const csgBase = total - csgExemption;

  let alert: SocialAlert = 'aucune';
  if (fullLiability) alert = isExecutive ? 'plus_5_pass_mandataire' : 'plus_10_pass';
  else if (total > socialCap) alert = 'plus_2_pass';

  return {
    alert,
    fullLiability,
    csgExemption,
    csgBase,
    csgAmount: csgBase * CSG_CRDS_RATE,
    amountBeyondSocialCap: Math.max(0, total - socialCap),
  };
}

export interface EmployerContributionInput {
  type: RuptureType;
  /** Limite d'exclusion issue de l'article 80 duodecies (ancien régime). */
  oldExemption: number;
  pass: number;
  fullLiability: boolean;
}

export interface EmployerContribution {
  base: number;
  amount: number;
}

/**
 * Contribution patronale de 40 % sur les ruptures conventionnelles (LFSS 2026, art. 15 ;
 * CSS art. L137-12). À la charge de l'employeur : elle ne réduit pas le net du salarié.
 *
 * EN: 40% employer levy on mutual terminations, never deducted from the employee's net.
 */
export function computeEmployerContribution({
  type,
  oldExemption,
  pass,
  fullLiability,
}: EmployerContributionInput): EmployerContribution {
  const due = type === 'rupture_conventionnelle' && !fullLiability;
  const base = due ? Math.min(oldExemption, SOCIAL_EXEMPTION_PASS * pass) : 0;
  return { base, amount: base * EMPLOYER_CONTRIBUTION_RATE };
}
