# france-indemnite-2027

Minimal Python 3.12 CLI image (`python:3.12-slim`, zero runtime dependencies, non-root user) for 2026–2027 French employment termination calculations.

## Quick start

Run the built-in 2026–2027 reference scenarios:

```bash
docker run --rm licenciementnet/france-indemnite-2027
```

Output structured JSON:

```bash
docker run --rm licenciementnet/france-indemnite-2027 --demo --json
```

Show all commands and flags:

```bash
docker run --rm licenciementnet/france-indemnite-2027 --help
```

## Subcommands

### 1. Statutory severance (`indemnité légale de licenciement`)

Applies to dismissal, *licenciement économique*, *inaptitude* (ordinary rate), and the statutory minimum in a *rupture conventionnelle* (Code du travail, art. L1234-9, R1234-1, R1234-2, R1234-4).

```bash
docker run --rm licenciementnet/france-indemnite-2027 \
  legale --salary12 4500 --years 12 --months 6
```

### 2. 2026–2027 income tax, `case 0XX`, CSG/CRDS, and 40% employer contribution

Computes net pay under the 1 PASS exemption cap (48,060 € in 2026; 48,900 € in 2027), the *système du quotient* (`case 0XX`, CGI art. 163-0 A), CSG/CRDS at 9.70% without the 1.75% allowance, and the 40% employer contribution on *rupture conventionnelle* (LFSS 2026 art. 15, CSS art. L137-12).

```bash
docker run --rm licenciementnet/france-indemnite-2027 \
  fiscalite \
    --year 2026 \
    --type rupture_conventionnelle \
    --total 100000 \
    --annual-salary 55000 \
    --legal-amount 15000 \
    --household-income 45000 \
    --compare-retroactivity
```

Use `--type licenciement` or `--type pse`, `--year 2027`, and `--json` for machine-readable output.

### 3. Public-sector ISRC (*rupture conventionnelle dans la fonction publique*)

Computes the statutory floor and ceiling under Décret n° 2026-746 (12-month cap) alongside the former Décret n° 2019-1596 scale (24-month cap), plus an optional 2027 tax/CSG estimate via `--amount` or `--share`.

```bash
docker run --rm licenciementnet/france-indemnite-2027 \
  isrc --status titulaire --rba 50000 --years 15 --months 6 --amount 20000
```

### 4. Mutual termination calendar (*calendrier de rupture conventionnelle*)

Computes the 15-calendar-day retraction period, TéléRC filing date, and 15-working-day DREETS review period (or 2-month marker for protected employees), supporting `metropole`, `alsace-sans-vs`, and `alsace-avec-vs` holiday rules as well as `.ics` export.

```bash
docker run --rm licenciementnet/france-indemnite-2027 \
  calendrier --signature 2027-03-11 --region metropole

docker run --rm licenciementnet/france-indemnite-2027 \
  calendrier --target 2026-12-31 --json
```

## Legal scope and limits

- **Legal reference date:** December 23, 2026. The 2027 Finance Bill (*PLF 2027*, art. 2) is under Constitutional Council review (*affaire 2026-919 DC*); `--compare-retroactivity` evaluates both outcomes for 2026 payments.
- **Social security thresholds:** Contributions above 2 PASS are flagged (`amount_beyond_social_cap`) but not deducted. *PLFSS 2027* art. 8 (not enacted as of Dec 23, 2026) is not applied.
- **Inaptitude / collective agreements:** This CLI computes the statutory baseline (*indemnité légale*); doubled compensation for occupational *inaptitude* (*inaptitude professionnelle*) or higher collective-agreement rates must be passed via `--legal-amount`.
- **Disclaimer:** Independent open-source estimates only; not legal or tax advice.

## Online calculators and documentation

- Main severance and 2026–2027 tax simulator: https://licenciementnet.com/
- Economic dismissal (*licenciement économique*): https://licenciementnet.com/indemnite-licenciement-economique
- Medical unfitness (*inaptitude*): https://licenciementnet.com/indemnite-licenciement-inaptitude
- Public-sector mutual termination (*ISRC*): https://licenciementnet.com/rupture-conventionnelle-fonction-publique

## Source and license

Source code, test suite, and official text references: https://github.com/lzlz4466/france-indemnite-licenciement-2027

MIT License.
