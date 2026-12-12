# Dank

docspine erfindet wenig neu, sondern verbindet bewährte Arbeiten und ruft ausgereifte Werkzeuge
auf. Großer Dank an die Menschen dahinter.

## Mitgelieferter Code

Das Prüfwerkzeug nutzt die Python-Standardbibliothek und bündelt genau eine fremde Bibliothek:

| Bibliothek | Wofür | Lizenz |
|---|---|---|
| [PyYAML](https://pyyaml.org) | Frontmatter und Profile lesen, eingepackt in `spine.pyz` | MIT ([Lizenztext](hub/cli/docspine/_vendor/PyYAML-LICENSE)) |

## Aufgerufene Werkzeuge

Diese Werkzeuge werden nicht mit docspine verteilt. Module rufen sie auf, wo das Projekt sie
nutzt; wer sie einsetzt, installiert sie selbst und beachtet ihre Lizenz.

- **security** dirigiert fertige Scanner (Semgrep, Trivy, gitleaks, OWASP ZAP, Nuclei, naabu,
  Nmap). Tabelle mit Zweck und Lizenz: [security/ACKNOWLEDGEMENTS.md](security/ACKNOWLEDGEMENTS.md).
- **acceptance** führt Akzeptanztests in der Integration
  [Robot Framework mit Browser](acceptance/integrations/robot-browser.md) aus:
  [Robot Framework](https://robotframework.org), [Browser](https://robotframework-browser.org)
  (auf Basis von [Playwright](https://playwright.dev)) und RequestsLibrary.
- **implementation** bindet Builds an, zuerst [Maven](https://maven.apache.org) mit
  [JUnit 5](https://junit.org).

## Ideen und Standards

- **[arc42](https://arc42.org)** von Gernot Starke und Peter Hruschka: die Gliederung der Doku.
- **[IREB](https://www.ireb.org)** mit dem CPRE-Lehrplan: Begriffe und Grundsätze des
  Requirements Engineering.
- **[EARS](https://alistairmavin.com/ears/)** von Alistair Mavin und Kollegen: der Satzbau der
  Requirements.
- **[Architecture Decision Records](https://adr.github.io)** nach Michael Nygard.
- **[ISTQB](https://www.istqb.org)** mit dem Lehrplan Foundation Level: das Vokabular des Testens.
- **[Mermaid](https://mermaid.js.org)**: Diagramme als Text.
- **[Agent Skills](https://agentskills.io)** und **[AGENTS.md](https://agents.md)**:
  werkzeugübergreifende Wege, KI-Agenten Abläufe und Einstieg mitzugeben.
- Die **Docs-as-Code**-Bewegung.

Ausführlicher in der Doku des hub: [hub/docs/README.md](hub/docs/README.md#dank).
