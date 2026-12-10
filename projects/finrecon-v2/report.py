"""Generate genuine XLSX reports without external dependencies (OOXML ZIP)."""
import io
import zipfile
from xml.sax.saxutils import escape
from engine import dashboard

def workbook(run):
    def sheet(rows):
        def cell(v):
            if isinstance(v,(int,float)): return f"<c><v>{v}</v></c>"
            return '<c t="inlineStr"><is><t xml:space="preserve">'+escape("".join(c for c in str(v) if ord(c)>=32 or c in "\t\n\r"))+'</t></is></c>'
        return '<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>'+''.join("<row>"+''.join(cell(v) for v in row)+"</row>" for row in rows)+"</sheetData></worksheet>"
    summary=[["FinRecon 2.0 — reconciliation report"],["Run",run["id"]],["Period",run["period"]],["AR entity",run["ar_company"]],["AP entity",run["ap_company"]],["State",run["state"]],["Currency","Groups","Matched","Net difference (units)","Gross difference (units)"]]
    for cur,d in dashboard(run["groups"]).items():
        summary.append([cur,d["groups"],d["matched"],d["net_cents"]/100,d["gross_cents"]/100])
    details=[["Group","Currency","AR amount","AP amount","Difference","Status","Flags","References"]]
    for g in run["groups"]:
        details.append([g["group_no"],g["currency"],g["ar_cents"]/100,g["ap_cents"]/100,(g["ar_cents"]-g["ap_cents"])/100,g["status"],"; ".join(g["flags"]),"; ".join(e["side"]+":"+e["reference"] for e in g["members"])])
    audit=[["Timestamp","From","To","Actor","Note"]]+[[e["created_at"],e.get("previous_state") or "",e["new_state"],e["actor"],e["note"]] for e in run["events"]]
    entries=[["Group","Line","Side","Reference","Currency","Amount"]]+[[g["group_no"],e["id"],e["side"],e["reference"],e["currency"],e["cents"]/100] for g in run["groups"] for e in g["members"]]
    names=["Summary","Exceptions and matches","Workflow","Entries"]; data=[summary,details,audit,entries]
    buf=io.BytesIO(); ns="http://schemas.openxmlformats.org"
    with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml",f'<Types xmlns="{ns}/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'+''.join(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' for i in range(1,5))+'</Types>')
        z.writestr("_rels/.rels",f'<Relationships xmlns="{ns}/package/2006/relationships"><Relationship Id="rId1" Type="{ns}/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>')
        z.writestr("xl/workbook.xml",f'<workbook xmlns="{ns}/spreadsheetml/2006/main" xmlns:r="{ns}/officeDocument/2006/relationships"><sheets>'+''.join(f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>' for i,name in enumerate(names,1))+'</sheets></workbook>')
        z.writestr("xl/_rels/workbook.xml.rels",f'<Relationships xmlns="{ns}/package/2006/relationships">'+''.join(f'<Relationship Id="rId{i}" Type="{ns}/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>' for i in range(1,5))+'</Relationships>')
        for i,rows in enumerate(data,1): z.writestr(f"xl/worksheets/sheet{i}.xml",sheet(rows))
    return buf.getvalue()
