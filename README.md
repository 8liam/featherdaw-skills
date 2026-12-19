# openstudio-skills

Agent skills for making beats with the [openstudio](https://github.com/8liam/openstudio) DAW over its MCP server.

```sh
npx skills add 8liam/openstudio-skills
```

## Skills

| Skill | What it does |
| --- | --- |
| `openstudio-good-song` | Start here. Runs the other skills in order, from an empty project to a mixed WAV and stems. |
| `openstudio-jerk-beat` | Jerk drums and 808: the 3-3-3 snare, clap roll, quarter-note open hat, chants and the bouncing 808. |
| `openstudio-layered-lead` | A lead in four layers: a three-part bell melody, a sampled hook, a counter melody and a pad. |
| `openstudio-song-arrangement` | A 32-bar form with an intro, one-bar breaks and drops, A/B patterns and markers. |
| `openstudio-mix-master` | Insert chains, a master chain, and per-section loudness checks in place of listening. |
| `openstudio-flp-import` | Converts an FL Studio `.flp` to an `.osp`: notes, steps, clips and levels, with a sound picked for each channel. |

Install one skill: `npx skills add 8liam/openstudio-skills --skill openstudio-jerk-beat`

## Needs

- openstudio with its MCP server (`openstudio-mcp`) connected to your agent.
- A sample library with drum one-shots, an 808, a few vocal chants and a lead one-shot.
- Python 3 for the scripts in `scripts/`. They use the standard library only.

MIT licensed.
