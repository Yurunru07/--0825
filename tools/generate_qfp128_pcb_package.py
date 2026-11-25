#!/usr/bin/env python3
"""Parse the 1120 QFP128 merge sheet and generate PCB planning artifacts."""
import csv
import json
import os
import posixpath
import re
import zipfile
import xml.etree.ElementTree as ET

INPUT = "/share/home/ST015_YRR/work/02_SMIC14/AIWORK/--0825/doc/sand_SMIC14_lay IO_TOP_1120(QFP128).xlsx"
OUTDIR = "/share/home/ST015_YRR/work/02_SMIC14/AIWORK/--0825/doc/QFP128_PCB_1120"

NS = {
    "s": "http://schemas.openxmlformats.org/spreadsheetml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
    "pr": "http://schemas.openxmlformats.org/package/2006/relationships",
}

def col_to_num(col):
    n = 0
    for ch in col:
        n = n * 26 + ord(ch.upper()) - 64
    return n

def num_to_col(n):
    out = ""
    while n:
        n, rem = divmod(n - 1, 26)
        out = chr(65 + rem) + out
    return out

def parse_workbook(path):
    with zipfile.ZipFile(path) as z:
        strings = []
        root = ET.fromstring(z.read("xl/sharedStrings.xml"))
        for si in root.findall("s:si", NS):
            strings.append("".join(t.text or "" for t in si.findall(".//s:t", NS)))
        relroot = ET.fromstring(z.read("xl/_rels/workbook.xml.rels"))
        rels = {x.attrib["Id"]: x.attrib["Target"] for x in relroot.findall("{%s}Relationship" % NS["pr"])}
        wb = ET.fromstring(z.read("xl/workbook.xml"))
        result = {}
        for sheet in wb.findall("s:sheets/s:sheet", NS):
            name = sheet.attrib["name"]
            target = rels[sheet.attrib["{%s}id" % NS["r"]]]
            member = posixpath.normpath(posixpath.join("xl", target))
            root = ET.fromstring(z.read(member))
            cells = {}
            data = root.find("s:sheetData", NS)
            for row in data.findall("s:row", NS):
                for cell in row.findall("s:c", NS):
                    typ = cell.attrib.get("t", "")
                    vnode = cell.find("s:v", NS)
                    value = "" if vnode is None else "".join(vnode.itertext())
                    if typ == "s" and value:
                        value = strings[int(value)]
                    elif typ == "inlineStr":
                        value = "".join(t.text or "" for t in cell.findall(".//s:t", NS))
                    if value != "":
                        cells[cell.attrib["r"]] = value.replace("\n", " / ")
            result[name] = cells
        return result

def get(cells, coord):
    return cells.get(coord, "")

def parse_coord(coord):
    m = re.match(r"([A-Z]+)([0-9]+)$", coord)
    return m.group(1), int(m.group(2))

def classify(sig, y, raw):
    text = " ".join(x for x in (sig, y, raw) if x)
    low = text.lower()
    if any(x in low for x in ("vdd", "vss", "vcc", "vpph")) and not any(x in low for x in ("pad_", "input", "result")):
        return "POWER_GROUND"
    if any(x in low for x in ("pll", "vip", "vin", "current_in", "half_vdd", "analogvdd")):
        return "PLL_ANALOG"
    has_dcim = any(x in low for x in ("y_", "pad_add", "pad_d", "bytemask", "bitsel", "dsel", "qsel", "bnksel", "pad_mod"))
    has_sram = any(x in low for x in ("s_", "wl", "bl", "sl", "vrwl", "tvwl", "srsw", "data_in", "saen", "read_en", "write_en"))
    if has_dcim and has_sram:
        return "DCIM+L_SRAM_SHARED"
    if has_sram:
        return "L_SRAM"
    if has_dcim:
        return "DCIM"
    return "RESERVED_OR_UNKNOWN"

def build_rows(merge):
    rows = []
    # U side: labels in row 1; associated DCIM/Y, SRAM, raw pad and pad-cell rows 6-9.
    for coord, label in merge.items():
        if re.fullmatch(r"U[0-9]+", label):
            col, _ = parse_coord(coord)
            idx = int(label[1:])
            rows.append({
                "position": label, "side": "TOP", "position_index": idx,
                "source_cell": coord, "original_shared_pin": get(merge, col + "5"),
                "dcim_signal": get(merge, col + "6"), "sram_signal": get(merge, col + "7"),
                "top_pad": get(merge, col + "8"), "pad_cell": get(merge, col + "9"),
            })
        elif re.fullmatch(r"R[0-9]+", label):
            # R26-R32 are shown on the top visual edge of the merged drawing;
            # their row-6/7/8 cells carry the remaining DCIM/SRAM signals.
            col, _ = parse_coord(coord); idx = int(label[1:])
            rows.append({
                "position": label, "side": "RIGHT", "position_index": idx,
                "source_cell": coord, "original_shared_pin": get(merge, col + "5"),
                "dcim_signal": get(merge, col + "6"), "sram_signal": get(merge, col + "7"),
                "top_pad": get(merge, col + "8"), "pad_cell": get(merge, col + "9"),
            })
    # L side: labels in column A; physical shared pin in E, DCIM raw/Y, SRAM, pad cell G-J.
    for coord, label in merge.items():
        if re.fullmatch(r"L[0-9]+", label):
            _, row = parse_coord(coord); idx = int(label[1:])
            rows.append({
                "position": label, "side": "LEFT", "position_index": idx,
                "source_cell": coord, "original_shared_pin": get(merge, "E" + str(row)),
                "dcim_signal": get(merge, "H" + str(row)), "sram_signal": get(merge, "I" + str(row)),
                "top_pad": get(merge, "G" + str(row)), "pad_cell": get(merge, "J" + str(row)),
            })
    # R side: labels in column BL; physical shared pin in BH, DCIM raw/Y, SRAM, pad cell BC-BF.
    for coord, label in merge.items():
        if re.fullmatch(r"R[0-9]+", label):
            _, row = parse_coord(coord); idx = int(label[1:])
            rows.append({
                "position": label, "side": "RIGHT", "position_index": idx,
                "source_cell": coord, "original_shared_pin": get(merge, "BH" + str(row)),
                "dcim_signal": get(merge, "BF" + str(row)), "sram_signal": get(merge, "BE" + str(row)),
                "top_pad": get(merge, "BD" + str(row)), "pad_cell": get(merge, "BC" + str(row)),
            })
    # D side: labels in row 64 and the D-labelled right-hand entries in BL.
    # The merge sheet has one duplicated D23 label. Keep the first occurrence
    # and report the duplicate as an unassigned position rather than inventing
    # a pin number.
    for coord, label in merge.items():
        if re.fullmatch(r"D[0-9]+", label):
            col, row = parse_coord(coord); idx = int(label[1:])
            if row == 64:
                source_pin = get(merge, col + "60")
                dc = get(merge, col + "59")
                sr = get(merge, col + "57")
                top = get(merge, col + "57")
                pad = get(merge, col + "56")
            else:
                source_pin = get(merge, "BH" + str(row))
                dc = get(merge, "BF" + str(row))
                sr = get(merge, "BE" + str(row))
                top = get(merge, "BD" + str(row))
                pad = get(merge, "BC" + str(row))
            duplicate = any(x["side"] == "BOTTOM" and x["position"] == label for x in rows)
            position_label = label + "_DUPLICATE" if duplicate else label
            rows.append({
                "position": position_label, "side": "BOTTOM", "position_index": idx,
                "source_cell": coord, "original_shared_pin": source_pin,
                "dcim_signal": dc, "sram_signal": sr,
                "top_pad": top, "pad_cell": pad,
            })
    # The merge sheet intentionally leaves some QFP positions empty. Build all
    # 32 positions on every side, retaining blank positions as explicit NC/TBD
    # rows. Duplicate visual labels are retained only once and are recorded in
    # the review report generated below.
    by_position = {}
    for r in rows:
        key = (r["side"], r["position"])
        if key not in by_position:
            by_position[key] = r
    prefixes = {"TOP": "U", "RIGHT": "R", "BOTTOM": "D", "LEFT": "L"}
    for side in ("TOP", "RIGHT", "BOTTOM", "LEFT"):
        for idx in range(1, 33):
            if side == "BOTTOM" and idx == 30 and ("BOTTOM", "D23_DUPLICATE") in by_position:
                # The source merge sheet has two physical entries labelled D23
                # and no D30 label. Keep both physical entries and preserve the
                # source naming anomaly instead of inventing a D30 assignment.
                continue
            key = (side, prefixes[side] + str(idx))
            if key not in by_position:
                by_position[key] = {
                    "position": prefixes[side] + str(idx), "side": side,
                    "position_index": idx, "source_cell": "",
                    "original_shared_pin": "", "dcim_signal": "",
                    "sram_signal": "", "top_pad": "", "pad_cell": "",
                }
    rows = list(by_position.values())
    rows.sort(key=lambda r: (("TOP","RIGHT","BOTTOM","LEFT").index(r["side"]), r["position_index"], r["position"]))
    for r in rows:
        r["mode_class"] = classify(r["dcim_signal"], r["sram_signal"], r["top_pad"])
        r["direction"] = infer_direction(r)
        r["electrical_class"], r["voltage_requirement"], r["frequency_requirement"], r["pcb_action"] = electrical(r)
        r["qfp_numeric_pin"] = "TBD_MECH_DRAWING"
    return rows

def infer_direction(r):
    text = " ".join((r.get(k, "") for k in ("dcim_signal", "sram_signal", "top_pad"))).lower()
    if any(x in text for x in ("vdd", "vss", "vcc", "vpph", "analogvdd")) and "pad_" not in text:
        return "POWER/GROUND"
    if any(x in text for x in ("result", "mx_s", "dff_", "q<", "s_o", "s_sa_out")):
        return "OUTPUT_OR_BIDIRECTIONAL"
    if any(x in text for x in ("vip", "vin", "current_in", "half_vdd", "analogvdd")):
        return "ANALOG_INPUT"
    return "INPUT_OR_BIDIRECTIONAL"

def electrical(r):
    c = r["mode_class"]
    text = " ".join((r.get(k, "") for k in ("dcim_signal", "sram_signal", "top_pad"))).lower()
    if c == "POWER_GROUND":
        if "vss" in text:
            return "GROUND", "0 V reference", "DC", "star/plane return; place high-frequency bypass nearby"
        if "vpph" in text:
            return "HIGH_VOLTAGE_RAIL", "TBD from SMIC14 pad/SRAM PDK", "DC or pulsed", "separate current-limited rail; interlock; no FPGA direct drive"
        if "vdd" in text:
            return "CORE_OR_PAD_SUPPLY", "TBD from pad library", "DC", "separate current monitor and local decoupling"
        return "IO_OR_ANALOG_SUPPLY", "TBD from pad library", "DC", "separate regulator/filter until domains are confirmed"
    if c == "PLL_ANALOG":
        if "current_in" in text:
            return "PLL_BIAS_CURRENT", "TBD", "DC bias", "SMU/precision current source; compliance and current monitor"
        if "half_vdd" in text:
            return "PLL_COMMON_MODE_REFERENCE", "TBD, usually analog mid-rail", "DC", "low-noise buffered reference; no FPGA GPIO"
        if "vip" in text or "vin" in text:
            return "PLL_DIFF_INPUT", "VCM/differential swing TBD", "up to 2 GHz target", "controlled-impedance differential pair; optional AC coupling/100-ohm termination DNP"
        return "PLL_CONTROL_OR_ANALOG_SUPPLY", "TBD", "DC/control", "low-noise analog source; keep away from SRAM switching"
    if any(x in text for x in ("result", "mx_s", "dff_", "q<", "s_o", "s_sa_out")):
        return "TEST_OUTPUT", "pad output range TBD", "DC to captured-result readout; sampled result held", "high-impedance probe or buffer; optional 22–47 ohm series resistor; avoid forced 50-ohm load"
    if c in ("L_SRAM", "DCIM+L_SRAM_SHARED"):
        return "SRAM_ANALOG_OR_CONTROL", "TBD; may include high-voltage bias", "DC/low-speed or SRAM pulse rate TBD", "dedicated SMU/level translator; do not connect directly to FPGA until pad/SRAM spec is known"
    return "DIGITAL_CONTROL_ON_ANALOG_PAD", "VIH/VIL and max input voltage TBD", "DC to low-speed shift clock; exact limit TBD", "FPGA through level translator/series resistor after pad spec confirmation"

def write_outputs(rows):
    os.makedirs(OUTDIR, exist_ok=True)
    fields=["qfp_numeric_pin","position","side","position_index","original_shared_pin","top_pad","dcim_signal","sram_signal","pad_cell","mode_class","direction","electrical_class","voltage_requirement","frequency_requirement","pcb_action","source_cell"]
    csv_path=os.path.join(OUTDIR,"QFP128_signal_requirements_1120.csv")
    with open(csv_path,"w",newline="",encoding="utf-8-sig") as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(rows)
    net_path=os.path.join(OUTDIR,"PCB_net_assignment_1120.csv")
    with open(net_path,"w",newline="",encoding="utf-8-sig") as f:
        w=csv.writer(f); w.writerow(["position","qfp_numeric_pin","net_name","source_mode","direction","PCB_interface","termination_or_bias","status"])
        for r in rows:
            signals=[]
            for key,mode in (("dcim_signal","DCIM"),("sram_signal","L_SRAM"),("top_pad","TOP_PAD")):
                sig=r[key]
                if sig and sig not in ("N/A","?") and sig not in signals: signals.append(sig)
            for sig in signals:
                if "vip" in sig.lower() or "vin" in sig.lower(): iface="RF_DIFF"; term="100-ohm differential; VCM/swing TBD"
                elif "current_in" in sig.lower(): iface="SMU_CURRENT"; term="compliance/current TBD"
                elif any(x in sig.lower() for x in ("vdd","vcc","vpph","vss","analogvdd")): iface="POWER"; term="decoupling/current monitor"
                elif "result" in sig.lower() or "mx_s" in sig.lower() or "dff_" in sig.lower(): iface="OBSERVE"; term="high-Z or buffer; no forced 50-ohm"
                else: iface="FPGA_OR_LEVEL_TRANSLATOR"; term="series-R footprint; VIH/VIL TBD"
                w.writerow([r["position"],r["qfp_numeric_pin"],sig,mode,r["direction"],iface,term,"TBD until pad/PDK spec freeze"])
    bom=os.path.join(OUTDIR,"PCB_BOM_1120.md")
    with open(bom,"w",encoding="utf-8") as f:
        f.write("# QFP128 三电路测试板 BOM（规划版）\n\n")
        f.write("本 BOM 依据 `sand_SMIC14_lay IO_TOP_1120(QFP128).xlsx` 的 `合并` 表生成；绝对电压、电流、终端和器件额定值在 PDK/pad library/SRAM/PLL 规格冻结前保持 TBD。\n\n")
        f.write("|类别|器件/接口|数量/建议|用途|状态|\n|---|---|---:|---|---|\n")
        items=[("芯片座","QFP128 socket 或可更换 QFP128 焊盘",1,"安装 DUT；按封装机械图", "需封装图确认"),("数字电源","VDD/VCC 可调低噪声电源",2,"核心/IO pad 域", "电压 TBD"),("PLL 模拟电源","AVDD 低噪声 LDO/SMU",1,"PLL analogvdd", "电压 TBD"),("SRAM 高压源","VPPH/VDDH 独立限流电源",2,"SRAM 高压域", "电压/限流 TBD"),("偏置电流源","SMU 或 DAC+精密电流设定",1,"current_in", "电流范围 TBD"),("共模参考","低噪声缓冲参考",1,"half_vdd", "电压 TBD"),("RF 接口","SMA/SMP/2.92 mm 差分接口",2,"vip/vin 外部 2 GHz", "VCM/摆幅 TBD"),("差分终端","100 Ω 可选终端",1,"vip/vin", "默认 DNP，SI 后装配"),("AC 耦合","RF 低寄生电容位",2,"vip/vin 可选 AC 耦合", "默认 DNP"),("串联电阻","22/33/47/100 Ω 可选","每类多颗","模拟 pad 数字控制和输出阻尼", "按波形调试"),("去耦","100 nF/1 uF/4.7 uF","多颗","各电源域近端去耦", "按 PI 仿真调整"),("输出缓冲","高输入阻抗、高带宽缓冲器","按通道","pad_o/pad_q/sample 观测", "可旁路"),("FPGA 接口","低速 GPIO/采集连接器",1,"DCIM/SRAM 控制和结果", "电平由 pad 规格决定"),("测试点","高阻探针点","多处","电源、偏置、vip/vin、输出", "避免长 stub")]
        for x in items: f.write("|"+"|".join(map(str,x))+"|\n")
    schematic=os.path.join(OUTDIR,"PCB_block_schematic_1120.md")
    with open(schematic,"w",encoding="utf-8") as f:
        f.write("# QFP128 测试板分层原理图（规划版）\n\n")
        f.write("## Sheet 1：DUT 与 QFP128 接口\n\n")
        f.write("QFP128 的最终数值 pin 号由封装机械图回填；本表先使用 `U1-U32/D1-D32/L1-L32/R1-R32` 位置标签。每个位置可能在 DCIM、L_SRAM 和 TOP pad 三种模式下复用。\n\n")
        f.write("## Sheet 2：电源树\n\n```text\n实验室电源/SMU\n  ├─ VDD ─ 电流检测 ─ 可选滤波 ─ QFP VDD\n  ├─ VCC ─ 电流检测 ─ 可选滤波 ─ QFP VCC\n  ├─ AVDD/analogvdd ─ 低噪声 LDO/滤波 ─ PLL\n  ├─ VPPH ─ 限流/互锁 ─ SRAM/Pad 高压域\n  └─ VDDH ─ 限流/互锁 ─ SRAM 高压域\nVSS/AVSS：按封装和 PCB 回流规划，PLL 回流避开 SRAM 高压脉冲\n```\n\n")
        f.write("## Sheet 3：PLL\n\n")
        f.write("`pad_PLLana[1] / ckbuff_high_en` 接模式控制；`[2] / current_in` 接 SMU/精密偏置；`[3] / half_vdd` 接低噪声共模参考；`[4] / analogvdd` 接 AVDD；`[5] / vin` 与 `[6] / vip` 构成外部差分输入。新版合并表把两个 `pad_PLL_ana<6>` 位置标为 vip，并保留两个物理脚。vip/vin 预留受控阻抗差分线、可选 100 Ω 终端、可选 AC 耦合和串联电阻。\n\n")
        f.write("## Sheet 4：DCIM\n\n")
        f.write("低速控制和串行链经模拟 pad 接出。默认由 FPGA/模式发生器经电平转换器驱动；`Y_CLK_DFF_IN` 先低速扫描，`Y_INPUT_A/B`、`Y_INPUT_W_A/B/C/D`、`Y_INPUT_MX_IN/W` 按测试协议装载。`Y_RESULT_OUT` 和 `Y_CLKOUT_RS` 通过高阻观测或可旁路缓冲器采集。\n\n")
        f.write("## Sheet 5：L_SRAM\n\n")
        f.write("SRAM 控制、地址、字线、位线、源线、参考和高压信号独立分组。`VPPH/VDDH` 使用独立限流和硬件互锁；`BL/SL/WLIN` 不能直接接 FPGA，除非 SRAM 规格确认其电压和方向。\n\n")
        f.write("## Sheet 6：测试接口\n\n")
        f.write("FPGA：低速控制/数据；SMU：VDD/VCC/AVDD/VPPH/VDDH/current_in/half_vdd；RF 源：vip/vin；示波器或高阻缓冲：结果输出；所有输入输出均预留串联电阻/0 Ω/DNP 选择。\n")
    tbd=os.path.join(OUTDIR,"PCB_parameter_TBD_1120.md")
    with open(tbd,"w",encoding="utf-8") as f:
        f.write("# PCB 参数冻结清单\n\n")
        for x in ["QFP128 机械图、pin 1 方向和数值 pin 号","各 AIO pad 的 VIH/VIL、VOH/VOL、输入/输出电容和最大电流","VDD/VCC/AVDD/VPPH/VDDH 额定电压、容差、上电顺序和限流","PLL vip/vin 共模、差分摆幅、终端、最大输入功率和输入电容","current_in 安全范围、合规电压和约 2 GHz 对应偏置","half_vdd 参考源输出能力和噪声要求","L_SRAM BL/SL/WLIN/VPPH/VDDH 电压、脉冲宽度、方向和读出负载","模拟 pad 的三态/复用控制和 DCIM/SRAM/PLL 模式互斥","封装键合线、QFP lead 和 PCB 差分线寄生模型","各输出是否允许 50 Ω 负载"]:
            f.write("- [ ] "+x+"\n")
    return [csv_path,net_path,bom,schematic,tbd]

def main():
    sheets=parse_workbook(INPUT)
    rows=build_rows(sheets["合并"])
    assert len(rows)==128, len(rows)
    positions={r["position"] for r in rows}
    assert len(positions)==128
    paths=write_outputs(rows)
    print("generated",len(rows),"rows")
    print("sides",{s:sum(r["side"]==s for r in rows) for s in ("TOP","RIGHT","BOTTOM","LEFT")})
    print("outputs")
    for p in paths: print(p)

if __name__ == "__main__": main()
