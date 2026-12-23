/** Borne haute d'un montant saisi, en euros. / Upper bound for any amount. */
export const MAX_AMOUNT = 100_000_000;

/**
 * Convertit une saisie en montant utilisable : toute valeur invalide, négative
 * ou infinie devient 0, et le résultat est plafonné à `max`.
 *
 * EN: sanitises any input into a finite, non-negative number capped at `max`.
 */
export function toAmount(value: unknown, max = Infinity): number {
  const n = typeof value === 'number' || typeof value === 'string' ? Number(value) : 0;
  return Number.isFinite(n) && n > 0 ? Math.min(n, max) : 0;
}
