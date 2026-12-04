# Traffic desk handbook

## T1. Packet and time

The UTF-8 scenario files are `shift.json` and `airchecks.jsonl`. Identifiers are case-sensitive. A tick is 15 seconds. Tick positions are nonnegative integers measured from the same start of the day.

| Shift field | Contents |
|---|---|
| `stations` | Each station has an `id`, a `breaks` array, and sponsor cooldowns in the `spacing` object. Each break has globally unique `id`, absolute `start` tick and positive `ticks` capacity. Breaks for one station are chronological and do not overlap. |
| `incidents` | Each original airing group has `id` and the provisional Boolean `ledger_missed`. |
| `spots` | Each replacement obligation has `id`, `station`, `incident`, `sponsor`, duration in `ticks`, inclusive earliest and latest break IDs in `ready` and `due`, positive integer `points`, and `docket` rank unique within its station. |

There are at most three stations, four breaks and ten spots per station, and five ticks per break. Spots last one or two ticks. Sponsor cooldowns are nonnegative. The incident and sponsor references are defined in the packet.

## T2. Action file

Write one JSON object per line. These are the two action forms.

```jsonl
{"break":"Q-42","op":"play","spot":"P-38","proof":"R-26"}
{"break":"Q-42","op":"wait","ticks":1}
```

All fields except wait ticks are strings. Wait ticks is a positive integer. Blank lines, JSON formatting, property order and extra fields have no effect. An empty plan is valid. A malformed action fails the scenario.

## T3. Silent replay

The desk groups actions by break and replays each station independently in chronological break order. Actions retain file order within each break. An unknown break has no effect. The cursor starts at the beginning of the break. Actions after it is full have no effect.

A wait advances the cursor by its tick count, up to the end of the break. A play advances it by the spot's duration, capped at the end. A play with an unknown spot ID advances one tick.

A play starts the spot at the old cursor position if all these conditions hold.

- The spot belongs to this station, has never been requested in a non-full break on this station, and is within its ready and due breaks.
- It fits in the break and the signed aircheck authorizes replacement. The action cites the controlling report.
- If a previous replacement for the same sponsor aired on this station, its exclusive end tick plus the sponsor's spacing is at most the new start tick.

The first request for a known spot on its own station while a break has room is final, even if the play fails. Further requests spend time and cannot air it. Failed plays leave silence and do not affect sponsor spacing. A successful play records its break, start tick and proof ID. Sponsor spacing carries between breaks.

## T4. Release target

Maximize the sum of points for spots aired on each station. Among equally valuable plans, compare the start ticks in ascending docket order. Prefer the earlier tick at the first difference. An unaired spot sorts after any aired spot.

The verifier checks each spot's final status. It also checks the break, start and proof whenever it aired. Any plan producing the same final records is accepted.
