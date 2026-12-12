# Vision

## Kernsatz

Für Teams, die nach docspine arbeiten, setzt accspine (Arbeitsname) die Akzeptanzkriterien
der Stories in abnahmefähige Testläufe um und schließt so den Kreis von der Spezifikation
über das Produkt zurück zur Spezifikation: Schon beim Ableiten der Tests zeigt sich, wo ein
Kriterium unklar oder unvollständig ist, und jeder rote Lauf wird so eingeordnet, dass er
einen Fehler im Produkt oder eine Lücke in der Spezifikation benennt.

## Problem

In Projekten ohne ausgeprägtes Testmanagement ist die Verbindung zwischen Stories und
Akzeptanztests meist lose: über Namen, Tickets oder das Wissen Einzelner. Sie liegt außerhalb
der Spezifikation, niemand prüft sie, und sie driftet. Aber auch mit Testmanagement schließt
sich der Kreis oft nicht: Rote Läufe werden behoben, doch selten wird gefragt, was sie über die
Spezifikation sagen, weil Testmanagement und Spezifikation getrennt liegen.

## Abgrenzung zu docspine

accspine ergänzt docspine: docspine läuft ohne accspine vollständig, accspine braucht docspine
als Eingang (Story-IDs und Akzeptanzkriterien).

docspine prüft, ob jedes Akzeptanzkriterium **gefordert** ist; das lässt sich am Text
entscheiden. accspine prüft, ob es sich **abnehmen** lässt; das zeigt sich erst beim Versuch,
den Test zu bauen. Beides findet Lücken in der Spezifikation, aber verschiedene: docspine die
fehlende Forderung, accspine die fehlende Vorbedingung, Rolle oder Beobachtbarkeit.

Typische Lücken, die erst beim Ableiten auffallen:

- **Vorbedingung fehlt:** welcher Datenbestand, welcher Zustand, angelegt von wem?
- **Rolle unklar:** wer darf es, und was sieht, wer es nicht darf?
- **Nur der Gutfall:** was passiert, wenn der Schritt scheitert?
- **Nicht beobachtbar:** „wird gespeichert“ — woran sieht man das von außen?
- **Begriff mehrdeutig:** „aktuell“, „gültig“, „sofort“.

## Zielgruppe und Stakeholder

Teams, die ein Projekt mit docspine dokumentieren. Projekte ohne ausgeprägtes Testmanagement
profitieren am meisten: Ihnen fehlt die Verbindung zwischen Stories und Akzeptanztests, die
accspine herstellt. Wo Testmanagement besteht, liefert accspine abnahmefähige Läufe und den
Rückfluss in die Spezifikation zu; Planung, Berichte und Freigabe bleiben dort.

Stakeholder: wer eine Story stellt und ihre Akzeptanzkriterien formuliert; wer die Tests betreibt;
wer die Erkenntnisse in die Doku übernimmt.

## Erfolg

- Jeder Akzeptanztest lässt sich auf das Akzeptanzkriterium seiner Story zurückführen, und
  die Prüfung meldet, wo dieser Bezug fehlt oder ins Leere zeigt.
- Ein Kriterium, das sich nicht in einen Test übersetzen lässt, geht als offene Frage an die
  Story zurück, bevor ein Lauf startet.
- Ein Testfall ändert sich nur, wenn sich sein Akzeptanzkriterium ändert; er wird einmal
  abgeleitet und liegt versioniert im Repo.
- Die Testfälle bleiben stabil, wenn sich die Technik ändert (Oberfläche, Framework oder
  Testtreiber); angepasst werden nur die technischen Schichten darunter.
- Jeder Lauf prüft einen definierten Versionsstand des Produkts in einer benannten
  Umgebung, und das Ergebnis nennt beides.
- Jeder rote Lauf ist eingeordnet, bevor er etwas in der Doku ändert.

## Nicht-Ziele

- Kein Ersatz für Testmanagement: accspine unterstützt Projekte, in denen es fehlt oder
  schwach ausgeprägt ist; wo es vorhanden ist, ergänzt accspine es.
- Keine Formalisierung in der Story: Die Akzeptanzkriterien bleiben die Aufzählung des
  Anforderungsstellers (docspine ADR-0030). Given/When/Then gehört in die Tests.
- Kein Ersatz für Unit- und Integrationstests; Requirements werden weiter dort nachgewiesen.
- Kein Teil des Merge-Gates: Akzeptanztests setzen oder entziehen kein `verified`.
- Kein exploratives Testen: Ein Agent, der das Produkt frei erkundet, kann Hinweise liefern,
  liefert aber keinen Abnahmenachweis.
- Keine Korrekturen am Produkt im Lauf: Behoben wird im Projekt, auf eigenen Branches.

## Qualitätsziele

- **Reproduzierbarkeit:** Derselbe Versionsstand in derselben Umgebung liefert dasselbe
  Ergebnis.
- **Stabilität:** Änderungen der Technik treffen nur die technischen Schichten, nicht die
  Testfälle.
- **Nachvollziehbarkeit:** Von der Story über den Testfall bis zum eingeordneten Ergebnis
  ist jeder Schritt verfolgbar.

## Themen

Die Vision bricht sich in Epics herunter. Übersicht mit Stories und Status:
[01-goals](README.md).
