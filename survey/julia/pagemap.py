import re,sys
lines=open(sys.argv[1]).read().split('\n')
# page markers: lines starting with number followed by spaces and title, or ending with number
pm=[]
for i,l in enumerate(lines):
    m=re.match(r'^(\d{1,3})\s{3,}[A-Z][\w ,\-]+$',l.strip()) 
    m2=re.match(r'^\d{1,2}\.\d{1,2}\s+[A-Z][\w ,\-]+?\s{3,}(\d{1,3})$',l.strip())
    if m: pm.append((i+1,int(m.group(1))))
    elif m2: pm.append((i+1,int(m2.group(1))))
def page(n):
    best=None
    for ln,p in pm:
        if ln<=n: best=p
    return best
for a in sys.argv[2:]:
    print(a, page(int(a)))
