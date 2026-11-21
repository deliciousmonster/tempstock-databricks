# REQ-046 framing read, 2026-11-21 2:25 pm MST

Command: grep -rniE "job application|apply(ing)? for|hiring|interview|candidate" agents/brief.md agents/requirements.md presentation/ README.md

```
agents/brief.md:14:The owner's questions and answers are each repository's `interview.md`. The rulings that are
agents/brief.md:256:  options, the crew's pick first and marked "(Recommended)". Each answer lands in `interview.md` or
agents/brief.md:258:- **The SDLC set.** crewkit's `sdlc` owns the five documents: this brief, `interview.md`,
agents/requirements.md:634:  job application; verbatim quotes of the original request stay as recorded.
```

Result: no application framing. The hits are the SDLC's interview.md and REQ-046's own statement.
