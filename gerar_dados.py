#!/usr/bin/env python3
"""Gera dados.json (só dados de visualização) para a página pública das etiquetas.
Uso: python3 gerar_dados.py <pasta_com_itens/ e manut/> <saida dados.json>
As pastas vêm do ArtifactData list com out_dir (um JSON por documento)."""
import json, sys, os, re, glob, calendar, datetime as dt
src, out = sys.argv[1], sys.argv[2]
def load(c):
    L=[]
    for f in sorted(glob.glob(os.path.join(src, c, "*.json"))):
        d=json.load(open(f, encoding="utf-8")); d["_id"]=os.path.splitext(os.path.basename(f))[0]; L.append(d)
    return L
IT, MA = load("itens"), load("manut")
AREAS={"fabrica":"Fábrica","escritorio":"Escritório"}
STATUS={"reserva":"Reserva / guardado","manutencao":"Em conserto","baixado":"Baixado"}
MT={"preventiva":"Preventiva","corretiva":"Corretiva","calibracao":"Calibração","verificacao":"Verificação / aferição interna","limpeza":"Limpeza / formatação","troca":"Troca de peça / upgrade","outro":"Outro"}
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
res={}
for it in IT:
    c=re.sub(r"[^A-Za-z0-9-]","",str(it.get("codigo",""))).upper()
    if not c: continue
    d={"a":AREAS.get(it.get("area"),""),"c":it.get("codigo"),"n":cut(it.get("nome"),60)}
    mm=" ".join(x for x in [it.get("marca"),it.get("modelo")] if x)
    for k,v in (("s",cut(it.get("setor"),50)),("m",cut(mm,50)),("r",it.get("serie")),("y",str(it.get("ano") or "")),("p",it.get("responsavel")),("e",it.get("estado")),("st",STATUS.get(it.get("status"))),("b",br(it.get("compra"))),("g",br(it.get("garantia")))):
        if v: d[k]=v
    pm=num(it.get("prevMeses"))
    if pm:
        u=ultimo(it,["preventiva"],"prevUlt"); d["pv"]="a cada %d meses"%pm+(" · última %s · próxima %s"%(br(u),br(addm(u,pm))) if u else " · nunca lançada")
    cm=num(it.get("calMeses"))
    if cm or it.get("cat") in ("medicao","balanca","termometro"):
        cm=cm or 12; u=ultimo(it,["calibracao","verificacao"],"calUlt"); d["cl"]="última %s · vence %s"%(br(u),br(addm(u,cm))) if u else "não registrada"
    H=sorted([m for m in MA if m.get("itemId")==it["_id"] and m.get("tipo")!="movimentacao"],key=lambda m:m.get("data",""),reverse=True)
    if H: d["u"]=br(H[0]["data"])+" · "+MT.get(H[0].get("tipo"),H[0].get("tipo",""))
    res[c]=d
agora=dt.datetime.now(dt.timezone(dt.timedelta(hours=-3)))
novo={"atualizado":agora.strftime("%d/%m/%Y %H:%M"),"itens":dict(sorted(res.items()))}
try:
    velho=json.load(open(out,encoding="utf-8"))
    if velho.get("itens")==novo["itens"]: print("sem mudanças"); sys.exit(0)
except Exception: pass
json.dump(novo,open(out,"w",encoding="utf-8"),ensure_ascii=False,indent=1); print("gerado",len(res),"equipamentos")
