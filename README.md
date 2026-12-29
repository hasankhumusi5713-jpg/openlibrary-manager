# OpenLibrary Manager

An open-source starter application for managing a small library's catalogue, members, and book circulation.

## Features

- Dashboard with collection and circulation statistics
- Add and search books
- Register and search members
- Issue available books to members
- Record book returns
- SQLite database created automatically

## Run locally

Requires Python 3.10 or newer.

```bash
python -m venv .venv
# macOS/Linux:
source .venv/bin/activate
# Windows:
.venv\\Scripts\\activate

pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000 in your browser.

## Development status

This is an early MVP intended for learning, testing, and community contribution. It has not yet been security-audited or validated for production use. Do not enter real personal information or use it as the sole record system for a library.

## Contributing

Issues and pull requests are welcome. Please describe the problem, expected behaviour, and steps to reproduce bugs.

## Licence

MIT. See [LICENSE](LICENSE).
