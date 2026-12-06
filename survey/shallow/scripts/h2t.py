import sys, html.parser, re
data = open(sys.argv[1], 'rb').read().decode('utf-8', 'replace')
if '<html' not in data[:5000].lower() and '<!doctype' not in data[:500].lower():
    print(data); sys.exit()
class P(html.parser.HTMLParser):
    def __init__(s): super().__init__(); s.out=[]; s.skip=0
    def handle_starttag(s,t,a):
        if t in ('script','style'): s.skip+=1
        if t in ('p','div','br','li','tr','h1','h2','h3','h4','pre','dt','dd','section','table'): s.out.append('\n')
        if t in ('h1','h2','h3','h4'): s.out.append('## ')
    def handle_endtag(s,t):
        if t in ('script','style'): s.skip-=1
    def handle_data(s,d):
        if not s.skip: s.out.append(d)
p=P(); p.feed(data)
t=''.join(p.out); t=re.sub(r'[ \t]+',' ',t); t=re.sub(r'\n\s*\n+','\n\n',t)
print(t)
