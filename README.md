# Indemnité de licenciement 2026-2027 : combien reste-t-il vraiment ?

1. **Une indemnité de départ n'est pas toujours exonérée d'impôt.** Le budget 2027, encore devant le Conseil constitutionnel, limite l'exonération à 1 PASS (48 060 € en 2026, 48 900 € en 2027), PSE compris. Sur 65 000 € versés en 2026, cela représente **5 082 € d'impôt en plus**.
2. **Une case oubliée peut coûter plus de 1 000 €.** Sur 100 000 €, ne pas remplir la case 0XX de la déclaration 2042 C revient à payer **1 155,22 € de trop**.
3. **Le brut négocié n'est ni le net perçu, ni le coût pour l'employeur.** La CSG/CRDS prend 9,70 %, sans l'abattement de 1,75 %. En rupture conventionnelle, l'employeur verse en plus une contribution de **40 %** : 26 000 € pour une indemnité de 65 000 €. Mieux vaut avoir ces deux chiffres avant de signer.

Ce dépôt contient le moteur de calcul (TypeScript, sans dépendance d'exécution), les barèmes en JSON avec leurs sources officielles, et les tests qui vérifient chaque montant ci-dessus.

**Sans installation :** [simulateur en ligne, gratuit et sans inscription](https://licenciementnet.com/).

> **État du droit au 23 décembre 2026.** Le budget 2027 est considéré comme adopté depuis le 18 décembre, mais n'est pas promulgué. Le Conseil constitutionnel est saisi (affaire 2026-919 DC), notamment de l'application du plafond aux indemnités versées dès 2026. Le moteur calcule les deux issues.

## Résultats chiffrés

Hypothèses : licenciement hors PSE, salarié non mandataire, 55 000 € brut l'année précédente, 45 000 € de revenu net imposable, 1 part, 15 000 € d'indemnité légale. Le net est calculé après CSG/CRDS et impôt, avec la case 0XX.

### Versement en 2026, selon la décision du Conseil constitutionnel

| Indemnité brute | CSG/CRDS | Impôt sans 0XX | Impôt avec 0XX | Net si plafond validé | Net si rétroactivité censurée | Écart |
|---:|---:|---:|---:|---:|---:|---:|
| 30 000 € | 1 455 € | 0 € | 0 € | 28 545 € | 28 545 € | 0 € |
| 48 060 € | 3 206,82 € | 0 € | 0 € | 44 853,18 € | 44 853,18 € | 0 € |
| 48 900 € | 3 288,30 € | 252 € | 252 € | 45 359,70 € | 45 611,70 € | 252 € |
| **65 000 €** | 4 850 € | 5 082 € | 5 082 € | **55 068 €** | **60 150 €** | **5 082 €** |
| **100 000 €** * | 8 245 € | 16 737,22 € | 15 582 € | **76 173 €** | 91 755 € | 15 582 € |
| 150 000 € * | 13 095 € | 37 237,22 € | 30 582 € | 106 323 € | 124 905 € | 18 582 € |

### Versement en 2027

| Indemnité brute | Part imposable | CSG/CRDS | Impôt sans 0XX | Impôt avec 0XX | Gain 0XX | Net |
|---:|---:|---:|---:|---:|---:|---:|
| 30 000 € | 0 € | 1 455 € | 0 € | 0 € | 0 € | 28 545 € |
| 48 060 € | 0 € | 3 206,82 € | 0 € | 0 € | 0 € | 44 853,18 € |
| 48 900 € | 0 € | 3 288,30 € | 0 € | 0 € | 0 € | 45 611,70 € |
| 65 000 € | 16 100 € | 4 850 € | 4 830 € | 4 830 € | 0 € | 55 320 € |
| 100 000 € * | 51 100 € | 8 245 € | 16 392,82 € | 15 330 € | 1 062,82 € | 76 425 € |
| 150 000 € * | 101 100 € | 13 095 € | 36 892,82 € | 30 330 € | 6 562,82 € | 106 575 € |

\* Au-delà de 2 PASS, des cotisations sociales s'ajoutent. Elles ne sont pas calculées ici : le net réel est donc plus bas.

**Rupture prenant effet en 2027 :** le tableau 2027 suppose une indemnité versée en 2027 pour une rupture ayant pris effet au plus tard le 31 décembre 2026. Au-delà, la CSG/CRDS pourrait changer : voir [Limites](#limites).

## Installation (npm)

Il faut Node.js 20.10 ou plus récent. Le paquet est un module ES, types TypeScript inclus.

```bash
npm install france-indemnite-licenciement-2027
```

```ts
import { REFERENCE_CASE, compareRetroactivity, simulate } from 'france-indemnite-licenciement-2027';

// 100 000 € versés en 2026, plafond de 1 PASS
const resultat = simulate({ ...REFERENCE_CASE, total: 100_000 });
console.log(resultat.net.toFixed(2)); // 76173.00
console.log(resultat.tax.saving.toFixed(2)); // 1155.22, gain de la case 0XX

// 65 000 € : plafond validé ou rétroactivité censurée (affaire 2026-919 DC)
const ecart = compareRetroactivity({ ...REFERENCE_CASE, total: 65_000 });
console.log(ecart.netGain.toFixed(2)); // 5082.00
```

Les barèmes seuls : `import baremes from 'france-indemnite-licenciement-2027/data/baremes-2026-2027.json' with { type: 'json' };`

## Utiliser le moteur depuis les sources

Il faut Node.js 20.10 ou plus récent, et pnpm.

```bash
git clone https://github.com/lzlz4466/france-indemnite-licenciement-2027.git
cd france-indemnite-licenciement-2027
pnpm install
pnpm run example
```

La dernière commande affiche les tableaux comparatifs dans le terminal. Pour votre propre cas, créez un fichier `mon-cas.ts` à la racine :

```ts
import { compareRetroactivity, computeLegalIndemnity, simulate } from './src/index.js';

// Indemnité légale : 12 ans d'ancienneté, 4 500 € brut par mois
const legal = computeLegalIndemnity({ salary12: 4_500, years: 12 });
console.log(legal.amount); // 14250

const depart = {
  year: 2026, // année de versement
  type: 'rupture_conventionnelle', // ou 'licenciement', 'pse'
  total: 100_000,
  annualSalary: 55_000,
  legalAmount: 15_000, // montant légal ou conventionnel
  householdIncome: 45_000, // revenu net imposable du foyer, hors indemnité
  parts: 1,
  isExecutive: false, // true pour un mandataire social
} as const;

const resultat = simulate({ ...depart, scenario: 'budget_2027' });
console.log(resultat.net.toFixed(2)); // 76173.00
console.log(resultat.tax.saving.toFixed(2)); // 1155.22, gain de la case 0XX
console.log(resultat.employerContribution.amount); // 38448, à la charge de l'employeur

// Écart de net si le Conseil constitutionnel censure la rétroactivité
console.log(compareRetroactivity(depart).netGain.toFixed(2)); // 15582.00
```

Lancez-le avec `pnpm exec tsx mon-cas.ts`.

| Fichier | Contenu |
|---|---|
| [`data/baremes-2026-2027.json`](data/baremes-2026-2027.json) | Barèmes, seuils, textes et URL officielles. Le code y lit toutes ses constantes. |
| [`src/`](src) | Indemnité légale, impôt, CSG/CRDS, contribution patronale, simulation complète |
| [`examples/compare-2026-2027.ts`](examples/compare-2026-2027.ts) | Tableaux comparatifs dans le terminal |
| [`tests/`](tests) | Cas chiffrés, seuils et cohérence des données |

## Règles et sources officielles

| Règle | Valeur | Texte |
|---|---|---|
| PASS 2026 | 48 060 € | [Arrêté du 22 décembre 2025](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000053143451) |
| PASS 2027 | 48 900 € | [Arrêté du 18 novembre 2026, JORFTEXT000055159295](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000055159295) |
| Indemnité légale | Dès 8 mois d'ancienneté : 1/4 de mois par an jusqu'à 10 ans, 1/3 au-delà | [Code du travail, art. R1234-1, R1234-2 et R1234-4](https://www.legifrance.gouv.fr/codes/id/LEGISCTA000018537572) |
| Exonération d'impôt, ancien régime | La plus élevée de trois limites, dont deux bornées à 6 PASS ; PSE exonéré en totalité | [CGI, art. 80 duodecies](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000041464202/) |
| Exonération d'impôt, budget 2027 | 1 PASS pour l'ensemble des indemnités, PSE compris | [PLF 2027, art. 2, texte adopté n° 413](https://www.assemblee-nationale.fr/dyn/17/textes/l17t0413_texte-adopte-provisoire) |
| Impôt 2027 sur les revenus 2026, par part | 0 % jusqu'à 11 855 €, 11 % jusqu'à 30 230 €, 30 % jusqu'à 86 438 €, 41 % jusqu'à 185 919 €, puis 45 % | [PLF 2027, art. 2, texte adopté n° 413](https://www.assemblee-nationale.fr/dyn/17/textes/l17t0413_texte-adopte-provisoire) |
| Case 0XX (formulaire 2042 C) | `4 × (IR(R + I/4) - IR(R))` | [impots.gouv.fr, système du quotient](https://www.impots.gouv.fr/particulier/questions/afin-deviter-une-imposition-importante-puis-je-beneficier-du-systeme-du) |
| CSG/CRDS | 9,70 % au-delà du montant légal ou conventionnel, sans abattement de 1,75 % | [Urssaf, rupture conventionnelle](https://www.urssaf.fr/accueil/employeur/embaucher-gerer-salaries/gerer-fin-relation-travail/rupture-conventionnelle.html) |
| Seuils sociaux | Cotisations au-delà de 2 PASS ; tout est assujetti au-delà de 10 PASS (5 PASS pour un mandataire social) | [Urssaf, rupture conventionnelle](https://www.urssaf.fr/accueil/employeur/embaucher-gerer-salaries/gerer-fin-relation-travail/rupture-conventionnelle.html) |
| Contribution patronale, rupture conventionnelle | 40 % depuis 2026, contre 30 % auparavant | [LFSS 2026, art. 15 ; CSS, art. L137-12](https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000053282399/2026-01-13) |
| Recours sur le budget 2027 | Affaire 2026-919 DC, en instance | [Conseil constitutionnel, affaires en instance](https://www.conseil-constitutionnel.fr/les-decisions/affaires-en-instance) |

### Quand la case 0XX est-elle utile ?

Le système du quotient calcule l'impôt sur un quart de la part imposable, puis multiplie le résultat par quatre. Il ne fait gagner de l'argent que si l'indemnité fait franchir une tranche. Dans l'exemple à 65 000 €, tout reste dans la tranche à 30 % : le gain est nul.

L'option n'est pas automatique. Elle se demande dans la déclaration des revenus 2026, à partir d'avril 2027. En principe, le revenu exceptionnel doit dépasser la moyenne des revenus nets imposables des trois dernières années, avec des exceptions détaillées au [BOFiP](https://bofip.impots.gouv.fr/bofip/4620-PGP.html/identifiant=BOI-IR-LIQ-20-30-20-20160720). Le moteur ne vérifie pas cette condition.

## Limites

- **Ruptures prenant effet à partir du 1er janvier 2027.** L'[article 8 du PLFSS 2027](https://www.assemblee-nationale.fr/dyn/17/textes/l17t0412_texte-adopte-provisoire), adopté mais non promulgué au 23 décembre 2026, fixerait à 1 PASS la part exclue de la CSG/CRDS et des cotisations, sauf pour certains PSE. Le moteur applique encore le régime social antérieur : la CSG/CRDS, la contribution patronale et le net peuvent donc différer pour ces ruptures.
- **Cotisations sociales au-delà de 2 PASS.** Le moteur signale la part concernée (`amountBeyondSocialCap`), sans calculer les cotisations.
- **Impôt.** La décote, les réductions et crédits d'impôt, le plafonnement du quotient familial, la CSG déductible et la contribution sur les hauts revenus ne sont pas pris en compte.
- **Cas particuliers.** Les indemnités fixées par un juge, la cessation forcée d'un mandat social et l'exception prévue pour les métiers à limite d'âge ne sont pas modélisées.

## Contribuer

Un texte a changé, un montant vous semble faux ? Ouvrez une issue avec la source officielle : voir [CONTRIBUTING.md](CONTRIBUTING.md).

## Avertissement

Projet open source indépendant, maintenu par l'équipe de [licenciementnet.com](https://licenciementnet.com/), sans lien avec l'administration, l'Urssaf ou le Conseil constitutionnel. Les résultats sont des estimations et ne constituent pas un conseil fiscal ou juridique. Avant de signer, faites vérifier votre situation par un professionnel.

Licence [MIT](LICENSE).
