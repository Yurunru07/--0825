# `sand_zcy_SMIC14_lay_IO_TOP.xlsx` 核对报告

## 结论

**原表作为共用 IO 资源总表没有引脚连续性问题，但不能直接当作本次 QFP128 最终封装表。** 文件实际列出 pin 1–172，这是多个芯片共用的完整 IO 环；本次只需从中选出 128 个封装引脚，未使用的 IO 可以不键合/不引出。

## 核对结果与需要确认的事项

1. **总表与封装数的区别**：表中编号连续覆盖 1–172，共 172 个共用 IO 资源；这不构成错误，但本次 QFP128 需要从中选出 128 个实际引脚，通常每边 32 个，最终编号以封装供应商机械图为准。
2. **PLL analog6 是有意双脚并联**：pin 96 与 pin 97 都标成 `pad_PLL_ana<6>`，应理解为同一模拟网的双引脚并联/分流，用于提高可提供电流；新表保留为 `PLL_ANA6_A/B`，封装内部是否直接短接、各自供电能力和 ESD 规则仍需按 pad 设计确认。
3. **SRAM 专用电源/高压域较多**：`VPPH`、`VDDH`、`VCPST`、`VBL/TBL/VWL/TSL` 等不能直接按普通数字 IO 连接，额定值、上电顺序、限流、ESD 和 PCB 间距必须由 PDK/pad owner 冻结。
4. **不能证明三电路可共存**：原表没有 L_SRAM/DCIM_930_2/PLL 的模式复用协议，也没有说明同一 pad 在不同模式下的三态控制；不能直接据此把三种电路接到同一 QFP。
5. **方向/命名需回到顶层核对**：部分 `pad_dsel/pad_qsel/pad_bitsel/pad_o` 在不同电路中可能是输入、输出或复用信号，原表仅按 SRAM 版本命名，不能作为 DCIM 的方向真值。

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
