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
