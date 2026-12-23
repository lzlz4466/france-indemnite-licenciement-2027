/**
 * Constantes du moteur, toutes lues dans `data/baremes-2026-2027.json` :
 * une évolution de barème se fait dans le JSON, jamais dans le code.
 *
 * EN: every constant is read from the JSON dataset, the single source of truth.
 */
import baremes from '../data/baremes-2026-2027.json' with { type: 'json' };

/** Jeu de données complet, avec textes et URL des sources. / Full dataset with sources. */
export const BAREMES = baremes;

/** Année de versement de l'indemnité. / Year the indemnity is paid. */
export type PassYear = 2026 | 2027;

/** Plafond annuel de la sécurité sociale, en euros. / Annual social security ceiling. */
export const PASS_BY_YEAR: Readonly<Record<PassYear, number>> = {
  2026: baremes.pass['2026'].annuel,
  2027: baremes.pass['2027'].annuel,
};

/** Tranche du barème : `rate` s'applique au-delà de `from`. / Tax bracket. */
export interface TaxBracket {
  readonly from: number;
  readonly rate: number;
}

/** Barème 2027 de l'impôt sur les revenus 2026, par part. / 2027 income tax scale, per share. */
export const TAX_BRACKETS_2027: readonly TaxBracket[] = baremes.impot_revenu_2027.tranches.map(
  ({ au_dela_de, taux }) => ({ from: au_dela_de, rate: taux }),
);

/** Diviseur du système du quotient (case 0XX). / Quotient system divisor. */
export const QUOTIENT_DIVISOR = baremes.systeme_du_quotient.diviseur;

/** CSG 9,20 % + CRDS 0,50 %, sans abattement de 1,75 %. */
export const CSG_CRDS_RATE = baremes.social.csg_crds.taux;

/** Contribution patronale sur les ruptures conventionnelles (LFSS 2026, art. 15). */
export const EMPLOYER_CONTRIBUTION_RATE = baremes.contribution_patronale_rupture_conventionnelle.taux;

/** Plafond d'exonération d'impôt du budget 2027, en PASS. */
export const NEW_REGIME_CAP_PASS = baremes.exoneration_impot.budget_2027.plafond_pass;

/** Plafond d'exonération d'impôt de l'ancien régime, en PASS. */
export const OLD_REGIME_CAP_PASS = baremes.exoneration_impot.ancien_regime.plafond_pass;

/** Limite d'exclusion des cotisations sociales, en PASS. */
export const SOCIAL_EXEMPTION_PASS = baremes.social.seuils_pass.exclusion_cotisations;

/** Seuil d'assujettissement dès le premier euro pour un mandataire social, en PASS. */
export const EXECUTIVE_FULL_LIABILITY_PASS = baremes.social.seuils_pass.assujettissement_integral_mandataire_social;

/** Seuil d'assujettissement dès le premier euro dans les autres cas, en PASS. */
export const FULL_LIABILITY_PASS = baremes.social.seuils_pass.assujettissement_integral;
