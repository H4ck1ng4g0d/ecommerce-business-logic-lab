# Start here — Kali Linux

1. `python3 -m venv .venv`
2. `source .venv/bin/activate`
3. `python -m pip install -r requirements.txt`
4. `python -m unittest discover -s tests -v`
5. `uvicorn app.main:app --host 127.0.0.1 --port 8002`
6. In another terminal: `curl -s http://127.0.0.1:8002/catalog | python3 -m json.tool`
7. Read `docs/HTTP-EXERCISES.md` for the baseline, mutation and independent Oracle of each scenario.

Only fictional content is included. This lab intentionally contains insecure endpoints. Do not expose it to other devices or the Internet.
