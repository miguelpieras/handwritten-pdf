"""Literal text and explicit math. Ordinary $, &, @, _, ^ and braces stay visible."""
import re
import unicodedata as ud
from letters import FORMS, form

# The same pen units as letters.py. Median lowercase height is ten units.
extra = {
    '"':(6,'1.1,16 .2,12|5,16 4.1,12'),
    '¡':(3,'1.3,9.5 1.4,8.7|1.5,5.1 .7,-4'),
    '€':(12,'11.4,13.3 7,15 3,12 1.7,6 3.1,1.3 7.5,.1 11.5,2|0,8.9 9.2,9|0,5.8 8.7,5.9'),
    '$':(10,'9,12.4 6.3,14.4 1.2,12.4 .6,9.6 4.5,7.3 8.8,5.3 8.2,1.7 3.7,.1 .2,2.1|5,17.1 4.5,-2'),
    '£':(12,'10.7,13.4 7.1,15 3.7,12.8 4.7,6 3,1 .3,0! 11,.4|.7,7.4 8.2,7.5'),
    '&':(13,'12.3,0 6.5,7.2 2.8,13 5,15 7.9,13 7,10.6 1.6,6 .4,2.1 3.2,.1 8.4,2 12.5,7.8'),
    '@':(17,'11,9.8 8,11.3 5.2,8.8 5,5 8,4.7 11,10.4! 11,5 14.6,6 15.9,10.7 13.2,14.3 7.2,15 1.3,10.7 .5,4.4 4.6,-.5 12,.1'),
    '#':(13,'5,14 2,-.4|11,14 8,.1|.3,4.5 12.6,4.9|.6,9.3 13,9.7'),
    '_':(11,'0,-1.7 11,-1.8'), '^':(9,'0,10 4.8,15.2! 8.9,9.8'),
    '\\':(8,'.2,16 7.6,-2'), '\x60':(5,'.2,16 4.5,12'),
    '{':(7,'6.7,15.7 3,14 2.8,8.5 0,7! 3,5.8 2.4,.1 6,-2.2'),
    '}':(7,'0,15.7 3.5,14 3.8,8.5 6.7,7! 4,5.8 4.4,.1 .4,-2.2'),
    '•':(4,'1.3,6.1 1.1,7.6 2.7,7.3 2.4,5.5 .8,5.7 1.8,7.1 2.1,6.2'),
    '—':(16,'0,6.2 8,6 16.2,6.4'), '…':(10,'.1,0 .5,.6|4.4,.2 4.6,.9|9,.1 9.4,.8'),
    '«':(10,'4.6,11 .1,6! 4.2,1.4|9.3,11 5.1,6! 9.4,1.4'),
    '»':(10,'.5,11 4.7,6! .3,1.4|5.3,11 9.8,6! 5.2,1.4'),
    'º':(7,'5.6,13.8 4,15 1.1,14.1 .6,11.3 2.4,9.6 5,10.1 5.9,14|.5,7.9 6,8'),
    'ª':(7,'5.5,14 3.2,14.8 .7,12 1.7,10.1 5.3,14! 5.5,10|.3,8.1 6,8'),
    'ß':(10,'0,-2 .5,11.5 3.4,15.4 7.6,14.4 7.5,11 4,7.9! 7.8,6.2 8.8,2.9 7.4,.5 3,1.3'),
    '÷':(10,'0,6.7 10,6.9|5,10.4 5.3,11|4.8,2.1 5.2,2.9'),
    '↔':(18,'1,6.5 17.1,6.4|4.1,10 .2,6.6! 4.3,3|13,10 17.8,6.3! 13,3'),
    '↑':(7,'3.5,0 3.4,14|0,10.6 3.4,15! 7,10.4'), '↓':(7,'3.4,15 3.6,.4|0,4 3.5,0! 7,4.2'),
    '∫':(8,'8,17.7 6.1,18.1 4.3,15 3.1,1.6 1,-3.3 -1.5,-3'),
    '∂':(10,'.4,14.8 4.9,14 8,10.1 7.6,3 4.4,.3 1,1.5 .6,4.1 4.1,7 8.2,6.2'),
    'λ':(10,'0,15 2.1,14.4 5.3,7 9.6,.4|.1,.2 5.2,7'),
    'η':(10,'0,9.3 1,8.4 1.1,.3! 3.2,7.1 6.3,9.4 8.7,7.1 8.9,-6.7'),
    'γ':(10,'0,9.2 2.6,8.5 4.3,3 5,-6.1 4.3,-4.5 5.5,1.8 9.7,9.5'),
    'δ':(9,'7.7,14.1 4.8,15.5 2,14 4.3,10.1 7.8,6.5 7.3,1.5 3.4,0 .3,2.7 .9,6.6 5.4,9'),
    'τ':(10,'.2,8 3.3,9.5 9.8,9.4|5,9.4 4.2,2.2 5.6,.5 7.3,1'),
    'σ':(11,'10.7,9.4 4,9.4 .6,6.5 .5,2.7 3,.3 6.5,1.2 8.4,5.6 6.4,9.5'),
    'ψ':(12,'0,9.3 1.6,3 5.4,.3 10.1,4.1 11.3,9.4|6.2,14.3 5.2,-6.7'),
    'χ':(10,'0,10 2,9.3 7,-1 9,-3|9,10 7.2,8.9 0,-3.7'),
    'Ω':(15,'0,.2 5,.2! 1.7,5 1.9,11.6 6.6,15 12,13 13.4,7 10.4,.5! 15,.1'),
    'Φ':(14,'7,12.6 2.3,11.1 .6,7.1 3.4,3.8 10.2,3.3 13.1,7.9 11.7,11.7 6.9,12.6|7,15.5 6.7,0'),
    'Θ':(12,'6.4,15.4 1.7,13 .1,5.8 3.7,.4 9,1 11,9.1 9.5,14.2 5.8,15.6|2.4,7.3 9,7.6'),
    'Σ':(12,'11,14.5 0,14.5! 6.3,7.5! .1,.1! 11.9,.4'),
    'Π':(13,'1,0 .8,14.8! 11.7,14.7! 12.2,0'),
    'Γ':(10,'0,0 .4,15! 10.2,15'),
    '∇':(13,'0,14! 12.1,14! 6,.2! -.3,14.2'),
    '∝':(12,'11.7,7.8 9.1,9.8 6.2,5.8 3.5,1.9 .1,4.5 2,9.7 6,5.6 9,1.9 12,3.3'),
    '∈':(11,'10,12.2 3.6,11.2 .9,7 2,2.4 9.8,1|.8,6.8 8.5,6.8'),
    '∪':(11,'0,10 .9,2.8 5.2,.4 9.6,2.9 10.1,10.2'),
    '≈':(11,'.1,8.4 3.6,9.7 7,7.9 10.8,9.8|0,4.3 3.4,5.3 7.4,4 11,5.7'),
}
for ch,(width,points) in extra.items(): form(ch,width,points)
for a,b in {'‘':"'",'“':'"','”':'"','„':'"','µ':'μ','ϕ':'φ','ϵ':'ε','ν':'v',
            'κ':'k','ϑ':'θ','ι':'i','ο':'o','⋅':'·','∙':'·','∗':'*','⁄':'/','‐':'-','‑':'-',
            '‒':'–','·':'·','∼':'~','✓':'✓','✔':'✓','∏':'Π','Ø':'O','ø':'o'}.items():
    FORMS[a] = FORMS[b]
for a in 'Øø':
    FORMS[a]=[(w,p+[[[0,-1,0],[w+1,17 if a=='Ø' else 11,0]]]) for w,p in FORMS[a]]
# Western Latin accents, in the same hand as their base characters.
for ch in map(chr,range(192,384)):
    if ch in FORMS: continue
    seq=ud.normalize("NFD", ch)
    if len(seq)!=2 or seq[0] not in FORMS:continue
    base,mark=seq
    variants=[]
    for w,paths in FORMS[base]:
        h=18 if base.isupper() else 12.7
        a=w/2
        strokes={
            '\u0300':[[(a-2,h+3,0),(a+1,h,0)]],
            '\u0301':[[(a-1,h,0),(a+3,h+3,0)]],
            '\u0302':[[(a-3,h,0),(a,h+3,1),(a+3,h,0)]],
            '\u030c':[[(a-3,h+3,0),(a,h,1),(a+3,h+3,0)]],
            '\u0303':[[(a-4,h,0),(a-2,h+1.6,0),(a+2,h+.3,0),(a+4,h+1.7,0)]],
            '\u0308':[[(a-2,h+1,0),(a-1.6,h+1.6,0)],[(a+2,h,0),(a+2,h+.7,0)]],
            '\u0327':[[(a,0,0),(a-.5,-1.6,0),(a+1.8,-3.5,0),(a-1.5,-5,0)]],
            '\u0304':[[(a-3,h,0),(a+3,h+.5,0)]],
            '\u030a':[[(a,h,0),(a-2,h+2,0),(a,h+4,0),(a+2,h+2,0),(a,h,0)]],
        }.get(mark)
        if strokes:variants.append((w,(paths[:1] if base=='i' else paths)+strokes))
    if variants:FORMS[ch]=variants

SUP = dict(zip('⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁽⁾ⁿⁱ⁼','0123456789+-()ni='))
SUB = dict(zip('₀₁₂₃₄₅₆₇₈₉₊₋₍₎ₐₑₕᵢⱼₖₗₘₙₒₚᵣₛₜᵤᵥₓᵧ₌','0123456789+-()aehijklmnoprstuvxy='))
SUP.update(dict(zip('ᵃᵇᶜᵈᵉᶠᵍʰʲᵏˡᵐᵒᵖʳˢᵗᵘᵛʷˣʸᶻ','abcdefghjklmoprstuvwxyz')))
SUB.update({'ᵦ':'β','ᵨ':'ρ','ᵩ':'φ','ᵪ':'χ'})
CLEAN = str.maketrans({'\u200b':'','\u00ad':'','\u00a0':' ','\u202f':' ','\u2009':' ',
                       'ﬁ':'fi','ﬂ':'fl','ﬀ':'ff','ﬃ':'ffi','ﬄ':'ffl','″':"''",'‴':"'''",
                       '½':'1/2','¼':'1/4','¾':'3/4','‖':'||','\t':' '})
def clean(s):
    return ud.normalize("NFC",s.translate(CLEAN))

def parse(s,mathmode=False):
    """Recognize Unicode scripts in all text. Extra markup is opt-in for formulas."""
    s=clean(s)
    n=len(s)
    def error(pos,why):
        raise ValueError(f"{why} at character {pos+1} in {s[:110]!r}")
    def part(i,depth):
        if i>=n:error(i,"Missing math argument")
        if depth>16:error(i,"Too much nesting")
        ch=s[i]
        if mathmode and ch=='{':
            spec,j=sequence(i+1,depth+1)
            if not spec:error(i,"Empty group")
            return spec,j
        if mathmode and ch=='\\' and i+1<n and s[i+1] in '\\_{}%^@&$':
            return [s[i+1]],i+2
        if mathmode and (s.startswith('@{',i) or s.startswith('%{',i) or s.startswith('&{',i)):
            a,j=part(i+1,depth+1)
            b=[]
            if ch=='@':
                if j>=n or s[j]!='{':error(j,'Expected denominator in braces')
                b,j=part(j,depth+1)
            return [('$' if ch=='%' else ch,a,b)],j
        if ch not in FORMS and ch!=' ':error(i,f"Unsupported character {ch!r} (U+{ord(ch):04X})")
        return [ch],i+1
    def sequence(i,depth):
        out=[]
        while i<n:
            ch=s[i]
            if mathmode and ch=='}':
                if depth==0:error(i,'Unmatched closing brace')
                return out,i+1
            if ch in SUB or ch in SUP or (mathmode and ch in '_^'):
                if ch in SUB or ch in SUP:
                    down=ch in SUB
                    lut=SUB if down else SUP
                    values=[]
                    while i<n and s[i] in lut:
                        values.append(lut[s[i]])
                        i+=1
                else:
                    down=ch=='_'
                    if i+1>=n or s[i+1] in ' }^_':error(i,"Missing script")
                    values,i=part(i+1,depth)
                if out and isinstance(out[-1],tuple) and out[-1][0]=='_' and not out[-1][1 if down else 2]:
                    _,lo,hi=out.pop()
                    out.append(('_',values or lo,hi) if down else ('_',lo,values or hi))
                else:out.append(('_',values,[]) if down else ('_',[],values))
            else:
                terms,i=part(i,depth)
                out.extend(terms)
        if depth:error(n,'Missing closing brace')
        return out,i
    return sequence(0,0)[0]
