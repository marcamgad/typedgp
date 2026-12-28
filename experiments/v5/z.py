import mpmath as mp,subprocess,re
from concurrent.futures import ThreadPoolExecutor
mp.mp.dps=30
o=subprocess.run([r'..\v3\cfinal8.exe','--zeros','100'],capture_output=True,text=True,encoding='utf-8',errors='replace').stdout
iv=re.findall(r'\[(\S+), (\S+)\]',o)[:100]; ok=0
for i,(a,b) in enumerate(iv,1):
    t=mp.zetazero(i).imag; ok+= mp.mpf(a)<=t<=mp.mpf(b)
print('zeros from mpmath inside the enclosures',ok,'of',len(iv)); print(o[-420:])
