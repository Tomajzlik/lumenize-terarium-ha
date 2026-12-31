# LumenIZE Terárium – Home Assistant

Česká lokální integrace pro vlastní řídicí aplikaci **LumenIZE Terárium 1.12** (API 2), která běží na Android tabletu. Podporuje jedno svítidlo Arcadia LumenIZE ProT5. Integrace není oficiálním produktem Arcadia a nekomunikuje se svítidlem přímo. Samotná Android aplikace je samostatný předpoklad.

## Co umí

- Ověřený režim, aktuální plánovaný jas a naposledy přenesený den.
- Sedmidenní výhled světelného programu, sezónní a tropické klima.
- Ovládání počasí, sezón, ručního jasu a limitu jasu.
- Diagnostiku výpadků, zmeškaného přenosu, neověřeného zápisu a PINu.
- Grafickou kartu v češtině, distribuovanou spolu s integrací.
- Volitelný Blueprint pro upozornění v Home Assistantu.

Home Assistant se dotazuje tabletu přes lokální HTTP API po 30 sekundách. Pravidelné čtení stavu z HA nevyvolává žádnou Bluetooth operaci. Tablet zůstává jediným BLE řadičem. Příkazy ovládání mohou přepsat program nebo vypnout automatiku; provádějí se výslovně uživatelem, ne automaticky z HA.

## Instalace přes HACS

Vyžaduje Home Assistant 2025.1.0 nebo novější, HACS a běžící kompatibilní aplikaci na tabletu dostupném z HA v místní síti.

1. V HACS otevřete nabídku se třemi tečkami a **Vlastní repozitáře** (Custom repositories).
2. Vložte `https://github.com/Tomajzlik/lumenize-terarium-ha`, vyberte kategorii **Integrace** (Integration) a přidejte.
3. Vyhledejte **LumenIZE Terárium** a stáhněte jej. Restartujte Home Assistant.
4. V Nastavení → Zařízení a služby → Přidat integraci vyhledejte **LumenIZE Terárium**.
5. Zadejte místní IPv4 adresu tabletu, port (výchozí 8080) a skutečné uživatelské jméno/heslo nastavené v aplikaci. Údaje zůstávají v konfiguraci vlastního HA.
6. Zkontrolujte, že zařízení v HA zobrazuje stav. Doporučená je rezervace IP adresy tabletu v DHCP.

## Změna IP adresy tabletu

V Nastavení → Zařízení a služby otevřete integraci **LumenIZE Terárium** a v nabídce konkrétního připojení (tři tečky) vyberte **Překonfigurovat / Reconfigure**. Zadejte novou místní IPv4 a port. Přihlašovací údaje se znovu nezadávají; integrace je použije k ověření, že jde o stejné svítidlo. Pouze při úspěšném ověření se aktualizuje existující připojení a integrace se znovu načte. Entity a automatizace nejsou odstraňovány.

## Grafická karta (bez kopírování JavaScriptu)

Po přidání integrace v Nastavení → Nástěnky → tři tečky → Zdroje (pokročilý režim profilu) přidejte jednou nový zdroj typu **JavaScript modul**:

```text
/lumenize_terarium/lumenize-terarium-card.js?v=1.7
```

Obnovte stránku prohlížeče. Kartu přidejte jako ruční YAML kartu:

```yaml
type: custom:lumenize-terarium-card
title: Terárium
# initial_tab: weather  # volitelné otevření rovnou na Počasí
```

Vlastní panel nebo podstránku můžete vytvořit podle ukázky v [examples/UKAZKA_PODSTRANKY.yaml](examples/UKAZKA_PODSTRANKY.yaml). Integrace sama nepřepisuje dashboardy ani jejich konfiguraci. Pokud byly zdroje dříve přidány ručně z /local, nahraďte zdroj výše a ponechte jen jednu verzi karty. Při dalším vydání stačí aktualizovat integraci v HACS a restartovat HA; při potížích s cache obnovte stránku.

## Volitelné oznámení poruchy

V Nastavení → Automatizace a scény → Blueprinty → Importovat blueprint vložte:

```text
https://github.com/Tomajzlik/lumenize-terarium-ha/blob/main/blueprints/automation/lumenize_terarium/porucha.yaml
```

Z blueprintu vytvořte automatizaci. Vyberte čtyři poruchové binární senzory (výpadek Bluetooth, zmeškaný denní přenos, neověřený zápis, PIN odmítnut), senzor **Světelný plán** a senzor **Poslední chyba**. Oznámení se objeví v HA, pokud porucha trvá alespoň minutu nebo tablet není dostupný dvě minuty. Nemění stav světla ani neprovádí automatické restarty. Blueprint je samostatný import (HACS ho s integrací automaticky neinstaluje).

## Důležité poznámky

- Karta odlišuje poslední ověřený režim od návrhu budoucího programu. Plánovaný jas je očekávaná hodnota z potvrzené křivky (nebo nastavený ruční jas), nikoli živé měření. Při neověřeném zápisu, neznámém profilu nebo nedostupnosti tabletu není hodnota dostupná. Stavový údaj raw v AUTO se během cyklu nemění a je pouze v diagnostice.
- Změny plánovací konfigurace se ukládají do tabletu. Aktuální program se nezmění, dokud není výslovně spuštěn nový režim nebo dokud nenastane naplánovaný denní přenos.
- Plné úpravy časů, profilů a pravděpodobností zůstávají v tabletové aplikaci.
- API je určeno pro důvěryhodnou místní síť. Nevystavujte port tabletu přímo do internetu; nepoužívejte stejné heslo pro další služby.
- Bezpečné UVB nastavení a minimální noční klid je nutné ověřit podle konkrétního terária, vzdálenosti od zvířete a měření UV indexu.
- Stav testování: syntaktická kontrola Pythonu a JavaScriptu, simulovaný API server, 169 případů shody plánovače s Android aplikací, simulované ovládání karty v prohlížeči. Nasazení na konkrétní HA a HACS musí ověřit uživatel.

## Verze

- 1.7.0: oprava interpretace jasu po testu skutečného svítidla. V režimu AUTO vrací stavový bajt hodnotu z aktivace programu, nikoli aktuální výstup. Původní entita jasu zachovává unikátní ID a nyní poskytuje plánovaný jas z naposledy ověřeného programu podle času tabletu (ruční režim: nastavená hodnota). Aktualizuje se běžným 30s HTTP čtením bez dalších BLE požadavků. Graf zobrazuje pouze plán a ukazatel, raw zůstává v diagnostice. Dřívější entity očekávané raw hodnoty a odchylky se již nevytvářejí; případné nedostupné staré entity lze odstranit. Platí i pro API 2 aplikace 1.11 při aktualizaci pouze HA.

- 1.6.0: pasivní sledování jasu s aplikací 1.11. Modré body v grafu ověřeného programu jsou odečty svítidla, oranžové označují pouze orientační rozdíl nad 5 raw jednotek. Křivka je plán, ne měření; raw hodnota není procento ani měření UVB. HA nevyvolává žádné další BLE požadavky. V diagnostice jsou poslední odečet, očekávaná/hlášená raw hodnota, rozdíl a počty za sedm dní; úplná historie je v exportu APK. Dokud význam stavového bajtu neověříme na skutečném svítidle, odchylka není porucha a nezpouští žádné zásahy. Starší APK zůstává kompatibilní.

- 1.5.0: změna IP adresy a portu řídicího tabletu přes existující konfiguraci HA, s ověřením identity svítidla. Zachovává přihlášení i entity; URL zdroje karty zůstává stejná (v=1.4).

- 1.4.0: karta včetně boxů s časy, křivek, tlačítek a výstrah dědí aktivní motiv Home Assistantu. Při automatickém přepínání se barvy aktualizují bez zásahu do konfigurace. Kompaktní přehled pro tablet na šířku, graf a výhled vedle sebe; žlutý ukazatel aktuálního času a interpolovaného plánovaného jasu; limit jasu v Počasí; odstranění běžného nápisu Úsporný režim BLE a poznámky s verzí karty. Vlastní navigace a hlavní dlaždice SM-X115 zůstávají v samostatném panelu. Pokud externí tabletový panel dříve přidával vlastní CSS, značku aktuálního času nebo přesouval části karty, odstraňte tyto již zabudované úpravy z externího panelu, aby se neaplikovaly dvakrát. Čas a jas žluté značky jsou pouze výpočtem z posledního ověřeného programu, nikoli novým měřením.

- 1.3.0: detailní časová osa, přesné časy začátku náběhu a konce stmívání, délka osvětlení a časy v sedmidenním plánu. Nemění denní program ani Bluetooth. Karta funguje s aplikací 1.9 i 1.10.

- 1.2.0: distribuce v jednom repozitáři HACS, grafická karta přímo z integrace, import blueprintu z GitHubu, bez předvyplněných přihlašovacích údajů.
- 1.1.0: dashboard a rozšířená diagnostika.
