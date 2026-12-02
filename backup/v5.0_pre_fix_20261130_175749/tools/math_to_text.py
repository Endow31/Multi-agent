import re

GREEK={"alpha":"α","beta":"β","gamma":"γ","delta":"δ","Delta":"Δ","epsilon":"ϵ","varepsilon":"ε",
"zeta":"ζ","eta":"η","theta":"θ","kappa":"κ","lambda":"λ","mu":"μ","nu":"ν","xi":"ξ","pi":"π","rho":"ρ",
"sigma":"σ","tau":"τ","phi":"φ","chi":"χ","psi":"ψ","omega":"ω","Omega":"Ω","Sigma":"Σ","Phi":"Φ",
"Gamma":"Γ","Lambda":"Λ","Pi":"Π","Theta":"Θ","Psi":"Ψ"}
OPS={"times":"×","cdot":"·","pm":"±","le":"≤","leq":"≤","ge":"≥","geq":"≥","ne":"≠","approx":"≈",
"sim":"∼","propto":"∝","infty":"∞","partial":"∂","nabla":"∇","sum":"∑","prod":"∏","int":"∫",
"exists":"∃","forall":"∀","in":"∈","notin":"∉","subset":"⊂","cup":"∪","cap":"∩","wedge":"∧",
"vee":"∨","neg":"¬","to":"→","rightarrow":"→","leftarrow":"←","top":"⊤","perp":"⊥","circ":"∘",
"dots":"…","ldots":"…","cdots":"⋯","star":"⋆","qquad":"  ","quad":" ",
"equiv":"≡","iff":"⇔","Leftrightarrow":"⇔","Rightarrow":"⇒","subseteq":"⊆",
"supset":"⊃","setminus":"∖","emptyset":"∅","langle":"⟨","rangle":"⟩","ast":"∗",
"otimes":"⊗","oplus":"⊕","ll":"≪","gg":"≫"}
SUB={"0":"₀","1":"₁","2":"₂","3":"₃","4":"₄","5":"₅","6":"₆","7":"₇","8":"₈","9":"₉",
"a":"ₐ","e":"ₑ","h":"ₕ","i":"ᵢ","j":"ⱼ","k":"ₖ","l":"ₗ","m":"ₘ","n":"ₙ","o":"ₒ","p":"ₚ",
"r":"ᵣ","s":"ₛ","t":"ₜ","u":"ᵤ","v":"ᵥ","x":"ₓ"}
SUP={"0":"⁰","1":"¹","2":"²","3":"³","4":"⁴","5":"⁵","6":"⁶","7":"⁷","8":"⁸","9":"⁹",
"n":"ⁿ","i":"ⁱ","*":"*","+":"⁺","-":"⁻"}

def grp(s,i):
    d=0;j=i
    while j<len(s):
        if s[j]=='{': d+=1
        elif s[j]=='}':
            d-=1
            if d==0: return s[i+1:j],j+1
        j+=1
    return s[i+1:],len(s)

def conv(s):
    s=s.strip(); out=[]; i=0
    while i<len(s):
        c=s[i]
        if c=='\\' and s[i:i+2]=='\\\\':
            out.append(' ; '); i+=2; continue
        if c=='\\':
            m=re.match(r"\\([A-Za-z]+)",s[i:])
            if not m:
                nxt = s[i+1] if i+1 < len(s) else ""
                esc_map = {"{":"{", "}":"}", "%":"%", "&":"&", "#":"#", "_":"_",
                           "$":"$", " ":" ", ",":" ", ";":" ", ":":" ", "!":""}
                if nxt in esc_map:
                    out.append(esc_map[nxt])
                i += 2 if nxt else 1
                continue
            cmd=m.group(1); i+=len(m.group(0))
            while i<len(s) and s[i]==' ': i+=1
            if cmd=='frac':
                a,i=grp(s,i) if s[i]=='{' else (s[i],i+1)
                while i<len(s) and s[i]==' ': i+=1
                b,i=grp(s,i) if s[i]=='{' else (s[i],i+1)
                out.append('(%s)/(%s)'%(conv(a),conv(b)))
            elif cmd in ("text","mathrm","mathbf","mathcal","mathbb","operatorname"):
                a,i=grp(s,i) if i<len(s) and s[i]=='{' else (s[i] if i<len(s) else "",i+1)
                out.append(conv(a) if cmd!='text' else a)
            elif cmd in ("bar","overline","tilde","dot","hat","underline"):
                if i<len(s) and s[i]=='{': a,i=grp(s,i)
                elif i<len(s) and s[i]=='\\':
                    m2=re.match(r"\\([A-Za-z]+)",s[i:]); a=m2.group(1); i+=len(m2.group(0))
                elif i<len(s): a=s[i]; i+=1
                else: a=""
                dec={"bar":"\u0305","overline":"\u0305","tilde":"\u0303","dot":"\u0307","hat":"\u0302","underline":"\u0332"}[cmd]
                out.append((GREEK.get(a, conv(a)))+dec)
            elif cmd in ("left","right","big","Big","bigg","Bigg"):
                if i<len(s) and s[i] in "()[]|.":
                    if s[i]!=".": out.append(s[i])
                    i+=1
            elif cmd=='begin' or cmd=='end':
                a,i=grp(s,i) if s[i]=='{' else ("",i+1)
                out.append(' [ ' if cmd=='begin' else ' ] ')
            elif cmd in GREEK: out.append(GREEK[cmd])
            elif cmd in OPS: out.append(OPS[cmd])
            else: out.append(cmd)
            continue
        if c in '_^':
            i+=1
            while i<len(s) and s[i]==' ': i+=1
            if i<len(s) and s[i]=='{': a,i=grp(s,i)
            elif i<len(s) and s[i]=='\\':
                m2=re.match(r"\\([A-Za-z]+)",s[i:])
                a=m2.group(1); i+=len(m2.group(0))
            elif i<len(s): a=s[i]; i+=1
            else: a=""
            tbl=SUB if c=='_' else SUP
            if c=='^' and a.strip() in ("circ", "degree"):
                out.append("°")
                continue
            t=conv(a)
            out.append("".join(tbl.get(ch,ch) for ch in t) if len(t)<=6 else t)
            continue
        if c=='{':
            a,i=grp(s,i); out.append(conv(a)); continue
        if c=='&': out.append('  '); i+=1; continue
        out.append(c); i+=1
    return "".join(out)

def md_preprocess(md):
    def disp(m):
        return "\n\n"+conv(m.group(1))+"\n\n"
    md=re.sub(r"\$\$(.+?)\$\$",disp,md,flags=re.S)
    def inl(m):
        return conv(m.group(1))
    md=re.sub(r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)",inl,md,flags=re.S)
    return md

if __name__=="__main__":
    import sys
    print(conv(sys.argv[1]))
