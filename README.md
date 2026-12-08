# Børsoversikt

**Adresse:** https://enurpriv.github.io/bors/

## Hva programmet gjør
Viser fakta om aksjene på listen i `aksjer.txt` (bare Oslo Børs), uten antall eller verdier av beholdning:
- **Oversikt:** ett kort per aksje med kurs, endring i dag og minigraf, og en sorterbar sammenligningstabell
- **Per aksje:** kurs, kjøps- og salgskurs, nøkkeltall, trend, utbytte (siste 12 mnd, snitt 5 år, vekst, utbyttegrad, eks-dato),
  en tabell år for år (i år og 5 år bakover) og en kursgraf
- **Spørsmål:** faste spørsmål som rangerer aksjene, for eksempel høyest direkteavkastning, mest stabile utbyttebetalere og størst økning

## Slik virker det
1. GitHub kjører `hent_data.py` automatisk (se `.github/workflows/hent-data.yml`):
   kurser ca. hvert 20. minutt mens børsen er åpen, historikk og utbytte én gang om dagen, og alt med en gang når listen endres.
2. Programmet henter fra Yahoo Finance (gratis, ca. 15–20 min forsinket) og lagrer resultatet i `data/`.
3. Nettsiden `index.html` leser filene i `data/` og regner ut resten.

## Endre listen
Rediger `aksjer.txt` på GitHub (lenken «Endre listen» på siden), og trykk «Commit changes».

## Filer
| Fil | Hva den er |
| --- | --- |
| `index.html` | Nettsiden |
| `aksjer.txt` | Listen over aksjer |
| `hent_data.py` | Henter data fra Yahoo Finance |
| `.github/workflows/hent-data.yml` | Sier når GitHub skal hente data |
| `data/` | Hentede data (lages automatisk, ikke rediger) |

## Status
Fase 1: egen liste. Planlagt: fase 2 (spørsmål for hele Oslo Børs) og fase 3 (legg til/fjern med knapper på siden).

Del av Runes programsamling – se startsiden https://enurpriv.github.io
