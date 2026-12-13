-- ============================================================================
-- Project Squid V9.0 — ArduSub 4.5/4.7 Native Lua Flight Controller & Allocator
-- ============================================================================
-- Architecture:
--   Runs natively on TBS Lucid H7 (ArduSub 4.6.1) AND in ArduSub SITL (WSL2)
--   with ZERO C++ firmware recompile!
--   Owns thrusters 1..4 via SERVO1..4_FUNCTION = 94..97 (Script1..Script4).
--
-- Control Modes (selected via RC CH7, or ArduSub flight mode fallback):
--   1. ANGLE_HOLD   (Default): Roll auto-levels to vertical (0 deg); Pitch & Yaw
--                              inputs slew persistent angle targets that Squid
--                              actively tracks & holds (CH8 > 1750 snaps pitch 0 deg).
--   2. DEPTH_CRUISE          : Reverse-safe pitch-to-depth hold with vertical
--                              velocity damping & underactuated dive assist.
--   3. STABILIZE             : Classic self-leveling pitch & roll + yaw hold.
--   4. ACRO                  : Direct body-rate FPV control.
--   5. MANUAL                : Open-loop direct thruster mix via allocator.
--
-- Inner Loop & Allocator:
--   - Gimbal-lock-free quaternion attitude error (supports +/-75 deg steep dives)
--   - Speed-scheduled body-rate PID + hydrostatic BG feedforward + forward-speed
--     tether pitch-trim feedforward
--   - Priority-ordered axial-quad allocator: Pitch & Yaw > Surge > Roll
--   - Asymmetric quadratic thrust -> bidirectional AM32 3D PWM (1100..1900 us)
--   - 95A traction bus current cap + shallow-depth cavitation guard (sigma >= 0.38)
--   - Real-time AM32 ESC_TELEM eRPM N-1 fault detection, exact 3x3 reallocation
--     with BG-safe surge cap, and periodic spin-recovery probe
--   - Native DataFlash logging (`SQID` message) + MAVLink NAMED_VALUE_FLOAT HUD
--
-- RC Channel Map (matches Squid 3D Cockpit MAVLink Bridge & standard ArduSub):
--   CH1 : Roll          (1100..1900, 1500 neutral; + = roll right)
--   CH2 : Pitch         (1100..1900, 1500 neutral; + = nose up)
--   CH3 : Heave / Depth (1100..1900, 1500 neutral; slews depth if CH9 absent)
--   CH4 : Yaw           (1100..1900, 1500 neutral; + = yaw starboard)
--   CH5 : Surge Forward (1100..1900, 1500 neutral; + = forward, ArduSub standard)
--   CH6 : Lateral       (unused on Rank-4 axial quad)
--   CH7 : Squid Mode    (1100=ANGLE_HOLD, 1300=DEPTH_CRUISE, 1500=STABILIZE,
--                        1700=ACRO, 1900=MANUAL)
--   CH8 : Level Pitch   (>1750 snaps Angle-Hold pitch target to 0 deg)
--   CH9 : Target Depth  (1000 + depth_m * 50 -> 0.0..20.0 m; 0/nil uses CH3)
--   CH10: Feature Flags (1050 + mask*50; b0=CavGuard b1=BG_FF b2=TetherFF b3=BankTurn)
--   CH11: Bilge Leak    (>1750 = emergency motor cutoff; complements LEAK1_PIN)
--   CH12: SITL Health   (1050 + mask*50; simulated AM32 eRPM health when ESC_TELEM absent)
-- ============================================================================

local LOOP_MS = 20          -- 50 Hz deterministic control loop
local PI = math.pi
local DEG2RAD = PI / 180.0
local RAD2DEG = 180.0 / PI

-- ---- Squid V9.0 Exact Physical Constants (from Squid/system.yaml) ----
local RHO_SW          = 1025.0
local GRAV            = 9.80665
local W_GRAV          = 138.371832   -- 14.11 kg * 9.80665
local B_BUOY          = 143.841595   -- 14.31 L displaced seawater
local R_CB_X          =  0.000000    -- CB - CG in FRD (m) -> -0.2 deg dead-level trim
local R_CB_Y          =  0.000000
local R_CB_Z          = -0.012400
local BG_MAX_NM       = B_BUOY * math.abs(R_CB_Z) -- 1.7836 N*m

local MAX_FWD_N       = 195.0        -- Per-thruster F5085 forward bollard thrust
local MAX_REV_N       = 135.0        -- Per-thruster reverse thrust
local FX_FULL_N       = MAX_FWD_N * 4.0
local K_TAU           = 0.020        -- Prop reaction torque arm (N*m / N)
local V_NOM           = 44.4         -- 12S nominal voltage
local BUS_CURR_LIM_A  = 95.0         -- 100A MIDI fuse ceiling
local ETA_TOT         = 0.52
local V_I0            = 2.1
local PROP_DIA_M      = 0.120
local PROP_PITCH_M    = 0.126
local MAX_LOADED_RPM  = 4972.8
local V_PITCH_MAX     = 10.44288
local ESC_DEADBAND    = 0.025

local TETH_D_M        = 0.0040       -- Blue Robotics Fathom Slim 1-Pair Tether OD (4.0 mm)
local TETH_CF_AX      = 0.025
local TETH_DRAG_LEN_M = 15.0

-- Servo function assignments (SERVO1..4_FUNCTION = 94..97 -> Script1..Script4)
local SERVO_FUNCS = {94, 95, 96, 97}
local PWM_MIN     = 1100
local PWM_MID     = 1500
local PWM_MAX     = 1900

-- Exact 4x4 B4^-1 mapping [Fx, Tx, Ty, Tz] -> [T1_UR, T2_UL, T3_LL, T4_LR] (FRD)
local B4_INV = {
  { 0.217324,  12.500000, -2.678380,  2.678380},
  { 0.217324, -12.500000, -2.678380, -2.678380},
  { 0.282676,  12.500000,  2.678380, -2.678380},
  { 0.282676, -12.500000,  2.678380,  2.678380},
}

-- Exact 3x3 N-1 pseudoinverses mapping [Fx, Ty, Tz] -> 3 healthy thrusters (Roll dropped)
local N1_TABLE = {
  -- dead = 1 (T1_UR dead -> healthy {2, 3, 4})
  [1] = {
    idx = {2, 3, 4},
    inv = {
      { 0.434648, -5.356760,  0.000000},
      { 0.065352,  5.356760, -5.356760},
      { 0.500000,  0.000000,  5.356760},
    },
  },
  -- dead = 2 (T2_UL dead -> healthy {1, 3, 4})
  [2] = {
    idx = {1, 3, 4},
    inv = {
      { 0.434648, -5.356760,  0.000000},
      { 0.500000,  0.000000, -5.356760},
      { 0.065352,  5.356760,  5.356760},
    },
  },
  -- dead = 3 (T3_LL dead -> healthy {1, 2, 4})
  [3] = {
    idx = {1, 2, 4},
    inv = {
      {-0.065352, -5.356760,  5.356760},
      { 0.500000,  0.000000, -5.356760},
      { 0.565352,  5.356760,  0.000000},
    },
  },
  -- dead = 4 (T4_LR dead -> healthy {1, 2, 3})
  [4] = {
    idx = {1, 2, 3},
    inv = {
      { 0.500000,  0.000000,  5.356760},
      {-0.065352, -5.356760, -5.356760},
      { 0.565352,  5.356760,  0.000000},
    },
  },
}

-- ---- Native ArduPilot Tunable Parameters (`SQID_*`, safe fallback if table unsupported) ----
local PARAM_KEY = 78
local P_DEFAULTS = {
  KP_ATT    = 5.2,     -- Attitude P pitch (rad/s per rad); yaw = 0.80x, roll = 4.6
  KP_RATE   = 9.2,     -- Rate P pitch (N*m per rad/s); yaw = 0.91x
  KI_RATE   = 14.0,    -- Rate I pitch; yaw = 0.71x
  KD_RATE   = 0.52,    -- Rate D pitch; yaw = 0.88x
  KP_DEP    = 0.72,    -- Depth-Hold outer P
  SPD_SCH   = 0.16,    -- Speed-scheduled gain multiplier per m/s
  TETH_Z    = -0.0122, -- Tether attach Z arm in FRD (m): -0.0122 tail-tip (V9.0 CG_z = -12.2mm)
  PITCH_DPS = 68.0,    -- Angle-Hold pitch target slew rate (deg/s)
  YAW_DPS   = 88.0,    -- Angle-Hold yaw target slew rate (deg/s)
  N1_ROLL   = 18.0,    -- Max steady N-1 roll angle (deg) for BG-safe surge cap
}

local P_HANDLES = {}
local function init_params()
  if param == nil then return end
  local ok_tbl = pcall(function()
    param:add_table(PARAM_KEY, "SQID_", 10)
    param:add_param(PARAM_KEY, 1,  "KP_ATT",    P_DEFAULTS.KP_ATT)
    param:add_param(PARAM_KEY, 2,  "KP_RATE",   P_DEFAULTS.KP_RATE)
    param:add_param(PARAM_KEY, 3,  "KI_RATE",   P_DEFAULTS.KI_RATE)
    param:add_param(PARAM_KEY, 4,  "KD_RATE",   P_DEFAULTS.KD_RATE)
    param:add_param(PARAM_KEY, 5,  "KP_DEP",    P_DEFAULTS.KP_DEP)
    param:add_param(PARAM_KEY, 6,  "SPD_SCH",   P_DEFAULTS.SPD_SCH)
    param:add_param(PARAM_KEY, 7,  "TETH_Z",    P_DEFAULTS.TETH_Z)
    param:add_param(PARAM_KEY, 8,  "PITCH_DPS", P_DEFAULTS.PITCH_DPS)
    param:add_param(PARAM_KEY, 9,  "YAW_DPS",   P_DEFAULTS.YAW_DPS)
    param:add_param(PARAM_KEY, 10, "N1_ROLL",   P_DEFAULTS.N1_ROLL)
  end)
  if ok_tbl and Parameter ~= nil then
    for k, _ in pairs(P_DEFAULTS) do
      local ok_p, h = pcall(function() return Parameter("SQID_" .. k) end)
      if ok_p and h ~= nil then
        P_HANDLES[k] = h
      end
    end
  end
end

local function pget(name)
  local h = P_HANDLES[name]
  if h ~= nil then
    local v = h:get()
    if type(v) == "number" then return v end
  end
  return P_DEFAULTS[name]
end

-- ---- Math & Quaternion Utilities (pure Lua 5.3, no deprecated atan2/pow) ----
local function clamp(x, lo, hi)
  if x < lo then return lo end
  if x > hi then return hi end
  return x
end

local function wrap_pi(a)
  local r = (a + PI) % (2.0 * PI)
  if r < 0.0 then r = r + 2.0 * PI end
  return r - PI
end

local function euler_to_quat(roll, pitch, yaw)
  local cr = math.cos(0.5 * roll)
  local sr = math.sin(0.5 * roll)
  local cp = math.cos(0.5 * pitch)
  local sp = math.sin(0.5 * pitch)
  local cy = math.cos(0.5 * yaw)
  local sy = math.sin(0.5 * yaw)
  local w = cr * cp * cy + sr * sp * sy
  local x = sr * cp * cy - cr * sp * sy
  local y = cr * sp * cy + sr * cp * sy
  local z = cr * cp * sy - sr * sp * cy
  local n = math.sqrt(w*w + x*x + y*y + z*z)
  if n < 1e-12 then return 1.0, 0.0, 0.0, 0.0 end
  return w / n, x / n, y / n, z / n
end

local function quat_mul(w1, x1, y1, z1, w2, x2, y2, z2)
  return
    w1*w2 - x1*x2 - y1*y2 - z1*z2,
    w1*x2 + x1*w2 + y1*z2 - z1*y2,
    w1*y2 - x1*z2 + y1*w2 + z1*x2,
    w1*z2 + x1*y2 - y1*x2 + z1*w2
end

-- Returns row 3 of R_body_to_ned (which equals R^T * [0, 0, 1] in body frame)
local function body_down_from_quat(w, x, y, z)
  local dx = 2.0 * (x*z - w*y)
  local dy = 2.0 * (y*z + w*x)
  local dz = 1.0 - 2.0 * (x*x + y*y)
  return dx, dy, dz
end

-- ---- Safe Sensor Readers (version-proof across ArduSub 4.5 / 4.6) ----
local has_rel_pos_ned = nil
local has_vel_ned     = nil
local has_baro_alt    = nil
local has_esc_telem   = nil
local has_named_float = nil
local has_logger      = nil
local has_rad_euler   = false

local function probe_capabilities()
  has_rad_euler   = pcall(function() return ahrs:get_roll_rad() end)
  has_rel_pos_ned = pcall(function() return ahrs:get_relative_position_NED_origin() end)
  has_vel_ned     = pcall(function() return ahrs:get_velocity_NED() end)
  has_baro_alt    = (baro ~= nil) and pcall(function() return baro:get_altitude() end)
  has_esc_telem   = (esc_telem ~= nil) and pcall(function() return esc_telem:get_rpm(0) end)
  has_named_float = (gcs ~= nil) and pcall(function() gcs:send_named_float("SQ_INIT", 1.0) end)
  has_logger      = (logger ~= nil) and pcall(function() return logger.write ~= nil end)
end

local function read_euler_rad()
  local r, p, y
  if has_rad_euler then
    r = ahrs:get_roll_rad()
    p = ahrs:get_pitch_rad()
    y = ahrs:get_yaw_rad()
  else
    r = ahrs:get_roll()
    p = ahrs:get_pitch()
    y = ahrs:get_yaw()
  end
  if type(r) ~= "number" then r = 0.0 end
  if type(p) ~= "number" then p = 0.0 end
  if type(y) ~= "number" then y = 0.0 end
  return r, p, y
end

-- Bulletproof RC reader: ArduPilot rc:get_pwm(chan) returns integer OR boolean `false` (or nil)!
local function get_rc_pwm(chan)
  local ok, v = pcall(function() return rc:get_pwm(chan) end)
  if ok and type(v) == "number" then
    return v
  end
  return nil
end

local function read_rc_norm(chan, deadband)
  local pwm = get_rc_pwm(chan)
  if pwm == nil or pwm < 800 or pwm > 2200 then
    return 0.0, false
  end
  local v = clamp((pwm - 1500.0) / 400.0, -1.0, 1.0)
  if math.abs(v) < (deadband or 0.03) then
    return 0.0, true
  end
  return v, true
end

local function read_depth_and_vz(dt, prev_depth, vz_filt)
  local depth_m = prev_depth
  local valid = false
  if has_baro_alt then
    local alt = baro:get_altitude()
    if type(alt) == "number" then
      depth_m = -alt
      valid = true
    end
  end
  if has_rel_pos_ned then
    local pned = ahrs:get_relative_position_NED_origin()
    if pned and type(pned) == "userdata" then
      depth_m = pned:z()
      valid = true
    end
  end
  local vz = vz_filt
  local got_vel = false
  if has_vel_ned then
    local vned = ahrs:get_velocity_NED()
    if vned and type(vned) == "userdata" then
      vz = vned:z()
      got_vel = true
    end
  end
  if not got_vel and dt > 0.001 then
    local raw_vz = (depth_m - prev_depth) / dt
    vz = vz_filt + clamp(dt / 0.12, 0.0, 1.0) * (raw_vz - vz_filt)
  end
  return depth_m, vz, valid
end

-- ---- Controller & Fault-Detector Persistent State ----
local MODE_NAMES = {"ANGLE_HOLD", "DEPTH_CRUISE", "STABILIZE", "ACRO", "MANUAL"}
local st = {
  inited        = false,
  last_ms       = nil,
  was_armed     = false,
  last_mode     = 1,
  pitch_hold    = 0.0,
  yaw_hold      = 0.0,
  target_depth  = 3.5,
  rate_int_y    = 0.0,
  rate_int_z    = 0.0,
  depth_int     = 0.0,
  prev_omega    = {0.0, 0.0, 0.0},
  d_omega_filt  = {0.0, 0.0, 0.0},
  prev_depth    = 0.0,
  vz_filt       = 0.0,
  u_est         = 0.0,
  last_dshot    = {0.0, 0.0, 0.0, 0.0},
  health        = {1, 1, 1, 1},
  fault_timers  = {0.0, 0.0, 0.0, 0.0},
  probe_timers  = {0.0, 0.0, 0.0, 0.0},
  esc_telem_seen = false,
  last_health_cnt = 4,
  was_leak      = false,
  last_yaw_nz   = false,
  tick          = 0,
}

local function send_status(sev, text)
  if gcs ~= nil then
    pcall(function() gcs:send_text(sev, text) end)
  end
end

local function write_all_neutral()
  for i = 1, 4 do
    SRV_Channels:set_output_pwm(SERVO_FUNCS[i], PWM_MID)
    st.last_dshot[i] = 0.0
  end
end

local function reset_integrators(pitch, yaw, depth)
  st.rate_int_y   = 0.0
  st.rate_int_z   = 0.0
  st.depth_int    = 0.0
  st.d_omega_filt = {0.0, 0.0, 0.0}
  st.pitch_hold   = clamp(pitch, -75.0 * DEG2RAD, 75.0 * DEG2RAD)
  st.yaw_hold     = wrap_pi(yaw)
  st.target_depth = math.max(0.3, depth)
end

-- ---- Mode & Feature Decoding ----
local function decode_mode()
  local pwm7 = get_rc_pwm(7)
  if pwm7 ~= nil and pwm7 >= 950 and pwm7 <= 2100 then
    if pwm7 < 1200 then return 1 end     -- ANGLE_HOLD
    if pwm7 < 1400 then return 2 end     -- DEPTH_CRUISE
    if pwm7 < 1600 then return 3 end     -- STABILIZE
    if pwm7 < 1800 then return 4 end     -- ACRO
    return 5                             -- MANUAL
  end
  -- Fallback when flying from standard QGC gamepad without CH7 switch:
  -- ArduSub modes: 0=STABILIZE, 1=ACRO, 2=ALT_HOLD, 19=MANUAL
  local vmode = vehicle:get_mode()
  if vmode == 2 then return 2 end        -- ALT_HOLD -> DEPTH_CRUISE
  if vmode == 1 then return 4 end        -- ACRO
  return 1                               -- Default to Squid's ANGLE_HOLD!
end

local function decode_feature_flags()
  -- Defaults: CavGuard=ON, BG_FF=ON, TetherFF=ON, BankTurn=OFF
  local cav_guard = true
  local bg_ff     = true
  local teth_ff   = true
  local bank_turn = false
  local pwm10 = get_rc_pwm(10)
  if pwm10 ~= nil and pwm10 >= 1000 and pwm10 <= 1900 then
    local bits = math.floor((pwm10 - 1025) / 50)
    if bits >= 0 and bits <= 15 then
      cav_guard = (bits & 1) ~= 0
      bg_ff     = (bits & 2) ~= 0
      teth_ff   = (bits & 4) ~= 0
      bank_turn = (bits & 8) ~= 0
    end
  end
  return cav_guard, bg_ff, teth_ff, bank_turn
end

-- ---- AM32 eRPM Telemetry & N-1 Fault Detector ----
local function update_erpm_and_health(dt, surge_cmd)
  local rpm_sum = 0.0
  local rpm_cnt = 0
  local rpms = {0.0, 0.0, 0.0, 0.0}

  if has_esc_telem then
    for i = 1, 4 do
      local r = esc_telem:get_rpm(i - 1)
      if type(r) == "number" then
        rpms[i] = r
        if math.abs(r) > 50.0 then
          st.esc_telem_seen = true
        end
        rpm_sum = rpm_sum + r
        rpm_cnt = rpm_cnt + 1
      end
    end
  end

  if st.esc_telem_seen then
    -- Real hardware / AM32 eRPM mode: detect stall & run periodic spin-recovery probe
    for i = 1, 4 do
      local cmd_mag = math.abs(st.last_dshot[i])
      local rpm_mag = math.abs(rpms[i])
      if st.health[i] == 0 then
        st.probe_timers[i] = st.probe_timers[i] + dt
        if rpm_mag > 260.0 then
          st.health[i] = 1
          st.fault_timers[i] = 0.0
          st.probe_timers[i] = 0.0
          send_status(6, string.format("SQUID: T%d RECOVERED via AM32 eRPM", i))
        end
      else
        st.probe_timers[i] = 0.0
        if cmd_mag > 0.12 and rpm_mag < 180.0 then
          st.fault_timers[i] = st.fault_timers[i] + dt
          if st.fault_timers[i] >= 0.18 then
            st.health[i] = 0
            send_status(4, string.format("SQUID: T%d STALL DETECTED -> N-1 ALLOC", i))
          end
        else
          st.fault_timers[i] = math.max(0.0, st.fault_timers[i] - 2.0 * dt)
        end
      end
    end
    -- Estimate forward speed from mean AM32 RPM (0.52 empirical shrouded slip ratio)
    local mean_rpm = rpm_sum / math.max(rpm_cnt, 1)
    local u_tgt = 0.52 * (mean_rpm / 60.0) * PROP_PITCH_M
    st.u_est = st.u_est + clamp(dt / 0.45, 0.0, 1.0) * (u_tgt - st.u_est)
  else
    -- SITL mode without AM32 ESC_TELEM: optional CH12 simulated health mask + throttle speed est
    local pwm12 = get_rc_pwm(12)
    if pwm12 ~= nil and pwm12 >= 1000 and pwm12 <= 1900 then
      local mask = math.floor((pwm12 - 1025) / 50)
      if mask >= 0 and mask <= 15 then
        for i = 1, 4 do
          st.health[i] = ((mask & (1 << (i - 1))) ~= 0) and 1 or 0
        end
      end
    else
      for i = 1, 4 do st.health[i] = 1 end
    end
    -- Estimate speed from mean active dshot command (matches ~5.4 m/s full pitch speed * 0.52)
    local mean_ds = 0.25 * (st.last_dshot[1] + st.last_dshot[2] + st.last_dshot[3] + st.last_dshot[4])
    local u_tgt = 0.52 * V_PITCH_MAX * mean_ds
    st.u_est = st.u_est + clamp(dt / 0.55, 0.0, 1.0) * (u_tgt - st.u_est)
  end

  local hcnt = st.health[1] + st.health[2] + st.health[3] + st.health[4]
  if hcnt ~= st.last_health_cnt then
    if hcnt == 3 then
      send_status(4, "SQUID: N-1 DEGRADED MODE (BG-SAFE SURGE CAP)")
    elseif hcnt < 3 then
      send_status(3, "SQUID: >=2 THRUSTERS LOST - SAFE CUTOFF")
    else
      send_status(6, "SQUID: 4/4 THRUSTERS NOMINAL")
    end
    st.last_health_cnt = hcnt
  end
  return hcnt
end

-- ---- Priority-Ordered Axial-Quad Allocator (Pitch/Yaw > Surge > Roll) ----
local function max_scale_box(n, base, delta, lo, hi)
  local alpha = 1.0
  for i = 1, n do
    local d = delta[i]
    local b = base[i]
    if d > 1e-9 then
      local a = (hi[i] - b) / d
      if a < 0.0 then a = 0.0 end
      if a < alpha then alpha = a end
    elseif d < -1e-9 then
      local a = (lo[i] - b) / d
      if a < 0.0 then a = 0.0 end
      if a < alpha then alpha = a end
    end
  end
  return clamp(alpha, 0.0, 1.0)
end

local function max_power_thrust_sum(u_est, v_pack, depth_m, cav_guard)
  local u_pos = math.max(0.0, u_est)
  local v_eff = u_pos + V_I0 * math.exp(-u_pos / V_I0)
  local p_cap = math.max(32.0, v_pack) * BUS_CURR_LIM_A * 0.96
  local t_sum_bus = (ETA_TOT * p_cap) / math.max(v_eff, 0.5)

  if cav_guard then
    local p_abs = 101325.0 + RHO_SW * GRAV * math.max(0.0, depth_m)
    local v_tip_safe = math.sqrt(math.max(10.0, (p_abs - 2500.0) / (0.5 * RHO_SW * 0.38)))
    local rpm_safe = (v_tip_safe * 60.0) / (PI * PROP_DIA_M)
    local frac_safe = math.min(1.0, rpm_safe / MAX_LOADED_RPM)
    local j_fac = math.max(0.20, 1.0 - u_pos / V_PITCH_MAX)
    local t_sum_cav = FX_FULL_N * (frac_safe * frac_safe) * j_fac
    if t_sum_cav < t_sum_bus then return t_sum_cav end
  end
  return t_sum_bus
end

local function thrust_to_dshot(t_des, u_est, v_pack)
  local v_scale = clamp(v_pack / V_NOM, 0.75, 1.12)
  local v2 = v_scale * v_scale
  local u_pos = math.max(0.0, u_est)
  local j_fwd = math.max(0.18, 1.0 - u_pos / V_PITCH_MAX)
  local dshot = {0.0, 0.0, 0.0, 0.0}
  for i = 1, 4 do
    local ti = t_des[i]
    if math.abs(ti) < 0.15 then
      dshot[i] = 0.0
    elseif ti > 0.0 then
      local denom = math.max(1.0, MAX_FWD_N * j_fwd * v2)
      local s = math.sqrt(math.min(1.0, ti / denom))
      dshot[i] = clamp(ESC_DEADBAND + (1.0 - ESC_DEADBAND) * s, 0.0, 1.0)
    else
      local denom = math.max(1.0, MAX_REV_N * v2)
      local s = math.sqrt(math.min(1.0, (-ti) / denom))
      dshot[i] = -clamp(ESC_DEADBAND + (1.0 - ESC_DEADBAND) * s, 0.0, 1.0)
    end
  end
  return dshot
end

local function allocate_thrusters(fx, tx, ty, tz, hcnt, u_est, depth_m, v_pack, cav_guard)
  local v_scale = clamp(v_pack / V_NOM, 0.75, 1.12)
  local v2 = v_scale * v_scale
  local u_pos = math.max(0.0, u_est)
  local j_fwd = math.max(0.18, 1.0 - u_pos / V_PITCH_MAX)
  local fwd_lim = MAX_FWD_N * j_fwd * v2
  local rev_lim = MAX_REV_N * v2
  local hi4 = {fwd_lim, fwd_lim, fwd_lim, fwd_lim}
  local lo4 = {-rev_lim, -rev_lim, -rev_lim, -rev_lim}
  local t_sum_lim = max_power_thrust_sum(u_est, v_pack, depth_m, cav_guard)

  local t_des = {0.0, 0.0, 0.0, 0.0}
  local roll_shed = 0.0
  local saturated = false

  if hcnt == 4 then
    local t_py = {0.0, 0.0, 0.0, 0.0}
    local t_fx = {0.0, 0.0, 0.0, 0.0}
    local t_tx = {0.0, 0.0, 0.0, 0.0}
    for i = 1, 4 do
      local row = B4_INV[i]
      t_fx[i] = row[1] * fx
      t_tx[i] = row[2] * tx
      t_py[i] = row[3] * ty + row[4] * tz
    end

    -- Priority 1: Pitch & Yaw
    local zeros4 = {0.0, 0.0, 0.0, 0.0}
    local a_py = max_scale_box(4, zeros4, t_py, lo4, hi4)
    local t1 = {a_py*t_py[1], a_py*t_py[2], a_py*t_py[3], a_py*t_py[4]}

    -- Priority 2: Surge (box + bus/cavitation budget)
    local a_fx_box = max_scale_box(4, t1, t_fx, lo4, hi4)
    local t1_abs = math.abs(t1[1]) + math.abs(t1[2]) + math.abs(t1[3]) + math.abs(t1[4])
    local fx_need = math.abs(t_fx[1]) + math.abs(t_fx[2]) + math.abs(t_fx[3]) + math.abs(t_fx[4])
    local rem1 = math.max(0.0, t_sum_lim - t1_abs)
    local a_fx_pwr = (fx_need > 1e-6) and math.min(1.0, rem1 / fx_need) or 1.0
    local a_fx = math.min(a_fx_box, a_fx_pwr)
    local t12 = {
      t1[1] + a_fx*t_fx[1], t1[2] + a_fx*t_fx[2],
      t1[3] + a_fx*t_fx[3], t1[4] + a_fx*t_fx[4],
    }

    -- Priority 3: Roll (shed gracefully first so Pitch/Yaw/Surge stay crisp!)
    local a_tx_box = max_scale_box(4, t12, t_tx, lo4, hi4)
    local t12_abs = math.abs(t12[1]) + math.abs(t12[2]) + math.abs(t12[3]) + math.abs(t12[4])
    local tx_need = math.abs(t_tx[1]) + math.abs(t_tx[2]) + math.abs(t_tx[3]) + math.abs(t_tx[4])
    local rem2 = math.max(0.0, t_sum_lim - t12_abs)
    local a_tx_pwr = (tx_need > 1e-6) and math.min(1.0, rem2 / tx_need) or 1.0
    local a_tx = math.min(a_tx_box, a_tx_pwr)

    for i = 1, 4 do
      t_des[i] = t12[i] + a_tx * t_tx[i]
    end
    roll_shed = 1.0 - a_tx
    saturated = (a_py < 0.99) or (a_fx < 0.99) or (a_tx < 0.99)

  elseif hcnt == 3 then
    -- N-1 Degraded Mode: drop Roll (let BG hold upright) & cap Surge to prevent roll inversion!
    local dead = 1
    for i = 1, 4 do
      if st.health[i] == 0 then dead = i break end
    end
    local entry = N1_TABLE[dead]
    local n1_roll_rad = pget("N1_ROLL") * DEG2RAD
    local fx_bg_safe = 0.85 * (BG_MAX_NM * math.sin(n1_roll_rad)) / K_TAU
    local fx_c = clamp(fx, -fx_bg_safe, fx_bg_safe)

    local t_py3 = {0.0, 0.0, 0.0}
    local t_fx3 = {0.0, 0.0, 0.0}
    local lo3 = {-rev_lim, -rev_lim, -rev_lim}
    local hi3 = {fwd_lim, fwd_lim, fwd_lim}
    for k = 1, 3 do
      local row = entry.inv[k]
      t_fx3[k] = row[1] * fx_c
      t_py3[k] = row[2] * ty + row[3] * tz
    end
    local zeros3 = {0.0, 0.0, 0.0}
    local a_py = max_scale_box(3, zeros3, t_py3, lo3, hi3)
    local t1_3 = {a_py*t_py3[1], a_py*t_py3[2], a_py*t_py3[3]}
    local a_fx = max_scale_box(3, t1_3, t_fx3, lo3, hi3)
    for k = 1, 3 do
      t_des[entry.idx[k]] = t1_3[k] + a_fx * t_fx3[k]
    end
    roll_shed = 1.0
    saturated = true
  else
    -- >= 2 thrusters lost -> safe passive buoyant ascent
    roll_shed = 1.0
    saturated = true
  end

  local dshot = thrust_to_dshot(t_des, u_est, v_pack)
  return dshot, roll_shed, saturated
end

-- ---- Speed-Scheduled Body-Rate PID + Hydrostatic BG & Tether Pitch FF ----
local function rate_loop(wx_ref, wy_ref, wz_ref, gx, gy, gz, qw, qx, qy, qz, dt, bg_ff, teth_ff)
  local ex = wx_ref - gx
  local ey = wy_ref - gy
  local ez = wz_ref - gz

  -- Filtered gyro derivative (prevents IMU vibration amplification)
  local raw_dx = (gx - st.prev_omega[1]) / dt
  local raw_dy = (gy - st.prev_omega[2]) / dt
  local raw_dz = (gz - st.prev_omega[3]) / dt
  st.prev_omega[1] = gx
  st.prev_omega[2] = gy
  st.prev_omega[3] = gz
  local ad = clamp(dt / 0.030, 0.0, 1.0)
  st.d_omega_filt[1] = st.d_omega_filt[1] + ad * (raw_dx - st.d_omega_filt[1])
  st.d_omega_filt[2] = st.d_omega_filt[2] + ad * (raw_dy - st.d_omega_filt[2])
  st.d_omega_filt[3] = st.d_omega_filt[3] + ad * (raw_dz - st.d_omega_filt[3])

  local kp_rp = pget("KP_RATE")
  local ki_rp = pget("KI_RATE")
  local kd_rp = pget("KD_RATE")
  local kp_ry = kp_rp * 0.913
  local ki_ry = ki_rp * 0.714
  local kd_ry = kd_rp * 0.885
  local sched = 1.0 + pget("SPD_SCH") * math.min(6.0, math.abs(st.u_est))

  st.rate_int_y = clamp(st.rate_int_y + ey * dt, -2.0, 2.0)
  st.rate_int_z = clamp(st.rate_int_z + ez * dt, -2.0, 2.0)

  local tx = 2.8 * ex - 0.14 * st.d_omega_filt[1]
  local ty = sched * (kp_rp * ey - kd_rp * st.d_omega_filt[2]) + ki_rp * st.rate_int_y
  local tz = sched * (kp_ry * ez - kd_ry * st.d_omega_filt[3]) + ki_ry * st.rate_int_z

  -- Hydrostatic BG feedforward: pre-cancel r_cb x f_b so sustained dives need zero integrator windup
  if bg_ff then
    local bdx, bdy, bdz = body_down_from_quat(qw, qx, qy, qz)
    local fbx = -B_BUOY * bdx
    local fby = -B_BUOY * bdy
    local fbz = -B_BUOY * bdz
    local tbg_x = R_CB_Y * fbz - R_CB_Z * fby
    local tbg_y = R_CB_Z * fbx - R_CB_X * fbz
    tx = tx - tbg_x
    ty = ty - tbg_y
  end

  -- Forward-speed tether pitch-trim feedforward (cancels dorsal/tail shackle drag nose-up torque)
  if teth_ff then
    local arm_z = pget("TETH_Z")
    local dq_teth = 0.5 * RHO_SW * TETH_CF_AX * (PI * TETH_D_M * TETH_DRAG_LEN_M)
    local fx_teth = -dq_teth * math.abs(st.u_est) * st.u_est
    local tau_teth_y = arm_z * fx_teth
    ty = ty - tau_teth_y
  end

  return tx, ty, tz
end

-- ---- Main 50 Hz Deterministic Control Loop ----
local function update_inner()
  if not st.inited then
    probe_capabilities()
    st.last_ms = millis()
    local _, init_p, init_y = read_euler_rad()
    local init_d, _, _ = read_depth_and_vz(0.02, 0.0, 0.0)
    reset_integrators(init_p, init_y, init_d)
    st.prev_depth = init_d
    st.inited = true
    write_all_neutral()
    -- Verify SERVO1..4_FUNCTION = 94..97 so misconfigured eeprom.bin is caught immediately!
    local ok_f, ch1 = pcall(function() return SRV_Channels:find_channel(94) end)
    if (not ok_f) or (type(ch1) ~= "number") then
      send_status(3, "SQUID ERR: SERVO1_FUNCTION != 94 (re-run with --wipe)")
    else
      send_status(6, "SQUID V8.6 LUA CTRL READY (ANGLE_HOLD, SERVO1-4=94..97)")
    end
    return
  end

  local now_ms = millis()
  local dt = clamp((now_ms - st.last_ms):tofloat() * 0.001, 0.005, 0.10)
  st.last_ms = now_ms
  st.tick = st.tick + 1

  -- Read attitude, gyro, depth, battery
  local roll, pitch, yaw = read_euler_rad()
  local gyro  = ahrs:get_gyro()
  local gx    = (gyro and type(gyro) == "userdata") and gyro:x() or 0.0
  local gy    = (gyro and type(gyro) == "userdata") and gyro:y() or 0.0
  local gz    = (gyro and type(gyro) == "userdata") and gyro:z() or 0.0
  local depth_m, vz_ned, _ = read_depth_and_vz(dt, st.prev_depth, st.vz_filt)
  st.prev_depth = depth_m
  st.vz_filt    = vz_ned

  local v_pack = V_NOM
  if battery ~= nil then
    local bv = battery:voltage(0)
    -- Only trust battery monitor if in 12S LiPo range (>28V); ignores 3S SITL default 12.6V!
    if type(bv) == "number" and bv > 28.0 then v_pack = bv end
  end

  -- Check arming & emergency bilge leak cutoff (CH11 > 1750)
  local armed = arming:is_armed()
  local pwm11 = get_rc_pwm(11)
  local bilge_leak = (pwm11 ~= nil and pwm11 > 1750)
  if bilge_leak and not st.was_leak then
    send_status(2, "SQUID: BILGE LEAK DETECTED - EMERGENCY MOTOR CUTOFF!")
  elseif (not bilge_leak) and st.was_leak then
    send_status(6, "SQUID: Bilge leak flag cleared")
  end
  st.was_leak = bilge_leak

  if (not armed) or bilge_leak then
    write_all_neutral()
    reset_integrators(pitch, yaw, depth_m)
    st.u_est = st.u_est * math.max(0.0, 1.0 - 2.0 * dt)
    if st.was_armed and not armed then
      send_status(6, "SQUID: Disarmed - outputs neutral 1500us")
    end
    st.was_armed = armed
    -- Stream live status at 5 Hz even while disarmed so 3D HUD stays synced
    if has_named_float and (st.tick % 10 == 0) then
      pcall(function()
        gcs:send_named_float("SQ_PIT", st.pitch_hold * RAD2DEG)
        gcs:send_named_float("SQ_YAW", st.yaw_hold * RAD2DEG)
        gcs:send_named_float("SQ_MOD", decode_mode())
      end)
    end
    return
  end

  if not st.was_armed then
    reset_integrators(pitch, yaw, depth_m)
    st.was_armed = true
    send_status(6, "SQUID: ARMED - Active mode " .. MODE_NAMES[decode_mode()])
  end

  -- Read pilot RC inputs
  local cmd_roll,  _ = read_rc_norm(1, 0.03)
  local cmd_pitch, _ = read_rc_norm(2, 0.03)
  local cmd_heave, _ = read_rc_norm(3, 0.04)
  local cmd_yaw,   _ = read_rc_norm(4, 0.03)
  local cmd_surge, _ = read_rc_norm(5, 0.03)

  local mode_id = decode_mode()
  local cav_guard, bg_ff, teth_ff, bank_turn = decode_feature_flags()

  -- CH8 > 1750 snaps Angle-Hold pitch target cleanly to 0 deg level
  local pwm8 = get_rc_pwm(8)
  if pwm8 ~= nil and pwm8 > 1750 then
    st.pitch_hold = 0.0
  end

  -- CH9 encodes explicit target depth (1000..2000 -> 0..20m); fallback CH3 slews target_depth
  local pwm9 = get_rc_pwm(9)
  if pwm9 ~= nil and pwm9 >= 980 and pwm9 <= 2050 then
    st.target_depth = clamp((pwm9 - 1000.0) / 50.0, 0.2, 20.0)
  elseif math.abs(cmd_heave) > 0.04 then
    st.target_depth = clamp(st.target_depth - cmd_heave * 1.6 * dt, 0.3, 20.0)
  end

  -- Bumpless mode transition into ANGLE_HOLD (locks onto current pitch & yaw!)
  if mode_id ~= st.last_mode then
    if mode_id == 1 then
      st.pitch_hold = clamp(pitch, -75.0 * DEG2RAD, 75.0 * DEG2RAD)
      st.yaw_hold   = wrap_pi(yaw)
    elseif mode_id == 2 then
      st.depth_int = 0.0
    end
    send_status(6, "SQUID: Mode -> " .. MODE_NAMES[mode_id])
    st.last_mode = mode_id
  end

  -- Keep yaw_hold synced when steering yaw in non-ANGLE_HOLD modes
  if mode_id ~= 1 then
    if math.abs(cmd_yaw) > 0.03 then
      st.yaw_hold = wrap_pi(yaw)
      st.last_yaw_nz = true
    elseif st.last_yaw_nz then
      st.yaw_hold = wrap_pi(yaw)
      st.last_yaw_nz = false
    end
  end

  -- Update AM32 eRPM health & speed estimate
  local hcnt = update_erpm_and_health(dt, cmd_surge)

  -- Current attitude quaternion
  local qw, qx, qy, qz = euler_to_quat(roll, pitch, yaw)

  local fx_des, tx_des, ty_des, tz_des = 0.0, 0.0, 0.0, 0.0
  local theta_ref = st.pitch_hold
  local yaw_ref_val = st.yaw_hold

  if mode_id == 5 then
    -- MANUAL: open-loop direct wrench mix
    fx_des = cmd_surge * FX_FULL_N * 0.70
    tx_des = cmd_roll  * 4.5
    ty_des = cmd_pitch * 12.0
    tz_des = cmd_yaw   * 12.0
    theta_ref = pitch
    yaw_ref_val = yaw

  elseif mode_id == 4 then
    -- ACRO: direct body-rate FPV control
    local wx_r = cmd_roll  * 120.0 * DEG2RAD
    local wy_r = cmd_pitch * 110.0 * DEG2RAD
    local wz_r = cmd_yaw   * 120.0 * DEG2RAD
    fx_des = cmd_surge * FX_FULL_N * 0.90
    tx_des, ty_des, tz_des = rate_loop(wx_r, wy_r, wz_r, gx, gy, gz, qw, qx, qy, qz, dt, bg_ff, teth_ff)
    theta_ref = pitch
    yaw_ref_val = yaw

  else
    -- Cascaded Quaternion Attitude Modes: ANGLE_HOLD (1), DEPTH_CRUISE (2), STABILIZE (3)
    local phi_ref = 0.0
    local q_ff = 0.0
    local r_ff = 0.0
    local hold_yaw = true
    fx_des = cmd_surge * FX_FULL_N * 0.92

    if mode_id == 1 then
      -- ANGLE_HOLD: Roll self-levels to 0 deg; Pitch & Yaw slew persistent locked targets!
      local max_p = 75.0 * DEG2RAD
      local p_dps = pget("PITCH_DPS") * DEG2RAD
      local y_dps = pget("YAW_DPS") * DEG2RAD
      if math.abs(cmd_pitch) > 0.03 then
        st.pitch_hold = clamp(st.pitch_hold + cmd_pitch * p_dps * dt, -max_p, max_p)
        q_ff = cmd_pitch * p_dps
      end
      if math.abs(cmd_yaw) > 0.03 then
        st.yaw_hold = wrap_pi(st.yaw_hold + cmd_yaw * y_dps * dt)
        r_ff = cmd_yaw * y_dps
      end
      theta_ref   = st.pitch_hold
      yaw_ref_val = st.yaw_hold
      if bank_turn and math.abs(cmd_roll) < 0.05 then
        phi_ref = clamp(0.22 * math.max(0.0, st.u_est) * r_ff, -28.0 * DEG2RAD, 28.0 * DEG2RAD)
      else
        phi_ref = cmd_roll * 45.0 * DEG2RAD
      end

    elseif mode_id == 2 then
      -- DEPTH_CRUISE: Reverse-safe pitch-to-depth hold with vertical velocity damping
      local z_err = st.target_depth - depth_m
      st.depth_int = clamp(st.depth_int + z_err * dt, -5.0, 5.0)
      local flow_sign = (cmd_surge < -0.08 and st.u_est < -0.10) and -1.0 or 1.0
      local vz_ref = clamp(pget("KP_DEP") * z_err + 0.14 * st.depth_int, -1.8, 1.8)
      local v_denom = math.max(math.abs(st.u_est), 0.90)
      local vz_cmd = vz_ref + 0.35 * (vz_ref - vz_ned)
      local max_pit = 48.0 * DEG2RAD
      theta_ref = clamp(-flow_sign * math.atan(vz_cmd, v_denom), -max_pit, max_pit)

      -- Gentle forward assist for positive buoyancy / active diving
      local net_buoy = B_BUOY - W_GRAV
      local need_assist = (math.abs(z_err) > 0.18) or (net_buoy > 1.5 and math.abs(cmd_surge) < 0.05)
      local surge_eff = cmd_surge
      if flow_sign > 0.0 and need_assist then
        local min_surge = math.min(0.24, 0.06 + 0.07 * math.abs(z_err))
        if min_surge > surge_eff then surge_eff = min_surge end
      end
      fx_des = surge_eff * FX_FULL_N * 0.92
      if math.abs(cmd_yaw) > 0.03 then
        r_ff = cmd_yaw * 105.0 * DEG2RAD
        hold_yaw = false
        yaw_ref_val = yaw
      else
        yaw_ref_val = st.yaw_hold
      end
      phi_ref = cmd_roll * 45.0 * DEG2RAD

    else
      -- STABILIZE: classic self-leveling pitch & roll springs back to 0 deg
      theta_ref = cmd_pitch * 65.0 * DEG2RAD
      if math.abs(cmd_yaw) > 0.03 then
        r_ff = cmd_yaw * 110.0 * DEG2RAD
        hold_yaw = false
        yaw_ref_val = yaw
      else
        yaw_ref_val = st.yaw_hold
      end
      if bank_turn and math.abs(cmd_roll) < 0.05 then
        phi_ref = clamp(0.22 * math.max(0.0, st.u_est) * r_ff, -28.0 * DEG2RAD, 28.0 * DEG2RAD)
      else
        phi_ref = cmd_roll * 45.0 * DEG2RAD
      end
    end

    -- Quaternion attitude error: q_err = conj(q_est) * q_ref (shortest path on S^3)
    local rw, rx, ry, rz = euler_to_quat(phi_ref, theta_ref, yaw_ref_val)
    local ew, ex, ey, ez = quat_mul(qw, -qx, -qy, -qz, rw, rx, ry, rz)
    if ew < 0.0 then
      ex, ey, ez = -ex, -ey, -ez
    end
    local kp_ap = pget("KP_ATT")
    local kp_ay = kp_ap * 0.80
    local max_w = 150.0 * DEG2RAD
    local wx_r = clamp(4.6 * (2.0 * ex), -max_w, max_w)
    local wy_r = clamp(kp_ap * (2.0 * ey) + q_ff, -max_w, max_w)
    local wz_r = hold_yaw and clamp(kp_ay * (2.0 * ez) + r_ff, -max_w, max_w) or clamp(r_ff, -max_w, max_w)

    tx_des, ty_des, tz_des = rate_loop(wx_r, wy_r, wz_r, gx, gy, gz, qw, qx, qy, qz, dt, bg_ff, teth_ff)
  end

  -- Priority-ordered allocation + quadratic thrust -> bidirectional DShot/PWM
  local dshot, roll_shed, saturated = allocate_thrusters(
    fx_des, tx_des, ty_des, tz_des, hcnt, st.u_est, depth_m, v_pack, cav_guard
  )

  -- Periodic AM32 spin-recovery probe for faulted motors (real eRPM mode)
  if st.esc_telem_seen then
    for i = 1, 4 do
      if st.health[i] == 0 and (st.probe_timers[i] % 1.4) >= 1.15 then
        dshot[i] = 0.18
      end
    end
  end

  -- Conditional anti-windup decay when saturated
  if saturated then
    local decay = math.max(0.0, 1.0 - 4.0 * dt)
    st.rate_int_y = st.rate_int_y * decay
    st.rate_int_z = st.rate_int_z * decay
  end

  -- Output integer 1100..1900 us PWM to Script1..Script4 (SERVO1..4_FUNCTION = 94..97)
  for i = 1, 4 do
    st.last_dshot[i] = dshot[i]
    local pwm = clamp(math.floor(PWM_MID + dshot[i] * 400.0 + 0.5), PWM_MIN, PWM_MAX)
    SRV_Channels:set_output_pwm(SERVO_FUNCS[i], pwm)
  end

  -- Stream live Lua HUD targets over MAVLink NAMED_VALUE_FLOAT (~10 Hz)
  if has_named_float and (st.tick % 5 == 0) then
    pcall(function()
      gcs:send_named_float("SQ_PIT",  theta_ref * RAD2DEG)
      gcs:send_named_float("SQ_YAW",  yaw_ref_val * RAD2DEG)
      gcs:send_named_float("SQ_MOD",  mode_id)
      gcs:send_named_float("SQ_SHED", roll_shed)
      gcs:send_named_float("SQ_HLTH", hcnt)
    end)
  end

  -- Write custom SQID DataFlash message into ArduSub .bin log (~10 Hz)
  if has_logger and (st.tick % 5 == 0) then
    pcall(function()
      logger:write(
        "SQID",
        "Mode,PRef,Pit,YRef,Yaw,Dep,DTgt,Shed,Hlth",
        "Bffffffff",
        mode_id,
        theta_ref * RAD2DEG,
        pitch * RAD2DEG,
        yaw_ref_val * RAD2DEG,
        yaw * RAD2DEG,
        depth_m,
        st.target_depth,
        roll_shed,
        hcnt
      )
    end)
  end

end

local last_err_tick = -1000
function update()
  local ok, err = pcall(update_inner)
  if not ok then
    pcall(write_all_neutral)
    if (st.tick - last_err_tick) >= 100 then
      last_err_tick = st.tick
      send_status(3, "SQUID LUA ERR: " .. tostring(err))
    end
    st.tick = st.tick + 1
  end
  return update, LOOP_MS
end

-- Register SQID_* custom parameters and immediately set 1500us neutral at script load time
init_params()
pcall(write_all_neutral)
return update, 50
