"""Henter børsdata fra Yahoo Finance for aksjene i aksjer.txt.

To typer kjøring (styres av GitHub, se .github/workflows/hent-data.yml):
  python hent_data.py kurs        -> data/kurser.json          (siste kurs og nøkkeltall)
  python hent_data.py historikk   -> data/historikk/KODE.json  (kurser og utbytte i 7 år)
Nettsiden (index.html) leser disse filene og regner ut resten."""
import json, math, sys, datetime, pathlib, time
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


def les_liste():
    """Leser aksjer.txt: tickerkode og navnet i kommentaren."""
    ut = {}
    for linje in (MAPPE / "aksjer.txt").read_text(encoding="utf-8").splitlines():
        kode, _, navn = linje.partition("#")
        kode = kode.strip().upper()
        if kode:
            ut[kode] = navn.strip() or kode
    return ut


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


def kjor_kurs(liste):
    fil = DATA / "kurser.json"
    gammel = {}
    if fil.exists():  # behold forrige tall hvis en aksje feiler denne gangen
        gammel = {a["kode"]: a for a in json.loads(fil.read_text()).get("aksjer", [])}
    aksjer, feil = [], []
    for kode, navn in liste.items():
        try:
            aksjer.append(nokkeltall(kode, navn))
            print("OK", kode)
        except Exception as e:
            print("FEIL", kode, e)
            feil.append(kode)
            if kode in gammel:
                aksjer.append(gammel[kode])
        time.sleep(0.5)
    fil.write_text(json.dumps({
        "oppdatert": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
        "feil": feil,
        "aksjer": aksjer,
    }, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def kjor_historikk(liste):
    mappe = DATA / "historikk"
    mappe.mkdir(parents=True, exist_ok=True)
    for kode in liste:
        try:
            (mappe / f"{kode}.json").write_text(
                json.dumps(historikk(kode), separators=(",", ":")), encoding="utf-8")
            print("OK historikk", kode)
        except Exception as e:
            print("FEIL historikk", kode, e)
        time.sleep(0.5)
    for f in mappe.glob("*.json"):  # rydd bort aksjer som er fjernet fra listen
        if f.stem not in liste:
            f.unlink()


if __name__ == "__main__":
    DATA.mkdir(exist_ok=True)
    liste = les_liste()
    hva = sys.argv[1:] or ["kurs", "historikk"]
    if "historikk" in hva:
        kjor_historikk(liste)
    if "kurs" in hva:
        kjor_kurs(liste)
