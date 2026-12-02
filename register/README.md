# traqer-register

What the traqer-skills plugin measures: one line per `/refine`, `/deliver`, `/fix-pr` and `/retro`
(date, sprint, ticket, story points, duration, tokens, cost, result and PR).

```
team.json                  the people who use the plugin (the `person` of each ~/.traqer-skills/config.json)
<project>/<person>.jsonl   one file per person for each product repo, named after the repo
```

The plugin writes and pushes these files by itself: each person only writes their own, straight to
`main`. Never edit someone else's file. `/sprint-report` reads the folder of the repo it runs in. The dashboard in `../dashboard` reads them too.

To join: clone this repo, add your name to `register/team.json`, and point `register_dir` in
`~/.traqer-skills/config.json` at the `register/` folder of the clone, not at the clone itself.
