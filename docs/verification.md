# Verification guide

## Start the local preview

```sh
docker compose up --build -d --wait
uvx --from playwright==1.66.0 playwright install chromium
uv run --no-project --with playwright==1.66.0 python qa/smoke.py
```

The default gateway address is `http://127.0.0.1:8080/`. Use `--channel chrome` or
`--channel msedge` to test with an installed browser. Test screenshots are saved in
`build/qa/`.

## Browser coverage

| Session | Viewport | Workflow |
| --- | --- | --- |
| Desktop | 1440 × 1000 | Portfolio, explorer with a plain CSV, and report search and downloads |
| Mobile | 390 × 844 | Explorer with a gzip upload, report, and responsive portfolio |
| Compact desktop | 1050 × 920 | Report, portfolio, then invalid, corrupt, oversized, and malware test uploads |

The runner warms the explorer before opening three concurrent sessions. Each session has
separate cookies and storage. The checks cover both simulations, all
available estimators, the published PSX case, recomputation with distinct synthetic data,
and download and upload removal. The malware fixture is the inert EICAR test signature.

## Gateway and transport

The script checks the content-security policy, origin-protected uploads, compression,
cache headers, and search metadata. An upload without the expected XSRF token must be
rejected. The rate-limit test sends a fixed burst of 180 requests to loopback, checks for
200 and 429 responses, and verifies that the service responds afterward.

The homepage and report use fresh per-response CSP nonces. The explorer allows its local
scripts and the pinned Streamlit startup script by SHA-256 hash. It permits inline styles
for widget theming. Protected HTML and explorer responses use `no-store`. Public static
assets use cache validation and a one-hour lifetime.

## Dependency audit

```sh
uv export --locked --all-extras --no-emit-project --no-hashes --format requirements-txt -o build/dependencies.txt
uvx --from pip-audit==2.10.1 pip-audit --disable-pip --no-deps -r build/dependencies.txt
```

## Verification record

On 12 December 2026, all three browser sessions completed their workflows with distinct
results from the uploaded synthetic data. The local gateway accepted 83 of 180 requests
and returned 429 for the remaining 97. The accepted requests had a 125.9 ms p95 latency,
and the explorer health check succeeded afterward. This measurement covers the local preview.

The Python suite passed 95 tests with 92.05% coverage. The dependency audit reported no
known advisories across 87 locked Python distributions.

[Security policy](https://github.com/ahmershahdev/closureimpact/blob/main/SECURITY.md)
