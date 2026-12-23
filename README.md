# SSD Automations

A public collection of automations for [OpsMx SSD](https://www.opsmx.com/). An automation is a saved list of plain-language requests that SSD's chat carries out in order.

**[Browse the catalog](https://opsmx.github.io/ssd-automations/)** by use case, persona or function.

Install from the **Marketplace** tab in SSD, in releases that include it.

## Before you use one

- Anyone can propose an automation. Automated checks look at format, and a maintainer reviews each pull request. Neither proves what an automation will do.
- An automation runs **with your access** in your SSD instance. Read its requests before you install or update it.

## Layout

| Path | What is there |
|---|---|
| `automations/` | one YAML file per automation; this is what SSD installs |
| `docs/` | README and example output for an automation, at the same path |
| `templates/` | files to copy |
| `taxonomy.yaml` | allowed personas, functions and use cases |

To add or change one, see [CONTRIBUTING.md](CONTRIBUTING.md).
