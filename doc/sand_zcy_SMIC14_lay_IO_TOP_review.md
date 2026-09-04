# `sand_zcy_SMIC14_lay_IO_TOP.xlsx` 核对报告

## 结论

**从当前正式 `TOP_CHIP/schematic` 的 OA 层次连接来看，工程师表的“信号名—共用 IO 资源”关系是正确的；它可以作为 172-pin 共用 IO 资源总表使用。** 文件实际列出 pin 1–172，这是多个芯片共用的完整 IO 环；本次 QFP128 只需从中选出 128 个封装引脚，未使用的 IO 可以不键合/不引出。

我对原表 172 个编号和 TOP_CHIP 正式 OA 导出做了自动比对：除电源/地脚外，所有 `pad_*` 信号均能在 TOP_CHIP 顶层端口中找到；位宽和 bit 索引一致。TOP_CHIP 顶层实际实例数也是 128 个，其中包含 96/97 对应的两个 `pad_PLLana<6>` pad。

## 核对结果与需要确认的事项

1. **总表与封装数的区别**：表中编号连续覆盖 1–172，共 172 个共用 IO 资源；这不构成错误，但本次 QFP128 需要从中选出 128 个实际引脚，通常每边 32 个，最终编号以封装供应商机械图为准。
2. **PLL analog6 双脚关系已得到顶层确认**：原表 pin 96、97 都标成 `pad_PLL_ana<6>`；TOP_CHIP 中对应 `pad_PLLana<6>` 被 `I142<1:2>` 两个 `AIO_VDD_H` pad 实例共同驱动，并且两个 `PADR` 都连接到同一个 `P_ana<6>`。这与“为提供更大电流而保留两个并联脚”的解释一致。表格中建议统一写成 `pad_PLLana<6>`，并在封装/PCB 图上标 `PLL_ANA6_A/B`。
3. **SRAM 专用电源/高压域较多**：`VPPH`、`VDDH`、`VCPST`、`VBL/TBL/VWL/TSL` 等不能直接按普通数字 IO 连接，额定值、上电顺序、限流、ESD 和 PCB 间距必须由 PDK/pad owner 冻结。
4. **三电路共用仍需验证 mux/三态**：原表信号关系本身正确，但它没有定义 L_SRAM/DCIM_930_2/PLL 的模式复用协议；若同一物理 pad 被多个电路复用，必须在 TOP_CHIP 确认选择逻辑和三态隔离。
5. **方向以 TOP_CHIP 为准**：原表是布局/资源表，不是完整方向真值表。当前 TOP_CHIP 中 `pad_dsel/pad_qsel/pad_bitsel` 为输入，`pad_q` 为输出，`pad_o` 为顶层 inputOutput；测试文档中的功能方向应按具体模式另行标注。


## 与 TOP_CHIP 原理图的核对证据

|核对项|结果|
|---|---|
|工程师表 pin 编号|连续 1–172，无缺号、无重复编号|
|TOP_CHIP 顶层端口|包含 SRAM 相关总线、DCIM 控制/串行/输出总线及 `pad_PLLana<1:6>`|
|信号名覆盖|172-pin 表中所有非电源 `pad_*` 信号均可映射到 TOP_CHIP 顶层端口；`<n>` 与 `<n:0>` 仅为表格标法差异|
|PLL analog6|`pad_PLLana<6>` 有 2 个 pad 实例，两个 `PADR` 均接 `P_ana<6>`；确认是并联资源|
|SRAM 重复电源/偏置脚|`pad_avcc`、`pad_vbl`、`pad_tbl`、`pad_vwl`、`pad_tsl`、`pad_vsl`、`pad_vcpst`、`pad_VDDH` 在 TOP_CHIP 中均有两个对应 pad 实例，符合冗余/大电流或分布式供电用途|
|物理编号方向|仅凭 schematic/OA connectivity 无法确认版图的 pin 1 方向、顺/逆时针编号；必须再与 `z_INV_sand_zcy_SMIC14_lay` 最终 layout 和 QFP 封装机械图核对|

## 本次新表的使用边界

- `sand_zcy_SMIC14_QFP128_TEST_IO_MAP.xlsx/csv` 是**测试规划版**，不是已签核的封装网表。
- 物理编号采用 1–128、每边 32 pin 的 QFP128 规划；pin 1 方向、逆/顺时针编号必须与封装厂机械图确认。
- 16 个电源/地脚是起始分配，不代表最终 IR-drop/封装电源完整性已经通过。
- DCIM 和 L_SRAM 信号在功能测试模式下复用；若 TOP_CHIP 没有相应的 pad mux/三态隔离，必须修改顶层后重新 LVS/DRC。
- PLL 的 `PLL_FREQ_MON`、`PLL_LOCK/OSC_STATUS`、独立 `PLL_EXT_CLK_P/N` 标成 TBD，是为测试预留的建议脚，当前 OA 中没有证据证明这些端口已经存在。
- 所有电压、电流、VPPH、差分共模/摆幅、current_in 安全范围均保持 TBD，禁止直接照抄历史仿真值上板。

## 生成文件字段

|字段|含义|
|---|---|
|QFP128_pin / side|封装编号及四边位置|
|TOP_CHIP_pad|建议在 TOP_CHIP/pad ring 使用的顶层别名|
|L_SRAM_signal|L_SRAM 测试模式下对应的内部/顶层网|
|DCIM_930_2_signal|DCIM_930_2/TOP_TAPEOUT 对应网|
|PLL_signal|PLL/DCIM PLL 模式对应网；TBD 表示需补端口|
|direction|测试端方向；复用信号注明 bidirectional/TBD|
|test_mode|L_SRAM、DCIM、PLL 或公共模式|
|engineer_IO_TOP_pin(s)|工程师 172-pin 共用表中同名信号的候选脚号；空白表示原表无同名信号或为新建议脚|
