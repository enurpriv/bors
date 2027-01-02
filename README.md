# Børsoversikt

**Adresse:** https://enurpriv.github.io/bors/

## Hva programmet gjør
Viser fakta om aksjene hver bruker selv følger på Oslo Børs, uten antall eller verdier av beholdning:
- **Din liste:** legg til selskaper med børskode eller navn, fjern med kontrollspørsmål og «Angre».
  Listen lagres bare i nettleseren. «Kopier listen min» lager en lenke (`#liste=TEL,DNB,…`) som flytter listen til en annen enhet.
- **Oversikt:** ett kort per aksje med kurs, endring i dag og minigraf, og en sorterbar sammenligningstabell
- **Per aksje:** kurs, kjøps- og salgskurs, nøkkeltall, trend, utbytte (siste 12 mnd, snitt 5 år, vekst, utbyttegrad, eks-dato),
  en tabell år for år (i år og 5 år bakover) og en kursgraf
- **Spørsmål:** faste spørsmål som rangerer aksjene, for eksempel høyest direkteavkastning, mest stabile utbyttebetalere og størst økning

## Slik virker det
1. GitHub kjører `hent_data.py` automatisk (se `.github/workflows/hent-data.yml`):
   kurser for **alle** aksjene på Oslo Børs og Euronext Expand Oslo (ca. 200) ca. hvert 20. minutt mens børsen er åpen,
   og lista over aksjer (fra Euronext), historikk og utbytte én gang om dagen.
2. Programmet henter fra Yahoo Finance (gratis, ca. 15–20 min forsinket) og lagrer resultatet i `data/`.
3. Nettsiden `index.html` leser filene i `data/` og regner ut resten.

## Startlisten
`aksjer.txt` er startlisten: de 12 selskapene en ny enhet får første gang. Den kan endres her på GitHub.
En enhet som allerede har endret sin egen liste, påvirkes ikke.

## Hjelp og versjon
Den gule «?»-knappen øverst til høyre åpner hjelpen, med faner for alle funksjonene og hvordan tallene regnes ut.
Nederst i hjelpen står «Et Enur-program · versjon X.Y · Kurser hentet …». Versjonen står i konstanten `VERSJON` i `index.html`
og økes ved hver endring som legges ut.

## Filer
| Fil | Hva den er |
| --- | --- |
| `index.html` | Nettsiden |
| `aksjer.txt` | Startlisten for nye enheter |
| `data/oslo_bors.json` | Alle aksjer på Oslo Børs (hentes fra Euronext hver dag) |
| `hent_data.py` | Henter data fra Yahoo Finance |
| `.github/workflows/hent-data.yml` | Sier når GitHub skal hente data |
| `data/` | Hentede data (lages automatisk, ikke rediger) |

## Status
**Versjon 2.2** (2.1.2027): hjelpevinduet er bredere på PC, og fanene går over flere linjer, så alle er synlige på både PC og mobil.

**Versjon 2.1** (25.12.2026): lenken «← Alle programmer» er fjernet fra siden.

**Versjon 2.0** (25.12.2026): egen liste i nettleseren (legg til, fjern med bekreftelse og Angre, kopier listen til andre enheter),
kurser for hele Oslo Børs, og standardpakken: versjonsnummer, «?»-hjelp med signatur og ingen spor av GitHub i programmet.
Installerbar som app. **Deles ikke** på Cloudflare (Runes valg 25.12.2026).

Vurderes senere: automatisk lik liste på alle enheter (lagring på nett), og om andre skal kunne bruke programmet.

Del av Runes programsamling – se startsiden https://enurpriv.github.io
