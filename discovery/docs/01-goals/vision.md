# Vision

## Kernsatz

Für Teams, die ein gewachsenes System übernehmen, pflegen oder erneuern wollen, beschreibt
discovery dessen heutigen Stand nach docspine: von oben nach unten, Epic für Epic, in schmalen
Tiefenbohrungen. Am Ende jeder Sitzung steht eine brauchbare Doku, nie ein halbfertiges Ganzes.

## Problem

Ein gewachsenes System erfüllt die Anforderungen, die über Jahre an es gestellt wurden. Ob noch
alle gelten, ob es sie gut erfüllt und wo abgelöste Anforderungen im Code liegen geblieben sind,
weiß niemand genau. Das Wissen steckt im Code und in den Köpfen weniger Personen; eine Doku fehlt
oder ist veraltet.

Wer von unten beschreibt („wofür ist dieses Attribut?“), schreibt ab, was das System tut, und
adelt dabei Ablagerungen zu Anforderungen. Wer alles auf einmal beschreiben will, wird nie
fertig.

## Abgrenzung

- **Zu `spine-adopt`:** adopt zieht eine vorhandene Doku in die Struktur von docspine um;
  discovery erarbeitet eine Doku, wo keine brauchbare ist.
- **Zur Weiterentwicklung:** discovery beschreibt nur. Was bleibt, sich ändert oder wegfällt,
  entscheidet das Team danach mit specification und implementation.
- **Zum Code:** discovery ändert keinen Code und keine Tests. Tests zu verknüpfen und fehlende
  zu schreiben ist Arbeit von implementation.

## Zielgruppe und Stakeholder

Teams, die ein System übernehmen, modernisieren oder ablösen wollen, und Berater, die ein fremdes
System für ihre Kunden aufnehmen.

Stakeholder: wer die Beschreibung führt; die Gruppen, die je Epic das Fachwissen haben (etwa
Fachbereich, Betrieb, Support); wer das System entwickelt und wartet.

## Erfolg

- Nach jeder Sitzung ist die Doku brauchbarer als vorher, und man kann jederzeit aufhören.
- Man sieht jederzeit, welche Epics beschrieben, welche bestätigt und welche angebohrt sind, und
  welcher Code noch zu keinem Epic gehört.
- Jede Beschreibung ist erkennbar als beobachtet oder bestätigt; aus Beobachtung wird Absicht
  nur, wenn eine Person sie bestätigt.
- Fehlende Tests und unbekannte Gründe werden benannt, nicht verdeckt.
- discovery endet mit einem Abschluss; danach gilt nur noch `docs/`, und nichts geht verloren.
