// Project Squid V8.4 — ArduSub AP_Motors6DOF Custom Axial-Quad Frame (FRAME_CONFIG = 7)
// Body FRD: +X Forward, +Y Starboard, +Z Down | 4x Axial Kort-Shrouded F5085 Thrusters
// Args: (motor_num, roll, pitch, yaw, throttle/heave, forward/surge, lateral/sway, testing_order)
case SUB_FRAME_CUSTOM:
    _frame_class_string = "SQUID_AXIAL_QUAD";
    add_motor_raw_6dof(AP_MOTORS_MOT_1, +1.000f, -1.000f, +1.000f, +0.000f, +1.000f, +0.000f, 1); // T1_UR
    add_motor_raw_6dof(AP_MOTORS_MOT_2, -1.000f, -1.000f, -1.000f, +0.000f, +1.000f, +0.000f, 2); // T2_UL
    add_motor_raw_6dof(AP_MOTORS_MOT_3, +1.000f, +0.779f, -1.000f, +0.000f, +1.000f, +0.000f, 3); // T3_LL
    add_motor_raw_6dof(AP_MOTORS_MOT_4, -1.000f, +0.779f, +1.000f, +0.000f, +1.000f, +0.000f, 4); // T4_LR
    break;
