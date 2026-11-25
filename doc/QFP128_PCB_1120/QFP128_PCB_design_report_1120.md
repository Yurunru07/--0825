# QFP128 三电路测试板设计报告（基于 1120 合并表）

## 已完成

已读取 `sand_SMIC14_lay IO_TOP_1120(QFP128).xlsx` 的三个工作表：

- `DCIM_四边图`
- `SRAM_四边图`
- `合并`

`合并` 表被作为 QFP128 测试封装的主输入，生成了 128 个位置记录：`U1–U32`、`R1–R32`、`D1–D32`、`L1–L32`。原表中未填写的位置保留为 NC/TBD 记录，便于封装和 PCB 审核。

输出文件：

- `QFP128_signal_requirements_1120.csv`：逐位置信号、电气类别和 PCB 动作；
- `PCB_net_assignment_1120.csv`：按测试模式拆分的网络连接；
- `PCB_block_schematic_1120.md`：分层原理图结构；
- `PCB_BOM_1120.md`：器件和接口清单；
- `PCB_parameter_TBD_1120.md`：封装前必须冻结的参数；
- `tools/generate_qfp128_pcb_package.py`：可重复运行的解析和生成脚本。

## 关键解析结果

### DCIM/Y 模式

新表把 DCIM 测试接口直接命名为 `Y_*`，包括：

```text
Y_IN_DFF_RD
Y_IN_SIGN
Y_TESTCHIP_Mode_Select<0:2>
Y_CORE_OUTMode_Select<0:2>
Y_MX_S<0:8>
Y_CHIP_OUT_S_T0C1
Y_INPUT_A<256>
Y_INPUT_B<256>
Y_INPUT_MX_IN<8>
Y_INPUT_MX_W<8>
Y_INPUT_W_A<64>
Y_INPUT_W_B<64>
Y_INPUT_W_C<64>
Y_INPUT_W_D<64>
Y_RESULT_OUT<0:43>
Y_CLK_DFF_IN
Y_CIM_EN_IN
Y_CLKOUT_RS<35:39>
```

DCIM 数字/串行控制由模拟 pad 承载，PCB 上默认经过可调电平接口和串联电阻位置；`Y_RESULT_OUT` 和 `Y_CLKOUT_RS` 默认按高阻观测或旁路缓冲采集。

### L_SRAM 模式

新表显示 SRAM 复用信号包括：

```text
S_WL_select<3:0>
S_WLB_select<3:0>
S_WL_EN
S_WRITE_EN
S_DATA_IN<0:5>
S_PRECK_EN
S_READ_EN
S_SAEN
S_O0_BL/BLB
S_O1_BL/BLB
S_SA_OUT
S_R0_T1
pad_ADDR<9:0>
pad_WLIN<15:0>
pad_BL<7:0>
pad_SL<7:0>
pad_VRWL
pad_TVWL
pad_SRSW<1:0>
pad_VPPH
pad_VDDH
```

`VPPH/VDDH`、字线/位线/源线和参考电压不能按普通 FPGA 数字 IO 处理。PCB 使用独立限流源、SMU 或专用电平/偏置电路；绝对电压和脉冲时序等 PDK/SRAM 参数冻结前保持 TBD。

### PLL 模式

合并表确认了以下物理位置关系：

|位置|外部/顶层名称|PLL 信号|PCB接口|
|---|---|---|---|
|`D28`|`pad_PLLana<1>`|`ckbuff_high_en`|低速模式控制|
|`D27`|`pad_PLLana<2>`|`current_in`|SMU/精密电流源|
|`D26`|`pad_PLLana<3>`|`half_vdd`|低噪声共模参考|
|`D25`|`pad_PLLana<4>`|`analogvdd`|PLL 模拟电源|
|`D24`|`pad_PLLana<5>`|`vin`|差分输入负端|
|`D23`|`pad_PLL_ana<6>`|`vip`|差分输入正端|
|`D23_DUPLICATE`|`pad_PLL_ana<6>`|`vip`|同一内部 vip 的第二并联 pad|

表中两个 `D23` 是源表的重复位置标签，但两行都明确是 `pad_PLL_ana<6>`/`vip`。生成表保留为 `D23` 和 `D23_DUPLICATE`，避免把并联 vip pad 错误合并成一个物理焊盘。封装机械图需要把第二个实际 pad 的正式位置和数值 pin 号回填。

## PCB 连接策略

```text
VDD/VCC       -> 可调低噪声电源 + 电流检测 + 近端去耦
AVDD          -> PLL 专用低噪声电源/滤波
VPPH/VDDH     -> 独立限流、硬件互锁、放电路径
current_in    -> SMU 或精密电流源，禁止直接接 FPGA GPIO
half_vdd      -> 低噪声参考缓冲，禁止悬空
vip/vin       -> 受控阻抗差分线，预留 AC 耦合、100 Ω 终端和串联电阻
Y_* 控制      -> FPGA/模式发生器 + 电平/限流网络
Y_RESULT_*    -> 高阻探头或可旁路缓冲器
S_* SRAM      -> SMU/专用偏置/电平网络，禁止未经规格确认直连 FPGA
```

目标 2 GHz 仅适用于 `vip/vin` 外部差分输入和内部振荡验证路径；`Y_CLKOUT_RS<35:39>` 是捕获后的结果读取信号，不要求 PCB 端持续传输 2 GHz。

## 必须冻结的参数

当前文件只定义了位置、逻辑名称和 pad cell，未定义以下最终数值：

- QFP128 机械图的 pin 1、顺/逆时针编号和第二个 vip pad 的正式编号；
- `VDD/VCC/AVDD/VPPH/VDDH` 的额定范围、容差、上电顺序和限流；
- 模拟 pad 的输入范围、VIH/VIL、输出能力、输入/输出电容和 ESD 钳位；
- `vip/vin` 的共模、差分摆幅、终端、允许输入功率和最大频率；
- `current_in` 的安全范围和约 2 GHz 偏置点；
- SRAM 位线、源线、字线和参考电压的范围与脉冲时序；
- 复用 pad 的三态隔离和 DCIM/SRAM/PLL 模式互斥；
- 封装键合线、QFP lead、PCB 差分线和电源回流寄生模型。

这些参数冻结前，生成的文件属于测试平台规划版，不应直接作为封装厂最终网表或 PCB 生产文件。
