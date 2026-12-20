#!/usr/bin/env python3
"""Zet zoekresultaten van open.overheid.nl om naar RSS-bestanden.

Leest feeds.json. Per feed worden meerdere zoektermen opgevraagd (alleen
in de titel van documenten, gesorteerd op publicatiedatum), samengevoegd,
gefilterd en weggeschreven als docs/<bestand>.xml. Daarnaast komt er een
docs/alles.xml met alle feeds bij elkaar.
Gebruikt alleen de standaardbibliotheek van Python 3.
"""
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from email.utils import format_datetime
from pathlib import Path
from xml.sax.saxutils import escape

API = "https://open.overheid.nl/overheid/openbaarmakingen/api/v0/zoek"
SITE = "https://open.overheid.nl"
MAP = Path(__file__).parent
MAX_PER_FEED = 100


def haal_op(term, alleen_titel=True, voorbeelden=None):
    """Haalt de 50 nieuwste documenten voor één zoekterm op."""
    if voorbeelden is not None:  # testmodus: opgeslagen API-antwoorden
        return voorbeelden.get(term, {"resultaten": []})
    params = {"zoektekst": term, "start": "0", "aantalResultaten": "50", "sort": "publicatiedatum"}
    if alleen_titel:
        params["zoekveld"] = "titel"
    verzoek = urllib.request.Request(
        API + "?" + urllib.parse.urlencode(params),
        headers={"User-Agent": "openoverheid-rss/2.0", "Accept": "application/json"},
    )
    with urllib.request.urlopen(verzoek, timeout=60) as antwoord:
        return json.load(antwoord)


def patroon(lijst):
    return re.compile("|".join(lijst), re.IGNORECASE) if lijst else None


def verzamel(feed, altijd_uit, voorbeelden=None):
    """Voegt de resultaten van alle termen samen, ontdubbelt en filtert."""
    uit = patroon(altijd_uit + feed.get("uitsluiten", []))
    vereist = patroon(feed.get("vereist", []))
    documenten = {}
    for term in feed["termen"]:
        try:
            data = haal_op(term, feed.get("alleen_titel", True), voorbeelden)
        except Exception as fout:  # één mislukte term mag de feed niet tegenhouden
            print(f"  let op: '{term}' mislukt: {fout}", file=sys.stderr)
            continue
        for resultaat in data.get("resultaten", []):
            doc = resultaat.get("document", {})
            titel = doc.get("titel") or ""
            if not doc.get("id") or not titel:
                continue
            if uit and uit.search(titel):
                continue
            if vereist and not vereist.search(titel):
                continue
            documenten.setdefault(doc["id"], resultaat)
        if voorbeelden is None:
            time.sleep(0.5)  # de site niet overvragen
    gesorteerd = sorted(
        documenten.values(),
        key=lambda r: (r["document"].get("openbaarmakingsdatum", ""), r["document"].get("mutatiedatumtijd", "")),
        reverse=True,
    )
    return gesorteerd[:MAX_PER_FEED]


def datum(tekst):
    dag = datetime.strptime(tekst[:10], "%Y-%m-%d").replace(hour=12, tzinfo=timezone.utc)
    return format_datetime(dag)


def maak_rss(naam, omschrijving, resultaten):
    regels = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0">',
        "<channel>",
        f"<title>{escape(naam)}</title>",
        f"<link>{SITE}/</link>",
        f"<description>{escape(omschrijving)}</description>",
        "<language>nl</language>",
        f"<lastBuildDate>{format_datetime(datetime.now(timezone.utc))}</lastBuildDate>",
    ]
    for resultaat in resultaten:
        doc = resultaat["document"]
        delen = []
        if doc.get("publisher"):
            delen.append(f"<p><b>{escape(doc['publisher'])}</b></p>")
        if doc.get("omschrijving"):
            delen.append(f"<p>{escape(doc['omschrijving'])}</p>")
        fragment = re.sub(r"<[^>]+>", "", resultaat.get("highlightedText") or "").strip()
        if fragment and fragment != doc.get("titel"):
            delen.append(f"<p>{escape(fragment)}</p>")
        regels.append("<item>")
        regels.append(f"<title>{escape(doc['titel'])}</title>")
        regels.append(f"<link>{SITE}/details/{escape(doc['id'])}</link>")
        regels.append(f"<guid isPermaLink=\"false\">{escape(doc.get('pid') or doc['id'])}</guid>")
        if doc.get("openbaarmakingsdatum"):
            regels.append(f"<pubDate>{datum(doc['openbaarmakingsdatum'])}</pubDate>")
        regels.append(f"<description>{escape(''.join(delen))}</description>")
        regels.append("</item>")
    regels += ["</channel>", "</rss>"]
    return "\n".join(regels) + "\n"


def main():
    instellingen = json.loads((MAP / "feeds.json").read_text(encoding="utf-8"))
    voorbeelden = None
    if len(sys.argv) > 1:  # testmodus: python3 maak_feed.py voorbeelden.json
        voorbeelden = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    uit = MAP / "docs"
    uit.mkdir(exist_ok=True)
    alles = {}
    gelukt = 0
    for feed in instellingen["feeds"]:
        resultaten = verzamel(feed, instellingen.get("altijd_uitsluiten", []), voorbeelden)
        if not resultaten and (uit / f"{feed['bestand']}.xml").exists():
            print(f"{feed['bestand']}.xml: niets opgehaald, oude versie blijft staan")
            continue
        gelukt += 1
        tekst = "Nieuwe documenten op open.overheid.nl met in de titel: " + ", ".join(feed["termen"])
        (uit / f"{feed['bestand']}.xml").write_text(maak_rss(feed["naam"], tekst, resultaten), encoding="utf-8")
        print(f"{feed['bestand']}.xml: {len(resultaten)} documenten")
        for resultaat in resultaten:
            alles.setdefault(resultaat["document"]["id"], resultaat)
    if alles:
        samen = sorted(alles.values(), key=lambda r: r["document"].get("openbaarmakingsdatum", ""), reverse=True)[:200]
        (uit / "alles.xml").write_text(
            maak_rss("Open overheid - energie (alles)", "Alle energiefeeds van open.overheid.nl samen", samen),
            encoding="utf-8",
        )
        print(f"alles.xml: {len(samen)} documenten")
    sys.exit(0 if gelukt else 1)


if __name__ == "__main__":
    main()
