# one known edit (edit1), asked with TRUE options: the statement must not switch a check off
import edit1; from g4 import *
S={';':'semicolon','\t':'tab',',':'comma',' ':'blank'}
def make(n,seed):
    out=[]
    for c in edit1.make(n,seed):
        m=re.search(r"sep='(.*?)' dec=(\d)",c.note); s=m.group(1).replace('\\t','\t')
        if s not in S: continue
        o=['--separator',S[s]]
        if m.group(2)=='1' or c.id[-1] in'13579': o+=['--decimal','comma' if m.group(2)=='1' else 'point']
        c.opts=list(c.opts)+o; c.note+=' tail'; out.append(c)
    return out
