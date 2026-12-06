import re,sys
lines=open(sys.argv[1]).read().split('\n')
start,end=int(sys.argv[2]),int(sys.argv[3])
sec=''
i=start
while i<end:
    l=lines[i]
    m=re.match(r'^(\d{1,2}\.\d{1,2})\s{2,}\S',l)
    if m: sec=m.group(1)
    if re.match(r'^\s*requires\(',l):
        req=l.strip()
        j=i+1
        while req.count('(')>req.count(')') and j<i+8:
            if lines[j].strip() and not re.match(r'^\d+\s+\S',lines[j].strip()) and not re.search(r'\s{10,}\d+$',lines[j]):
                req+=' '+lines[j].strip()
            j+=1
        # find name in following lines
        name=''
        for k in range(j,j+8):
            mm=re.match(r'^\s*[\w<>:, ]*?\b(\w+)\s*\(',lines[k])
            if mm and not lines[k].strip().startswith('requires') and not re.match(r'^\s*\d',lines[k]):
                name=mm.group(1);break
        print(f'{sec}\t{i+1}\t{name}\t{req}')
        i=j;continue
    i+=1
