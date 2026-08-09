# StringSweeper

Finds hardcoded user-facing strings in an Android project (Compose + XML) that should live
in `strings.xml`. Enforces the no-hardcoded-strings rule. Stdlib only.

```bash
python3 string_sweeper.py [PROJECT_DIR]   # default: cwd
python3 string_sweeper.py --max 200
```

Detects `Text("literal")`, `label/hint/placeholder/contentDescription = "literal"` in Compose,
and `android:text/hint/contentDescription="literal"` in XML. Skips tests, `res/values/`, comments,
resource refs (`@string/…`), URLs, and package-like tokens. Exits non-zero if anything is found.
