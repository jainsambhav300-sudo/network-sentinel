# Network Sentinel dashboard

The dashboard is served locally by Docker Compose at http://localhost:3000.
It reads tenant-scoped telemetry from the FastAPI service through a server-side
request, so API credentials and internal service URLs are not sent to the browser.

Run the complete local demo from the repository root:

```bash
./scripts/run-demo.sh
```
