# DATA

Overview of the exact variables measured in the two datasets, with figures visualising the data.

**This folder:**

- `README.md` - this overview
- `figures/` - graphs of the data
- `raw/` - the downloaded datasets, created by the download scripts in `SCRIPTS/`. Not stored in the repo (ignored by git): one dataset has no licence for redistribution and the other is too large.

Run the download scripts from the repo root.

---

## Dataset 1 - AlphaDataCenterCooling

(see [3] in the main README)

**Source:** https://github.com/wfzheng/AlphaDataCenterCooling (commit `1f4a704`). No licence stated, so the data is downloaded, not copied here.

**Download:** `python SCRIPTS/fetch_alphadatacentercooling.py` → `DATA/raw/alphadatacentercooling/`

**Files used** (inside `DATA/raw/alphadatacentercooling/`):

- `testing/RealWorld_Actions_Observations.csv` - the real plant log (29 MB)
- `Resources/AlphaDataCenterCooling_FMU.fmu` - the Modelica simulator of the same plant

**Plant:** 6 chillers, 6 chilled-water pumps, 6 condenser-water pumps, 6 cooling towers (12 fans) and free-cooling heat exchangers.

**Coverage:**

- 3 March 2022 19:45 to 5 March 2023 23:59, 5-minute steps, 100,330 rows
- 443 gaps, about 5,400 missing steps (5.1%); longest gap 1.8 days (13-15 April 2022)
- 120 rows (0.12%) flagged as suspect (e.g. a setpoint logged as 0 °C, a pump on at near-zero speed)

### Variables in the log

**Control actions (100):**

| Group | Columns | Count | Type |
|---|---|---|---|
| Chillers on/off | `CHI01`-`CHI06` | 6 | on/off |
| Chilled-water pumps | `CHWP01_ONOFF`-`CHWP06_ONOFF`, `CHWP01_rpm`-`CHWP06_rpm` | 12 | on/off, speed (rpm) |
| Condenser-water pumps | `CDWP01_ONOFF`-`CDWP06_ONOFF`, `CDWP01_rpm`-`CDWP06_rpm` | 12 | on/off, speed (rpm) |
| Condenser pumps, summary | `CWP_speedInput`, `CWP_activatedNumber` | 2 | mean speed (rpm), number running |
| Cooling-tower valves | `U_CT1`-`U_CT6` | 6 | open/closed |
| Cooling-tower fans | `Ffan_CT*` | 12 | speed (fraction of full) |
| Chiller and heat-exchanger valves | condenser-water and chilled-water side valves | 48 | open/closed |
| Setpoints | `Tchws_set_CHI`, `Tchws_set_HEX` | 2 | chilled-water supply setpoint for chillers and heat exchangers (K) |

**Conditions (not controlled):**

| Column | Meaning | Unit |
|---|---|---|
| `Twb_outside` | Outdoor wet-bulb temperature | K |
| `Mchw` | Chilled-water flow (the cooling load) | kg/s |
| `Tchw_r` | Chilled-water return temperature (the cooling load) | K |
| `Head_required` | Required pump head | as logged |

**Measured outcomes:**

| Column | Meaning | Unit |
|---|---|---|
| `P_CHWPs_sum` | Total chilled-water pump power | kW |
| `P_CDWPs_sum` | Total condenser-water pump power | kW |

Chiller and cooling-tower power are **not** in the log; they come from the simulator.

**Simulator outputs (86), main ones used:** `P_Chillers_sum`, `P_CHWPs_sum`, `P_CDWPs_sum`, `P_CTfans_sum` (power, W), `Tchw_supply`, `Tcw_supply` (temperatures, K), plus per-unit power, temperatures, pump heads and efficiencies.

### What the year looks like

- Two regimes: chillers run from May to November (two in July-August); from December to April the plant mostly free-cools through the heat exchangers. No chiller runs in 38.6% of the year.
- Wet-bulb temperature from -3.6 to 30.1 °C.
- Chiller supply setpoint 12.8-15.1 °C, heat-exchanger setpoint 12.5-22.4 °C (5th-95th percentile).

![Logged year, daily means](figures/adcc_log_overview.png)

### Simulator check

The operators' logged actions were replayed through the simulator and simulated pump power compared with measured pump power, over 85.6% of logged steps:

| | Chilled-water pumps | Condenser-water pumps |
|---|---|---|
| Mean error per 5-minute step | 3.7% | 2.2% |
| Total energy difference | -0.6% | +2.0% |

Three stretches in October-November 2022 (10% of the log) stop the simulator's solver and are excluded.

![Simulator check, pump power](figures/replay_check.png)

---

## Dataset 2 - CINECA M100 ExaData

(see [4] in the main README)

**Source:** Zenodo, https://doi.org/10.5281/zenodo.7588815 to https://doi.org/10.5281/zenodo.7590583. Metric documentation: https://gitlab.com/ecs-lab/exadata

**Licence:** CC BY 4.0. Any data here derived from M100 ExaData is shared under the same licence, with credit to Borghesi et al. (2023).

**Download:** `python SCRIPTS/fetch_m100.py` → `DATA/raw/m100/` (keeps only the `vertiv`, `schneider`, `logics` and `weather` plugins)

**Coverage:** the cooling plugins have data from about April 2021 to September 2022. Stored as Parquet, partitioned by month, plugin and metric.

### Vertiv - air-conditioning units

Sampled every 10 s per unit.

| Metric | Meaning | Unit |
|---|---|---|
| `Fan_Speed` | Cooling fan speed | % |
| `Free_Cooling_Valve_Open_Position` | Free-cooling three-way valve position | % |
| `Free_Cooling_Status` | Status of the free-cooling system | - |
| `Compressor_Utilization` | Compressor utilisation in the cooling circuit | % |
| `Supply_Air_Temperature_Set_Point` | Setpoint for air temperature at the unit outlet | °C |
| `Actual_Return_Air_Temperature_Set_Point` | Setpoint for air temperature at the unit inlet | °C |
| `Humidity_Set_Point` | Air humidity setpoint | %RH |
| `Actual_Return_Humidity_Set_Point` | Inlet humidity setpoint (when enabled) | %RH |
| `Supply_Air_Temperature` | Air temperature at the unit outlet | °C |
| `Return_Air_Temperature` | Air temperature at the unit inlet | °C |
| `Return_Humidity` | Air humidity at the unit inlet | %RH |
| `Adjusted_Humidity` | Adjusted humidity | % |
| `Ext_Air_Sensor_A/B/C_Temperature` | Exit air temperature, external sensors A, B, C | °C |
| `Ext_Air_Sensor_A/B/C_Humidity` | Exit air humidity, external sensors A, B, C | %RH |
| `Free_Cooling_Fluid_Temperature` | Fluid temperature in the free-cooling circuit | °C |
| `Underflow_Static_Pressure` | Static pressure at the unit outlet (when enabled) | Pa |
| `Filter_Pressure_Drop` | Pressure drop across the inlet filter | Pa |
| `Hot_Water___Hot_Gas_Valve_Open_Position` | Hot water/gas valve position | % |
| `Dehumidifier_Utilization`, `Humidifier_Utilization`, `Reheat_Utilization` | Utilisation of each (when enabled) | % |

### Schneider - rear-door liquid-cooling loop

Sampled every 20 s per panel (two redundant panels, `PLC_PLC_Q101` and `Q102`). Metric names are Italian: *mandata* = supply, *ritorno* = return, *portata* = flow, *valvola* = valve, *pompe* = pumps, *rif* = reference/command. Main metrics:

| Metric | Meaning | Unit |
|---|---|---|
| `Set_temperatura` | Temperature setpoint | °C (x10) |
| `Set_man_pid_pompe`, `Set_man_pid_valv` | Manual setpoints for the pump and valve PID loops | % (x100) |
| `Out_pid_pompe`, `Out_pid_val` | Pump and valve PID outputs | - |
| `Rif_inverter` | Pump inverter reference | % (x100) |
| `Rif_auto_p101/p102`, `Rif_man_p101/p102` | Automatic and manual references for pumps | % |
| `Rif_auto_ty141/ty142`, `Rif_man_ty141/ty142` | Automatic and manual references for valves | % |
| `Cmd_valvola_1/2` | Valve commands | - |
| `Pos_valvola1`, `Pos_valvola_2` | Valve positions | % (x100) |
| `Posizione_ty141/ty142` | Three-way valve positions | % |
| `Start_/In_marcia_/Stato_p101-p104` | Pump start, running and status | - |
| `Manuale_p101-p104`, `Manuale_ty141/ty142` | Manual-mode flags for pumps and valves | - |
| `Temp_mandata`, `Temp_ritorno` | Supply and return water temperature | °C (x10) |
| `Delta_temp` | Supply-return temperature difference | °C (x10) |
| `Portata_1`, `Portata_2` | Flow rate, sensors 1 and 2 | m3/h (x50) |
| `Portata_attiva` | Active flow rate | m3/h (x10) |
| `T_scambio_sala/quadri/cavedio` | Exchange temperature: room, panels, air shaft | °C |

Also logged: alarms, PID gains, pump running hours and HMI-panel copies of the readings.

### Logics - power meters

Sampling not stated in the documentation.

| Metric | Meaning | Unit |
|---|---|---|
| `Tot_cdz` | Total power of the air-conditioning (CRAC) units | kW |
| `Tot_qpompe` | Total power of the liquid-cooling equipment | kW |
| `Tot_chiller` | Total power of the chillers | kW |
| `Tot_ict` / `pit` | Total IT power | kW / W |
| `Tot` / `pt` | Total data-centre power | kW / W |
| `Pue` / `pue`, `Dcie` | Power usage effectiveness, data-centre infrastructure efficiency | - |
| `Potenza`, `Potenza_attiva`, `Energia` | Power and energy per panel/device | kW, kWh |
| `Bad_values`, `Comlost` | Flags for unreliable readings and lost sensor links | - |

Also logged: currents, voltages, power factor and frequency per panel.

### Weather

Outdoor conditions at the site (10 metrics); see the metric documentation for the full list.

### Figures

To be added once the data is downloaded and processed.
