#!/usr/bin/env python3
"""Generate a portable, formatted XLSX literature workbook using only the stdlib."""

from html import escape
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


OUT_DIR = Path(__file__).resolve().parents[1] / "doc" / "NC_DCIM_930_2_literature"
OUT_XLSX = OUT_DIR / "NC_related_DCIM_930_2_papers.xlsx"
OUT_CSV = OUT_DIR / "NC_related_DCIM_930_2_papers.csv"


PAPERS = [
    (1, "Fast and robust analog in-memory deep neural network training", 2024, "10.1038/s41467-024-51221-z", "模拟存算/鲁棒性", "最接近模拟计算误差、鲁棒性和训练/推理准确率的参考。", "误差分布；准确率；校准；PVT/器件差异", "A"),
    (2, "Accurate deep neural network inference using computational phase-change memory", 2020, "10.1038/s41467-020-16108-9", "存算一体推理", "参考低精度物理计算如何维持神经网络推理精度。", "输入/权重精度；推理误差；能效；吞吐率", "A"),
    (3, "Spectral convolutional neural network chip for in-sensor edge computing of incoherent natural light", 2025, "10.1038/s41467-024-55558-3", "芯片级边缘AI", "参考芯片架构、封装/测试、实测结果到应用演示的完整叙事。", "芯片照片；面积；频率；应用准确率；系统吞吐", "A"),
    (4, "Analog–digital hybrid computing with SnS2 memtransistor for low-powered sensor fusion", 2022, "10.1038/s41467-022-30564-5", "模拟-数字混合", "与FP-to-INT、模拟输入和整数后端计算的叙事方向相关。", "模拟/数字边界；电压；功耗；数据格式；融合任务", "A"),
    (5, "Tree-based machine learning performed in-memory with memristive analog CAM", 2021, "10.1038/s41467-021-25873-0", "非MAC存算", "参考如何把非传统计算单元包装成可验证的硬件加速器。", "计算原语；映射方法；延迟；误差；应用指标", "B"),
    (6, "A near-threshold memristive computing-in-memory engine for edge intelligence", 2025, "10.1038/s41467-025-61025-4", "低电压CIM", "参考低电压、近阈值工作、频率和能效的报告方式。", "供电电压；频率；功耗；能效；近阈值稳定性", "A"),
    (7, "Heterogeneous integration of 2D memristor arrays and silicon selectors for compute-in-memory hardware in convolutional neural networks", 2025, "10.1038/s41467-025-58039-3", "阵列与外围集成", "参考计算阵列、选择器、外围电路和系统级验证的组织。", "阵列规模；外围开销；良率；数据流；系统指标", "B"),
    (8, "Implementation of multilayer perceptron network with highly uniform passive memristive crossbar circuits", 2018, "10.1038/s41467-018-04482-4", "交叉阵列/神经网络", "参考权重映射、阵列误差和网络推理验证。", "权重精度；阵列一致性；网络准确率；读写方式", "B"),
    (9, "Recurrent models of orientation selectivity enable robust early-vision processing in mixed-signal neuromorphic hardware", 2025, "10.1038/s41467-024-55749-y", "混合信号神经形态", "参考模拟电路、数字控制、鲁棒性和任务指标的关联。", "混合信号接口；时序；鲁棒性；视觉任务结果", "B"),
    (10, "An ultra energy-efficient hardware platform for neuromorphic computing enabled by 2D-TMD tunnel-FETs", 2024, "10.1038/s41467-024-46397-3", "低能耗硬件", "参考工作电压、能耗和器件/电路优势的量化。", "电压；能量/操作；频率；器件与电路分摊", "B"),
    (11, "Full hardware implementation of neuromorphic visual system based on multimodal optoelectronic resistive memory arrays for versatile image processing", 2023, "10.1038/s41467-023-43944-2", "完整神经形态系统", "参考从计算单元扩展到完整应用系统的实验闭环。", "传感器接口；阵列；系统延迟；图像任务准确率", "B"),
    (12, "On-chip phonon-magnon reservoir for neuromorphic computing", 2023, "10.1038/s41467-023-43891-y", "片上物理计算", "参考非传统计算机制到芯片级任务的映射。", "物理状态；读出；训练方式；任务准确率；吞吐", "C"),
    (13, "Graphene memristive synapses for high precision neuromorphic computing", 2020, "10.1038/s41467-020-19203-z", "模拟权重/精度", "参考模拟权重误差、离散性和高精度计算的表达。", "权重分辨率；漂移；噪声；重复性；精度", "B"),
    (14, "An adaptive threshold neuron for recurrent spiking neural networks with nanodevice hardware implementation", 2021, "10.1038/s41467-021-24427-8", "硬件神经元/时序", "参考硬件状态、阈值和时序行为的定义与测试。", "阈值；脉冲时序；状态保持；能耗；稳定性", "C"),
    (15, "The backpropagation algorithm implemented on spiking neuromorphic hardware", 2024, "10.1038/s41467-024-53827-9", "算法硬件化", "参考把算法规则拆解为可测量硬件操作的方式。", "算法步骤；硬件开销；训练时间；精度；收敛", "C"),
    (16, "Highly-scaled and fully-integrated 3-dimensional ferroelectric transistor array for hardware implementation of neural networks", 2023, "10.1038/s41467-023-36270-0", "高密度集成", "参考集成度、阵列规模和硬件资源统计。", "阵列密度；集成层数；面积；功耗；网络规模", "B"),
    (17, "Signal and noise extraction from analog memory elements for neuromorphic computing", 2018, "10.1038/s41467-018-04485-1", "模拟信号与噪声", "对模拟IO芯片的信号幅度、噪声、重复性和读出误差尤其有参考价值。", "信号幅度；噪声；SNR；重复性；采样方法", "A"),
    (18, "A blueprint for precise and fault-tolerant analog neural networks", 2024, "10.1038/s41467-024-49324-8", "精度/容错/校准", "适合参考近似路径、失配、容错和校准方法。", "失配；容错；校准；误差预算；精度保持", "A"),
    (19, "The inherent adversarial robustness of analog in-memory computing", 2025, "10.1038/s41467-025-56595-2", "模拟计算鲁棒性", "参考硬件误差、近似性和输出稳定性的关联。", "误差模型；鲁棒性；输入扰动；输出偏差", "B"),
    (20, "Challenges hindering memristive neuromorphic hardware from going mainstream", 2018, "10.1038/s41467-018-07565-4", "综述/挑战", "用于引言和讨论，整理一致性、可靠性、外围电路和规模化挑战。", "技术瓶颈；可靠性；外围开销；可制造性", "B"),
]

FIELDS = [
    (1, "工艺节点", "nm", "与14 nm CMOS结果比较，注明是否为同一工艺平台。", "高"),
    (2, "计算类型", "MAC/LUT/卷积/神经元/其他", "明确DCIM_930_2的无存储器MAC-LUT计算原语。", "高"),
    (3, "是否带存储器", "是/否/外部", "突出本项目与存算一体阵列的结构差异。", "高"),
    (4, "输入/权重精度", "bit或FP格式", "对应FP-to-INT以及INT4/INT8等模式。", "高"),
    (5, "有符号计算", "支持/不支持", "对应SIGN=0无符号和SIGN=1补码权重模式。", "高"),
    (6, "近似误差", "%、LSB或绝对误差", "分别记录近似路径和较完整路径的误差。", "高"),
    (7, "工作频率", "Hz/GHz", "对应外部差分2 GHz与内部约2 GHz测试。", "高"),
    (8, "吞吐率", "op/s或TOPS", "注明每个操作的定义和并行度，避免不公平比较。", "高"),
    (9, "能效", "TOPS/W或pJ/op", "统一电压、频率和操作定义后再比较。", "高"),
    (10, "芯片面积", "mm²", "区分核心面积、宏面积和封装/测试面积。", "中"),
    (11, "封装与测试", "裸片/封装/板级", "记录是否完成QFP封装、PCB和完整IO测试。", "高"),
    (12, "PVT与失配", "电压/温度/样品数", "用于支撑频率、功能和误差的统计结论。", "高"),
    (13, "应用准确率", "%", "把电路误差映射到算法或任务级结果。", "中"),
]

READING = [
    (1, PAPERS[0][3], PAPERS[0][1], "模拟计算误差与鲁棒性", "误差、校准、准确率和测试条件", "近似路径与误差预算"),
    (2, PAPERS[1][3], PAPERS[1][1], "低精度物理计算推理", "精度、吞吐、能效和数据格式", "FP-to-INT/整数计算定位"),
    (3, PAPERS[2][3], PAPERS[2][1], "芯片级边缘AI叙事", "芯片、封装、实测和应用结果", "完整论文主线"),
    (4, PAPERS[3][3], PAPERS[3][1], "模拟-数字混合计算", "接口、电压、功耗和融合任务", "模拟IO与数字解释"),
    (5, PAPERS[5][3], PAPERS[5][1], "低电压CIM指标", "电压、频率、功耗、能效", "频率/功耗测试章节"),
    (6, PAPERS[8][3], PAPERS[8][1], "混合信号硬件鲁棒性", "时序、模拟电路和任务结果", "板级测试与鲁棒性"),
    (7, PAPERS[16][3], PAPERS[16][1], "模拟IO信号与噪声", "SNR、重复性和采样方法", "QFP/PCB信号完整性"),
    (8, PAPERS[17][3], PAPERS[17][1], "精度、容错和校准", "失配、误差预算和校准", "近似路径与PVT讨论"),
]


def cell(value, style=0):
    text = escape(str(value), quote=False)
    return f'<c s="{style}" t="inlineStr"><is><t xml:space="preserve">{text}</t></is></c>'


def sheet_xml(title, subtitle, headers, rows, widths):
    lines = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">',
        '<sheetViews><sheetView workbookViewId="0"><pane ySplit="4" topLeftCell="A5" activePane="bottomLeft" state="frozen"/></sheetView></sheetViews>',
        '<sheetFormatPr defaultRowHeight="18"/>',
        '<cols>',
    ]
    for idx, width in enumerate(widths, 1):
        lines.append(f'<col min="{idx}" max="{idx}" width="{width}" customWidth="1"/>')
    lines.append('</cols><sheetData>')
    lines.append('<row r="1" ht="28" customHeight="1">' + cell(title, 2) + '</row>')
    lines.append('<row r="2" ht="36" customHeight="1">' + cell(subtitle, 3) + '</row>')
    lines.append('<row r="3"></row>')
    lines.append('<row r="4" ht="32" customHeight="1">' + ''.join(cell(h, 1) for h in headers) + '</row>')
    for rno, row in enumerate(rows, 5):
        lines.append(f'<row r="{rno}" customHeight="1">' + ''.join(cell(v, 4 if isinstance(v, str) and len(v) > 45 else 0) for v in row) + '</row>')
    lines.append('</sheetData>')
    end = 4 + len(rows)
    lines.append(f'<autoFilter ref="A4:{chr(64 + len(headers))}{end}"/>')
    lines.append('</worksheet>')
    return ''.join(lines)


def csv_text():
    import csv
    import io
    out = io.StringIO(newline='')
    w = csv.writer(out)
    w.writerow(["ID", "Title", "Year", "DOI", "DOI Link", "Topic", "Relevance to DCIM_930_2", "Suggested fields", "Priority", "Venue", "Metadata note"])
    for p in PAPERS:
        w.writerow([p[0], p[1], p[2], p[3], "https://doi.org/" + p[3], p[4], p[5], p[6], p[7], "Nature Communications", "Title/DOI/year checked against Crossref metadata on 2026-11-30"])
    return out.getvalue()


def write_workbook():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    literature_rows = [[p[0], p[1], p[2], p[3], "https://doi.org/" + p[3], p[4], p[5], p[6], p[7], "Nature Communications", "Crossref metadata checked 2026-11-30"] for p in PAPERS]
    field_rows = [[f[0], f[1], f[2], f[3], f[4]] for f in FIELDS]
    reading_rows = [[r[0], r[1], r[2], r[3], r[4], r[5]] for r in READING]
    readme_rows = [
        ["Scope", "20 Nature Communications papers related to analog/mixed-signal compute, CIM, neuromorphic hardware, MAC-like operations, error and robustness."],
        ["Project", "DCIM_930_2: memoryless CMOS MAC-LUT circuit; FP-to-INT preprocessing; signed/unsigned modes; approximate and more-complete paths; external/internal ~2 GHz tests."],
        ["How to use", "Use Literature for filtering papers, Comparison_Fields for collecting comparable metrics, and Reading_Plan for the first eight papers to read."],
        ["Comparability caution", "Many papers use memristors, phase-change memory, ferroelectric devices or sensors. Compare only after aligning operation definition, precision, voltage, frequency, parallelism and whether memory is included."],
        ["Metadata", "Titles, DOI and year were checked against Crossref metadata on 2026-11-30. The DOI link is the stable landing-page link; verify final article details before manuscript submission."],
    ]
    sheets = [
        ("Literature", "NC literature set for DCIM_930_2 | filter by topic, priority or year", ["ID", "Title", "Year", "DOI", "DOI link", "Topic", "Relevance to DCIM_930_2", "Suggested fields to extract", "Priority", "Venue", "Metadata note"], literature_rows, [6, 52, 9, 29, 42, 22, 48, 44, 10, 22, 42]),
        ("Comparison_Fields", "Recommended fields for a fair comparison table", ["ID", "Field", "Unit/format", "How to map to DCIM_930_2", "Priority"], field_rows, [6, 22, 24, 70, 10]),
        ("Reading_Plan", "Suggested first-pass reading order", ["Order", "DOI", "Paper", "Why read first", "Record", "Use in DCIM_930_2"], reading_rows, [8, 29, 50, 28, 42, 36]),
        ("README", "Workbook notes", ["Item", "Description"], readme_rows, [24, 120]),
    ]
    content_types = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">', '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>', '<Default Extension="xml" ContentType="application/xml"/>', '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>', '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>']
    for i in range(1, len(sheets) + 1):
        content_types.append(f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>')
    content_types.append('</Types>')
    workbook = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">', '<bookViews><workbookView activeTab="0"/></bookViews><sheets>']
    for i, (name, *_rest) in enumerate(sheets, 1):
        workbook.append(f'<sheet name="{name}" sheetId="{i}" r:id="rId{i}"/>')
    workbook += ['</sheets><calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>']
    rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">', '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>', '</Relationships>']
    workbook_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    for i in range(1, len(sheets) + 1):
        workbook_rels.append(f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>')
    workbook_rels.append(f'<Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>')
    workbook_rels.append('</Relationships>')
    styles = '''<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
<fonts count="3"><font><sz val="10"/><name val="Calibri"/></font><font><b/><color rgb="FFFFFFFF"/><sz val="10"/><name val="Calibri"/></font><font><b/><color rgb="FF1F4E78"/><sz val="16"/><name val="Calibri"/></font></fonts>
<fills count="3"><fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill><fill><patternFill patternType="solid"><fgColor rgb="FF5B9BD5"/><bgColor indexed="64"/></patternFill></fill></fills>
<borders count="2"><border/><border><left style="thin"><color rgb="FFD9E2F3"/></left><right style="thin"><color rgb="FFD9E2F3"/></right><top style="thin"><color rgb="FFD9E2F3"/></top><bottom style="thin"><color rgb="FFD9E2F3"/></bottom></border></borders>
<cellXfs count="5"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/><xf numFmtId="0" fontId="1" fillId="2" borderId="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf><xf numFmtId="0" fontId="2" fillId="0" borderId="0" applyAlignment="1"><alignment vertical="center"/></xf><xf numFmtId="0" fontId="0" fillId="0" borderId="0" applyAlignment="1"><alignment vertical="center" wrapText="1"/></xf><xf numFmtId="0" fontId="0" fillId="0" borderId="1" applyAlignment="1"><alignment vertical="top" wrapText="1"/></xf></cellXfs>
</styleSheet>'''
    with ZipFile(OUT_XLSX, "w", ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", ''.join(content_types))
        z.writestr("_rels/.rels", ''.join(rels))
        z.writestr("xl/workbook.xml", ''.join(workbook))
        z.writestr("xl/_rels/workbook.xml.rels", ''.join(workbook_rels))
        z.writestr("xl/styles.xml", styles)
        for i, (_name, subtitle, headers, rows, widths) in enumerate(sheets, 1):
            z.writestr(f"xl/worksheets/sheet{i}.xml", sheet_xml(_name, subtitle, headers, rows, widths))
    with OUT_CSV.open("w", encoding="utf-8", newline="") as fh:
        fh.write(csv_text())
    print(f"Wrote {OUT_XLSX} ({OUT_XLSX.stat().st_size} bytes)")
    print(f"Wrote {OUT_CSV} ({OUT_CSV.stat().st_size} bytes)")


if __name__ == "__main__":
    write_workbook()
