# TOP_CHIP / DCIM_930_2 MAC-LUT 流片后板级测试方案

文档状态：逻辑接口与测试方法冻结；封装 pin、PCB 网络名、电源绝对额定值和内部振荡偏置值待封装/板卡设计后回填。

版本基线：

- 全芯片工程：`/share/home/EP018_ZCY/Projects/sand_zcy_SMIC14_fix`
- 全芯片顶层：`sand_zcy_SMIC14_fix/TOP_CHIP/schematic`（当前正式版本）
- 主 IP：`DCIM_930_2`
- IP 顶层：`DCIM_930_2/TOP_TAPEOUT/schematic`
- 工艺：SMIC 14 nm
- 测试对象：流片后的实验室板级/探针级芯片
- 主要目标：整数域 MAC-LUT 功能正确性、外部差分时钟采样上限、内部反馈振荡频率及其采样正确性

## 1. 测试结论和边界

本方案把 INT4、INT8、FP4、FP6、FP8 当作当前芯片已有的模式名称。FP 到 INT 的编码、指数对齐、舍入、NaN/Inf 等转换不属于本次芯片验收范围；送入芯片的 A、B、W_A、W_B、W_C、W_D 均按整数块或二进制 bit-plane 处理。

芯片中的 MAC 主体是组合逻辑。高速时钟没有驱动一个完整的流水化 MAC，而是用于在 `CIM_EN` 使能后一次性锁存 `RESULT_OUT[39:35]`。因此本方案中的“2 GHz 通过”定义为：

1. 外部差分时钟为 2 GHz 时，五个采样输出与采样前稳定的组合结果 `RESULT_OUT[39:35]` 一致；
2. 内部反馈振荡频率约为 2 GHz，并且由该内部时钟采样得到的五位结果仍然正确。

这不等同于已经证明整颗 MAC 每 0.5 ns 接收一组新输入，也不等同于证明 44-bit 组合路径延迟小于 0.5 ns。

## 2. 已确认的实际层次和模式选择

```text
TOP_CHIP
└── z_7_PAD_switch
    └── DCIM_930_2/TOP_TAPEOUT
        ├── TAPEOUT1
        │   ├── 8 条串行输入 DFF 链
        │   └── CIM_array8x32_modelmux
        │       └── CIM_array8x32
        │           ├── 2 × LUTx16_AdderTree_AFTshift
        │           └── 多级移位加法网络
        ├── TAPEOUT2（固定向量/LUT 诊断路径）
        ├── 44-bit core/test 输出复用
        └── 5-bit 结果采样链
```

全芯片 IP 选择：

| `pad_mod[1:0]` | 被选 IP |
|---|---|
| `00` | H / RRAM |
| `01` | Y / DCIM，本方案必须使用 |
| `10` | Z |
| `11` | S / SRAM |

DCIM 主功能路径必须设置：

```text
pad_mod[1:0] = 2'b01
pad_bnksel    = 1'b1    // 选择 TAPEOUT1/core 结果
```

`pad_bnksel=0` 选择 TAPEOUT2，仅作为失效定位和独立 LUT 诊断，不作为主功能验收路径。

## 3. MAC-LUT 整数数学模型

### 3.1 数据排布

每条 A/B 串行链有 256 bit：

```text
256 bit = 16 lane × 4 group × 4 bit
```

定义：

```text
a[g][i] = unsigned(IN_A[16*i + 4*g +: 4])
b[g][i] = unsigned(IN_B[16*i + 4*g +: 4])

wa[i] = W_A[4*i +: 4]
wb[i] = W_B[4*i +: 4]
wc[i] = W_C[4*i +: 4]
wd[i] = W_D[4*i +: 4]

i = 0...15
g = 0...3
```

`SIGN=0` 时，`wa/wb/wc/wd` 按 0～15 的无符号数解释；`SIGN=1` 时，按 4-bit 二进制补码 -8～+7 解释。A/B 的 4-bit 块是非负二进制激活块，`SIGN` 不会单独把 A/B 变成负数。

### 3.2 四组基础 MAC

第一棵树：

```text
R_AB[g] = Σ(i=0...15) (a[g][i] × wa[i] + b[g][i] × wb[i])
```

第二棵树：

```text
R_CD[g] = Σ(i=0...15) (a[g][i] × wc[i] + b[g][i] × wd[i])
```

单个 LUT 选择关系等价于：

| `(IN_A_bit, IN_B_bit)` | LUT 部分结果 |
|---|---|
| `00` | 0 |
| `01` | 对应的 W_B/W_D |
| `10` | 对应的 W_A/W_C |
| `11` | 两个对应权重之和 |

四个激活 bit 在 LUT 内按 `1, 2, 4, 8` 位权组合，因此得到 4-bit 激活乘 4-bit 权重，而不是四个无权重选择值的简单相加。

### 3.3 高模式组合关系

```text
AB01 = R_AB[0] + (R_AB[1] << 4)
AB23 = R_AB[2] + (R_AB[3] << 4)
CD01 = R_CD[0] + (R_CD[1] << 4)
CD23 = R_CD[2] + (R_CD[3] << 4)

FP6_AB = AB01 + (AB23 << 8)
FP6_CD = CD01 + (CD23 << 8)

INT8_0 = AB01 + (CD01 << 4)
INT8_1 = AB23 + (CD23 << 4)

FP8 = FP6_AB + (FP6_CD << 4)
```

这些名称只描述芯片模式和移位组合；本方案不再给它们附加外部浮点编码语义。

### 3.4 近似路径

| 基础结果 | 路径属性 |
|---|---|
| `R_AB[0]`, `R_AB[1]` | 近似 LUT + 近似累加 |
| `R_AB[2]`, `R_AB[3]` | 较完整 9-bit LUT 输出 + 完整累加树 |
| `R_CD[0]`, `R_CD[1]` | 近似 LUT + 近似累加 |
| `R_CD[2]`, `R_CD[3]` | 较完整 9-bit LUT 输出 + 完整累加树 |

近似路径不能用理想整数 MAC 做逐 bit 硬判。验收分成：

- 完整路径：与上述整数公式逐 bit 比较；
- 近似路径：零向量、重复性、符号方向和单调性作为硬检查；与流片前晶体管仿真参考做相关性检查；同时记录相对理想 MAC 的 MAE、NMAE、最大误差及 95/99 分位，但在用户未给出误差规范前不把某个任意数值设为流片成败门限。

## 4. 串行装载协议

八条链共用 `CLK_DFF_IN`：

| 链 | 长度 | 串行输入 pad | Q[0] 观察 pad |
|---|---:|---|---|
| A | 256 | `pad_add[12]` | `pad_bitsel[2]` |
| B | 256 | `pad_add[11]` | `pad_bitsel[1]` |
| MX_IN | 8 | `pad_add[10]` | `pad_bitsel[0]` |
| MX_W | 8 | `pad_add[9]` | `pad_d[7]` |
| W_A | 64 | `pad_add[8]` | `pad_d[6]` |
| W_B | 64 | `pad_add[7]` | `pad_d[5]` |
| W_C | 64 | `pad_add[6]` | `pad_d[4]` |
| W_D | 64 | `pad_add[5]` | `pad_d[3]` |

内部连接方向为：

```text
serial input → Q[N-1] → ... → Q[1] → Q[0]
```

所以必须 LSB-first：第一个发送的 bit 最终进入内部 bit 0，最后发送的 bit 进入内部最高位。

统一装载一帧 256 拍时：

| 拍号（从 1 开始） | A/B | W_A～W_D | MX_IN/MX_W |
|---:|---|---|---|
| 1～192 | bit 0～191 | 填充/无效 | 填充/无效 |
| 193～248 | bit 192～247 | bit 0～55 | 填充/无效 |
| 249～256 | bit 248～255 | bit 56～63 | bit 0～7 |

控制规则：

- `pad_add[4]=1`：输入链和五位输出采样 DFF 异步清零；
- `pad_add[4]=0`：正常工作；
- `CIM_EN=0`：进入计算网络的数据被门控为零，同时高速采样 one-shot 处于重新准备状态；
- `CIM_EN=1`：输入链数据进入组合计算网络；
- `CIM_EN` 不会停止串行移位，因此计算和读结果时必须停止 `CLK_DFF_IN`。

推荐装载时序：

1. 关闭高速时钟或保持为安全静态状态；
2. `CIM_EN=0`；
3. `RD=1` 保持至少两个慢速时钟周期；
4. `RD=0`；
5. 同时驱动八根 serial input，发送 256 拍；
6. 保持 serial input 不变，停止 `CLK_DFF_IN`；
7. 设置 `SIGN`、core mode 和 `pad_bnksel=1`；
8. 拉高 `CIM_EN`；
9. 先读 44-bit 组合结果，再触发/等待高速时钟采样五位结果。

## 5. 模式选择与 44-bit 结果打包

core mode 的 pad 到内部 bit 映射不是自然连续顺序：

```text
CORE_OUTMode_Select[2:0]
  = {pad_add[13], pad_add[14], pad_bytemask[0]}
```

| mode | 名称 | `RESULT_OUT[43:0]` |
|---:|---|---|
| 0 | INT4 AB | `[43:36]=R_AB[0][7:0]`, `[35:28]=R_AB[1][7:0]`, `[27:15]=R_AB[2][12:0]`, `[14:2]=R_AB[3][12:0]`, `[1:0]=0` |
| 1 | INT4 CD | 同样结构，改为 `R_CD[0...3]` |
| 2 | INT8 | `[43:26]=INT8_0[17:0]`, `[25:3]=INT8_1[22:0]`, `[2:0]=0` |
| 3 | FP4 name | `[43:31]=AB01[12:0]`, `[30:13]=AB23[17:0]`, `[12:0]=0` |
| 4 | FP6 name | `[43:22]=FP6_AB[21:0]`, `[21:0]=FP6_CD[21:0]` |
| 5 | FP8 name | `[43:17]=FP8[26:0]`, `[16:0]=0` |
| 6, 7 | reserved | 六选一 MUX 无合法输入；不得规定或验收功能值 |

测试模式选择：

```text
TESTCHIP_Mode_Select[2:0]
  = {pad_add[0], pad_add[1], pad_add[2]}
```

主功能测试把它固定为 `000`；仅在 `pad_bnksel=0` 的 TAPEOUT2 诊断中改变。

## 6. 结果 pad 映射和五位自比较关系

完整映射见 `mac_lut_pad_mapping.csv`。应特别注意，若干下降序号的顶层 bus 经 OA 实例数组连接后，其 pad bit 与 `RESULT_OUT`/`MX_S` 的编号是反序关系；软件不得仅凭 bus 名做自然位对位。最关键且不存在该歧义的高速采样映射为：

| 组合参考 | 一次采样输出 |
|---|---|
| `RESULT_OUT[35]` → `pad_o[1]` | `CLKOUT_RS[35]` → `pad_o[10]` |
| `RESULT_OUT[36]` → `pad_o[2]` | `CLKOUT_RS[36]` → `pad_o[11]` |
| `RESULT_OUT[37]` → `pad_o[3]` | `CLKOUT_RS[37]` → `pad_o[12]` |
| `RESULT_OUT[38]` → `pad_o[4]` | `CLKOUT_RS[38]` → `pad_o[13]` |
| `RESULT_OUT[39]` → `pad_o[5]` | `CLKOUT_RS[39]` → `pad_o[14]` |

高速采样的直接判定式为：

```text
sampled[4:0] = {pad_o[14], ..., pad_o[10]}
direct[4:0]  = {pad_o[5],  ..., pad_o[1]}

PASS ⇔ sampled[4:0] == direct[4:0] == expected_RESULT_OUT[39:35]
```

顶层若干端口元数据仍标为 input，但 `pad_mod=01` 时内部选择网络会反向驱动它们。测试仪/FPGA/电平转换器必须支持真正的高阻输入模式；读取结果前严禁外部继续驱动这些 pad，以免发生 IO 争用。

## 7. 时钟结构和测试定义

`pad_PLLana` 映射：

| pad | 内部信号 | 用途 |
|---|---|---|
| `pad_PLLana[1]` | `ckbuff_high_en` | 0=外部差分；1=内部反馈振荡 |
| `pad_PLLana[2]` | `current_in` | 内部时钟模拟偏置，绝对值暂不冻结 |
| `pad_PLLana[3]` | `half_vdd` | 模拟半电源参考 |
| `pad_PLLana[4]` | `avdd` | 时钟模拟电源 |
| `pad_PLLana[5]` | `vin` | 外部差分负端 |
| `pad_PLLana[6]` | `vip` | 外部差分正端 |

该模块没有传统 PLL 的鉴相器、分频器和环路滤波器，应在测试报告中称为“外部差分时钟接收/内部反馈振荡模块”，避免把它误报为锁相环锁定性能。

### 7.1 外部差分模式

```text
ckbuff_high_en = 0
vip/vin        = 互补差分时钟
VCM            = avdd/2（初始值，必须满足 pad 和前端额定范围）
```

外部差分频率测试验证的是五位采样链，而不是 44-bit 组合 MAC 吞吐率。

### 7.2 内部反馈振荡模式

```text
ckbuff_high_en = 1
vip = vin = half_vdd（外部差分输入停在安全共模）
current_in = 待仿真与首硅扫描确定
```

当前版 `ck_out/ckb_out` 没有直接引到 pad，不能直接接示波器测量。内部频率采用：

1. 主方法：振荡开/关差分的近场 EM 频谱，或模拟电源 RF 观测口上的频谱峰值；
2. 辅助方法：重复测量 `CIM_EN` 到 `pad_o[10:14]` 首次翻转的延迟分布，去掉固定 IO 延迟后，用等待时间分布宽度估计一个周期；
3. 两种结果必须相互一致，且频谱主峰接近目标 2 GHz，才能报告“内部振荡约 2 GHz”。

没有 direct clock monitor pad 时，不能只凭某次结果锁存成功便宣称内部频率恰好为 2 GHz。

## 8. 测试平台和板卡要求

### 8.1 仪器

- 多路低噪声 SMU/电源，用于 core、IO、analog 和偏置电源；
- 慢速 FPGA/数字 pattern generator，用于 8 路串行数据、`CLK_DFF_IN` 和模式控制；
- 2 GHz 以上差分时钟源或高速 pattern generator；
- 模拟带宽建议不低于 8～12 GHz、采样率不低于 40 GSa/s 的示波器；
- 3 GHz 以上频谱仪和近场探头，最好覆盖到 6 GHz 以观察谐波；
- 高阻数字采集或逻辑分析仪；
- 差分有源探头、低电容单端探头、SMA/2.92 mm 连接；
- 温箱或温控 chuck，用于后续 PVT 扫描。

### 8.2 封装/PCB 尚未完成时必须预留

- `vip/vin` 成对、等长、受控阻抗，旁边配置连续地回流；
- 外部差分时钟端提供 AC/DC bias 或 bias-tee 位置，以独立调整 VCM 和差分摆幅；
- `pad_PLLana[2]` 提供可编程低噪声电流源或可替换偏置网络；
- `half_vdd` 由低噪声缓冲器产生，不能用高阻电阻分压直接承担动态负载；
- analog supply 预留 RF 去耦组合、可更换磁珠/0 Ω、以及频谱观测焊盘；
- `pad_o[1:5]` 与 `pad_o[10:14]` 走线尽量等长，并保留低电容探测点；
- 所有会在 Y 模式成为输出的复用 pad，外部驱动器必须能三态；
- 2 GHz 测试前必须取得封装 S 参数或至少 RLC 模型，并对板线和探头去嵌；
- 如果后续还能改版，优先增加 `ck_out` 的分频 clock monitor pad；当前流片版只能间接测量内部振荡。

### 8.3 电源与电平

现有仿真资产采用约 0.8 V core/analog nominal 和约 0.4 V half-VDD，但这只是测试起点，不代替工艺和 IO library 的绝对额定值。最终上板前必须从 SMIC 14 nm PDK、pad library 和封装资料冻结：

- `vdd`、`vcc`、`vpph`、`avdd` nominal/min/max；
- 数字 pad VIH/VIL/VOH/VOL；
- `vip/vin` 允许共模和单端摆幅；
- `current_in` 安全范围；
- 上电和掉电顺序、允许的最大斜率和反向灌电流。

## 9. 推荐上电、掉电和安全流程

### 9.1 上电

1. 所有输入驱动为 0 V 或高阻；时钟关闭；所有输出通道高阻；
2. 连接全部 VSS/地；
3. 按 pad library 规定依次打开 IO/core/analog 电源，并设置严格限流；
4. 建立 `half_vdd`，检查其静态值和噪声；
5. `current_in` 从零或最小安全值开始，内部振荡模式保持关闭；
6. 设置 `pad_mod=01`、`pad_bnksel=1`、`CIM_EN=0`、`RD=1`；
7. 记录所有电源静态电流；确认无异常后 `RD=0`；
8. 先完成慢速功能测试，最后才连接和开启 2 GHz 差分时钟。

### 9.2 掉电

1. `CIM_EN=0`、`RD=1`；
2. 停止 `CLK_DFF_IN` 和高速差分时钟；
3. 内部振荡关闭，`current_in` 回到零/安全值；
4. 数字输入回到 0 或高阻；
5. 按 pad library 规定的反向顺序关闭电源。

## 10. 功能测试阶段

完整可执行清单见 `mac_lut_test_list.json`。

### F0：无源和上电筛查

- 断电检查电源-地、相邻电源和关键 IO 无低阻短路；
- 限流上电，记录各电源电流和温升；
- 所有时钟关闭时不得出现异常大电流或 pad 自激；
- 切换 `pad_mod` 时监测是否出现输出争用电流。

### F1：复位和串行链连通性

1. `RD=1`，验证八个 Q[0] 观察点全部为 0；
2. `RD=0`，`CIM_EN=0`；
3. 分别对每条链输入 walking-1、walking-0 和短 PRBS；
4. 对长度 N 的链，在第 k 个有效时钟边沿后，Q[0] 应对应 `serial[k-(N-1)]`；
5. 对所有八条链统计 bit error，要求零错误；
6. 再执行一帧统一 256 拍装载，验证短链数据必须放在最后 64/8 拍的规则。

### F2：MX 8-bit 加法器

验证：

```text
MX_S[8:0] = unsigned(MX_IN[7:0]) + unsigned(MX_W[7:0])
```

至少包含：0+0、0+255、1+1、127+1、128+128、255+255、walking-bit 和 256～1000 个随机向量。`MX_S[8:0]` 分散在 `pad_d[2:0]`、`pad_dsel[2:0]`、`pad_qsel[2:0]`，必须按映射重组后比较。

### F3：单 lane / 单权重 LUT 结构测试

每次只使能一个 lane、一个 group、A 或 B 中的一路：

- 激活：0、1、2、4、8、15；
- 无符号权重：0、1、2、7、8、15；
- 有符号权重：0、+1、+7、-1、-8；
- A-only、B-only、A+B；
- 16 个 lane 全部轮询；
- 四个 group 全部轮询；
- W_A/W_B 和 W_C/W_D 两棵树全部轮询。

完整路径 `g=2,3` 必须与整数公式逐 bit 一致。近似路径 `g=0,1` 记录输出与理想值差异，并检查零向量、重复性、符号方向及激活增大时的总体单调趋势。

### F4：多 lane 累加、进位和符号测试

- 2、4、8、16 lane 同时有效；
- 全正、全负、正负交错、理论完全抵消、正负边界；
- 无符号最大/次大值；
- 有符号 `-8 × 15`、`+7 × 15` 和其累加；
- 构造每级加法树进位传播；
- 对完整路径逐 bit 判定；近似路径作相关性和误差统计。

### F5：mode 和输出打包

通过一次只激活一个基础 group/tree 的正交向量，依次选择 mode 0～5：

- 检查移位量 4、8 是否正确；
- 检查输出字段边界和补零位；
- 检查 mode 0/1 是否正确切换 AB/CD 两棵树；
- mode 6/7 只记录，不作为功能失败，因为它们是保留值；
- `pad_bnksel=0/1` 切换验证 TAPEOUT2/core 输出复用没有粘连。

### F6：随机回归

建议分层：

- smoke：每个合法 mode、每个 SIGN 100 个向量；
- nominal：每个合法 mode、每个 SIGN 1000 个向量；
- characterization：每个合法 mode、每个 SIGN 10000 个向量。

每个向量保存 seed、八条内部目标链值、实际 serial stream、mode、SIGN、44-bit 原始 pad 读数、解包结果、理想参考、近似参考和误差指标。随机数 seed 必须可重复。

## 11. 外部差分时钟 2 GHz 测试

### 11.1 基线方法

1. 先在 100～250 MHz 外部差分时钟完成全流程；
2. `ckbuff_high_en=0`；内部 `current_in` 保持安全值；
3. 装载一个能使 `RESULT_OUT[39:35]` 形成非平凡图样的向量；
4. 停止 `CLK_DFF_IN`，确认 `pad_o[1:5]` 的组合参考稳定；
5. `CIM_EN=0` 保持至少两个高速时钟周期，使 one-shot 重新准备；
6. 在已知外部时钟相位下拉高 `CIM_EN`，初始 setup margin 使用至少 2 ns；
7. 第一个有效采样边沿后读取 `pad_o[10:14]`；
8. 比较 sampled、direct 和软件 expected；
9. 交替使用能产生互补五位图样的向量，避免“上一次锁存值恰好等于本次期望”形成假通过。

### 11.2 频率 shmoo

推荐频点：

```text
0.10, 0.25, 0.50, 0.75, 1.00, 1.25, 1.50,
1.75, 1.80, 1.90, 2.00, 2.05, 2.10 GHz ... 直到首次稳定失败
```

每个频点至少：

- 20 个覆盖不同 mode/输出图样的向量；
- 每个向量重复采样至少 1000 次；
- 记录 sampled-vs-direct mismatch、丢采样、重复采样、异常 IO 电平和各电源电流。

2 GHz 主验收条件：

```text
sampled[4:0] == direct[4:0] == expected[39:35]
```

在规定 nominal 电源、室温、规定 VCM/摆幅和 setup margin 下，目标是零 mismatch、零 missing capture。首次失效频点作为 characterization 数据，不覆盖 2 GHz 必须通过的目标。

### 11.3 setup/hold 窗口扫描

外部时钟可控，因此在 2 GHz 固定频率下扫描 `CIM_EN` 相对采样边沿的相位。先从安全 setup 开始，以 20～50 ps 步长逐渐靠近边沿，得到误码率 bathtub/窗口。该扫描用于测量输入门控到采样 DFF 的系统窗口；不能把异步边沿附近的预期 setup/hold 失效误判成内部振荡或 MAC 算术错误。

## 12. 内部反馈振荡约 2 GHz 测试

### 12.1 偏置扫描

`current_in` 的绝对值暂不冻结。流片前应先用当前版 PVT 仿真给出 `I_MIN/I_NOM/I_MAX` 和安全步长；首硅时从最低安全偏置逐步增加，禁止直接跳到未知大电流。

每个偏置点记录：

- 频谱主峰、-3 dB 带宽/抖动代理、谐波；
- core/analog/IO 电流；
- `half_vdd` 偏移和噪声；
- 芯片温度；
- 五位采样成功率。

选择使主峰最接近 2 GHz 且功耗、波形和功能稳定的偏置作为 `I_2G`，而不是预先假定某个电流一定对应 2 GHz。

### 12.2 内部频率主测量

1. 保持输入和结果不变；
2. 记录 `ckbuff_high_en=0` 且 `vip=vin=half_vdd` 时的背景频谱；
3. 切到 `ckbuff_high_en=1`，记录同一探头位置、同一 RBW/VBW 的频谱；
4. 只有开关差分后新增并随 `current_in` 单调移动的主峰才归因于内部振荡；
5. 通过供电 RF 端口或第二个近场探头位置复测；
6. 报告中心频率和测量不确定度，不把频谱仪 RBW 以内的读数写成过度精确数字。

建议“约 2 GHz”的初始报告窗口为目标值附近的工程容差窗口，最终容差由流片前 PVT 结果冻结。若没有冻结值，报告实测频率及偏差百分比，不擅自判死。

### 12.3 内部时钟采样正确性

为避免 free-running 时钟与 `CIM_EN` 异步导致的 setup 风险，主功能验收使用“先稳定数据、再启动内部振荡”的序列：

1. `ckbuff_high_en=0`，`vip=vin=half_vdd`，保证无外部时钟；
2. `CIM_EN=0`，完成 one-shot re-arm；
3. 装载向量并停止 `CLK_DFF_IN`；
4. 设置 mode/SIGN；
5. `CIM_EN=1`，等待组合结果稳定，读取 `pad_o[1:5]`；
6. `ckbuff_high_en=1`，启动内部振荡；
7. 等待首次采样并读取 `pad_o[10:14]`；
8. sampled、direct、expected 三者比较；
9. `ckbuff_high_en=0` 停振，再进入下一轮。

在 `I_2G` 偏置下使用至少 20 个非平凡五位图样，每个重复 1000 次，目标为零 mismatch/丢采样。

补充 characterization 可在内部振荡连续运行时异步翻转 `CIM_EN`，统计采样成功率和亚稳态窗口；这组结果必须与同步/停振启动的主功能验收分开报告。

### 12.4 延迟分布辅助估频

交替选择使五位锁存输出发生翻转的向量，连续记录 `CIM_EN` 上升到 `pad_o[10:14]` 翻转的延迟。若内部振荡 free-running 且相位随机，扣除固定 IO/逻辑延迟后，等待下一时钟边沿的分布宽度约为一个周期。2 GHz 周期为 0.5 ns，因此仪器、探头和去嵌后的系统时间分辨率必须远小于 0.5 ns。

该方法只作辅助；若与近场/供电频谱结果不一致，必须标为测量未闭环，不得单独用延迟直方图宣称频率通过。

## 13. PVT 和稳健性扩展

在 nominal 室温通过后再执行：

- core/analog/IO 电源 min/nom/max；
- `half_vdd` 小范围偏移；
- 外部差分 VCM 和摆幅扫描；
- `current_in` 扫描；
- 低温、室温、高温；
- 长时间内部振荡和重复 capture；
- 电源纹波/串扰敏感性。

所有扫描边界必须来自 foundry/pad/封装额定值。不得以“常规 14 nm”代替绝对最大额定值。

## 14. 通过/失败准则

| 类别 | 通过条件 |
|---|---|
| 上电安全 | 无电源短路、过流、异常温升或 IO 争用 |
| 串行链 | 八条链 walking/PRBS 零 bit error；LSB-first 和短链后对齐规则一致 |
| MX 加法器 | 所有测试向量逐 bit 等于 9-bit 无符号加法参考 |
| 完整 MAC 路径 | `g=2,3` 的定向和随机向量逐 bit 等于整数公式 |
| `SIGN` | 0=无符号、1=4-bit 补码有符号；边界和抵消向量正确 |
| mode/packing | mode 0～5 字段、移位、补零和 AB/CD 选择逐 bit 正确 |
| 近似路径 | 零向量正确、重复性 100%、无随机粘连；符号/趋势合理；完成流片前后相关性和误差统计 |
| 外部 2 GHz | nominal 条件下 `sampled==direct==expected[39:35]`，规定回归内零 mismatch/丢采样 |
| 内部约 2 GHz | 两种独立测量相互佐证频率接近 2 GHz；在 `I_2G` 下五位采样回归零 mismatch/丢采样 |

mode 6/7、尚未冻结的 approximate-to-ideal 数值误差和未规定的 `current_in` 绝对值不得被误列为硬失败项。

## 15. 数据记录格式

每次测试至少记录：

```text
chip_id, wafer_id, die_xy, package_id, board_rev
date_time, operator, equipment, calibration_date
temperature, vdd, vcc, vpph, avdd, half_vdd, current_in
pad_mod, bnksel, sign, core_mode, test_mode, cim_en
shift_clock_hz, high_speed_clock_source, high_speed_clock_hz
vip_vin_vcm, vip_vin_swing, termination, deembed_file
A_hex, B_hex, WA_hex, WB_hex, WC_hex, WD_hex, MX_IN, MX_W
serial_stream_crc, seed
raw_pad_bits, result44, direct_39_35, sampled_39_35
expected44, approximate_reference, error_metrics
pass_fail, failure_class, waveform_path, spectrum_path, notes
```

原始 pad 电平、解码后结果和软件 expected 必须同时保留，不能只保存最终 PASS/FAIL。

## 16. 失效定位顺序

出现错误时按以下顺序隔离：

1. 检查 `pad_mod=01`、输出通道是否高阻，排除 IP 选错和 IO 争用；
2. 检查 `RD`、`CIM_EN` 和 `CLK_DFF_IN` 是否在正确阶段停止；
3. 用八个 Q[0] 观察点核对串行链和 LSB-first；
4. 用 MX 加法器检查输出 pad 重组和基本 IO；
5. 用单 lane、`g=2/3` 完整路径隔离 LUT/加法树；
6. 比较 44-bit 组合输出与 expected；
7. 若组合正确但 sampled 错，转到高速时钟/one-shot/输出 DFF；
8. 外部时钟正确、内部时钟错误时，检查 `current_in`、`half_vdd`、内部振荡频谱和启动序列；
9. 只在 `g=0/1` 偏差时归入近似路径相关性，而不是立即判定逻辑损坏；
10. 保存失败首现场的串行流、完整 pad 快照、示波器波形和频谱，不先改变多个条件重试。

## 17. 测试交付物

- 本方案：`mac_lut_post_silicon_test_plan.md`
- pad 逻辑映射：`mac_lut_pad_mapping.csv`
- 机器可读测试清单：`mac_lut_test_list.json`
- 封装完成后新增：package pin ↔ pad ↔ PCB net ↔ tester channel 对照表
- 上板前新增：电源/IO 额定值冻结表、`current_in` PVT 扫描表、差分时钟去嵌文件
- 实验后新增：每颗 die 的原始数据、波形、频谱、shmoo 图、错误聚类和最终总结
