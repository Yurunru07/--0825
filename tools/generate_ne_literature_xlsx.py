#!/usr/bin/env python3
"""Generate a formatted, dependency-free Excel workbook for Nature Electronics references."""

from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

OUT_DIR = Path(__file__).resolve().parents[1] / "doc" / "Nature_Electronics_DCIM_930_2_literature"
OUT_XLSX = OUT_DIR / "Nature_Electronics_related_DCIM_930_2_papers.xlsx"
OUT_CSV = OUT_DIR / "Nature_Electronics_related_DCIM_930_2_papers.csv"

# Titles and DOI records were checked against Crossref metadata; Nature landing-page
# URLs are included so the user can inspect the final article type and full text.
PAPERS = [
    (1, "A fully integrated analogue closed-loop in-memory computing accelerator based on static random-access memory", 2026, "10.1038/s41928-025-01549-1", "Article", "Analogue CIM / SRAM", "Closest direct reference for a complete CMOS-style analogue in-memory accelerator and closed-loop operation.", "Architecture; SRAM array; ADC/DAC or mixed-signal boundary; throughput; energy/op; measured accuracy", "A"),
    (2, "Efficient training of neuromorphic electronics", 2026, "10.1038/s41928-026-01631-2", "Review Article", "Neuromorphic training", "Useful for positioning training versus inference and discussing hardware learning overhead.", "Training dataflow; update precision; convergence; energy; hardware overhead", "B"),
    (3, "Spintronic digital compute-in-memory macro for efficient artificial intelligence", 2025, "10.1038/s41928-025-01480-5", "Research Briefing", "Digital CIM macro", "Relevant to macro-level AI acceleration, although the article is a briefing rather than the primary research paper.", "Macro size; precision; frequency; TOPS/W; memory inclusion; comparison protocol", "A"),
    (4, "The design of analogue in-memory computing tiles", 2025, "10.1038/s41928-025-01537-5", "Perspective", "Analogue CIM architecture", "Useful design guidance for partitioning compute tiles, interfaces and peripheral circuits.", "Tile organization; signal range; accumulation; ADC/DAC; calibration; scaling", "A"),
    (5, "Neuromorphic pathways for transforming AI hardware", 2025, "10.1038/s41928-025-01432-z", "Review Article", "Neuromorphic AI hardware", "Provides a high-level framework for distinguishing device, circuit, architecture and system claims.", "System boundary; data movement; latency; energy; workload mapping", "B"),
    (6, "A universal neuromorphic vision processing system", 2024, "10.1038/s41928-024-01288-9", "News & Views", "Neuromorphic vision", "Useful as a system-level reference for sensor-to-compute demonstrations and task-level validation.", "Sensor interface; latency; event rate; task accuracy; system power", "B"),
    (7, "Scaling neuromorphic systems with 3D technologies", 2024, "10.1038/s41928-024-01188-y", "News & Views", "3D neuromorphic integration", "Useful for discussing integration and scaling limits even though it is not a primary chip report.", "Interconnect; density; thermal limits; yield; packaging", "C"),
    (8, "Organic electrochemical neurons for neuromorphic perception", 2024, "10.1038/s41928-024-01200-5", "Perspective", "Neuromorphic perception", "Useful for explaining neuron-like signal processing and distinguishing it from CMOS MAC computation.", "Signal dynamics; time constants; noise; task metric; energy", "C"),
    (9, "Neuromorphic dendritic network computation with silent synapses for visual motion perception", 2024, "10.1038/s41928-024-01171-7", "Article", "Neuromorphic computation", "A primary hardware-computation reference for nonlinear primitives and task-level evaluation.", "Primitive; temporal behavior; precision; latency; visual accuracy", "B"),
    (10, "Monolithic 3D stacking for neural network acceleration", 2023, "10.1038/s41928-023-01098-5", "News & Views", "3D AI acceleration", "Useful for system-level memory/compute integration and bandwidth discussion.", "Stacking; bandwidth; thermal budget; area; energy/op", "C"),
    (11, "A full spectrum of computing-in-memory technologies", 2023, "10.1038/s41928-023-01053-4", "Review Article", "CIM taxonomy", "Important review for defining a fair taxonomy and comparison boundary for a memoryless MAC-LUT.", "Analog/digital; volatile/nonvolatile; memoryless; precision; peripherals", "A"),
    (12, "A retrainable neuromorphic biosensor for on-chip learning and classification", 2023, "10.1038/s41928-023-01020-z", "Article", "On-chip learning", "Primary reference for hardware learning/classification and end-to-end data flow.", "On-chip update; classifier accuracy; retraining; latency; power", "B"),
    (13, "Neuromorphic acoustic sensing using an adaptive microelectromechanical cochlea with integrated feedback", 2023, "10.1038/s41928-023-00957-5", "Article", "Neuromorphic sensing", "Primary mixed-signal sensor-compute reference for measured signal ranges and real-time operation.", "Input amplitude; bandwidth; feedback; latency; task accuracy; power", "B"),
    (14, "Artificial intelligence on a resistive RAM chip", 2022, "10.1038/s41928-022-00846-3", "Research Highlight", "AI on memory hardware", "Useful as a concise pointer to memory-chip AI demonstrations; consult the underlying primary paper before quoting metrics.", "Array size; precision; model; accuracy; energy; underlying source", "C"),
    (15, "Reservoir computing with memristors", 2022, "10.1038/s41928-022-00867-y", "Article", "Reservoir computing", "Primary reference for temporal hardware computation and non-MAC alternatives.", "State update; memory depth; time resolution; accuracy; energy", "C"),
    (16, "Reconfigurable logic-in-memory", 2022, "10.1038/s41928-022-00861-4", "News & Views", "Logic-in-memory", "Useful for comparing configurable logic primitives with a configurable MAC-LUT data path.", "Reconfiguration; operation set; latency; area; energy", "B"),
    (17, "In-memory hyperdimensional computing", 2020, "10.1038/s41928-020-0410-3", "Article", "Alternative in-memory computing", "Primary reference for non-MAC, low-precision, high-throughput hardware computation.", "Vector dimension; bit precision; throughput; robustness; energy", "B"),
    (18, "In-memory computing with ferroelectrics", 2020, "10.1038/s41928-020-0411-2", "News & Views", "Ferroelectric CIM", "Useful background for nonvolatile CIM and device/circuit co-design, with primary-source follow-up required.", "Device state; write/read; endurance; precision; peripheral overhead", "C"),
    (19, "In-memory computing with resistive switching devices", 2018, "10.1038/s41928-018-0092-2", "Review Article", "Resistive CIM", "Foundational review for explaining why many CIM systems include memory and how they differ from a memoryless CMOS block.", "Crossbar; conductance mapping; ADC; nonidealities; scaling", "A"),
    (20, "Mixed-precision in-memory computing", 2018, "10.1038/s41928-018-0054-8", "Article", "Mixed precision", "Directly relevant to FP-to-INT conversion, low-bit operation and precision/energy trade-offs.", "Precision modes; conversion; error; throughput; energy/op", "A"),
    (21, "Photonic devices compute in memory", 2019, "10.1038/s41928-019-0226-1", "Research Highlight", "Photonic CIM", "Useful for a cross-domain comparison of parallelism, bandwidth and I/O bottlenecks.", "Wavelength/channel count; bandwidth; precision; conversion overhead", "C"),
    (22, "Resistive RAM arrays with multiple bits", 2019, "10.1038/s41928-019-0218-1", "Research Highlight", "Multi-bit memory", "Useful for multi-bit storage/compute context, but cite the underlying primary article for exact data.", "Bits/cell; variation; read margin; endurance; array yield", "C"),
    (23, "Tunnelling-based ternary metal–oxide–semiconductor technology", 2019, "10.1038/s41928-019-0272-8", "Article", "Ternary/low-bit logic", "Relevant to low-bit arithmetic and non-binary logic choices around an integer MAC-LUT.", "Logic levels; noise margin; delay; voltage; energy; error rate", "B"),
    (24, "Energy-efficient memcapacitor devices for neuromorphic computing", 2021, "10.1038/s41928-021-00649-y", "Article", "Neuromorphic devices", "Useful for comparing device-level temporal dynamics and energy claims with CMOS circuit-level MAC results.", "State variable; time constant; energy/event; variability; endurance", "C"),
    (25, "Neuromorphic spintronics", 2020, "10.1038/s41928-019-0360-9", "Review Article", "Spintronic neuromorphic hardware", "Review for alternative hardware mechanisms and a clear separation of device and system metrics.", "Device/circuit boundary; switching; latency; energy; retention", "C"),
    (26, "Neuromorphic electronics based on copying and pasting the brain", 2021, "10.1038/s41928-021-00646-1", "Perspective", "Neuromorphic architecture", "Useful conceptual reference for biological inspiration versus engineered compute primitives.", "Neuron/synapse abstraction; connectivity; event rate; system scaling", "C"),
    (27, "Organic electronics for neuromorphic computing", 2018, "10.1038/s41928-018-0103-3", "Review Article", "Organic neuromorphic hardware", "Useful broad review for positioning CMOS MAC-LUT against non-silicon neuromorphic approaches.", "Material/device; signal dynamics; energy; flexibility; integration", "C"),
    (28, "How we created neuromorphic engineering", 2020, "10.1038/s41928-020-0448-2", "Commentary", "Field history", "Useful for introduction and terminology, not for direct quantitative benchmarking.", "Terminology; historical motivation; definition of neuromorphic engineering", "C"),
]

FIELDS = [
    (1, "Publication type", "Article/Review/Perspective/etc.", "Separate primary measured results from reviews and News & Views.", "High"),
    (2, "Process technology", "nm or device technology", "Compare 14-nm CMOS only with genuinely comparable CMOS results.", "High"),
    (3, "Compute primitive", "MAC/LUT/logic/temporal/etc.", "State exactly what one operation means for the memoryless MAC-LUT.", "High"),
    (4, "Memory included", "Yes/No/External", "Make the absence of an embedded weight memory explicit.", "High"),
    (5, "Input and weight precision", "FP/INT and bit width", "Map FP-to-INT preprocessing and integer modes.", "High"),
    (6, "Signed arithmetic", "Supported/Not supported", "Report SIGN=0 unsigned and SIGN=1 two’s-complement modes.", "High"),
    (7, "Approximation/error", "LSB/%/absolute error", "Report approximate and more-complete paths separately.", "High"),
    (8, "Clock/frequency", "Hz/GHz", "Compare external differential 2 GHz and internal oscillator near 2 GHz.", "High"),
    (9, "Throughput", "op/s or TOPS", "Normalize operation definition, parallelism and valid-output rate.", "High"),
    (10, "Energy efficiency", "TOPS/W or pJ/op", "Use the same voltage, frequency and operation definition.", "High"),
    (11, "Area", "mm²", "Distinguish compute core, memory, analog peripherals and pad ring.", "Medium"),
    (12, "I/O and packaging", "Bare die/package/board", "Record whether the result includes QFP and PCB-level analog I/O.", "High"),
    (13, "PVT and variation", "Voltage/temperature/sample count", "Support frequency, function and error statistics.", "High"),
    (14, "Application metric", "%/task score", "Connect circuit error to a task-level result only when applicable.", "Medium"),
]

READING = [
    (1, PAPERS[0][3], PAPERS[0][1], "Closest full accelerator reference", "Architecture; closed loop; measured performance", "Main chip-story structure"),
    (2, PAPERS[10][3], PAPERS[10][1], "CIM taxonomy and fair boundaries", "Memoryless versus memory-based; analog/digital", "Positioning and comparison table"),
    (3, PAPERS[19][3], PAPERS[19][1], "Mixed precision and FP-to-INT", "Precision modes; conversion; error/energy", "Integer conversion rationale"),
    (4, PAPERS[2][3], PAPERS[2][1], "Digital CIM macro benchmark", "Macro metrics; frequency; TOPS/W", "Fair macro comparison"),
    (5, PAPERS[3][3], PAPERS[3][1], "Analogue tile design", "Signal range; accumulation; peripherals", "Circuit architecture and I/O"),
    (6, PAPERS[16][3], PAPERS[16][1], "Alternative low-bit hardware computing", "Precision; throughput; robustness", "Low-bit/approximate computation"),
    (7, PAPERS[8][3], PAPERS[8][1], "Primary neuromorphic hardware result", "Measured primitive and task performance", "System-level evidence"),
    (8, PAPERS[12][3], PAPERS[12][1], "Mixed-signal sensor-compute test style", "Signal amplitude; bandwidth; latency", "Analog I/O and PCB tests"),
    (9, PAPERS[23][3], PAPERS[23][1], "Device/circuit energy comparison", "Energy/event; variability; endurance", "Technology discussion"),
    (10, PAPERS[18][3], PAPERS[18][1], "Foundational resistive CIM review", "Nonidealities; ADC; scaling", "Related-work and limitations"),
]


def c(value, style=0):
    return f'<c s="{style}" t="inlineStr"><is><t xml:space="preserve">{escape(str(value), quote=False)}</t></is></c>'


def sheet_xml(name, subtitle, headers, rows, widths):
    out = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">', '<sheetViews><sheetView workbookViewId="0"><pane ySplit="4" topLeftCell="A5" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>', '<sheetFormatPr defaultRowHeight="18"/><cols>']
    for i, width in enumerate(widths, 1):
        out.append(f'<col min="{i}" max="{i}" width="{width}" customWidth="1"/>')
    out.append('</cols><sheetData>')
    out.append('<row r="1" ht="28" customHeight="1">' + c(name, 2) + '</row>')
    out.append('<row r="2" ht="36" customHeight="1">' + c(subtitle, 3) + '</row>')
    out.append('<row r="3"></row>')
    out.append('<row r="4" ht="32" customHeight="1">' + ''.join(c(h, 1) for h in headers) + '</row>')
    for r, row in enumerate(rows, 5):
        out.append(f'<row r="{r}" customHeight="1">' + ''.join(c(v, 4 if isinstance(v, str) and len(v) > 45 else 0) for v in row) + '</row>')
    out.append('</sheetData>')
    last_col = chr(64 + len(headers))
    out.append(f'<autoFilter ref="A4:{last_col}{4 + len(rows)}"/></worksheet>')
    return ''.join(out)


def csv_text():
    import csv
    import io
    out = io.StringIO(newline='')
    w = csv.writer(out)
    w.writerow(["ID", "Title", "Year", "DOI", "Nature URL", "Article type", "Theme", "Relevance to DCIM_930_2", "Metrics to extract", "Priority", "Journal", "Metadata note"])
    for p in PAPERS:
        w.writerow([p[0], p[1], p[2], p[3], "https://www.nature.com/articles/" + p[3].split('/', 1)[1], p[4], p[5], p[6], p[7], p[8], "Nature Electronics", "Title/DOI/year selected from Crossref metadata; verify article type before citation"])
    return out.getvalue()


def write():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    literature = [[p[0], p[1], p[2], p[3], "https://doi.org/" + p[3], "https://www.nature.com/articles/" + p[3].split('/', 1)[1], p[4], p[5], p[6], p[7], p[8], "Nature Electronics"] for p in PAPERS]
    fields = [[x[0], x[1], x[2], x[3], x[4]] for x in FIELDS]
    reading = [[x[0], x[1], x[2], x[3], x[4], x[5]] for x in READING]
    readme = [
        ["Scope", "28 Nature Electronics records related to chip-level in-memory computing, analogue/mixed-signal acceleration, low-bit arithmetic, neuromorphic hardware, edge AI and reliability."],
        ["Project mapping", "DCIM_930_2 is treated as a memoryless CMOS MAC-LUT block with FP-to-INT preprocessing, signed/unsigned modes, approximate and more-complete paths, and external/internal clock tests near 2 GHz."],
        ["Article types", "The workbook intentionally separates primary Articles from Reviews, Perspectives, News & Views, Research Highlights and Commentaries. Use primary Articles for quantitative benchmarking; use other types for context."],
        ["Fair comparison", "Normalize operation definition, bit precision, parallelism, voltage, frequency, memory inclusion, peripheral overhead, and whether the result is bare-die, packaged or PCB-tested."],
        ["Metadata", "Titles, DOI strings and years were selected from Crossref records on 2026-12-01. Nature article URLs are included for manual verification of final article type and publication details before manuscript submission."],
    ]
    sheets = [
        ("Literature", "Nature Electronics literature set for DCIM_930_2 | filter by topic, type, priority or year", ["ID", "Title", "Year", "DOI", "DOI link", "Nature article link", "Article type", "Theme", "Relevance to DCIM_930_2", "Metrics to extract", "Priority", "Journal"], literature, [6, 52, 9, 29, 42, 48, 18, 25, 50, 48, 10, 22]),
        ("Comparison_Fields", "Recommended fields for a fair hardware comparison", ["ID", "Field", "Unit/format", "How to map to DCIM_930_2", "Priority"], fields, [6, 24, 25, 72, 10]),
        ("Reading_Plan", "Suggested first-pass reading order", ["Order", "DOI", "Paper", "Why read first", "Record", "Use in DCIM_930_2"], reading, [8, 29, 52, 30, 46, 40]),
        ("README", "Workbook notes", ["Item", "Description"], readme, [24, 125]),
    ]
    content = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">', '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>', '<Default Extension="xml" ContentType="application/xml"/>', '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>', '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    for i in range(1, len(sheets) + 1):
        content.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
    content.append('</Types>')
    wb = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"><bookViews><workbookView activeTab="0"/></bookViews><sheets>']
    for i, (name, *_rest) in enumerate(sheets, 1):
        wb.append(f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>')
    wb.append('</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>')
    root_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/></Relationships>']
    wb_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i in range(1, len(sheets) + 1):
        wb_rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>')
    wb_rels.append(f'<Relationship Id="rId{len(sheets) + 1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/></Relationships>')
    styles = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="3"><font><sz val="10"/><name val="Calibri"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="10"/><name val="Calibri"/></font><font><b/><color rgb="FF1F4E78"/><sz val="16"/><name val="Calibri"/></font></fonts>
<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF5B9BD5"/><bgColor indexed="64"/></patternFill></fill></fills>
<borders count="2"><border/><border><left style="thin"><color rgb="FFD9E2F3"/></left><right style="thin"><color rgb="FFD9E2F3"/></right><top style="thin"><color rgb="FFD9E2F3"/></top><bottom style="thin"><color rgb="FFD9E2F3"/></bottom></border></borders>
<cellXfs count="5"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf><xf numFmtId="0" fontId="2" fillId="0" borderId="0" applyAlignment="1"><alignment vertical="center"/></xf><xf numFmtId="0" fontId="0" fillId="0" borderId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf><xf numFmtId="0" fontId="0" fillId="0" borderId="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs>
</styleSheet>'''
    with ZipFile(OUT_XLSX, 'w', ZIP_DEFLATED) as z:
        z.writestr('[Content_Types].xml', ''.join(content))
        z.writestr('_rels/.rels', ''.join(root_rels))
        z.writestr('xl/workbook.xml', ''.join(wb))
        z.writestr('xl/_rels/workbook.xml.rels', ''.join(wb_rels))
        z.writestr('xl/styles.xml', styles)
        for i, (_name, subtitle, headers, rows, widths) in enumerate(sheets, 1):
            z.writestr(f'xl/worksheets/sheet{i}.xml', sheet_xml(_name, subtitle, headers, rows, widths))
    with OUT_CSV.open('w', encoding='utf-8', newline='') as f:
        f.write(csv_text())
    print(f'Wrote {OUT_XLSX} ({OUT_XLSX.stat().st_size} bytes)')
    print(f'Wrote {OUT_CSV} ({OUT_CSV.stat().st_size} bytes)')


if __name__ == '__main__':
    write()
