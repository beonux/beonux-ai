# Runbook (beonux-ai)

## Is it on?

```sh
systemctl --user status beonux-ai.service
```

`condition unmet` means that there is no model, so the assistant is off.

## It says that it does not know

Questions about Beonux need no model. Any other one does. Check the service above, then its messages:

```sh
journalctl --user -u beonux-ai.service -b
```

## The setup says that the download was damaged or changed

Its SHA-256 is not the expected one. Nothing was kept or started. Run the setup again. If it repeats, report it through the [security policy](../SECURITY.md).

## Turn it off and remove everything

```sh
systemctl --user disable --now beonux-ai.service
rm -r ~/.local/share/beonux/models ~/.config/beonux/ai-policy.json
```

## Before a change is merged

Run `make test`, `make coverage` and `make sbom`. CI runs them too.
