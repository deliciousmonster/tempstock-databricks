# Knowledge

Durable facts about this folder that a later session would otherwise rediscover: how something here
behaves, a trap and its cause, where a thing lives. One fact a file, named in kebab case after its
`name`, opening with:

    ---
    name: <kebab-case-name>
    description: "<one line: the fact, specific enough to decide whether to load it>"
    metadata:
      type: project | reference | feedback
    ---

A fact true of every project belongs in the crew's own `knowledge/`, not here. When a fact turns out
wrong, fix or delete its file; the journal keeps the history.

Notes drawn from the project's knowledge sources live apart, under `knowledge/<source>/`, in the same
frontmatter with `type: reference`, and add `sources:`, the files they cite. `knowledge/sources.yaml` declares the sources and
`knowledge/sources.md`, rewritten by `developer knowledge index`, lists those notes; `developer knowledge guide`
is how they're drawn.
