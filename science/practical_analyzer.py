"""Local-first Physics Practical Notebook Analyzer for EZLA."""
from __future__ import annotations
import base64, io, json, re
from typing import Any

MAX_UPLOAD = 15 * 1024 * 1024

PROMPT = '''You are a careful physics laboratory notebook reader. Inspect the supplied page image.
Return ONLY valid JSON with this schema:
{
 "experiment_title":"", "aim":"", "working_formula_latex":"",
 "derivation_steps":["..."], "physical_explanation":"",
 "x_axis_label":"", "y_axis_label":"",
 "observations":{"x_label":"", "y_label":"", "x":[0.0],"y":[0.0]},
 "formula_expression":"", "formula_variables":{"name":number},
 "voice_summary":""
}
Transcribe visible observations faithfully; never invent missing readings. x and y must be numeric arrays of equal length. If a value is unclear, omit that row and mention uncertainty in physical_explanation. Keep formula LaTeX valid. Derivation steps should be concise and based on the experiment. voice_summary must be natural spoken prose, without LaTeX or markdown. If a user question is supplied, answer it within physical_explanation. Use null/empty values when unreadable.'''

def _pdf_first_page(data: bytes) -> bytes:
    import fitz
    doc = fitz.open(stream=data, filetype="pdf")
    if not len(doc): raise ValueError("The PDF contains no pages.")
    pix = doc[0].get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
    return pix.tobytes("png")

def _image_bytes(data: bytes, filename: str) -> bytes:
    if filename.lower().endswith(".pdf") or data[:4] == b"%PDF":
        return _pdf_first_page(data)
    from PIL import Image
    im = Image.open(io.BytesIO(data)).convert("RGB")
    im.thumbnail((2200, 2200))
    out = io.BytesIO(); im.save(out, format="JPEG", quality=92)
    return out.getvalue()

def _extract_json(text: str) -> dict[str, Any]:
    s = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.I|re.M).strip()
    a, b = s.find("{"), s.rfind("}")
    if a < 0 or b < a: raise ValueError("Vision model did not return structured JSON. Try a clearer page or a supported vision model.")
    return json.loads(s[a:b+1])

def _clean_voice(s: str) -> str:
    tagged = re.search(r"\[VOICE\](.*?)\[/VOICE\]", str(s), flags=re.S|re.I)
    if tagged: s = tagged.group(1)
    s = re.sub(r"\[/?VOICE\]", " ", str(s), flags=re.I)
    s = re.sub(r"\$\$?.*?\$\$?", " ", str(s), flags=re.S)
    s = re.sub(r"\\\[.*?\\\]|\\\(.*?\\\)", " ", s, flags=re.S)
    s = re.sub(r"\\(?:frac|sqrt|times|cdot|mu|alpha|beta|theta|lambda|Delta|pi|mathrm|text|left|right)\b", " ", s)
    s = re.sub(r"[_^{}\\]", " ", s)
    return re.sub(r"\s+", " ", s).strip()

def _safe_formula(expression: str, values: dict[str, Any]):
    """Evaluate basic arithmetic only; never eval model-produced Python."""
    import ast, operator, math
    ops={ast.Add:operator.add,ast.Sub:operator.sub,ast.Mult:operator.mul,ast.Div:operator.truediv,ast.Pow:operator.pow}
    try:
        expr=str(expression or "").strip().replace("×","*").replace("÷","/").replace("^","**")
        if "=" in expr: expr=expr.split("=",1)[1].strip()
        tree=ast.parse(expr,mode="eval")
        def calc(n):
            if isinstance(n,ast.Expression): return calc(n.body)
            if isinstance(n,ast.Constant) and isinstance(n.value,(int,float)): return float(n.value)
            if isinstance(n,ast.Name) and n.id in values: return float(values[n.id])
            if isinstance(n,ast.UnaryOp) and isinstance(n.op,(ast.UAdd,ast.USub)):
                v=calc(n.operand); return v if isinstance(n.op,ast.UAdd) else -v
            if isinstance(n,ast.BinOp) and type(n.op) in ops:
                a,b=calc(n.left),calc(n.right)
                if isinstance(n.op,ast.Pow) and abs(b)>12: raise ValueError("Exponent outside safe range")
                return ops[type(n.op)](a,b)
            raise ValueError("Unsupported formula syntax")
        result=float(calc(tree))
        if not math.isfinite(result): raise ValueError("Non-finite result")
        return result
    except Exception:
        return None

def analyze(image: bytes, question: str, model: str) -> dict[str, Any]:
    import httpx, os
    url = os.environ.get("OLLAMA_URL", "http://127.0.0.1:11434")
    payload = base64.b64encode(image).decode("ascii")
    prompt = PROMPT + ("\nUser question: " + question[:1200] if question else "")
    with httpx.Client(timeout=httpx.Timeout(300, connect=5)) as client:
        r = client.post(url + "/api/chat", json={"model":model,"stream":False,"format":"json","think":False,
            "messages":[{"role":"user","content":prompt,"images":[payload]}],
            "options":{"temperature":0,"num_ctx":8192,"num_predict":1800}})
        r.raise_for_status()
        raw = r.json().get("message",{}).get("content","")
    data = _extract_json(raw)
    obs = data.get("observations") or {}
    xs, ys = obs.get("x") or [], obs.get("y") or []
    pairs=[]
    for x,y in zip(xs,ys):
        try:
            x,y=float(x),float(y)
            if __import__('math').isfinite(x) and __import__('math').isfinite(y): pairs.append((x,y))
        except (TypeError,ValueError): pass
    if len(pairs) < 2: raise ValueError("At least two clear numeric observation pairs are needed to fit a graph.")
    import numpy as np
    from scipy.stats import linregress
    x=np.asarray([p[0] for p in pairs],dtype=float); y=np.asarray([p[1] for p in pairs],dtype=float)
    fit=linregress(x,y)
    metrics={"slope":float(fit.slope),"intercept":float(fit.intercept),"r_squared":float(fit.rvalue**2),
             "mean_x":float(np.mean(x)),"mean_y":float(np.mean(y)),"count":len(pairs)}
    data["observations"]={**obs,"x":x.tolist(),"y":y.tolist()}
    data["calculated"]=metrics
    data["formula_result"]=_safe_formula(data.get("formula_expression", ""), data.get("formula_variables") or {})
    data["voice_summary"]=_clean_voice(data.get("voice_summary") or data.get("physical_explanation") or data.get("aim") or "Practical analysis complete.")
    data["model_used"]=model
    data["graph_dark"]= _plot(x,y,fit.slope,fit.intercept, data.get("x_axis_label") or obs.get("x_label") or "X", data.get("y_axis_label") or obs.get("y_label") or "Y", False)
    data["graph_print"]= _plot(x,y,fit.slope,fit.intercept, data.get("x_axis_label") or obs.get("x_label") or "X", data.get("y_axis_label") or obs.get("y_label") or "Y", True)
    return data

def _plot(x,y,slope,intercept,xlabel,ylabel,print_theme):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig,ax=plt.subplots(figsize=(8.5,5.2),dpi=150)
    if print_theme:
        fig.patch.set_facecolor("white"); ax.set_facecolor("white")
        ax.scatter(x,y,s=38,color="#2563eb",label="Observed data",zorder=3)
        xx=__import__('numpy').linspace(min(x),max(x),200); ax.plot(xx,slope*xx+intercept,color="#4338ca",lw=2,label="Best-fit line")
        ax.grid(True,color="#dbe4ef",linewidth=.55); ax.tick_params(colors="#172033"); ax.xaxis.label.set_color("#172033"); ax.yaxis.label.set_color("#172033"); ax.title.set_color("#172033")
        for sp in ax.spines.values(): sp.set_color("#94a3b8")
    else:
        fig.patch.set_facecolor("#0b0f19"); ax.set_facecolor("#0b0f19")
        ax.scatter(x,y,s=38,color="#38bdf8",edgecolors="none",label="Observed data",zorder=3)
        xx=__import__('numpy').linspace(min(x),max(x),200); ax.plot(xx,slope*xx+intercept,color="#818cf8",lw=2,label="Best-fit line")
        ax.grid(True,color="#334155",alpha=.5,linewidth=.6); ax.tick_params(colors="#cbd5e1"); ax.xaxis.label.set_color("#e2e8f0"); ax.yaxis.label.set_color("#e2e8f0"); ax.title.set_color("#f8fafc")
        for sp in ax.spines.values(): sp.set_color("#334155")
    ax.set_xlabel(xlabel); ax.set_ylabel(ylabel); ax.set_title("Experimental observations and linear fit",pad=12); ax.legend(frameon=False,labelcolor=("#172033" if print_theme else "#e2e8f0")); fig.tight_layout()
    b=io.BytesIO(); fig.savefig(b,format="png",bbox_inches="tight",facecolor=fig.get_facecolor()); plt.close(fig)
    return "data:image/png;base64,"+base64.b64encode(b.getvalue()).decode("ascii")
