"""Comparable performance observations for one audited URL."""
from collections import Counter
from datetime import date, datetime, timezone

from seo_analysis.analysis.lighthouse import number
from seo_analysis.core.tools import CRUX


def dates(data):
    try:
        if data.get("kind")=="lab":
            when = datetime.fromisoformat(data["time"])
            if when.tzinfo is None:
                return None
            stamp = when.astimezone(timezone.utc).isoformat()
            return stamp,stamp,0
        period = data["collection_period"]
        start,end = (date(**period[k]) for k in ("firstDate","lastDate"))
        if end>=start:
            return start.isoformat(),end.isoformat(),(end-start).days+1
    except (ValueError,TypeError,KeyError,OverflowError):
        pass
    return None


def performance_history(observations,url):
    rows = []
    for run,data,warnings in observations:
        field = data.get("kind")=="field" or (not data.get("kind") and run["tool"]==CRUX.id)
        device = (data.get("form_factor") if field else data.get("device")) or ""
        actual = data.get("record_key") if field else {}
        actual = actual if isinstance(actual,dict) else {}
        final = actual.get("url") if field else data.get("url")
        period = dates(data)
        reason = ""
        if data.get("status")!="available" or data.get("runtime_error") or run["status"]!="succeeded":
            reason = "Incomplete measurement"
        elif not period:
            reason = "Missing measurement dates"
        elif final!=url or (field and (data.get("scope")!="url" or data.get("target")!=url or actual.get("origin"))):
            reason = "Different or unknown measured URL"
        elif (not isinstance(device,str) or not device or device.casefold()=="unknown"
              or (field and actual.get("formFactor","ALL_FORM_FACTORS")!=device)):
            reason = "Unknown or mismatched device"
        elif not field and (data.get("requested_url")!=url or data.get("requested_strategy",device)!=device
                            or not data.get("version") or not data.get("throttling_method")):
            reason = "Incomplete or different lab settings"
        start,end,width = period or ("","",0)
        scope = tuple(str(v) for v in (run["tool"],data.get("source"),data.get("kind"),device,final,width,
                                       data.get("version"),data.get("throttling_method")))
        metrics = {}
        for label,item in data.get("metrics",{}).items():
            value = number(item.get("p75" if field else "value"))
            metrics[label] = dict(value=value,unit=item.get("unit",""),delta=None)
        rows.append(dict(run=run["id"],source=data.get("source") or run["tool"],field=field,device=device,
                         final=final,status=data.get("status") or run["status"],warnings=warnings,
                         retrieved=data.get("retrieved_at") or run["started"],start=start,end=end,
                         scope=scope,reason=reason,metrics=metrics,base="",baseline="",
                         version=data.get("version"),throttle=data.get("throttling_method")))
    counts = Counter((r["scope"],r["end"]) for r in rows if not r["reason"])
    previous = {}
    for row in sorted(rows,key=lambda r:r["end"]):
        if row["reason"]:
            continue
        scope = row["scope"]
        if counts[scope,row["end"]]>1:
            row["reason"]="Repeated measurement date"
            continue
        history = previous.setdefault(scope,[])
        before = next((p for p in reversed(history) if p["end"]<row["start"]),None)
        history.append(row)
        if not before:
            row["reason"]="No earlier matching non-overlapping measurement"
            continue
        row.update(base=before["run"],baseline=before["end"])
        for label,metric in row["metrics"].items():
            prior = before["metrics"].get(label)
            if (prior and metric["unit"] and metric["unit"]==prior["unit"]
                    and metric["value"] is not None and prior["value"] is not None):
                metric["delta"] = round(metric["value"]-prior["value"],6)
    return rows
