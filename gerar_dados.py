#!/usr/bin/env python3
"""Gera dados.json (só dados de visualização) e fotos/ para a página pública das etiquetas.
Uso:
  python3 gerar_dados.py <pasta_banco> <dados.json> --precisa      -> lista ids de fotos principais que faltam baixar (um por linha)
  python3 gerar_dados.py <pasta_banco> <dados.json> [--fotos <pasta_com_fotos_baixadas>]
<pasta_banco> tem itens/ e manut/ (um JSON por documento, do ArtifactData list com out_dir).
Fotos baixadas: <id>.jpg (ou .png/.webp) na pasta de --fotos."""
import json, sys, os, re, glob, calendar, datetime as dt
args=sys.argv[1:]; src, out = args[0], args[1]
precisa="--precisa" in args
fdir=args[args.index("--fotos")+1] if "--fotos" in args else None
repo=os.path.dirname(os.path.abspath(out)); fotos_repo=os.path.join(repo,"fotos")
def load(c):
    L=[]
    for f in sorted(glob.glob(os.path.join(src, c, "*.json"))):
        d=json.load(open(f, encoding="utf-8")); d["_id"]=os.path.splitext(os.path.basename(f))[0]; L.append(d)
    return L
IT, MA = load("itens"), load("manut")
try: velho=json.load(open(out,encoding="utf-8"))
except Exception: velho={}
VI=velho.get("itens",{})
AREAS={"fabrica":"Fábrica","escritorio":"Escritório"}
STATUS={"uso":("Em uso","ok"),"reserva":("Parado / guardado","info"),"manutencao":("Em manutenção","warn"),"baixado":("Baixado","bad")}
MT={"preventiva":"Preventiva","oleo":"Troca de óleo","corretiva":"Conserto","calibracao":"Calibração","verificacao":"Verificação interna","limpeza":"Limpeza / formatação","troca":"Troca de peça","outro":"Outro"}
br=lambda s: "/".join(reversed(s[:10].split("-"))) if s else ""
def addm(s,n):
    y,m,d=map(int,s[:10].split("-")); t=m-1+n; y+=t//12; m=t%12+1
    return "%04d-%02d-%02d"%(y,m,min(d,calendar.monthrange(y,m)[1]))
def ultimo(it,tipos,campo):
    u=it.get(campo) or ""
    for m in MA:
        if m.get("itemId")==it["_id"] and m.get("tipo") in tipos and (m.get("data") or "")>u: u=m["data"]
    return u
def num(v):
    try: return int(float(v))
    except: return 0
cut=lambda s,n: (s[:n-1]+"…") if s and len(s)>n else (s or "")
def foto1(it):
    for f in it.get("fotos") or []:
        if re.fullmatch(r"[0-9a-f]{32}",str(f.get("id",""))): return f["id"]
    return None
res={}; falta=[]
for it in IT:
    c=re.sub(r"[^A-Za-z0-9-]","",str(it.get("codigo",""))).upper()
    if not c: continue
    S=STATUS.get(it.get("status") or "uso",STATUS["uso"])
    d={"a":AREAS.get(it.get("area"),""),"c":it.get("codigo"),"n":cut(it.get("nome"),60),"st":S[0],"stc":S[1]}
    mm=" ".join(x for x in [it.get("marca"),it.get("modelo")] if x)
    vp=" · ".join(x for x in [it.get("voltagem"),it.get("potencia")] if x)
    lp=" · ".join(x for x in [it.get("limpeza"),it.get("pop")] if x)
    for k,v in (("s",cut(it.get("setor"),50)),("m",cut(mm,50)),("r",it.get("serie")),("y",str(it.get("ano") or "")),("p",it.get("responsavel")),("e",it.get("estado")),("b",br(it.get("compra"))),("g",br(it.get("garantia"))),("v",cut(vp,50)),("epi",cut(it.get("epi"),120)),("lp",cut(lp,120)),("k",cut(it.get("assist"),80))):
        if v: d[k]=v
    pm=num(it.get("prevMeses"))
    if pm:
        u=ultimo(it,["preventiva"],"prevUlt")
        if u: d["pv"]="a cada %d meses · última %s · próxima %s"%(pm,br(u),br(addm(u,pm))); d["pvp"]=addm(u,pm)
        else: d["pv"]="a cada %d meses · nunca registrada"%pm; d["pvp"]="sem"
    om=num(it.get("oleoMeses"))
    if om:
        u=ultimo(it,["oleo","preventiva"],"oleoUlt")
        if u: d["ol"]="a cada %d meses · última %s · próxima %s"%(om,br(u),br(addm(u,om))); d["olp"]=addm(u,om)
        else: d["ol"]="a cada %d meses · nunca registrada"%om; d["olp"]="sem"
    cm=num(it.get("calMeses"))
    if cm or it.get("cat") in ("medicao","balanca","termometro"):
        cm=cm or 12; u=ultimo(it,["calibracao","verificacao"],"calUlt")
        if u: d["cl"]="última %s · vence %s"%(br(u),br(addm(u,cm))); d["clp"]=addm(u,cm)
        else: d["cl"]="não registrada"; d["clp"]="sem"
    H=sorted([m for m in MA if m.get("itemId")==it["_id"] and m.get("tipo")!="movimentacao"],key=lambda m:m.get("data",""),reverse=True)
    if H:
        h=H[0]; d["u"]=br(h["data"])+" · "+MT.get(h.get("tipo"),h.get("tipo",""))+(" · "+cut(re.sub(r"\s*\(?R\$\s*[\d.,]+[^);]*\)?","",h.get("desc")).strip(" ;,"),90) if h.get("desc") else "")
    fid=foto1(it)
    if fid:
        dest=os.path.join(fotos_repo,c+".jpg")
        if VI.get(c,{}).get("fid")==fid and os.path.exists(dest): d["f"]="fotos/"+c+".jpg"; d["fid"]=fid
        else:
            src_f=None
            if fdir:
                for ext in ("jpg","jpeg","png","webp"):
                    q=os.path.join(fdir,fid+"."+ext)
                    if os.path.exists(q): src_f=q; break
            if src_f:
                os.makedirs(fotos_repo,exist_ok=True)
                try:
                    from PIL import Image, ImageOps
                    im=ImageOps.exif_transpose(Image.open(src_f)).convert("RGB"); im.thumbnail((900,900)); im.save(dest,"JPEG",quality=78,optimize=True)
                except ImportError:
                    import shutil; shutil.copyfile(src_f,dest)
                d["f"]="fotos/"+c+".jpg"; d["fid"]=fid
            else: falta.append(fid)
    res[c]=d
if precisa:
    print("\n".join(falta)); sys.exit(0)
# remove fotos de equipamentos que não têm mais foto
if os.path.isdir(fotos_repo):
    for f in glob.glob(os.path.join(fotos_repo,"*.jpg")):
        if os.path.splitext(os.path.basename(f))[0] not in {k for k,v in res.items() if "f" in v}: os.remove(f)
agora=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3)))
novo={"atualizado":agora.strftime("%d/%m/%Y %H:%M"),"itens":dict(sorted(res.items()))}
if velho.get("itens")==novo["itens"]: print("sem mudanças"); sys.exit(0)
json.dump(novo,open(out,"w",encoding="utf-8"),ensure_ascii=False,indent=1); print("gerado",len(res),"equipamentos"+(" · faltaram fotos: "+", ".join(falta) if falta else ""))
