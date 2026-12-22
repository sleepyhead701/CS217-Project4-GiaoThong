"""Tạo báo cáo từ kết quả kiểm tra và thực nghiệm đã lưu."""

import json
from hashlib import sha256
import csv
from pathlib import Path
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from docx.opc.constants import RELATIONSHIP_TYPE

ROOT=Path(__file__).resolve().parent

FENCE = chr(96) * 3
REPORT = ROOT / "report"
EVAL = ROOT / "results/official_v1/evaluation"


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def verify():
    # The prose and error analysis apply to exactly this release and these tables.
    for paths in (read_json(REPORT / "inputs_v1.json"),
                  read_json(EVAL / "sources.json"),
                  read_json(ROOT / "release/official_v1.json")["files"]):
        for name, expected in paths.items():
            if sha256((ROOT / name).read_bytes()).hexdigest() != expected:
                raise ValueError(f"Sai SHA-256 của {name}. Kiểm tra nguồn và phiên bản trước khi dựng.")
    audit = read_json(ROOT / "results/validation/audit.json")
    locked = read_json(ROOT / "release/official_v1.json")["files"]
    if audit["workbook_sha256"] != locked["data/300_loi_giao_thong.xlsx"]:
        raise ValueError("Workbook trong audit khác bản đã khóa.")
    if [audit[k] for k in ("current_cases", "graph_nodes", "graph_edges", "rule_versions",
                           "rules_with_manual_confirmation")] != [300, 2622, 4286, 306, 121]:
        raise ValueError("Thống kê CSTT khác bản chính thức.")


def rows(name):
    with (EVAL / name).open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def table(columns, records):
    return "\n".join("| " + " | ".join(row) + " |"
                     for row in (columns, ["---"] * len(columns), *records))


def fields():
    scores = rows("strict_metrics.csv")
    def strict(dataset):
        return {r["config"]: r["passed"] + "/" + r["total"] for r in scores
                if r["dataset"] == dataset and r["stage"] == "primary"}
    it, h = strict("IT100 v1.1"), strict("Holdout-30")
    rw = [r for r in rows("rw50_rubric.csv") if r["stage"] == "combined" and r["group"] == "all"]
    def fraction(r, key):
        n = r[key + "_judged"]
        return r[key + "_passed"] + "/" + n if int(n) else "N/A"
    data = read_json(REPORT / "sections_v1.json")
    data["strict"] = table(["Cấu hình", "IT100 v1.1", "Holdout-30"],
                           [[key, it[key], h[key]] for key in it])
    data["rubric"] = table(["Cấu hình", "Intent", "Handling", "Grounding"],
                           [[r["config"]] + [fraction(r, k) for k in ("intent", "handling", "grounding")]
                            for r in rw])
    return data


def add_inline(paragraph, text):
    for token in re.split(r"(\*\*.*?\*\*|\[[^\]]+\]\([^)]+\))",text):
        if token.startswith("**") and token.endswith("**"):
            paragraph.add_run(token[2:-2]).bold=True
        elif re.fullmatch(r"\[[^\]]+\]\([^)]+\)",token):
            label,url=re.match(r"\[([^\]]+)\]\(([^)]+)\)",token).groups()
            link=OxmlElement("w:hyperlink")
            link.set(qn("r:id"),paragraph.part.relate_to(url,RELATIONSHIP_TYPE.HYPERLINK,is_external=True))
            run=OxmlElement("w:r")
            props=OxmlElement("w:rPr")
            color=OxmlElement("w:color")
            color.set(qn("w:val"),"174C70")
            props.append(color)
            run.append(props)
            value=OxmlElement("w:t")
            value.text=label
            run.append(value)
            link.append(run)
            paragraph._p.append(link)
        else:
            paragraph.add_run(token)


def write_docx(markdown: str, destination: Path):
    document=Document()
    section=document.sections[0]
    section.page_width,section.page_height=Inches(8.27),Inches(11.69)
    section.top_margin=section.bottom_margin=Inches(0.75)
    section.left_margin=section.right_margin=Inches(0.8)
    styles=document.styles
    for name in ("Normal","Body Text","List Bullet"):
        styles[name].font.name="Arial"
        styles[name].font.size=Pt(10.5)
        styles[name].paragraph_format.space_after=Pt(6)
        styles[name].paragraph_format.line_spacing=1.08
    styles["Title"].font.name="Arial"
    styles["Title"].font.size=Pt(22)
    styles["Title"].font.color.rgb=RGBColor(0,0,0)
    title_properties=styles["Title"].element.get_or_add_pPr()
    for border in list(title_properties.findall(qn("w:pBdr"))):
        title_properties.remove(border)
    for name,size in (("Heading 1",15),("Heading 2",12)):
        styles[name].font.name="Arial"
        styles[name].font.size=Pt(size)
        styles[name].font.color.rgb=RGBColor.from_string("173A54")
        styles[name].paragraph_format.space_before=Pt(14)
        styles[name].paragraph_format.space_after=Pt(7)
    header=section.header.paragraphs[0]
    header.add_run("CS217 Project 4   Nhóm 3").font.size=Pt(9)
    footer=section.footer.paragraphs[0]
    footer.alignment=2
    footer.add_run("Trang ").font.size=Pt(9)
    field=OxmlElement("w:fldSimple")
    field.set(qn("w:instr"),"PAGE")
    footer._p.append(field)
    lines=markdown.splitlines()
    index=0
    while index<len(lines):
        line=lines[index]
        if not line.strip():
            index+=1
            continue
        if line == "<!-- page -->":
            document.add_page_break()
            index += 1
            continue
        if line.startswith("|"):
            block=[]
            while index<len(lines) and lines[index].startswith("|"):
                cells=[text.strip() for text in lines[index].strip("|").split("|")]
                if not all(re.fullmatch(r"[-: ]+",text) for text in cells):
                    block.append(cells)
                index+=1
            table=document.add_table(rows=0,cols=len(block[0]))
            table.autofit=False
            columns=len(block[0])
            ratios={2:[0.31,0.69],3:[0.38,0.31,0.31],4:[0.33,0.26,0.18,0.23]}[columns]
            if columns==3 and block[0][1]=="Số câu":
                ratios=[0.58,0.13,0.29]
            for column,ratio in zip(table.columns,ratios):
                column.width=Inches(6.67*ratio)
            for row_number,values in enumerate(block):
                row=table.add_row()
                if row_number==0:
                    repeat=OxmlElement("w:tblHeader")
                    row._tr.get_or_add_trPr().append(repeat)
                for cell,value,ratio in zip(row.cells,values,ratios):
                    cell.width=Inches(6.9*ratio)
                    cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
                    paragraph=cell.paragraphs[0]
                    paragraph.paragraph_format.space_after=Pt(5)
                    paragraph.paragraph_format.space_before=Pt(5)
                    add_inline(paragraph,value)
                    for run in paragraph.runs:
                        run.font.size=Pt(10)
                        if row_number==0:
                            run.bold=True
                            run.font.color.rgb=RGBColor(255,255,255)
                    properties=cell._tc.get_or_add_tcPr()
                    shading=OxmlElement("w:shd")
                    shading.set(qn("w:fill"),"173A54" if row_number==0 else "F0F4F7" if row_number%2==0 else "FFFFFF")
                    properties.append(shading)
                    borders=OxmlElement("w:tcBorders")
                    for side in ("top","left","bottom","right"):
                        border=OxmlElement("w:"+side)
                        for attr,setting in (("val","single"),("sz","4"),("color","D9D9D9")):
                            border.set(qn("w:"+attr),setting)
                        borders.append(border)
                    properties.append(borders)
            document.add_paragraph().paragraph_format.space_after=Pt(1)
            continue
        if line.startswith(FENCE):
            index+=1
            while index<len(lines) and not lines[index].startswith(FENCE):
                paragraph=document.add_paragraph()
                paragraph.paragraph_format.space_after=Pt(1)
                paragraph.paragraph_format.line_spacing=1
                run=paragraph.add_run(lines[index])
                run.font.name="Consolas"
                run.font.size=Pt(10)
                index+=1
            index+=1
            document.add_paragraph().paragraph_format.space_after=Pt(1)
            continue
        if line.startswith("# "):
            document.add_paragraph(line[2:],style="Title")
        elif line.startswith("## "):
            document.add_paragraph(line[3:],style="Heading 1")
        elif line.startswith("### "):
            document.add_paragraph(line[4:],style="Heading 2")
        else:
            paragraph=document.add_paragraph(style="List Bullet" if line.startswith("- ") else "Normal")
            add_inline(paragraph,line[2:] if line.startswith("- ") else line)
        index+=1
    document.core_properties.title=lines[0].lstrip("# ")
    document.core_properties.author="Nhóm 3"
    document.save(destination)



def main():
    verify()
    values = fields()
    for template, md, doc in (("outline", "DE_CUONG_PROJECT4", "DE_CUONG_PROJECT4"),
                              ("draft", "bao_cao", "Bao_cao_Project4")):
        source = (REPORT / (template + ".md.in")).read_text(encoding="utf-8")
        text = re.sub(r"\{\{(\w+)\}\}", lambda match: values[match[1]], source)
        (REPORT / (md + ".md")).write_bytes(text.encode("utf-8"))
        write_docx(text, REPORT / (doc + ".docx"))
        print(md, "OK")


if __name__ == "__main__":
    main()
