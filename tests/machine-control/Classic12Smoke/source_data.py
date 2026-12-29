"""Strict read-only subset evaluator for the reviewed AvZ1 classic12 fixture.
Never executes C++, never evaluates arbitrary Python expressions, and rejects
unknown tokens, identifiers and statements. This is a QA-only sandbox fallback,
not a general C++ interpreter or a replacement for the C++17 exporter.
"""
import hashlib,re
from collections import Counter
EXPECTED='d7ef2a7781b09519881c7bbe5ca19a77b2ea724ff674a1b5edf653c4f80ac57e'
SEEDS={'HBG_14':14,'KFD_35':35,'M_HBG_14':62,'HMG_15':15,'DXG_13':13,'YTZD_2':2,'XPG_8':8,'YGG_9':9,'HP_33':33,'YZBHS_37':37}
ZOMBIES={'PJ_0':0,'TT_4':4,'WW_8':8,'QS_11':11,'BC_12':12,'XC_15':15,'KG_17':17,'HT_14':14,'CG_3':3,'BY_23':23,'HY_32':32}
class Parser:
 def __init__(self,source):
  if len(source)!=873 or hashlib.sha256(source).hexdigest()!=EXPECTED:raise ValueError('unreviewed source')
  src=source.decode('ascii');prefix='#include <avz.h>\r\nusing namespace AvZ;\r\nvoid Script()'
  if not src.startswith(prefix):raise ValueError('unknown script preamble')
  rest=src[len(prefix):];pattern=re.compile(r'\s+|[A-Za-z_]\w*|[0-9]+|[{}(),;.\-+:]')
  tokens=[];i=0
  while i<len(rest):
   m=pattern.match(rest,i)
   if not m:raise ValueError('unknown token')
   if not m[0].isspace():tokens.append(m[0])
   i=m.end()
  self.t=tokens;self.i=0
 def peek(self):return self.t[self.i] if self.i<len(self.t) else None
 def pop(self):
  val=self.peek()
  if val is None:raise ValueError('unexpected EOF')
  self.i+=1;return val
 def expect(self,v):
  if self.pop()!=v:raise ValueError('expected '+v)
 def expr(self):
  sign=1
  if self.peek()=='-':self.pop();sign=-1
  val=self.pop()
  if val.isdecimal():parts=[(sign,int(val))]
  elif val=='wave':parts=[(sign,val)]
  else:raise ValueError('unsupported expression')
  while self.peek() in ('+','-'):
   sign=1 if self.pop()=='+' else -1;val=self.pop()
   if not val.isdecimal():raise ValueError('expected integer')
   parts.append((sign,int(val)))
  return tuple(parts)
 def seq(self,item):
  self.expect('{');out=[item()]
  while self.peek()==',':self.pop();out.append(item())
  self.expect('}');return out
 def pair(self):
  self.expect('{');a=self.expr();self.expect(',');b=self.expr();self.expect('}');return a,b
 def body(self):
  self.expect('{');out=[]
  while self.peek()!='}':
   cmd=self.pop()
   if cmd=='for':
    for x in ('(','auto','wave',':'):self.expect(x)
    waves=self.seq(self.expr);self.expect(')');out.append(('for',waves,self.body()));continue
   if cmd=='pao_operator':self.expect('.');cmd=self.pop()
   self.expect('(')
   if cmd=='OpenMultipleEffective':args=()
   elif cmd in ('SetZombies','SelectCards'):args=self.seq(self.pop)
   elif cmd in ('SetTime',):args=(self.expr(),);self.expect(',');args+=(self.expr(),)
   elif cmd=='Card':args=(self.pop(),);self.expect(',');args+=(self.expr(),);self.expect(',');args+=(self.expr(),)
   elif cmd in ('resetPaoList','pao','recoverPao'):
    if self.peek()=='{':args=self.seq(self.pair)
    else:a=self.expr();self.expect(',');args=[(a,self.expr())]
   else:raise ValueError('unsupported operation '+cmd)
   self.expect(')');self.expect(';');out.append((cmd,args))
  self.expect('}');return out

def read_source_plan(source,host):
 p=Parser(source);commands=p.body()
 if p.peek() is not None:raise ValueError('trailing code')
 ops=[];repeat=None;deck=None;roster=None;when=None
 def ev(expr,w):
  return sum(sign*(w if value=='wave' else value) for sign,value in expr)
 def execute(stmts,w=0):
  nonlocal repeat,deck,roster,when
  for statement in stmts:
   cmd,*tail=statement;args=tail[0]
   if cmd=='for':
    for value in args:execute(tail[1],ev(value,w))
   elif cmd=='OpenMultipleEffective':
    if repeat is not None:raise ValueError('duplicate repeat')
    repeat='main'
   elif cmd=='SetZombies':
    if roster is not None:raise ValueError('duplicate roster')
    roster=tuple(sorted(ZOMBIES[x] for x in args))
   elif cmd=='SelectCards':
    if deck is not None:raise ValueError('duplicate deck')
    deck=tuple(SEEDS[x] for x in args)
   elif cmd=='SetTime':when=(ev(args[1],w),ev(args[0],w))
   else:
    if when is None:raise ValueError('unset time')
    if cmd=='Card':ops.append(host.Operation(*when,'card',(SEEDS[args[0]],ev(args[1],w),ev(args[2],w))))
    elif cmd=='resetPaoList':ops.append(host.Operation(*when,'list',(1,*[ev(e,w) for pair in args for e in pair])))
    else:
     for r,c in args:ops.append(host.Operation(*when,'boundfire' if cmd=='pao' else 'boundrecover',(1,ev(r,w),100*ev(c,w))))
 execute(commands)
 if Counter(o.verb for o in ops)!={'boundfire':41,'boundrecover':12,'card':1,'list':1} or len(deck)!=10 or len(roster)!=11 or repeat!='main':raise ValueError('unexpected verified source shape')
 if not all(host._valid_op(*o.fields[:3],o.args) for o in ops):raise ValueError('invalid source data operation')
 return host.Plan(deck,tuple(ops),None,repeat,roster)
