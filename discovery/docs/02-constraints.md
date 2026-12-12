# Randbedingungen

## Technik

- **Baut auf docspine auf.** Die Ergebnisse von discovery sind eine Dokumentation nach docspine:
  Vision, Epics, Stories, Requirements. Die Prüfung von docspine prüft sie wie jede andere.
- **Unabhängig von Sprache und Technik des beschriebenen Systems.** Was discovery selbst
  berechnet, etwa die Zuordnung von Code zu Epics, arbeitet auf Dateien und Pfaden, nicht auf
  Sprachelementen.
- **Python, Werkzeug nur mit der Standardbibliothek,** ohne Installation.
- **Liest Code und vorhandene Dokumente, ändert sie nicht.** Code, Tests, Build und
  Konfiguration des beschriebenen Systems bleiben unverändert, ebenso vorhandene Dokumente.
  discovery schreibt nur seine eigenen Ergebnisse.
- **Kein laufendes System vorausgesetzt.** Vieles lässt sich aus Code und Oberfläche ableiten;
  ein laufendes System hilft, etwa bei einer Vorführung, ist aber nicht nötig.

- **Doku und Code in einem Git-Repo.** Die Doku liegt unter `docs/`, der Code des beschriebenen
  Systems im selben Repo. Liegt der Code nicht in Git vor, etwa weil er aus einer Umgebung ohne
  Git geliefert wird, wird er vorher in ein Repo übernommen. Das ist die Ausgangsannahme;
  andere Anordnungen sind möglich, aber nicht vorgesehen.

## Umfang

- **Nie der ganze Code auf einmal.** Ein gewachsenes System ist größer als der Kontext eines
  Agenten; gelesen wird je Ebene und je Epic nur, was nötig ist.
- **Über viele Sitzungen,** mit Pausen und wechselnden Personen. Der Stand liegt im Repo, nicht
  im Gedächtnis eines Agenten.

## Daten und Personen

- **Keine echten Daten.** discovery liest keine Produktionsdaten und legt keine ab; Beispiele in
  der Doku sind erfunden.
- **Rollen statt Namen.** Wer bestätigt oder Wissen trägt, wird als Rolle festgehalten, nie mit
  Namen; das gilt auch für Hinweise aus der Git-Historie.
- **Nichts verlässt das Repo.** Keine externen Dienste; alle Ergebnisse bleiben beim
  beschriebenen System.

## Organisation

- **Fachleute haben wenig Zeit.** Sitzungen sind kurz und vorbereitet; Erkundung geschieht vorher.
- **Bestätigen kann nur eine Person.** discovery schlägt vor und bestätigt nie selbst.
