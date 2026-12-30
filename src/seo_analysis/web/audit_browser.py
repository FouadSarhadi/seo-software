"""Replay a bounded sample in a fresh offline browser using only approved responses."""

from datetime import datetime, timezone
from pathlib import Path
import os, sys, json, shutil, subprocess
from urllib.parse import urldefrag
from seo_analysis.web.transport import BudgetExceeded, ScopeError
from seo_analysis.core.urls import url_key

READ = r"""() => {
const clean=s=>(s||'').replace(/\s+/g,' ').trim().slice(0,8192);
const h=document.querySelectorAll('h1');
return {title:clean(document.title),heading:clean(h[0]?.textContent),headings:h.length,
description:clean(document.querySelector('meta[name="description" i]')?.content),
canonical:Array.from(document.querySelectorAll('link[rel~="canonical" i][href]')).filter(n=>n.getAttribute('href').trim()).slice(0,100).map(n=>n.href)};}"""


def replay(record, html, fetcher):
    url = record["url"]
    scripts = {}
    skipped = attempts = 0
    for item in record["markup"].get("assets", []):
        if item.get("kind") != "script":
            continue
        src = urldefrag(item["url"]).url
        if src in scripts:
            continue
        if attempts >= 5 or not fetcher.in_scope(src):
            skipped += 1
            continue
        try:
            attempts += 1
            response = fetcher.get(src, follow_redirects=False)
        except (ScopeError, BudgetExceeded):
            skipped += 1
            break
        if (
            response.final_status == 200
            and not response.truncated
            and not response.error
            and "javascript" in response.content_type.lower()
        ):
            scripts[src] = response.raw
        else:
            skipped += 1
    env = dict(os.environ)
    node = shutil.which("node")
    if node and sys.platform == "win32":
        env.setdefault("PLAYWRIGHT_NODEJS_PATH", node)
    if getattr(sys, "frozen", False):
        return {"error": "Use the Python launcher for automatic browser checks."}
    try:
        data = json.dumps(
            [
                url,
                html,
                {k: v.decode("utf8", "replace") for k, v in scripts.items()},
                skipped,
            ]
        )
        result = subprocess.run(
            [sys.executable, "-B", "-m", "seo_analysis.web.audit_browser"],
            input=data.encode("utf8"),
            capture_output=True,
            env=env,
            timeout=24,
            check=True,
        )
        return json.loads(result.stdout)
    except (subprocess.SubprocessError, OSError, ValueError):
        return {
            "error": "Browser process failed or exceeded its time limit. Try a manual capture."
        }


def _run(url, html, scripts, skipped):
    try:
        from playwright.sync_api import sync_playwright, Error
    except ImportError:
        return {"error": "Install the browser extra and Edge or Chromium."}
    try:
        with sync_playwright() as pw:
            channel = None if Path(pw.chromium.executable_path).exists() else "msedge"
            browser = pw.chromium.launch(
                channel=channel, headless=True, chromium_sandbox=True, timeout=10000
            )
            context = browser.new_context(
                service_workers="block", accept_downloads=False, offline=True
            )
            served = False

            def handle(route):
                nonlocal served
                req = route.request
                if req.resource_type == "document" and not served:
                    served = True
                    route.fulfill(
                        body=html,
                        content_type="text/html; charset=utf-8",
                        headers={
                            "Content-Security-Policy": "default-src 'none'; script-src 'self' 'unsafe-inline'; form-action 'none'; base-uri 'self'"
                        },
                    )
                elif req.resource_type == "script" and req.url in scripts:
                    route.fulfill(
                        body=scripts[req.url], content_type="application/javascript"
                    )
                else:
                    route.abort()

            context.route("**/*", handle)
            context.route_web_socket("**/*", lambda socket: socket.close())
            page = context.new_page()
            errors = []
            page.on("pageerror", lambda err: errors.append(True))
            page.goto(url, wait_until="domcontentloaded", timeout=6000)
            page.wait_for_timeout(900)
            values = page.locator("html").evaluate(
                "el => (" + READ + ")()", timeout=3000
            )
            if not served or url_key(page.url.split("#")[0]) != url_key(url):
                return {"error": "Browser navigation changed the page."}
            browser.close()
            return dict(
                values,
                version=1,
                url=url,
                observed=datetime.now(timezone.utc).isoformat(),
                skipped=skipped,
                errors=len(errors),
                scripts=len(scripts),
            )
    except (Error, OSError, ValueError):
        return {
            "error": "Browser unavailable or timed out. Check Edge or Chromium, or capture manually."
        }


if __name__ == "__main__":
    print(json.dumps(_run(*json.loads(sys.stdin.buffer.read()))))
