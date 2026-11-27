# RAID log

`raid_log.csv` is a Risks, Actions, Issues, Decisions (plus Dependencies) register for
the Westar + Great Plains integration, rebuilt from Evergy's public integration updates
to the Missouri PSC and other public filings.

| Column | Meaning |
|---|---|
| `basis` | **Fact**: restates the filing in `source_url`. **Fact + analyst framing**: the facts are from the filing; how they're framed as a risk or dependency is mine. **Analyst**: derived from this project's outputs. |
| `status`, `as_of` | Status as of the latest public source, not today |
| `owner_role` | Illustrative role, not a named person |

It shows how an IMO would carry these items. It isn't a reproduction of Evergy's internal register.
