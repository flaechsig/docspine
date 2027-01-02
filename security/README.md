# security

security ist die Speiche von [docspine](../README.md) für den Security-Test **eigener,
autorisierter** Anwendungen. Das Rückgrat ist die **Befund-Kette**: vom Verdacht über den
reproduzierbaren, schadensfreien Nachweis bis zur Maßnahme, verbunden über feste IDs und vom
Prüfwerkzeug geprüft. security dirigiert fertige Scanner, baut keine eigenen.

## Wofür

Scanner liefern viel Lärm und keine durchgängige Spur; was bestätigt, behoben oder verworfen
wurde, ist später kaum nachvollziehbar. security macht daraus einen wiederholbaren, belegbaren
Ablauf: Jeder Fund bekommt eine feste ID, einen harmlosen Nachweis und eine Maßnahme, und der
Bericht wird erzeugt, nicht von Hand geschrieben. Keine fremden Ziele, kein DoS, nichts
Zerstörerisches.

## Skills

| Skill | Wann |
|---|---|
| `/spine-sec-run` | Standardlauf auf einem eigenen Branch: Scan, Verifikation aller Kandidaten und Bericht in einem Zug, ohne Rückfragen bis zur Frage nach der Doku |
| `/spine-sec-enum` | Angriffsfläche erfassen: Ports und Dienste, Technik, Web-Endpunkte |
| `/spine-sec-scan` | die passenden Scanner fahren (Code, Abhängigkeiten, Secrets, laufende Anwendung, bekannte Lücken) und je echtem Verdacht einen Befund-Kandidaten anlegen |
| `/spine-sec-verify` | einen Kandidaten mit dem kleinsten harmlosen Nachweis bestätigen oder verwerfen, mit Reproduktion, Auswirkung und Maßnahme |
| `/spine-sec-triage` | nach einem (nächtlichen) Lauf: neue Logs gegen die vorhandenen Befunde halten, Lärm und Dubletten aussortieren |
| `/spine-sec-report` | Befunde prüfen, Risiko bewerten, Bericht erzeugen; überträgt bestätigte Befunde als Risiko in Kapitel 11 der Doku |

```mermaid
flowchart LR
    E[enum<br/>Angriffsfläche] --> S[scan<br/>Kandidaten] --> V[verify<br/>bestätigt / verworfen] --> R[report<br/>Bericht, Kapitel 11]
    N[nächtlicher Lauf] --> T[triage] --> V
```

`spine-sec-run` fasst scan, verify und report zu einem Durchlauf zusammen.

## Einschalten

security kommt mit docspine, in dessen Version. Im Verzeichnis der zu testenden Anwendung
installieren ([Schnellstart](../README.md#schnellstart)):

```
curl -fsSL https://github.com/flaechsig/docspine/archive/refs/heads/dist.tar.gz | tar -xz --strip-components=1 && python3 .spine/spine.pyz modules
```

Dann `security` im Profil unter `modules` eintragen, zum Beispiel
`modules: [specification, implementation, security]`, und `python3 .spine/spine.pyz modules`
ausführen.

Danach Claude Code im Projekt starten und einen Lauf beginnen, etwa mit `/spine-sec-run` oder
phasenweise mit `/spine-sec-scan`, `/spine-sec-verify` und `/spine-sec-report`.

## Wie es arbeitet

security wird in die zu testende Anwendung eingebaut; die Tests laufen dort auf einem eigenen
Branch, die Ergebnisse gehen nach `main`. Rohausgaben der Scanner landen unter `logs/`,
Befunde unter `security-review/`. Der Stack wird selbst erkannt, fehlende Scanner laufen als
Docker-Container.

Wie ein Befund aufgebaut ist, sein Lebenszyklus und die Scanner-Flotte stehen im Projekt in
`.spine/security/STANDARD.md`. Das Prüfwerkzeug:
`python3 .spine/security/security.py {check,render,list,new,scanners,version,pre-push,install-hook}`.
Hat die Anwendung einen Agenten-Einstieg (`AGENTS.md`), gehört dort ein kurzer Verweis auf
`.spine/security/STANDARD.md` hinein.

## Voraussetzungen

Was der hub braucht (Git, Python 3.9 oder neuer), dazu Docker für die Scanner, die nicht lokal
installiert sind.

## Weiter

- [docs/README.md](docs/README.md): die Doku von security
- [AGENTS.md](AGENTS.md): Einstieg für Agenten und Prüfungen vor dem Commit
- [ACKNOWLEDGEMENTS.md](ACKNOWLEDGEMENTS.md): die Scanner, ihr Zweck und ihre Lizenzen
- [LICENSE](LICENSE): 0BSD, wie ganz docspine
