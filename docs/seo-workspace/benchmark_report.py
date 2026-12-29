"""Time an actual filtered Sherlock request against a synthetic GSC snapshot."""
from pathlib import Path
import platform
from tempfile import TemporaryDirectory
from time import perf_counter

from fastapi.testclient import TestClient

from seo_analysis.storage.history import History
from seo_analysis.ui.dashboard import save
from seo_analysis.ui.studio import create_studio, studio_workspace


def run():
    with TemporaryDirectory() as path:
        workspace = studio_workspace(Path(path))
        history = History(workspace)
        history.add_project("Scale")
        pages = "Page,Clicks,Impressions,Position\n" + "".join(
            f"https://example.test/p/{i:05},1,2,3\n" for i in range(100_000))
        source = save(history, "Scale", dict(property="sc-domain:example.test",
            start="2026-01-01", end="2026-01-01"), [pages.encode()])
        with TestClient(create_studio(workspace), base_url="http://127.0.0.1:8766") as client:
            times = []
            for n in range(31):
                start = perf_counter()
                response = client.get(f"/seo/dashboard?project=Scale&source={source}&q=/p/{n%10}")
                times.append(perf_counter()-start)
                assert response.status_code == 200 and "10000 matching pages" in response.text
        print(platform.platform(), platform.processor())
        print(f"Cold request {times[0]:.3f}s. Warm p95 {sorted(times[1:])[28]:.3f}s over 30 requests.")


if __name__ == "__main__":
    run()
