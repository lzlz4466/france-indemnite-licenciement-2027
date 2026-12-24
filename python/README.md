# france-indemnite-licenciement

Calcul des indemnités de rupture en France, en Python, sans aucune dépendance :

- **`legale`** : indemnité légale de licenciement, qui est aussi le minimum en rupture conventionnelle ;
- **`fiscalite`** : impôt, CSG/CRDS et contribution patronale pour 2026 et 2027, case 0XX comprise ;
- **`isrc`** : indemnité de rupture conventionnelle des agents publics, décret n° 2026-746 ;
- **`calendrier`** : dates de la rupture conventionnelle, de la signature au départ ou l'inverse.

*[English version below](#english).*

> **État du droit au 23 décembre 2026.** Le budget 2027 est considéré comme adopté, mais n'est pas promulgué. Le Conseil constitutionnel est saisi (affaire 2026-919 DC). `compare_retroactivity` calcule les deux issues pour les indemnités versées en 2026.

## Installation

Python 3.9 ou plus récent. Les annotations de type sont incluses (`py.typed`).

```bash
pip install france-indemnite-licenciement
```

## Indemnité légale

Due à partir de 8 mois d'ancienneté : 1/4 de mois de salaire par année jusqu'à 10 ans, 1/3 au-delà, au prorata des mois complets.

```python
from france_indemnite_licenciement import compute_legal_indemnity

legal = compute_legal_indemnity(salary12=4_500, years=12, months=6)
print(f"{legal.amount:.2f}")  # 15000.00
```

Calculateur en ligne : [indemnité légale de licenciement](https://licenciementnet.com/calcul-indemnite-legale-licenciement).

## Fiscalité 2026-2027

```python
from france_indemnite_licenciement import compare_retroactivity, simulate

depart = dict(
    year=2026,  # année de versement
    rupture_type="rupture_conventionnelle",  # ou "licenciement", "pse"
    total=100_000,
    annual_salary=55_000,
    legal_amount=15_000,  # montant légal ou conventionnel
    household_income=45_000,  # revenu net imposable du foyer, hors indemnité
    parts=1,
    is_executive=False,  # True pour un mandataire social
)

resultat = simulate(**depart)
print(f"{resultat.net:.2f}")  # 76173.00
print(f"{resultat.new_tax.saving:.2f}")  # 1155.22
print(f"{resultat.employer_contribution:.2f}")  # 38448.00

# Gain de net si le Conseil constitutionnel censure la rétroactivité
print(f"{compare_retroactivity(**depart).net_gain:.2f}")  # 15582.00
```

`new_tax.saving` est l'économie apportée par la case 0XX. `employer_contribution` est à la charge de l'employeur et ne réduit pas le net.

En ligne : [simulateur fiscal](https://licenciementnet.com/) et [guide du plafond de 1 PASS](https://licenciementnet.com/plafond-48060-pass-2026-2027).

## ISRC des agents publics

Seules les années complètes comptent, dans la limite de 24. Exemple de la circulaire CPPF2619494C : 15 ans et 6 mois, 50 000 € de rémunération brute annuelle.

```python
from france_indemnite_licenciement import compute_isrc, isrc_tax

isrc = compute_isrc("titulaire", rba=50_000, years=15, months=6)  # ou "cdi", "cdd"
print(round(isrc.current.floor), round(isrc.current.ceiling))  # 11111 31250
print(round(isrc.former.floor), round(isrc.former.ceiling))  # 18750 62500

# Net estimé d'une ISRC de 20 000 €
print(f"{isrc_tax(20_000, rba=50_000).net:.2f}")  # 20000.00
```

| Ancienneté | Plancher par année, décret 2026-746 | Ancien barème, décret 2019-1596 |
|---|---:|---:|
| Jusqu'à 10 ans | 1/6 de mois | 1/4 de mois |
| De 10 à 15 ans | 1/5 | 2/5 |
| De 15 à 20 ans | 1/4 | 1/2 |
| De 20 à 24 ans | 1/3 | 3/5 |
| **Plafond par année** | 1/24 de la rémunération annuelle, 12 mois au plus | 1/12, 24 mois au plus |

Un agent en CDD n'a pas droit à la rupture conventionnelle : `eligible` vaut `False` et les montants valent 0.

Calculateur en ligne : [rupture conventionnelle dans la fonction publique](https://licenciementnet.com/rupture-conventionnelle-fonction-publique).

## Calendrier de la rupture conventionnelle

15 jours calendaires de rétractation, envoi de la demande, puis 15 jours ouvrables d'instruction par la DREETS. Un délai qui expire un samedi, un dimanche ou un jour férié est reporté au premier jour ouvré suivant.

```python
from france_indemnite_licenciement import build_ics, compute_backward, compute_forward

# De la signature au départ
calendrier = compute_forward("2027-03-11", region="metropole")
print(calendrier.retraction_end, calendrier.earliest_end)  # 2027-03-26 2027-04-16

# Même signature, dans une commune où le Vendredi saint est férié
alsace = compute_forward("2027-03-11", region="alsace-avec-vs")
print(alsace.retraction_end, alsace.earliest_end)  # 2027-03-30 2027-04-20

# Dernière signature possible pour partir au plus tard le 31 décembre 2026
print(compute_backward("2026-12-31").signature)  # 2026-11-25

# Fichier .ics, à enregistrer avec open(..., "w", encoding="utf-8", newline="")
ics = build_ics(calendrier)
```

| `region` | Jours fériés |
|---|---|
| `metropole` | 11 fêtes nationales |
| `alsace-sans-vs` | + 26 décembre |
| `alsace-avec-vs` | + 26 décembre et Vendredi saint : communes d'Alsace-Moselle ayant un temple protestant ou une église mixte |

- `delay_days` (0 à 30) ajoute le temps pris par l'employeur pour envoyer la demande.
- `employee="protege"` remplace l'instruction par un repère de 2 mois. Pour un salarié protégé, l'autorisation écrite de l'inspection du travail est obligatoire et le silence vaut refus.

Calculateur en ligne : [calendrier de la rupture conventionnelle](https://licenciementnet.com/calendrier-rupture-conventionnelle).

## Textes et sources officielles

| Règle | Texte |
|---|---|
| Indemnité légale | [Code du travail, art. L1234-9, R1234-1, R1234-2 et R1234-4](https://www.legifrance.gouv.fr/codes/id/LEGISCTA000018537572) |
| PASS 2026 : 48 060 € | [Arrêté du 22 décembre 2025](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000053143451) |
| PASS 2027 : 48 900 € | [Arrêté du 18 novembre 2026](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000055159295) |
| Exonération d'impôt, ancien régime (limites de 6 PASS) | [CGI, art. 80 duodecies](https://www.legifrance.gouv.fr/codes/article_lc/LEGIARTI000041464202/) |
| Exonération limitée à 1 PASS, barème de l'impôt 2027 | [PLF 2027, art. 2, texte adopté n° 413](https://www.assemblee-nationale.fr/dyn/17/textes/l17t0413_texte-adopte-provisoire) |
| Case 0XX : `4 × (IR(R + I/4) - IR(R))` | CGI, art. 163-0 A ; [impots.gouv.fr](https://www.impots.gouv.fr/particulier/questions/afin-deviter-une-imposition-importante-puis-je-beneficier-du-systeme-du) |
| CSG/CRDS à 9,70 % sans abattement de 1,75 %, seuils de 2, 5 et 10 PASS | [Urssaf](https://www.urssaf.fr/accueil/employeur/embaucher-gerer-salaries/gerer-fin-relation-travail/rupture-conventionnelle.html) |
| Contribution patronale de 40 % | [LFSS 2026, art. 15 ; CSS, art. L137-12](https://www.legifrance.gouv.fr/loda/article_lc/LEGIARTI000053282399/2026-01-13) |
| ISRC | [Décret n° 2026-746 du 6 août 2026](https://www.legifrance.gouv.fr/jorf/id/JORFTEXT000054632877) ; [circulaire DGAFP CPPF2619494C](https://www.fonction-publique.gouv.fr/files/files/droit-de-la-fonction-publique/CPPF2619494C_0_0.pdf) |
| ISRC hors CSG/CRDS jusqu'à 2 PASS | CSS, art. L136-1-1, III, 5° bis |
| Délais de la rupture conventionnelle | [Code du travail](https://www.legifrance.gouv.fr/codes/texte_lc/LEGITEXT000006072050/), art. L1237-13, L1237-14, L1237-15, R1231-1, R2421-4 et L3134-13 ; CPC, art. 641 et 642 |

## Limites

- **Ruptures prenant effet à partir du 1er janvier 2027.** L'[article 8 du PLFSS 2027](https://www.assemblee-nationale.fr/dyn/17/textes/l17t0412_texte-adopte-provisoire), adopté mais non promulgué au 23 décembre 2026, abaisserait à 1 PASS l'exclusion de CSG/CRDS et de cotisations. Le paquet applique encore le régime antérieur.
- **Au-delà de 2 PASS**, des cotisations sociales s'ajoutent. Leur assiette est signalée (`amount_beyond_social_cap`), leur montant n'est pas calculé.
- **Impôt.** Décote, plafonnement du quotient familial, réductions, crédits d'impôt et CSG déductible ne sont pas pris en compte. Les conditions d'accès à la case 0XX ne sont pas vérifiées.
- **`isrc_tax`** suppose un versement en 2027, une part et un revenu imposable égal à 90 % de la rémunération brute. Ses champs `employer_contribution*` suivent les règles du privé : ne les utilisez pas pour l'ISRC.
- **Saisies.** Un montant négatif ou illisible compte pour 0. Une date, une région, un statut ou un type de rupture inconnu lève `ValueError`.
- **Conventions collectives.** Une indemnité conventionnelle plus favorable s'applique à la place de l'indemnité légale : le paquet ne la calcule pas.

## English

Zero-dependency, fully typed Python calculators for French employment termination payments. Requires Python 3.9+.

| Module | Main functions | Purpose |
|---|---|---|
| `legale` | `compute_legal_indemnity` | Statutory severance pay: 1/4 month per year up to 10 years, 1/3 beyond, from 8 months of service |
| `fiscalite` | `simulate`, `compare_retroactivity` | 2026-2027 income tax (1 PASS cap, "case 0XX" income splitting), CSG/CRDS levies, 40% employer contribution |
| `isrc` | `compute_isrc`, `isrc_tax` | Legal range for civil servants under decree 2026-746, compared with the 2019 scale |
| `calendrier` | `compute_forward`, `compute_backward`, `build_ics` | Mutual termination timeline in both directions, with the three public holiday regimes and iCalendar export |

Amounts are unrounded euros. Results are frozen dataclasses. The code samples above run as is.

As of 23 December 2026, the 2027 budget was not yet enacted and was under Constitutional Council review (case 2026-919 DC): `compare_retroactivity` returns both outcomes. These are estimates, not legal or tax advice. Free online calculators, in French: [licenciementnet.com](https://licenciementnet.com/).

## Développement

Les tests n'utilisent que la bibliothèque standard. Ils rejouent aussi des résultats enregistrés du moteur de licenciementnet.com, comparés sans tolérance d'arrondi.

```bash
git clone https://github.com/lzlz4466/france-indemnite-licenciement-2027.git
cd france-indemnite-licenciement-2027/python
python -m venv .venv && . .venv/bin/activate
pip install -e .
python -m unittest discover -t . -s tests
```

Une erreur, un texte modifié ? Ouvrez une [issue](https://github.com/lzlz4466/france-indemnite-licenciement-2027/issues) avec la source officielle. Le même dépôt contient le [moteur TypeScript](https://github.com/lzlz4466/france-indemnite-licenciement-2027#readme).

## Avertissement et licence

Projet indépendant, sans lien avec l'administration. Les résultats sont des estimations et ne constituent pas un conseil juridique ou fiscal.

Licence [MIT](https://github.com/lzlz4466/france-indemnite-licenciement-2027/blob/main/LICENSE).
