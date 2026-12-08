from supervisor import execute
from broker import Broker
from fixtures import BASE, MAIN

def fixture_reader(url,limit):
    if url.endswith("/robots.txt"): return 404,"text/plain",None,b""
    return 200,"text/html",None,(BASE+MAIN).encode()

if __name__=="__main__":
    url="https://example.com/"
    result=execute(url,Broker(url,fixture_reader))
    print(result["protocol"],result["scores"])
    assert len(result["observation"]["runs"])==3
    assert all(r["denied"]==0 for r in result["observation"]["runs"])
