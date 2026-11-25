# QFP128 三电路测试板 BOM（规划版）

本 BOM 依据 `sand_SMIC14_lay IO_TOP_1120(QFP128).xlsx` 的 `合并` 表生成；绝对电压、电流、终端和器件额定值在 PDK/pad library/SRAM/PLL 规格冻结前保持 TBD。

|类别|器件/接口|数量/建议|用途|状态|
|---|---|---:|---|---|
|芯片座|QFP128 socket 或可更换 QFP128 焊盘|1|安装 DUT；按封装机械图|需封装图确认|
|数字电源|VDD/VCC 可调低噪声电源|2|核心/IO pad 域|电压 TBD|
|PLL 模拟电源|AVDD 低噪声 LDO/SMU|1|PLL analogvdd|电压 TBD|
|SRAM 高压源|VPPH/VDDH 独立限流电源|2|SRAM 高压域|电压/限流 TBD|
|偏置电流源|SMU 或 DAC+精密电流设定|1|current_in|电流范围 TBD|
|共模参考|低噪声缓冲参考|1|half_vdd|电压 TBD|
|RF 接口|SMA/SMP/2.92 mm 差分接口|2|vip/vin 外部 2 GHz|VCM/摆幅 TBD|
|差分终端|100 Ω 可选终端|1|vip/vin|默认 DNP，SI 后装配|
|AC 耦合|RF 低寄生电容位|2|vip/vin 可选 AC 耦合|默认 DNP|
|串联电阻|22/33/47/100 Ω 可选|每类多颗|模拟 pad 数字控制和输出阻尼|按波形调试|
|去耦|100 nF/1 uF/4.7 uF|多颗|各电源域近端去耦|按 PI 仿真调整|
|输出缓冲|高输入阻抗、高带宽缓冲器|按通道|pad_o/pad_q/sample 观测|可旁路|
|FPGA 接口|低速 GPIO/采集连接器|1|DCIM/SRAM 控制和结果|电平由 pad 规格决定|
|测试点|高阻探针点|多处|电源、偏置、vip/vin、输出|避免长 stub|
