# featherdaw-skills

Agent skills for making beats with the [FeatherDAW](https://github.com/8liam/featherdaw) DAW over its MCP server.

```sh
npx skills add 8liam/featherdaw-skills
```

## Skills

| Skill | What it does |
| --- | --- |
| `featherdaw-good-song` | Start here. Runs the other skills in order, from an empty project to a mixed WAV and stems. |
| `featherdaw-jerk-beat` | Jerk drums and 808: the 3-3-3 snare, clap roll, quarter-note open hat, chants and the bouncing 808. |
| `featherdaw-layered-lead` | A lead in four layers: a three-part bell melody, a sampled hook, a counter melody and a pad. |
| `featherdaw-song-arrangement` | A 32-bar form with an intro, one-bar breaks and drops, A/B patterns and markers. |
| `featherdaw-mix-master` | Insert chains, a master chain, and per-section loudness checks in place of listening. |

Install one skill: `npx skills add 8liam/featherdaw-skills --skill featherdaw-jerk-beat`

## Needs

- FeatherDAW with its MCP server (`featherdaw-mcp`) connected to your agent.
- A sample library with drum one-shots, an 808, a few vocal chants and a lead one-shot.
- Python 3 for the note generators in `scripts/`. They use the standard library only.

MIT licensed.
