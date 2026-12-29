# issue_fit

Which open issues are actually worth handing to a developer.

An issue list sorted by "good first issue" is not sorted by anything useful. The
label is applied by maintainers who mean different things by it, half the issues
have no reproduction, and the thread with forty comments is either a friendly
discussion or a fight. This scores issues against a developer's skills and reads
the issue body for the things that decide whether the fix is reachable.

```
$ python3 issue_fit.py issues.json profile.json
5 issue(s), best fit first.

   12  CLI crashes when config file is empty  (#41)
        written in python
        labelled good first issue
        matches cli
        has reproduction detail
        names files or paths
        includes code or logs
        barely discussed

    6  Add TypeScript types for the cache API  (#44)
        written in typescript
        labelled help wanted
        matches cache
        very short body
        barely discussed
```

## What moves the score

| Signal | Effect |
| --- | --- |
| Repository language is in the developer's languages | +3 |
| A friendly label (`good first issue`, `help wanted`, `beginner`) | +2 |
| A title word matches the developer's topics | +2 |
| The body has reproduction detail | +2 |
| The body names files or includes code and logs | +1 each |
| Barely discussed (two comments or fewer) | +1 |
| Very short body | −2 |
| More than fifteen comments | −2 |
| A design label (`discussion`, `rfc`, `needs-design`, `epic`) | −3 |
| Already assigned | −4 |

Every score comes with its reasons, so a developer can disagree with one signal
without throwing the ranking away. That is the point of printing them.

## Run it

```
python3 issue_fit.py issues.json profile.json
python3 issue_fit.py --selftest
```

```json
// profile.json
{"languages": ["Python", "TypeScript"], "topics": ["cli", "parser", "cache"]}
```

An issue needs `number` and `title`; everything else is optional and simply
scores nothing when absent.

Python 3 standard library only, no dependencies.

## What it is not

It reads the issue text, not the codebase, so it cannot tell whether a fix is
actually small. It decides which issues are worth reading first, which is the
step before that judgement.

Built by Deepak Adhikari.
