# Contribuer

Développeurs, fiscalistes, juristes, gestionnaires de paie, RH : vos corrections sont bienvenues. Signaler un texte modifié ou un cas mal calculé est aussi utile qu'une pull request.

## Signaler une erreur ou une évolution

Ouvrez une [issue](https://github.com/lzlz4466/france-indemnite-licenciement-2027/issues) avec :

- la règle ou le montant concerné ;
- le lien vers la source officielle : Légifrance, impots.gouv.fr, BOFiP, Urssaf, BOSS, Assemblée nationale, Sénat ou Conseil constitutionnel ;
- si possible, un exemple chiffré : saisie, résultat obtenu, résultat attendu.

Ne publiez aucune donnée personnelle : ni nom, ni employeur, ni document de rupture.

## Proposer une modification

```bash
corepack enable
pnpm install
pnpm test
pnpm run typecheck
```

1. Un barème se modifie dans `data/baremes-2026-2027.json`, avec son texte et son URL. Le code lit ce fichier.
2. Toute règle modifiée s'accompagne d'un test chiffré dans `tests/`.
3. Si un cas de référence change, mettez aussi à jour les tableaux du README.
4. Le moteur reste sans dépendance d'exécution.

## Ce qui n'est pas accepté

- Une date supposée ou attendue, faute de publication officielle. Cela vaut pour la décision du Conseil constitutionnel (affaire 2026-919 DC) comme pour l'ouverture de la déclaration, indiquée ici « avril 2027 » sans jour précis.
- Un montant dont la seule source est un article de presse, un blog ou un simulateur.
- Une règle encore en discussion présentée comme du droit en vigueur.

---

**In English:** issues and pull requests in English are welcome. Please link an official French source for any legal or numerical change; assumed dates are not accepted.
