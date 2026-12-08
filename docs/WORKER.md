# Worker qualification

The container processes one bundled fixture and exits. Build with `docker build -t agentspeed-worker:dev -f Dockerfile.worker .`. In PowerShell set `$env:AGENTSPEED_WORKER = "container"` to select the isolated runner. Run `python -m unittest test_dashboard -v` before starting the server. A failed container job returns failed without switching to host Chromium.

The Docker launcher requests a private network namespace with only loopback, read-only root, a capped temporary filesystem, a non-root user, all capabilities dropped, no-new-privileges, and limits on processes, CPU, memory and duration. chromium-seccomp.json is the upstream Playwright v1.58.0 Docker profile from https://github.com/microsoft/playwright/blob/v1.58.0/utils/docker/seccomp_profile.json. Its default action denies unlisted syscalls. Chromium uses its user namespace sandbox.

The experimental transport resolves all address records before connecting directly to one approved socket address, retaining the original hostname for TLS. It only issues GET and returns redirects to its caller. The public entry point stays closed until an independently bounded broker applies policy and robots checks to every fetch and a public-flow integration test passes. No credentials or cloud resources are required to test fixtures.
