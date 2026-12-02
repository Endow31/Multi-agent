import re, html

GREEK = {"alpha":"α","beta":"β","gamma":"γ","delta":"δ","Delta":"Δ","epsilon":"ϵ","varepsilon":"ε",
"zeta":"ζ","eta":"η","theta":"θ","kappa":"κ","lambda":"λ","mu":"μ","nu":"ν","xi":"ξ","pi":"π","rho":"ρ",
"sigma":"σ","tau":"τ","phi":"φ","varphi":"φ","chi":"χ","psi":"ψ","omega":"ω","Omega":"Ω","Sigma":"Σ",
"Phi":"Φ","Gamma":"Γ","Lambda":"Λ","Pi":"Π","Theta":"Θ","Psi":"Ψ"}
OPS = {"times":"×","cdot":"·","pm":"±","mp":"∓","le":"≤","leq":"≤","ge":"≥","geq":"≥","ne":"≠","neq":"≠",
"approx":"≈","sim":"∼","propto":"∝","infty":"∞","partial":"∂","nabla":"∇","sum":"∑","prod":"∏",
"int":"∫","exists":"∃","forall":"∀","in":"∈","notin":"∉","subset":"⊂","cup":"∪","cap":"∩",
"wedge":"∧","vee":"∨","neg":"¬","to":"→","rightarrow":"→","leftarrow":"←","mapsto":"↦",
"top":"⊤","perp":"⊥","pm":"±","circ":"∘","dots":"…","ldots":"…","cdots":"⋯","star":"⋆",
"dagger":"†","ddagger":"‡","equiv":"≡","iff":"⇔","Leftrightarrow":"⇔","Rightarrow":"⇒","Longrightarrow":"⟹",
"subseteq":"⊆","supset":"⊃","setminus":"∖","emptyset":"∅","varnothing":"∅",
"langle":"⟨","rangle":"⟩","|":"|","Vert":"‖","lVert":"‖","rVert":"‖",
"mid":"|","ast":"∗","otimes":"⊗","oplus":"⊕","times":"×","ll":"≪","gg":"≫"}
FUNCS = {"min","max","sin","cos","tan","exp","log","ln","det","arg","lim","sup","inf","Pr"}

def _read_group(s, i):
    # s[i] == '{'
    depth, j = 0, i
    while j < len(s):
        if s[j] == '{': depth += 1
        elif s[j] == '}':
            depth -= 1
            if depth == 0: return s[i+1:j], j+1
        j += 1
    return s[i+1:], len(s)

def render(s):
    s = s.strip()
    out=[]; i=0
    while i < len(s):
        c=s[i]
        if c == '\\' and s[i:i+2] == '\\\\':
            out.append("<br/>"); i+=2; continue
        if c == '\\':
            m=re.match(r"\\([A-Za-z]+)", s[i:])
            if not m:
                if i+1 < len(s):
                    nxt = s[i+1]
                    thin = chr(92) + ","
                    out.append({thin:"&thinsp;", ";":"&nbsp;", ":":"&nbsp;", "!":"", ",":""}.get(nxt, html.escape(nxt)))
                    i+=2
                else: i+=1
                continue
            cmd=m.group(1); i+=len(m.group(0))
            if cmd in ("frac",):
                while i<len(s) and s[i]==' ': i+=1
                a,i=_read_group(s,i); 
                while i<len(s) and s[i]==' ': i+=1
                b,i=_read_group(s,i)
                out.append('<span class="frac"><span class="num">%s</span><span class="den">%s</span></span>'%(render(a),render(b)))
            elif cmd in ("text","mathrm","mathbf","mathcal","mathbb","operatorname"):
                while i<len(s) and s[i]==' ': i+=1
                if i<len(s) and s[i]=='{': a,i=_read_group(s,i)
                else: a,i=s[i] if i<len(s) else "", i+1
                cls={"text":"mtxt","mathrm":"mrm","mathbf":"mbf","mathcal":"mcal","mathbb":"mbb"}.get(cmd)
                body = html.escape(a) if cmd=="text" else render(a)
                out.append('<span class="%s">%s</span>'%(cls,body) if cls else body)
            elif cmd in ("bar","tilde","overline","underline","dot","hat"):
                while i<len(s) and s[i]==' ': i+=1
                if i<len(s) and s[i]=='{': a,i=_read_group(s,i)
                elif i<len(s) and s[i]=='\\':
                    m2=re.match(r"\\([A-Za-z]+)", s[i:])
                    a=m2.group(1); i+=len(m2.group(0))
                elif i<len(s): a=s[i]; i+=1
                else: a=""
                dec={"bar":"\u0305","overline":"\u0305","tilde":"\u0303","dot":"\u0307","hat":"\u0302","underline":"\u0332"}[cmd]
                if a in GREEK: out.append('<span class="macc">%s%s</span>'%(GREEK[a],dec))
                else: out.append('<span class="macc">%s%s</span>'%(render(a),dec))
            elif cmd in ("left","right","big","Big","bigg","Bigg"):
                if i<len(s) and s[i] in "()[]|.":
                    ch=s[i]
                    out.append("" if ch=="." else ch)
                    i+=1
            elif cmd in ("quad","qquad",",",";",":","!"," "):
                out.append("&nbsp;&nbsp;" if cmd=="qquad" else "&nbsp;")
            elif cmd in ("begin","end"):
                # skip environment name
                while i<len(s) and s[i]!='{': i+=1
                _,i=_read_group(s,i)
                out.append('<span class="mvec">' if cmd=="begin" else '</span>')
            elif cmd == "\\":
                out.append("<br/>")
            elif cmd in GREEK:
                out.append(GREEK[cmd])
            elif cmd in ("operatorname",):
                pass
            elif cmd in OPS:
                out.append(OPS[cmd])
            elif cmd in FUNCS:
                out.append('<span class="mfn">%s</span>'%cmd)
            else:
                out.append(html.escape(cmd))
            continue
        if c == '_' or c == '^':
            i+=1
            while i<len(s) and s[i]==' ': i+=1
            tag = "sub" if c=="_" else "sup"
            if i<len(s) and s[i]=='{': a,i=_read_group(s,i)
            elif i<len(s) and s[i]=='\\':
                m3 = re.match(r"\\([A-Za-z]+)", s[i:])
                if m3:
                    a = s[i:i+len(m3.group(0))]; i += len(m3.group(0))
                else:
                    a = s[i]; i += 1
            elif i<len(s): a=s[i]; i+=1
            else: a=""
            # a bare command as the exponent/indicator (\circ, \dagger, ...)
            m2 = re.fullmatch(r"\\([A-Za-z]+)", a)
            if m2:
                out.append("<%s>%s</%s>" % (tag, OPS.get(m2.group(1), GREEK.get(m2.group(1), m2.group(1))), tag))
            else:
                out.append("<%s>%s</%s>"%(tag,render(a),tag))
            continue
        if c == '{':
            a,i=_read_group(s,i); out.append(render(a)); continue
        if c == '&':
            out.append('<span class="mamp"></span>'); i+=1; continue
        if c == '\\\\':
            out.append("<br/>"); i+=2; continue
        if c == '~': out.append("&nbsp;"); i+=1; continue
        if c == '*':
            out.append("&#42;"); i+=1; continue
        out.append(html.escape(c)); i+=1
    return "".join(out)

def mathjaxify(md):
    def disp(m):
        return '<div class="math-display">%s</div>'%render(m.group(1))
    md=re.sub(r"\$\$(.+?)\$\$", disp, md, flags=re.S)
    def inl(m):
        return '<span class="math-inline">%s</span>'%render(m.group(1))
    md=re.sub(r"(?<!\$)\$(?!\$)(.+?)(?<!\$)\$(?!\$)", inl, md, flags=re.S)
    return md

if __name__ == "__main__":
    import sys
    print(render(sys.argv[1]))
