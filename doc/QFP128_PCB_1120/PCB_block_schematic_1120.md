# QFP128 测试板分层原理图（规划版）

## Sheet 1：DUT 与 QFP128 接口

QFP128 的最终数值 pin 号由封装机械图回填；本表先使用 `U1-U32/D1-D32/L1-L32/R1-R32` 位置标签。每个位置可能在 DCIM、L_SRAM 和 TOP pad 三种模式下复用。

## Sheet 2：电源树

```text
实验室电源/SMU
  ├─ VDD ─ 电流检测 ─ 可选滤波 ─ QFP VDD
  ├─ VCC ─ 电流检测 ─ 可选滤波 ─ QFP VCC
  ├─ AVDD/analogvdd ─ 低噪声 LDO/滤波 ─ PLL
  ├─ VPPH ─ 限流/互锁 ─ SRAM/Pad 高压域
  └─ VDDH ─ 限流/互锁 ─ SRAM 高压域
VSS/AVSS：按封装和 PCB 回流规划，PLL 回流避开 SRAM 高压脉冲
```

## Sheet 3：PLL

`pad_PLLana[1] / ckbuff_high_en` 接模式控制；`[2] / current_in` 接 SMU/精密偏置；`[3] / half_vdd` 接低噪声共模参考；`[4] / analogvdd` 接 AVDD；`[5] / vin` 与 `[6] / vip` 构成外部差分输入。新版合并表把两个 `pad_PLL_ana<6>` 位置标为 vip，并保留两个物理脚。vip/vin 预留受控阻抗差分线、可选 100 Ω 终端、可选 AC 耦合和串联电阻。

## Sheet 4：DCIM

低速控制和串行链经模拟 pad 接出。默认由 FPGA/模式发生器经电平转换器驱动；`Y_CLK_DFF_IN` 先低速扫描，`Y_INPUT_A/B`、`Y_INPUT_W_A/B/C/D`、`Y_INPUT_MX_IN/W` 按测试协议装载。`Y_RESULT_OUT` 和 `Y_CLKOUT_RS` 通过高阻观测或可旁路缓冲器采集。

## Sheet 5：L_SRAM

SRAM 控制、地址、字线、位线、源线、参考和高压信号独立分组。`VPPH/VDDH` 使用独立限流和硬件互锁；`BL/SL/WLIN` 不能直接接 FPGA，除非 SRAM 规格确认其电压和方向。

## Sheet 6：测试接口

FPGA：低速控制/数据；SMU：VDD/VCC/AVDD/VPPH/VDDH/current_in/half_vdd；RF 源：vip/vin；示波器或高阻缓冲：结果输出；所有输入输出均预留串联电阻/0 Ω/DNP 选择。
