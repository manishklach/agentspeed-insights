from supervisor import execute
from broker import Broker
from fixtures import BASE, MAIN

def fixture_reader(url,limit):
    if url.endswith("/robots.txt"): return 404,"text/plain",None,b""
    return 200,"text/html",None,(BASE+MAIN).encode()

if __name__=="__main__":
    url="https://example.com/"
    def redirected_reader(resource,limit):
        if resource==url:
            return 302,"","/world/",b""
        status,media,location,body=fixture_reader(resource,limit)
        if media=="text/html":
            body+=b"<!--"+b"x"*(3*1024*1024)+b"-->"
        return status,media,location,body
    result=execute(url,Broker(url,redirected_reader))
    print(result["protocol"],result["scores"])
    assert len(result["observation"]["runs"])==3
    assert all(r["denied"]==0 for r in result["observation"]["runs"])
    assert all(r["labPerformance"]["scriptMs"] is not None for r in result["observation"]["runs"])
