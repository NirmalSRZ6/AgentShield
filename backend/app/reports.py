"""Export one consistent, verified snapshot in three formats."""

import csv
import json
from collections import Counter
from datetime import date
from io import BytesIO, StringIO
from xml.sax.saxutils import escape

from pydantic import Field, field_validator, model_validator
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .audit import LEVELS
from .simulation import Input, now


class Period(Input):
    head: str | None = Field(default=None, pattern="^[a-f0-9]{64}$", exclude=True)
    start: date | None = Field(default=None, strict=False)
    end: date | None = Field(default=None, strict=False)

    @field_validator("start", "end", mode="before")
    @classmethod
    def iso_date(cls, value):
        if value is not None and (
            not isinstance(value, str) or len(value) != 10 or value[4] != "-" or value[7] != "-"
        ):
            raise ValueError("Expected YYYY-MM-DD")
        return value

    @model_validator(mode="after")
    def valid_range(self):
        if self.start and self.end and self.start > self.end:
            raise ValueError("Invalid range")
        return self


def report(space, s, events, period):
    start, end = str(period.start or date.min), str(period.end or date.max)
    rows = [r for r in events if start <= r["time"][:10] <= end]
    requests = [r for r in rows if r["kind"] == "request"]
    threats = [f for r in requests for f in r["findings"]]
    blocks = [r for r in requests if r["decision"] == "BLOCK"]
    buckets = Counter(r["severity"] for r in requests)
    cases = []
    owners = {event: i["id"] for i in s["incidents"] for event in i["events"]}
    related = {i["id"]: [] for i in s["incidents"]}
    for row in rows:
        owner = row.get("incident") or owners.get(row["id"]) or owners.get(row.get("parent"))
        if owner in related:
            related[owner].append(row["id"])
    for item in s["incidents"]:
        ids = related[item["id"]]
        if ids:
            cases.append(dict(id=item["id"], current_status=item["status"], events=ids))
    stats = dict(
        requests=len(requests),
        blocked=len(blocks),
        findings=len(threats),
        incidents=len(cases),
        approved=sum(e["kind"] == "approved" for e in rows),
        rejected=sum(e["kind"] == "rejected" for e in rows),
    )
    summary = (
        f"{len(blocks)} of {len(requests)} tool requests blocked. "
        f"{len(threats)} findings and {len(cases)} related incidents in this UTC period."
    )
    if not s["integrity"]["ok"]:
        summary = "Integrity failure. Event data withheld. Counts unavailable."
    return dict(
        workspace=space,
        generated=now(),
        period=period.model_dump(mode="json"),
        summary=summary,
        integrity=s["integrity"],
        statistics=stats,
        distribution={level: buckets[level] for level in LEVELS},
        threats=dict(Counter(f["category"] for f in threats)),
        violations=dict(Counter(r["reason"] for r in blocks)),
        recommendations=sorted(
            {f["remediation"] for f in threats}
            | ({"Review agent permissions and request limits."} if blocks else set())
        ),
        incidents=cases,
        events=rows,
    )


def csv_cell(value):
    if isinstance(value, str) and value.lstrip().startswith(("=", "+", "-", "@")):
        return "'" + value
    return value


def csv_bytes(data):
    out = StringIO(newline="")
    writer = csv.writer(out)
    writer.writerow(
        ["section", "id", "time_utc", "agent", "tool", "decision", "risk", "detail"]
    )
    for key, value in data.items():
        if key != "events":
            writer.writerow(
                [key, "", "", "", "", "", "", json.dumps(value, ensure_ascii=False)]
            )
    for r in data["events"]:
        writer.writerow(
            [
                *(
                    csv_cell(r.get(key))
                    for key in ("kind", "id", "time", "name", "tool", "decision", "score")
                ),
                json.dumps(r, ensure_ascii=False),
            ]
        )
    return out.getvalue().encode("utf-8-sig")


def pdf_bytes(data):
    stream = BytesIO()
    doc = SimpleDocTemplate(
        stream,
        pagesize=A4,
        leftMargin=42,
        rightMargin=42,
        topMargin=80,
        bottomMargin=58,
        title="AgentShield security report",
    )

    def frame(c, d):
        c.setFillColor(colors.HexColor("#101f39"))
        c.rect(0, 786, 596, 56, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(42, 807, "AgentShield   /   Security report")
        c.setFont("Helvetica", 10)
        c.drawRightString(550, 808, data["workspace"].upper() + "   /   SYNTHETIC")
        c.setFillColor(colors.HexColor("#476079"))
        c.drawString(42, 30, "Generated " + data["generated"][:19].replace("T", " ") + " UTC")
        c.drawRightString(550, 30, "Page " + str(d.page))

    story = []

    def line(text, heading=False):
        style = ParagraphStyle(
            "section",
            fontName="Helvetica-Bold" if heading else "Helvetica",
            fontSize=13 if heading else 10,
            leading=17 if heading else 14,
            spaceBefore=11 if heading else 2,
            keepWithNext=heading,
            textColor=colors.HexColor("#085c88" if heading else "#162d48"),
        )
        story.append(Paragraph(escape(str(text)), style))

    p = data["period"]
    line(f"{p['start'] or 'First event'}   /   {p['end'] or 'Latest event'}     UTC")
    line("Executive summary", True)
    line(data["summary"])
    line(
        "Full audit chain: "
        + ("Verified" if data["integrity"]["ok"] else "FAILED")
        + "  |  Events checked: "
        + str(data["integrity"]["count"])
    )
    if data["integrity"]["ok"]:
        for key, title in [
            ("statistics", "Security statistics"),
            ("distribution", "Risk distribution"),
            ("threats", "Detected threats"),
            ("violations", "Policy violations"),
        ]:
            line(title, True)
            line(
                "    /    ".join(
                    f"{k.title() if k.islower() else k} - {v}" for k, v in data[key].items()
                )
                or "None recorded"
            )
        line("Recommendations", True)
        for fix in data["recommendations"] or ["No indicator-specific actions in this period."]:
            line("- " + fix)
        line("Incident timeline", True)
        if not data["incidents"]:
            line("No related incidents.")
        by_id = {event["id"]: event for event in data["events"]}
        for case in data["incidents"]:
            line(case["id"][:10] + "   /   Current status: " + case["current_status"])
            for event_id in case["events"]:
                if e := by_id.get(event_id):
                    line(
                        "   ".join(
                            [
                                e["time"][:19].replace("T", " "),
                                e["name"],
                                e["kind"],
                                e.get("tool", ""),
                                e.get("decision", ""),
                                e.get("status", ""),
                                e.get("note", ""),
                            ]
                        )
                    )
        if data["events"]:
            line("Activity ledger", True)
            story.append(Spacer(1, 6))
            cells = [["UTC", "Actor", "Action", "Decision", "Risk"]]
            for e in data["events"]:
                cells.append(
                    [
                        e["time"][:19].replace("T", " "),
                        e["name"],
                        e.get("tool", e["kind"]),
                        e.get("decision", "-"),
                        str(e.get("score", "-")),
                    ]
                )
            table = Table(cells, colWidths=[106, 70, 148, 118, 46], repeatRows=1, hAlign="LEFT")
            table.setStyle(
                TableStyle(
                    [
                        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#d9ecf7")),
                        ("FONTSIZE", (0, 0), (-1, -1), 8),
                        (
                            "ROWBACKGROUNDS",
                            (0, 1),
                            (-1, -1),
                            [colors.white, colors.HexColor("#f3f7fa")],
                        ),
                    ]
                )
            )
            story.append(table)
    doc.build(story, onFirstPage=frame, onLaterPages=frame)
    return stream.getvalue()


def render(data, fmt):
    if fmt == "json":
        return json.dumps(data, indent=2).encode(), "application/json"
    if fmt == "csv":
        return csv_bytes(data), "text/csv"
    return pdf_bytes(data), "application/pdf"
