"""Henter børsdata fra Yahoo Finance for alle aksjer på Oslo Børs.

Hver bruker velger selv sine selskaper på siden (lagres i nettleseren), så her hentes alle.
aksjer.txt er startlisten som nye brukere og nye enheter får.

Kjøringer (styres av GitHub, se .github/workflows/hent-data.yml):
  python hent_data.py liste       -> data/oslo_bors.json       (alle aksjer på Oslo Børs, fra Euronext)
  python hent_data.py kurs        -> data/kurser.json          (siste kurs og nøkkeltall)
  python hent_data.py historikk   -> data/historikk/KODE.json  (kurser og utbytte i 7 år)
Nettsiden (index.html) leser disse filene og regner ut resten."""
import csv, io, json, math, sys, datetime, pathlib, time, urllib.request, urllib.parse
from concurrent.futures import ThreadPoolExecutor
import yfinance as yf

MAPPE = pathlib.Path(__file__).parent
DATA = MAPPE / "data"


def tall(x, des=2):
    """Gjør om til vanlig tall, eller None hvis verdien mangler."""
    try:
        x = float(x)
        return None if math.isnan(x) or math.isinf(x) or x == 0 else round(x, des)
    except (TypeError, ValueError):
        return None


def dato(sekunder):
    """Yahoo oppgir datoer som sekunder siden 1970."""
    try:
        return datetime.datetime.fromtimestamp(int(sekunder), datetime.timezone.utc).date().isoformat()
    except (TypeError, ValueError):
        return None


def les_startliste():
    """Leser aksjer.txt: tickerkode og navnet i kommentaren. Dette er startlisten på siden."""
    ut = {}
    for linje in (MAPPE / "aksjer.txt").read_text(encoding="utf-8").splitlines():
        kode, _, navn = linje.partition("#")
        kode = kode.strip().upper()
        if kode:
            ut[kode] = navn.strip() or kode
    return ut


EURONEXT = ("https://live.euronext.com/en/pd_es/data/stocks/download?mics=XOSL%2CXOAS")  # Oslo Børs + Euronext Expand Oslo


def hent_oslo_bors():
    """Laster ned lista over alle aksjer på Oslo Børs fra Euronext og lagrer den i data/oslo_bors.json.
    Går det galt, brukes forrige liste."""
    skjema = urllib.parse.urlencode({"args[fe_type]": "csv", "args[fe_layout]": "ver",
                                     "args[fe_decimal_separator]": ".", "args[fe_date_format]": "d/m/Y"}).encode()
    foresp = urllib.request.Request(EURONEXT, data=skjema, headers={"User-Agent": "Mozilla/5.0"})
    tekst = urllib.request.urlopen(foresp, timeout=60).read().decode("utf-8-sig")
    rader = list(csv.reader(io.StringIO(tekst), delimiter=";"))
    hode = next(i for i, r in enumerate(rader) if "Symbol" in r)
    navn_i, kode_i, isin_i = rader[hode].index("Name"), rader[hode].index("Symbol"), rader[hode].index("ISIN")
    ut = {}
    for r in rader[hode + 1:]:
        if len(r) <= max(navn_i, kode_i, isin_i):
            continue
        kode, isin = r[kode_i].strip().upper(), r[isin_i].strip()
        if kode and len(isin) == 12 and kode.replace("-", "").isalnum():
            ut[kode + ".OL"] = r[navn_i].strip()
    if len(ut) < 100:
        raise ValueError(f"for få aksjer i lista ({len(ut)})")
    (DATA / "oslo_bors.json").write_text(json.dumps(dict(sorted(ut.items())), ensure_ascii=False, indent=0), encoding="utf-8")
    print("Oslo Børs:", len(ut), "aksjer")


def les_alle():
    """Alle aksjer som skal hentes: hele Oslo Børs + startlisten (i tilfelle Euronext-lista mangler noe)."""
    fil = DATA / "oslo_bors.json"
    alle = json.loads(fil.read_text(encoding="utf-8")) if fil.exists() else {}
    for kode, navn in les_startliste().items():
        alle.setdefault(kode, navn)
    return alle


def parallelt(jobb, koder):
    """Kjører jobben for mange aksjer samtidig (4 om gangen), og gir tilbake (kode, svar eller feil)."""
    def en(kode):
        try:
            return kode, jobb(kode), None
        except Exception as e:
            return kode, None, e
        finally:
            time.sleep(0.3)
    with ThreadPoolExecutor(4) as p:
        return list(p.map(en, koder))


def nokkeltall(kode, navn):
    info = yf.Ticker(kode).info or {}
    kurs = tall(info.get("currentPrice") or info.get("regularMarketPrice"))
    if kurs is None:
        raise ValueError("fant ingen kurs")
    return {
        "kode": kode,
        "navn": info.get("longName") or info.get("shortName") or navn,
        "valuta": info.get("currency") or "NOK",
        "kurs": kurs,
        "forrige": tall(info.get("regularMarketPreviousClose") or info.get("previousClose")),
        "kjop": tall(info.get("bid")),
        "salg": tall(info.get("ask")),
        "dagHoy": tall(info.get("dayHigh")),
        "dagLav": tall(info.get("dayLow")),
        "volum": info.get("volume") or info.get("regularMarketVolume"),
        "aarHoy": tall(info.get("fiftyTwoWeekHigh")),
        "aarLav": tall(info.get("fiftyTwoWeekLow")),
        "pe": tall(info.get("trailingPE"), 1),
        "pb": tall(info.get("priceToBook"), 2),
        "borsverdi": info.get("marketCap"),
        "utbyttegrad": tall(info.get("payoutRatio"), 3),       # andel av overskuddet, 0.75 = 75 %
        "exDato": dato(info.get("exDividendDate")),             # siste/neste dato for rett til utbytte
        "bransje": info.get("industry") or info.get("sector"),
    }


def historikk(kode):
    """Daglige sluttkurser og alle utbytter fra 1. januar for 6 år siden."""
    t = yf.Ticker(kode)
    start = datetime.date(datetime.date.today().year - 6, 1, 1)
    hist = t.history(start=start.isoformat(), interval="1d", auto_adjust=False)
    if hist.empty:
        raise ValueError("ingen kurshistorikk")
    # Kompakt lagring: første dato, så antall dager mellom hver kurs, og selve kursene
    dager, kurser, forrige = [], [], None
    for d, r in hist.iterrows():
        k = tall(r["Close"])
        if k is None:
            continue
        d = d.date()
        dager.append(0 if forrige is None else (d - forrige).days)
        kurser.append(k)
        if forrige is None:
            forste = d
        forrige = d
    utbytte = [[d.date().isoformat(), round(float(v), 4)]
               for d, v in t.dividends.items() if d.date() >= start]
    return {"kode": kode, "start": forste.isoformat(), "dager": dager, "kurser": kurser, "utbytte": utbytte}


def kjor_kurs(alle):
    fil = DATA / "kurser.json"
    gammel = {}
    if fil.exists():  # behold forrige tall hvis en aksje feiler denne gangen
        gammel = {a["kode"]: a for a in json.loads(fil.read_text()).get("aksjer", [])}
    aksjer, feil = [], []
    for kode, svar, e in parallelt(lambda k: nokkeltall(k, alle[k]), list(alle)):
        if svar:
            aksjer.append(svar)
        else:
            print("FEIL", kode, e)
            feil.append(kode)
            if kode in gammel:
                aksjer.append(gammel[kode])
    print("Kurser:", len(aksjer) - len([k for k in feil if k in gammel]), "OK,", len(feil), "feil")
    fil.write_text(json.dumps({
        "oppdatert": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "standard": list(les_startliste()),   # startlisten for nye brukere og enheter
        "feil": feil,
        "aksjer": aksjer,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def kjor_historikk(alle):
    mappe = DATA / "historikk"
    mappe.mkdir(parents=True, exist_ok=True)

    def lagre(kode):
        (mappe / f"{kode}.json").write_text(json.dumps(historikk(kode), separators=(",", ":")), encoding="utf-8")
        return True
    svar = parallelt(lagre, list(alle))
    for kode, _, e in svar:
        if e:
            print("FEIL historikk", kode, e)
    print("Historikk:", sum(1 for _, ok, _ in svar if ok), "OK")
    for f in mappe.glob("*.json"):  # rydd bort aksjer som ikke lenger er på børsen
        if f.stem not in alle:
            f.unlink()


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    hva = sys.argv[1:] or ["liste", "kurs", "historikk"]
    if "liste" in hva or not (DATA / "oslo_bors.json").exists():
        try:
            hent_oslo_bors()
        except Exception as e:
            print("FEIL: fikk ikke lista fra Euronext, bruker forrige:", e)
    alle = les_alle()
    if "historikk" in hva:
        kjor_historikk(alle)
    if "kurs" in hva:
        kjor_kurs(alle)
