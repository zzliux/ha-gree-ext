# ha-gree-ext

Home Assistant 内置 **Gree Climate** 集成的扩展版：仍然使用官方 `gree` 集成
（同名覆盖），但按设备实际支持的能力把状态列补全，并新增「化霜中」、室内温度、
PM2.5、WiFi 信号等额外实体。

- 不改官方插件目录/不改 HACS 里的东西，只是把一份修改后的 `gree` 放到
  `/config/custom_components/gree/`，HA 启动时会优先加载它
- 原有 `climate` / `switch` 实体 ID、配置条目、设备完全保留
- 适用于：官方集成「实体太少 / 室温是 null / 几个开关是 unknown / 想看化霜」

## 为什么会有这个项目

实测空调：`JD_GR-AC_XXX`，MID `11000`，协议 `V3.0.0`，
固件 `362001064270+U-BL3332_JDNEWV7.bin`；HA 2026.12.2（`greeclimate==4.3.1`）。

官方库 `greeclimate` 4.3.1 里，MID `11000` 的轮询列只有：

```
Pow Mod TemUn SetTem TemRec host name AllErr JFErrorCode Add0.5 WdSpd Quiet Tur SwingLfRig SwUpDn
```

但这台机器实际还支持很多列；逐列探测（把 greeclimate MID 表里 534 个候选列名
都发了一遍）后确认可用：

```
TemSen Lig Air Blo Health SwhSlp SlpMod StHt SvSt HeatCoolType
Defrost AllErr AppTimer Dfltr ElcEn PM2P5 Wet LigSen Add0.5
rssi hid time host ver vender MidType
```

因为官方轮询没请求这些列，导致：

- `climate.current_temperature` 永远是 `null`（有 `TemSen`，值 13，但没被请求）
- `面板灯 / 新鲜空气 / 额外风扇` 三个 switch 永远 `unknown`（`Lig/Air/Blo` 没被请求）
- `Defrost`（化霜）等字段根本看不到

这个项目就是把轮询列补全，并给官方没映射的列新增平台实体。

## 基于哪个仓库 / 版本 / 文件

| 项 | 内容 |
|---|---|
| 上游仓库 | https://github.com/home-assistant/core |
| 版本 / tag | `2026.12.2` |
| 路径 | `homeassistant/components/gree/` |
| 依赖 | `greeclimate==4.3.1`（与官方一致，无新增依赖） |
| 许可 | Apache-2.0（保留原 LICENSE + NOTICE） |

### 相对上游的修改

| 文件 | 改动 |
|---|---|
| `manifest.json` | 加 `version: 0.1.0`（自定义集成必需）；name → `Gree Climate (Extended)`；documentation/issue_tracker 指向本仓库 |
| `__init__.py` | `PLATFORMS` 增加 `Platform.BINARY_SENSOR`、`Platform.SENSOR` |
| `coordinator.py` | 新增 `EXTRA_STATUS_COLUMNS` 常量；轮询时在 `device._status_columns()` 基础上把设备支持的列补齐，再 `update_state(columns=columns)` |
| `binary_sensor.py` | **新增**：`GreeDefrostSensor`（化霜中） |
| `sensor.py` | **新增**：`GreeRoomTemperatureSensor`（室内温度）+ `GreeExtraSensor`（扩展原始值传感器） |
| `translations/en.json` | **新增**：从 `strings.json` 复制，作为自定义集成的翻译文件 |

**未修改**（保持上游原样）：`climate.py`、`switch.py`、`config_flow.py`、`const.py`、
`entity.py`、`diagnostics.py`、`strings.json`、`icons.json`、`quality_scale.yaml`。

关键 diff（`coordinator.py`）：

```python
+ EXTRA_STATUS_COLUMNS = ("TemSen", "Lig", "Air", "Blo", "Health", "SwhSlp",
+     "SlpMod", "StHt", "SvSt", "HeatCoolType", "Defrost", "AllErr", "AppTimer",
+     "Dfltr", "ElcEn", "PM2P5", "Wet", "LigSen", "Add0.5", "rssi", "hid",
+     "time", "host", "ver", "vender", "MidType")
...
-             await self.device.update_state()
+             columns = list(self.device._status_columns())
+             for name in EXTRA_STATUS_COLUMNS:
+                 if name not in columns:
+                     columns.append(name)
+             await self.device.update_state(columns=columns)
```

## 新增 / 恢复的实体

### 原有实体被修复

| 实体 | 之前 | 现在 |
|---|---|---|
| `climate.…格立空调` 的 `current_temperature` | `null` | 室温（当前 13°C，来自 `TemSen`） |
| `switch.…面板灯` | `unknown` | 可用（`Lig`） |
| `switch.…新鲜空气` | `unknown` | 可用（`Air`） |
| `switch.…额外风扇` | `unknown` | 可用（`Blo`） |

### 新增实体（挂在原来「客厅-格立空调」设备上）

| 实体 | 来源列 | 默认启用 | 说明 |
|---|---|---|---|
| `binary_sensor.…化霜中` | `Defrost` | ✅ | 1 = 化霜中；0 = 正常 |
| `sensor.…室内温度` | `TemSen`（同一套解码） | ✅ | °C |
| `sensor.…PM2.5` | `PM2P5` | ✅ | µg/m³ |
| `sensor.…WiFi 信号` | `rssi` | ✅ | dBm，诊断 |
| `sensor.…固件版本` | `hid` | ✅ | 诊断 |
| `sensor.…故障码` | `AllErr` | ✅ | 原始值，诊断 |
| `sensor.…电辅热（原始值）` | `ElcEn` | ✅ | 语义待确认 |
| `sensor.…定时（原始值）` | `AppTimer` | ✅ | 语义待确认 |
| `sensor.…滤网清洁（原始值）` | `Dfltr` | ❌ | 需手动启用 |
| `sensor.…Wet（原始值）` | `Wet` | ❌ | 需手动启用 |
| `sensor.…光照（原始值）` | `LigSen` | ❌ | 需手动启用 |
| `sensor.…0.5℃精度（原始值）` | `Add0.5` | ❌ | 需手动启用 |
| `sensor.…设备时间` | `time` | ❌ | 需手动启用 |
| `sensor.…云主机` | `host` | ❌ | 需手动启用 |
| `sensor.…协议版本` | `ver` | ❌ | 需手动启用 |
| `sensor.…厂商码` | `vender` | ❌ | 需手动启用 |
| `sensor.…机型码` | `MidType` | ❌ | 需手动启用 |

说明：

- **只有 `Defrost` 的“1=化霜中”语义较有把握**（按字段名 + Gree 协议惯例）；
  但尚未实际观察到化霜时变 1，第一次制热化霜时请留意
- 带「原始值」的字段只是把协议值原样暴露，含义尚未验证，不要拿来做关键自动化
- 默认禁用项可在 设备页 → 实体 → 右上角设置里启用

## 部署 / 替换

前提：HA 已有内置 Gree 集成且已配置好（本项目是覆盖它，配置条目沿用）。

1. 把本仓库的 `custom_components/gree/` 整个目录拷到 HA 的
   `/config/custom_components/gree/`（Samba / File editor / SSH 均可）
   ```bash
   scp -r custom_components/gree root@<HA_IP>:/config/custom_components/
   ```
2. 确认目录存在：`/config/custom_components/gree/manifest.json`
3. **重启 HA**（设置 → 系统 → 重启）
4. 启动日志会出现类似（正常）：
   ```
   WARNING ... Using a custom integration for gree which has not been tested by Home Assistant.
   ```
5. 验证：
   - 客厅格立空调 `current_temperature` 不再是 null（应显示 13°C）
   - 面板灯 / 新鲜空气 / 额外风扇 三个 switch 不再是 unknown
   - 新增 `binary_sensor.…化霜中`、`sensor.…室内温度`、`sensor.…PM2.5` 等
   - 原 climate 控制（模式、温度、风速）仍正常

### 回滚

删除 `/config/custom_components/gree/` → 重启 HA。
官方内置 gree 集成自动恢复；新增的实体在实体注册表里可能残留（显示为孤体/不可用，
可在 设置 → 设备与服务 → 实体 里删除）。

## 注意事项 / 维护

- 这是**覆盖内置集成**，HA 日志会有一条 custom integration 警告，属预期
- HA 升级后内置 gree 代码可能变化；升级前建议对照新 tag 重新 diff
  `homeassistant/components/gree/` 后再合并本仓库改动
- 依赖 `greeclimate==4.3.1`（HA 2026.12.2 自带），不要随意升版本
- 测试环境：HA 2026.12.2 / `JD_GR-AC_XXX` MID 11000 / `V3.0.0`
- 若设备型号 MID 不同：`EXTRA_STATUS_COLUMNS` 中不支持的列会被设备忽略，
  返回里没有的列对应实体显示为不可用；不会影响官方原有功能

## 已知限制（实测）

- `Defrost` 字段**不反映真实的化霜状态**：2026-12-22 两次面板显示化霜期间（并 140 个可读字段全量采样），
  `Defrost` 始终为 0，其它字段也全部不变。因此 `binary_sensor.化霜中` 在这台机器上永远是 off，
  默认建议在实体注册表里禁用（`disabled_by: user`）。
- 自动化的“化霜播报”因此只能在云端接口层面可能实现，本地 UDP 协议做不到。

## License

Apache-2.0。原始 `gree` 集成代码来自
[home-assistant/core](https://github.com/home-assistant/core)（Apache-2.0），
见 `LICENSE` 与 `NOTICE`。
