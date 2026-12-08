"""One fixture job per container. External URL support requires a qualified transport."""
import json
import sys

from collector import collect
from fixtures import PAGES
from scoring import score

def main():
    request = json.loads(sys.stdin.buffer.readline(4097))
    url = request["url"]
    if request.get("mode") == "brokered":
        from live import live
        print(json.dumps({"report":live(url)},allow_nan=False),flush=True)
        return
    if url not in PAGES:
        raise ValueError("Ineligible destination")
    json.dump(score(collect(url)), sys.stdout, allow_nan=False)

if __name__ == "__main__":
    main()

