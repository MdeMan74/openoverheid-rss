# open.overheid.nl naar RSS

Dit haalt één keer per dag de nieuwste documenten van open.overheid.nl op en zet ze als RSS-bestand klaar voor Feedly. Het draait gratis op GitHub.

## Eenmalig instellen

1. Maak op github.com een nieuwe **openbare** repository, bijvoorbeeld `openoverheid-rss`.
2. Upload alle bestanden uit deze map, inclusief de map `.github`.
3. Ga naar Settings > Pages. Kies bij "Source" voor "Deploy from a branch", branch `main`, map `/docs`. Sla op.
4. Ga naar Actions, kies "Feed bijwerken" en klik op "Run workflow" voor de eerste keer.
5. Na een paar minuten staat de feed op:
   `https://<jouw-gebruikersnaam>.github.io/openoverheid-rss/alles.xml`
6. Plak dat adres in Feedly.

Daarna werkt het vanzelf, elke ochtend.

## Feeds

Er zijn negen themafeeds en één verzamelfeed. Na de eerste run staan ze op
`https://<jouw-gebruikersnaam>.github.io/openoverheid-rss/<bestand>.xml`:

`warmte`, `slim-gebruik`, `netten`, `batterij`, `wind`, `zon`, `labels-eisen`, `olie-gas`, `waterstof` en `alles`.

## Zoektermen aanpassen

Open `feeds.json`. Het script zoekt alleen in de **titel** van documenten. Zoeken in de volledige tekst levert vooral ruis op: omgevingsvisies en legesverordeningen waarin een woord één keer voorkomt.

Per feed:

- `termen`: de woorden waarop gezocht wordt. Een woord vindt ook samenstellingen: `warmte` vindt ook aardwarmte, warmtenet en warmteprogramma.
- `uitsluiten`: titels met een van deze woorden vallen af.
- `vereist`: als je dit invult, blijven alleen titels over waarin een van deze woorden staat.
- `alleen_titel`: zet op `false` om toch in de volledige tekst te zoeken.

`altijd_uitsluiten` bovenaan geldt voor alle feeds. Daar staan nu uitstelbrieven en mandaatbesluiten in.

## Goed om te weten

- GitHub zet geplande taken stil als er 60 dagen niets in de repository verandert. Zolang er nieuwe documenten zijn, wordt er dagelijks iets opgeslagen en loopt het door.
- Per zoekterm worden de 50 nieuwste documenten opgehaald. Bij de huidige termen komen er per term hooguit een paar per dag bij, dus er valt niets weg.
- Bij de eerste import zie je ook oudere documenten; daarna alleen wat er nieuw bijkomt.
