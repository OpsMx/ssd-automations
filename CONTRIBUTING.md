# Contributing an automation

**What you publish is public and permanent.** Closing a pull request or deleting a file does not remove copies. Check your text for internal hostnames, repository and application names, account IDs, people's names and secrets. Use a `{{parameter}}` for anything specific to your organisation.

## Steps

1. Build and run the automation in SSD against a demo application.
2. Add the YAML file, either with **Publish** in SSD or by copying [`templates/automation.yaml`](templates/automation.yaml).
3. Add documentation to the same branch (optional, recommended): see below.
4. Open the pull request and fix anything the check reports.
5. A maintainer confirms that the description matches what the requests do, then merges. The [catalog](https://opsmx.github.io/ssd-automations/) updates by itself.

## The automation file

| Field | Rule |
|---|---|
| `apiVersion`, `kind` | as in the template |
| `name` | 3 to 60 characters |
| `description` | required, at most 500 characters; say what the requests actually do |
| `functions`, `personas` | at least one each, from [`taxonomy.yaml`](taxonomy.yaml), at most 10 |
| `requests` | 1 to 20, run in order; each at most 2,000 characters, 20,000 in total |
| parameters | `{{name}}` in a request: letters, digits and underscores, not starting with a digit; at most 10 |

## Path rules

- `automations/com/<you or your organisation>/<area>/<name>.yaml`, using only letters, digits, `-` and `_`.
- The path below `automations/`, without `.yaml`, with `/` written as `.`, is the automation's identity.
- **Do not move or rename a published file.** That creates a new automation, and existing installs of the old one are marked withdrawn.
- Do not change another publisher's files without their agreement.

Any change to a YAML file is a new version. People who installed it see the difference and choose whether to update.

## Documentation

For `automations/<path>.yaml`, add to `docs/<path>/`:

- `README.md`, from [`templates/README.md`](templates/README.md): when to use it, what you need first, the parameters and the limits.
- `example-output.md`, from [`templates/example-output.md`](templates/example-output.md): real output from a demo application.

With both, the catalog marks the automation **Documented** and lists it first. Videos are linked from the README, not stored here: SSD downloads the whole repository on every sync.

## Writing requests

- Say plainly what each request does. If a request changes anything (raises a pull request, starts a scan, sends data somewhere), say so in the description.
- Do not ask for data to be sent outside the user's SSD instance without making it obvious in the name and description.

## Run the checks locally

```sh
pip install -r scripts/requirements.txt
python scripts/validate.py
python scripts/build_catalog.py _site
```
