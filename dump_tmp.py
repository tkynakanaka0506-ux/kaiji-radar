import os,json,zlib,base64,time
from concurrent.futures import ThreadPoolExecutor
from disclosure import edinet,extract
key=os.environ["EDINET_API_KEY"];out={}
for n in open("dump.ids").read().split():
    time.sleep(.3)
    try: out[n]=[[r["要素ID"],r["値"]] for r in edinet.fetch_rows(n,key) if r.get("要素ID","").endswith("TextBlock")]
    except edinet.EdinetError as e: print("NG",n,e)
b=base64.b64encode(zlib.compress(json.dumps(out,ensure_ascii=False).encode(),9)).decode()
for i in range(0,len(b),20000): print("DUMP:"+b[i:i+20000])
