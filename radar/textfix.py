r"""Publisher markup in titles and abstracts -> plain text, for the site, the feeds and tagging.

Publishers (IEEE above all) put TeX into their metadata, sometimes inside XML wrappers, often with the spaces around
a formula lost:    a$73.8 \text{pA}_{\text{RMS}}$noise floor    ->    a 73.8 pARMS noise floor
data/papers keeps what arrived. build.py works on converted copies (clean_record), so a rule fixed here applies to
every paper at the next build.

Convert only what is fully understood. A formula with a command this module does not know, or one whose meaning plain
text would change, is left exactly as the publisher wrote it. Subscripts are joined to their base (VDD, pARMS) unless
that would read as arithmetic (x_(n+1)); superscripts use Unicode where it has them (mm², 10⁻⁶) and keep ^ otherwise
(2^n); \frac{a}{b} becomes a/b. Dollar amounts are not formulas.

python -m radar.textfix            check the sample cases at the bottom
python -m radar.textfix --scan     run over the archive: what stays unconverted, and why
"""
import collections
import re
import sys

# ---- what the commands stand for ----

GREEK = dict(zip("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi rho sigma tau upsilon "
                 "phi chi psi omega".split(), "αβγδεζηθικλμνξπρστυφχψω"))
GREEK.update({"up" + k: v for k, v in list(GREEK.items())})        # upright forms: \upmu
GREEK.update(zip("Gamma Delta Theta Lambda Xi Pi Sigma Upsilon Phi Psi Omega".split(), "ΓΔΘΛΞΠΣΥΦΨΩ"))
GREEK.update(varepsilon="ε", vartheta="ϑ", varphi="φ", varrho="ϱ", varsigma="ς", varpi="ϖ", textmu="μ", micro="μ",
             varDelta="Δ", varSigma="Σ", varOmega="Ω", varPhi="Φ", upOmega="Ω", upDelta="Δ")

SYMBOLS = dict(
    times="×", cdot="·", div="÷", pm="±", mp="∓", ast="*", star="⋆", bullet="•", circ="∘", degree="°", textdegree="°",
    prime="′", sim="~", thicksim="~", approx="≈", simeq="≃", cong="≅", equiv="≡", neq="≠", ne="≠", leq="≤", le="≤",
    leqslant="≤", geq="≥", ge="≥", geqslant="≥", lesssim="≲", gtrsim="≳", lt="<", gt=">", ll="≪", gg="≫",
    propto="∝", infty="∞", partial="∂", nabla="∇", sum="∑", prod="∏", int="∫", surd="√", checkmark="✓", notin="∉",
    subset="⊂", subseteq="⊆", supset="⊃", cup="∪", cap="∩", forall="∀", exists="∃", wedge="∧", land="∧", vee="∨",
    lor="∨", neg="¬", lnot="¬", oplus="⊕", ominus="⊖", otimes="⊗", odot="⊙", to="→", rightarrow="→",
    longrightarrow="→", leftarrow="←", longleftarrow="←", leftrightarrow="↔", longleftrightarrow="↔",
    Rightarrow="⇒", Leftarrow="⇐", Leftrightarrow="⇔", uparrow="↑", downarrow="↓", mapsto="↦", ldots="…",
    dots="…", cdots="…", dotsc="…", llbracket="⟦", rrbracket="⟧", langle="⟨", rangle="⟩", lfloor="⌊", rfloor="⌋",
    lceil="⌈", rceil="⌉", lbrace="{", rbrace="}", lbrack="[", rbrack="]", vert="|", lvert="|", rvert="|", mid="|",
    Vert="‖", lVert="‖", rVert="‖", parallel="∥", perp="⊥", angle="∠", triangle="△", square="□", Box="□",
    diamond="⋄", ell="ℓ", hbar="ℏ", AA="Å", dagger="†", ddagger="‡", S="§", copyright="©", circledR="®",
    textregistered="®", texttrademark="™", textendash="–", textemdash="—", textasciitilde="~", textbar="|",
    emptyset="∅", varnothing="∅", top="⊤", Re="ℜ", Im="ℑ")
SYMBOLS["in"] = "∈"

OPERATORS = set("log ln lg exp max min sin cos tan sinh cosh tanh arg lim sup inf det dim gcd deg Pr mod argmax "
                "argmin bmod".split())
# change only the look of what follows
NOOP = set("mathrm mathbf boldsymbol mathsf mathcal mathit mathtt mathnormal mathfrak mathscr mathsfit bm pmb rm bf "
           "it sf tt cal sc em emph boldmath unboldmath operatorname displaystyle textstyle scriptstyle "
           "scriptscriptstyle scriptsize footnotesize small normalsize large tiny nonumber limits nolimits "
           "mathversion mathord mathinner ul".split())
# size a delimiter; "\left." stands for no delimiter at all
SIZERS = set("left right middle big Big bigg Bigg bigl bigr Bigl Bigr biggl biggr Biggl Biggr bigm Bigm".split())
TEXT_MODE = set("text textrm textit textbf texttt textsf textsc textup textnormal textmd mbox hbox".split())
SPACES = set("quad qquad thinspace enspace medspace thickspace nobreakspace space".split())
ACCENTS = dict(bar="\u0304", overline="\u0305", hat="\u0302", widehat="\u0302", tilde="\u0303", widetilde="\u0303",
               vec="\u20d7", dot="\u0307", ddot="\u0308")
BLACKBOARD = dict(zip("RNZCFQE", "ℝℕℤℂ𝔽ℚ𝔼"))
CHAR_COMMANDS = {",": " ", ";": " ", ":": " ", " ": " ", ">": " ", "!": "", "%": "%", "&": "&", "#": "#", "_": "_",
                 "{": "{", "}": "}", "$": "$", "|": "‖"}
SUPERSCRIPT = str.maketrans("0123456789+-−", "⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻⁻")

# markers used while a formula is being put together
SOFT, GLUE, OP = "\x01", "\x02", "\x03"       # a space in the source; a sub/superscript ends here; operator name edge
MARKS = SOFT + GLUE + OP


class Unconvertible(Exception):
    pass


# ---- one formula ----

TOKEN = re.compile(r"\\([A-Za-z]+)|\\(.)|([{}])|(\^)|(_)|(\s+)|(.)", re.S)


def parse(src):
    stack = [[]]
    gobble = False                       # TeX swallows the space after a command word
    for m in TOKEN.finditer(src):
        cmd, charcmd, brace, sup, sub, space, char = m.groups()
        if space is not None:
            if not gobble:
                stack[-1].append(("space", " "))
            gobble = False
            continue
        gobble = cmd is not None
        if cmd is not None:
            stack[-1].append(("cmd", cmd))
        elif charcmd is not None:
            stack[-1].append(("charcmd", charcmd))
        elif brace == "{":
            group = []
            stack[-1].append(("group", group))
            stack.append(group)
        elif brace == "}":
            if len(stack) == 1:
                raise Unconvertible("unbalanced braces")
            stack.pop()
        elif sup:
            stack[-1].append(("sup", "^"))
        elif sub:
            stack[-1].append(("sub", "_"))
        elif char == "~":
            stack[-1].append(("hard", " "))
        else:
            stack[-1].append(("char", char))
    if len(stack) != 1:
        raise Unconvertible("unbalanced braces")
    return stack[0]


def argument(nodes, i):
    """The argument starting at nodes[i]: (its nodes, index after it)."""
    while i < len(nodes) and nodes[i][0] == "space":
        i += 1
    if i >= len(nodes):
        raise Unconvertible("missing argument")
    kind, val = nodes[i]
    if kind == "group":
        return val, i + 1
    if kind == "cmd" and (val in TEXT_MODE or val in NOOP or val in ACCENTS):
        inner, j = argument(nodes, i + 1)
        return [nodes[i], ("group", inner)], j
    if kind in ("sup", "sub"):
        raise Unconvertible("script without argument")
    return [nodes[i]], i + 1


def visible(s):
    return s.rstrip(MARKS + " ")[-1:]


def script(kind, s, base=""):
    """A subscript or superscript written as plain text."""
    if not s:
        return ""
    if kind == "sub":
        if len(s) > 1 and re.search(r"[+\-−=×/<>≤≥±· ^()⁰¹²³⁴⁵⁶⁷⁸⁹⁺⁻]", s):
            return "_" + s if re.fullmatch(r"\([^()]*\)", s) else f"_({s})"                       # x_(n+1): joined it would read as arithmetic
        if base.isdigit() and s[0].isdigit():
            return f"_({s})"                       # 1010_(2)
        return s
    if s in ("∘", "°"):
        return "°"
    if s in ("*", "⋆", "†", "‡", "′", "″", "′′", "®", "™"):
        return "*" if s == "⋆" else s
    if re.fullmatch(r"[+\-−]?\d+|[+\-−]", s):
        return s.translate(SUPERSCRIPT)
    if s in ("th", "st", "nd", "rd"):
        return s
    if s == "TM":
        return "™"
    if re.fullmatch(r"[A-Za-z0-9Α-ω]+", s):
        return "^" + s
    return f"^({s})"


def atomic(s):
    return re.fullmatch(r"[\w.°%′$⁰¹²³⁴⁵⁶⁷⁸⁹]+", s) is not None


def joins(nodes, i):
    """Does what follows at nodes[i] run straight on, so that a/b or √x needs parentheses?"""
    if i >= len(nodes):
        return False
    kind, val = nodes[i]
    return kind == "group" or (kind == "char" and val.isalnum()) or (kind == "cmd" and (val in GREEK or val in NOOP))


def render(nodes, text=False):
    res, i = "", 0
    while i < len(nodes):
        kind, val = nodes[i]
        i += 1
        if kind == "char":
            res += "′" if val == "'" and not text else val
        elif kind == "space":
            res += " " if text else SOFT
        elif kind == "hard":
            res += " "
        elif kind == "group":
            res += render(val, text)
        elif kind in ("sup", "sub"):
            arg, i = argument(nodes, i)
            s = finish(render(arg).replace(SOFT, "")).strip()
            if s in ("+", "-", "−") and i < len(nodes) and nodes[i][0] == "char" and nodes[i][1].isdigit():
                raise Unconvertible("sign outside the braces")        # 10^-6 means more than TeX would show
            res = res.rstrip(SOFT)
            op = res.endswith(OP)                       # log_2: the space belongs after the 2
            if op:
                res = res[:-1]
            res += script(kind, s, visible(res)) + (OP if op else "") + GLUE
        elif kind == "charcmd":
            if val not in CHAR_COMMANDS:
                raise Unconvertible("\\" + val)
            res += CHAR_COMMANDS[val]
        elif val in GREEK:
            res += GREEK[val]
        elif val in SYMBOLS:
            res += SYMBOLS[val]
        elif val in OPERATORS:
            res += OP + val + OP
        elif val in TEXT_MODE:
            arg, i = argument(nodes, i)
            res += render(arg, True)
        elif val == "mathbb":
            arg, i = argument(nodes, i)
            res += "".join(BLACKBOARD.get(c, c) for c in finish(render(arg)))
        elif val in NOOP:
            pass
        elif val in SIZERS:
            if i < len(nodes) and nodes[i] == ("char", "."):
                i += 1
        elif val in SPACES:
            res += " "
        elif val in ("hspace", "vspace", "label"):
            _, i = argument(nodes, i)
            res += "" if val == "label" else " "
        elif val in ("frac", "dfrac", "tfrac"):
            a, i = argument(nodes, i)
            b, i = argument(nodes, i)
            a, b = finish(render(a)).strip(), finish(render(b)).strip()
            if not a or not b:
                raise Unconvertible("empty fraction")
            frac = "/".join(x if atomic(x) else f"({x})" for x in (a, b))
            res += f"({frac})" if visible(res).isalnum() or joins(nodes, i) else frac
        elif val == "sqrt":
            if i < len(nodes) and nodes[i] == ("char", "["):
                raise Unconvertible("n-th root")
            a, i = argument(nodes, i)
            a = finish(render(a)).strip()
            res += "√" + (a if atomic(a) and not joins(nodes, i) else f"({a})")
        elif val in ACCENTS:
            a, i = argument(nodes, i)
            a = finish(render(a)).strip()
            if len(a) != 1:
                raise Unconvertible("\\" + val + " over several characters")
            res += a + ACCENTS[val]
        else:
            raise Unconvertible("\\" + val)
    return res


def finish(s):
    """Settle the spaces. TeX ignores them in math; plain text keeps the ones a reader needs: between a number and
    what follows it (0.5 V) and after a comma."""
    out = []
    for k, ch in enumerate(s):
        if ch != SOFT:
            out.append(ch)
            continue
        j, glued = len(out) - 1, False
        while j >= 0 and out[j] in MARKS:
            glued = glued or out[j] == GLUE
            j -= 1
        left = out[j] if j >= 0 else ""
        right = s[k + 1:].lstrip(MARKS)[:1]
        if not glued and ((left.isdecimal() and right.isalpha()) or (left in (",", ";") and right)):
            out.append(" ")
    s = "".join(out).replace(GLUE, "")
    s = re.sub(r"(?<=[^\W_)\]])" + OP + r"+(?=[^\W_])", " ", s).replace(OP, "")
    return re.sub(r" {2,}", " ", s)


def convert_math(src):
    """The plain text of one formula (without its delimiters), or None when it has to stay as it is."""
    try:
        s = finish(render(parse(src))).strip().replace("</p>", "").replace("<p>", "")   # tags typed as TeX
    except Unconvertible:
        return None
    if "\\" in s and "backslash" not in src or re.search("</?(?:su[bp]|inf)>", s):
        return None                       # markup written inside the formula
    return s


# ---- finding formulas in running text ----

# <, -, +/-, "< -35"
OPERATORS_ONLY = re.compile(r"(?:[<>=+\-−±~×/≤≥](?: ?[<>=+\-−±~×/≤≥])*)(?: ?\d+(?:\.\d+)?)?")
TEXISH = re.compile(r"\\[A-Za-z]+|\\[,;:!{}%]|[_^{]")


def is_formula(content, following=""):
    """Is the text between two delimiters a formula, and not what lies between two dollar amounts?"""
    if not content.strip() or len(content) > 600:
        return False
    if TEXISH.search(content):
        bare = re.sub(r"\\(?:text[a-z]*|mbox|hbox|mathrm)\s*\{[^{}]*\}|\\[A-Za-z]+", " ", content)
        return not re.search(r"(?:\b[a-z]{3,}\b[ ,.]+){4,}", bare)
    return plain_formula(content, following)


def plain_formula(content, following):
    """A pair without any TeX in it: $-$, $<$, $W$, $I/Q$, $19.8 dBm$."""
    c = content.strip()
    if OPERATORS_ONLY.fullmatch(c) or re.fullmatch(r"[A-Za-z][-=!+]?", c):
        return True
    return (content == c and len(c) <= 40
            and not following[:1].isdigit()                                   # "…-$20,000"
            and (c[-1].isalnum() or c[-1] in ")]}%+'*|!" or (c[-1] == "." and " " not in c))
            and not re.search(r"[A-Za-z]{3,}\s+[A-Za-z]{3,}", c)
            and not re.match(r"\d[\d.,]*\s+(?:[a-z]{3,}\b|USD\b)", c))


def formulas(s):
    """(start, end, content) of every formula: $…$, $$…$$ and \\(…\\)."""
    opening = re.compile(r"\$|\\\(")
    i = 0
    while True:
        m = opening.search(s, i)
        if not m:
            return
        i = m.start()
        if m[0] != "$":
            j = s.find("\\)", i + 2)
            if j >= 0 and is_formula(s[i + 2:j]):
                yield i, j + 2, s[i + 2:j]
                i = j + 2
            else:
                i += 2
            continue
        if s.startswith("$$", i):
            j = s.find("$$", i + 2)
            body = s[i + 2:j] if j >= 0 else ""
            if body and "$" not in body and TEXISH.search(body) and is_formula(body):
                yield i, j + 2, body
                i = j + 2
                continue
        j = s.find("$", i + 1)
        while j > 0 and s[j - 1] == "\\":                     # \$ inside the formula
            j = s.find("$", j + 1)
        if j >= 0 and is_formula(s[i + 1:j], s[j + 1:j + 2]):
            yield i, j + 1, s[i + 1:j]
            i = j + 1
        else:
            i += 1                       # a dollar sign of its own; the next one may open a formula


WRAPPERS = re.compile(r"^(?:\s|\{|\}|\\(?:mathrm|mathbf|boldsymbol|mathit|mathsf|text|textit|textbf|textrm|rm|bf|it|"
                      r"scriptstyle|displaystyle)(?![A-Za-z]))+")
PREFIXES = set("k K M G T m n p μ µ u f".split())
COMPOUNDS = set("multi dual single triple quad sub non self ultra low high all cross inter intra post pre near super".split())
CAPITALISED = set("The A An With In At When For Consuming Since This To Of And We Our On By As Using Its It Is".split())
UNITS = set("nm um mm cm m V mV uV kV A mA uA nA pA W mW uW nW kW Hz kHz MHz GHz THz dB dBm dBc F fF pF nF uF J pJ fJ "
            "nJ uJ mJ s ms us ns ps fs b bit bits Gb Mb Kb TOPS GOPS TFLOPS LSB K g ng MeV".split())


def word_gap(before, out):
    """The same when a word ends right before the formula: a unit and its prefix stay together, a name stands apart."""
    word = re.search(r"[^\W\d_]*$", before)[0]
    number = re.search(r"\d[ \-‑–]?$", before[:len(before) - len(word)])           # "250-m", "0.62 mm", "14 dBm"
    first = out[:1]
    if first.isdigit():
        return " "
    if first == "/" or (first == "Ω" and word in PREFIXES) or (word == "d" and first.isalpha()) or (word == "m" and out[:2] in ("m²", "m³")):
        return ""                                          # 1 k$\Omega$, d$V$/d$t$
    if number and word in PREFIXES and re.match(r"Ω|m|V|W|A|F|Hz|J|s|b", out):
        return ""                                          # 5m$m^2$, 300m$V_{pp}$
    if number and (word in UNITS or word in PREFIXES) and first in "×·":
        return ""                                          # 0.62 mm$\times$0.39 mm
    if first in "-−" and out[1:2].isalpha() and (len(word) == 1 or word.lower() in COMPOUNDS):
        return ""                                          # multi$-V_t$
    if len(word) == 1 and word != "a" and first in "([":
        return ""                                          # f$(x)$
    if word.islower() or word in CAPITALISED:
        return " "
    if first.isalpha() or first in "(⟦√":                  # a name or a quantity follows
        if len(word) >= 3 and word[0].isupper() and word[1:].islower():
            return " "                                     # Walden$FoM$
        if number and word in UNITS and first.isascii():
            return " "                                     # 1-V$V_{DD}$, 14 dBm$P_{sat}$
        if out.startswith(("ΔΣ", "ΣΔ", "FoM")) or "×" in out[1:3]:
            return " "                                     # CT$\Delta\Sigma$
    return ""


def space_before(before, out, src, adjacent, following):
    """The space the publisher dropped in front of a formula, if one belongs there."""
    p = before[-1:]
    if not p or p.isspace() or p in "([{-–—‐‑/“‘\"'":
        return ""
    if WRAPPERS.sub("", src)[:1] in ("_", "^"):
        return ""                                          # Ge$_{0.95}$: belongs to the word
    if out in ("-", "−") and following[:1].isalpha():
        return ""                                          # p$-$type
    if adjacent:                                           # $M$$n$
        return " " if p.isalnum() and out[:1].isalnum() and p not in "μΔ" else ""
    if p.isalpha():
        return word_gap(before, out)
    return " " if p in ".,;:!?)]}%’”" else ""


def space_after(out, after):
    n = after[:1]
    if not n or n.isspace():
        return ""
    if n.isalpha():
        word = re.match(r"[^\W\d_]+", after)[0]
        last = out[-1:]
        if last == "μ" or (last == "Δ" and word[0].isupper()):
            return ""                                      # $\mu$m, $\Delta$VTH
        if last == "°":
            return "" if word in ("C", "F") else " "
        if last.isalnum() and word in ("th", "st", "nd", "rd", "x", "X", "s"):
            return ""                                      # $N$th, $2$x
        if last in "-–—(/[~=<>≤≥≈+±√·":
            return ""
        if last.isdigit() and word in UNITS:
            return ""
        return " "
    if n == "(" and len(out) >= 2 and out[-1].isalpha():
        return " "
    return ""


def replace_formulas(s):
    done, pos, last_end = "", 0, -1
    for i, j, src in formulas(s):
        out = convert_math(src)
        if out is None:
            continue
        done += s[pos:i]
        if out:
            done += space_before(done, out, src, i == last_end, s[j:]) + out + space_after(out, s[j:])
        elif done[-1:].strip() and s[j:j + 1].strip():
            done += " "
        pos = last_end = j
    return done + s[pos:]


# ---- XML wrappers ----

XML_FORMULA = re.compile(r"<(inline-formula|disp-formula|formula)\b[^<>]*>(.*?)</\1>", re.S)
XML_TEX = re.compile(r"<(tex-math|tex)\b[^<>]*>(.*?)</\1>", re.S)
# only bare tags: "a<b and c>d" must not look like a tag with attributes. A lone "<T>" stays: it is a type name.
STYLE_TAGS = re.compile(r"</?(?:italic|bold|underline|sc|u|i|b|em|strong|monospace|roman|p)>")
SCRIPT_TAGS = re.compile(r"<(sup|sub|inf)>([^<>]*)</\1>")          # <inf> is IEEE's older subscript tag
FOOTNOTE = re.compile(r"<xref\b[^<>]*>.*?</xref>", re.S)           # a footnote mark: gone with what it holds
NEWLINE = re.compile(r"\s*<newline\s*/>\s*")
NAMED = re.compile(r"(?:(?<=-)(<named-content\b[^<>]*>)\s+|</?named-content\b[^<>]*>)")
DOCUMENT = re.compile(r"\\documentclass.*?\\begin\{document\}\$*(.*?)\$*\\end\{document\}", re.S)


def _unwrap(m):
    tex = XML_TEX.search(m[2])
    if not tex:                          # an empty shell (the formula was lost before it reached us) goes
        return m[0] if re.sub(r"<[^<>]*>", "", m[2]).strip() else ""
    body = tex[2].strip()                # what else the wrapper holds (MathML, a picture) repeats the formula
    return body if "$" in body else f"${body}$"


def unwrap_xml(s):
    if "<" not in s:
        return s
    before = s
    s = XML_FORMULA.sub(_unwrap, s)
    s = NAMED.sub("", NEWLINE.sub(" ", FOOTNOTE.sub("", s)))
    s = STYLE_TAGS.sub("", s)
    s = SCRIPT_TAGS.sub(lambda m: script("sup" if m[1] == "sup" else "sub", m[2].strip(), s[:m.start()][-1:])
                        .replace(GLUE, ""), s)
    return re.sub(r" {2,}", " ", s).rstrip() if s != before else s


def drop_document(s):
    """A whole LaTeX file pasted after the plain text of the same formula (Nature): remove the repeat."""
    def squeeze(x):
        return re.sub(r"\s", "", x)
    m = DOCUMENT.search(s)
    if m:
        out = convert_math(m[1])
        if out and squeeze(s[:m.start()]).endswith(squeeze(out)):
            return s[:m.start()] + s[m.end():]
    return s


TEXT_STYLE = r"\\(?:textbf|textit|texttt|textsc|textsf|textrm|mathsf|emph|underline)"


def plain_commands(s):
    """TeX written straight into the text, outside any formula: font commands and escaped signs. Left alone when the
    text still holds a formula or a stray dollar sign, so that no formula gets half converted."""
    if "\\" not in s or "$" in s or "\\(" in s:
        return s
    s = s.replace("\\texttimes", "×")
    s = re.sub(TEXT_STYLE + r"\s*\{([^{}\\]*)\}", r"\1", s)
    s = re.sub(TEXT_STYLE + r"(?=[A-Za-z])", "", s)            # the braces are already lost: \textttVerilog
    s = re.sub(r"\{\\em\s+([^{}\\]*)\}", r"\1", s)
    return re.sub(r"\\([%&#_])", r"\1", s)


def clean(text):
    if not text or not ("$" in text or "\\" in text or "<" in text):
        return text
    return plain_commands(replace_formulas(drop_document(unwrap_xml(text))))


def clean_record(rec):
    """rec itself when nothing changes, else a copy with the converted title and abstract."""
    new = {k: clean(rec[k]) for k in ("title", "abstract") if rec.get(k)}
    return rec if all(rec[k] == v for k, v in new.items()) else dict(rec, **new)


# ---- checks ----

SAMPLES = [
    (r"a$73.8 \text{pA}_{\text{RMS}}$noise floor", "a 73.8 pARMS noise floor"),
    (r"${74}\text{pA}_{\text{RMS}}$ Neurotransmitter", "74pARMS Neurotransmitter"),
    (r"$7.46 \times$improvement on required photon lifetime and$6.82 \times$",
     "7.46× improvement on required photon lifetime and 6.82×"),
    (r"Evaluation on the$\llbracket 144,12,12 \rrbracket$bivariate bicycle code",
     "Evaluation on the ⟦144,12,12⟧ bivariate bicycle code"),
    (r"$2088 \mu \mathrm{A} / \boldsymbol{\mu} \mathrm{m}$ Ion at $\mathrm{V}_{\text{DS}}=\mathrm{V}_{\text{ov}}=0.5 \mathrm{V}$",
     "2088 μA/μm Ion at VDS=Vov=0.5 V"),
    (r"around$\text{Ge}_{0.95} \text{Si}_{0.05}$nanosheets", "around Ge0.95Si0.05 nanosheets"),
    (r"To reduce$\mathrm{V}_{\text{DD}}$, not only", "To reduce VDD, not only"),
    (r"below$10 \mu$W", "below 10 μW"),
    (r"Achieving $\mathbf{2 mV}$ Hysteresis, $\mathbf{27 mV}$ /dec SS", "Achieving 2 mV Hysteresis, 27 mV /dec SS"),
    ('Diode in a <inline-formula> <tex-math notation="LaTeX">$\\Delta$ </tex-math> </inline-formula>-<inline-formula> '
     '<tex-math notation="LaTeX">$\\Sigma$ </tex-math> </inline-formula> Loop', "Diode in a Δ-Σ Loop"),
    ('<inline-formula><tex-math notation="LaTeX">$h$</tex-math><alternatives><mml:math><mml:mi>h</mml:mi></mml:math>'
     '<inline-graphic xlink:href="a.gif"/></alternatives></inline-formula>-extra connectivity', "h-extra connectivity"),
    (r"speedups of \( 2.18\times \) to \( 10.73\times \) .", "speedups of 2.18× to 10.73× ."),
    (r"load$M$$n$-bit patterns", "load M n-bit patterns"),
    (r"complexity$O(n \log n)$ and$\log_{2}N$bits", "complexity O(n log n) and log2 N bits"),
    (r"a $1\,\mathrm{mm}^{2}$ core, $10^{-6}$ BER, $2^{n}$ states", "a 1 mm² core, 10⁻⁶ BER, 2^n states"),
    (r"at$25 ^{\circ}$C", "at 25°C"),
    (r"gain of$\frac{1}{2}$and $\frac{g_{m}}{C_{L}}$", "gain of 1/2 and gm/CL"),
    (r"$\frac{1}{2}\pi$ and $\frac{a+b}{c}$", "(1/2)π and (a+b)/c"),
    (r"state $x_{n+1}$ and base $1010_{2}$", "state x_(n+1) and base 1010_(2)"),
    (r"a$\Delta\Sigma$modulator keeps$\Delta V_{\text{TH}}$low", "a ΔΣ modulator keeps ΔVTH low"),
    (r"$I/Q$ mismatch in a$W$-Band receiver", "I/Q mismatch in a W-Band receiver"),
    (r"error $\lt 1\%$ and$\gt 90\%$accuracy", "error <1% and >90% accuracy"),
    (r"a spur<sub>REF</sub> of the MM<sup>*</sup> model, <underline>A</underline>ccelerated",
     "a spurREF of the MM* model, Accelerated"),
    (r"a latency of O(1)μs\documentclass[12pt]{minimal} \usepackage{amsmath} \begin{document}$${\mathcal{O}}(1)\,\upmu{\rm{s}}$$\end{document} is required",
     "a latency of O(1)μs is required"),
    (r"better than$-$19 dB and ($<$32 mV) with D$>$50% at p$-$type", "better than -19 dB and (<32 mV) with D>50% at p-type"),
    (r"NF,$< $-14dB, an area$>$2$\times $smaller", "NF, <-14dB, an area >2× smaller"),
    (r"$P_{\text {sat }}$ of $19.8 dBm$ and $P_{1 dB}$", "Psat of 19.8 dBm and P1dB"),
    (r"over$-$40 to 85$^{\circ}$C", "over -40 to 85°C"),
    (r"in \( {\mathbb F}_{p^{2}} \) at least ${\$}$5.5T", "in 𝔽_(p²) at least $5.5T"),
    (r"a multi$-\mathrm{V}_{\mathrm{t}}$option", "a multi-Vt option"),
    (r"1-V${V}_{\text{DD}}$and 14 dBm$P_{\text{sat}}$at", "1-V VDD and 14 dBm Psat at"),
    (r"1k$\Omega$ to 10M$\Omega$, 250-m$\Omega$ and 54-dB$\Omega$gain", "1kΩ to 10MΩ, 250-mΩ and 54-dBΩ gain"),
    (r"area is 0.62 mm$\times $0.39 mm with a 5m$\text{m}^{2}$die", "area is 0.62 mm×0.39 mm with a 5mm² die"),
    (r"a CT$\Delta \Sigma $modulator, Walden$\text{FoM}$ and d$V$/d$t$", "a CT ΔΣ modulator, Walden FoM and dV/dt"),
    (r"0.85 pJ$\cdot$K$^{2}$ at $-40^{\circ} \mathrm{C}, 25^{\circ} \mathrm{C}$ in m$\text{m}^{2}$",
     "0.85 pJ·K² at -40°C, 25°C in mm²"),
    (r"ASAP: \underline{A}ccelerated, \textttVerilog, \emphe.g., 96\% of {\em all} cases",
     "ASAP: Accelerated, Verilog, e.g., 96% of all cases"),
    ("F<inf>MAX</inf>/V<inf>MIN</inf> and noise margin of HfZrO<inf>x</inf>", "FMAX/VMIN and noise margin of HfZrOx"),
    ("Based on Generalized <newline/>Outer Synchronization", "Based on Generalized Outer Synchronization"),
    ("<monospace>STES</monospace>: A Cipher in 65-<roman>nm</roman> CMOS", "STES: A Cipher in 65-nm CMOS"),
    ('A 8.3-ENOB 1.7-<named-content content-type="math" xlink:type="simple"> μW</named-content> ADC', "A 8.3-ENOB 1.7-μW ADC"),
    ('Procrustes<xref rid="fn1" ref-type="fn"> ¹ </xref>: Power Constrained', "Procrustes: Power Constrained"),
    ('DAC Resolution Requirements<formula formulatype="inline"> <tex Notation="TeX"/> </formula>', "DAC Resolution Requirements"),
    ("which consumes </p><1 uA at light load", "which consumes <1 uA at light load"),
    # left as they are
    ("Uncertain<T>: Abstractions for Uncertain Hardware", None),
    (r"a core of 0.72\times 0.27\ \text{mm}^{2}$ (the publisher lost the first dollar sign)", None),
    ("costs $115 billion a year and $16 trillion by 2050", None),
    ("priced at ($15,000-$20,000) per unit", None),
    ("from $5 to $10", None),
    (r"with $\begin{matrix} a & b \end{matrix}$ inside", None),
    (r"kept$\unknowncommand{x}$as is", None),
    ("A 5-nm <1 mW design with >90% accuracy, where a<b and c>d", None),
]


def check_samples():
    bad = 0
    for src, want in SAMPLES:
        want = src if want is None else want
        got = clean(src)
        if got != want or clean(got) != got:
            bad += 1
            print(f"FAIL\n  in    {src}\n  got   {got}\n  want  {want}")
    print(f"textfix: {len(SAMPLES) - bad}/{len(SAMPLES)} samples as expected")
    return bad


def scan():
    from .store import Store
    found = kept = changed = twice = 0
    why = collections.Counter()
    for r in Store().records():
        c = clean_record(r)
        changed += c is not r
        for field in ("title", "abstract"):
            if not r.get(field):
                continue
            twice += clean(c[field]) != c[field]
            for _, _, src in formulas(drop_document(unwrap_xml(r[field]))):
                found += 1
                try:
                    finish(render(parse(src)))
                except Unconvertible as e:
                    kept += 1
                    why[str(e)] += 1
    print(f"papers changed {changed}; formulas {found}, left as published {kept} ({kept / max(found, 1):.1%}); "
          f"fields a second pass would change again {twice}")
    print("why:", why.most_common(20))


if __name__ == "__main__":
    if "--scan" in sys.argv[1:]:
        scan()
    else:
        sys.exit(1 if check_samples() else 0)
