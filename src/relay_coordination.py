from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "outputs"

# IEEE C37.112 curve constants: (A, B, p)
IEEE_CURVES = {
    "MI": (0.0515, 0.1140, 0.02),  # Moderately Inverse
    "VI": (19.61, 0.4910, 2.0),  # Very Inverse
    "EI": (28.2, 0.1217, 2.0),  # Extremely Inverse
}


def ieee_51_trip_time(
    current: np.ndarray | float,
    pickup: float,
    tds: float,
    curve: str = "VI",
) -> np.ndarray:
    """
    Calculate IEEE C37.112 inverse-time overcurrent (Device 51) trip time.
    """
    if curve not in IEEE_CURVES:
        raise ValueError(f"Unknown curve '{curve}'. Choose from {list(IEEE_CURVES)}")

    A, B, p = IEEE_CURVES[curve]
    i_arr = np.atleast_1d(np.asarray(current, dtype=float))
    M = i_arr / pickup

    trip_time = np.full_like(M, np.inf, dtype=float)
    tripping = M > 1.0
    trip_time[tripping] = tds * ((A / (M[tripping] ** p - 1.0)) + B)
    return trip_time


def apply_device_50(
    current: np.ndarray | float,
    t_51: np.ndarray,
    inst_pickup: float,
    inst_time: float = 0.05,
) -> np.ndarray:
    """
    Overlay Device 50 (instantaneous) onto a Device 51 trip-time array.
    """
    i_arr = np.atleast_1d(np.asarray(current, dtype=float))
    return np.where(i_arr >= inst_pickup, inst_time, t_51)


def solve_min_tds(
    i_fault: float,
    t_downstream: float,
    pickup_upstream: float,
    cti_req: float = 0.30,
    curve: str = "VI",
    step: float = 0.05,
) -> float:
    """
    Solve for the minimum upstream TDS to meet a required CTI at one fault current,
    rounded up to the nearest standard dial increment (step).
    """
    if curve not in IEEE_CURVES:
        raise ValueError(f"Unknown curve '{curve}'. Choose from {list(IEEE_CURVES)}")

    A, B, p = IEEE_CURVES[curve]
    m_up = i_fault / pickup_upstream
    if m_up <= 1.0:
        raise ValueError(
            f"Fault current ({i_fault} A) must exceed upstream pickup ({pickup_upstream} A)."
        )

    curve_factor = (A / (m_up**p - 1.0)) + B
    td_exact = (t_downstream + cti_req) / curve_factor
    return float(np.ceil(td_exact / step) * step)


if __name__ == "__main__":
    # Current sweep from 100 A to 20,000 A (12.47 kV base)
    I_sweep = np.logspace(np.log10(100), np.log10(20_000), 1000)

    # Transformer nameplate parameters (20 MVA, 69 / 12.47 kV)
    S_TX_MVA = 20.0
    V_HV_KV = 69.0
    V_LV_KV = 12.47
    TURNS_RATIO = V_HV_KV / V_LV_KV  # ~5.533

    I_FL_HV = (S_TX_MVA * 1e3) / (np.sqrt(3) * V_HV_KV)  # ~167.35 A
    I_FL_LV = (S_TX_MVA * 1e3) / (np.sqrt(3) * V_LV_KV)  # ~925.98 A

    # Coordination requirement & fault level
    cti_req = 0.30
    I_fault_max = 12_345

    # Feeder 50/51 settings (Primary, 600:5 CT)
    feeder_pickup = 400
    feeder_tds = 1.5
    feeder_inst_pickup = 4500  # Device 50 pickup (A)
    inst_clearing_time = 0.05  # Relay + breaker clearing time (s)
    I_below_50 = feeder_inst_pickup - 1  # 4,499 A

    # Main 51 pickup (Secondary Main, 1200:5 CT)
    main_pickup = 1200

    # Transformer Primary 51-P pickup (69 kV side, 300:5 CT) reflected to 12.47 kV base
    primary_pickup_hv = 270.0  # 4.5 A secondary on 300:5 CT
    primary_pickup_lv = primary_pickup_hv * TURNS_RATIO  # ~1,494.0 A reflected

    # --- Step 1: Evaluate Feeder trip times at both check points ---
    t_f_bus = apply_device_50(
        I_fault_max,
        ieee_51_trip_time(I_fault_max, feeder_pickup, feeder_tds, curve="VI"),
        feeder_inst_pickup,
        inst_clearing_time,
    )[0]
    t_f_below = ieee_51_trip_time(I_below_50, feeder_pickup, feeder_tds, curve="VI")[0]

    # --- Step 2: Automatically solve for Main 51 TDS ---
    td_m_at_bus = solve_min_tds(I_fault_max, t_f_bus, main_pickup, cti_req=cti_req)
    td_m_below_50 = solve_min_tds(I_below_50, t_f_below, main_pickup, cti_req=cti_req)
    main_tds = max(td_m_at_bus, td_m_below_50)

    t_m_bus = ieee_51_trip_time(I_fault_max, main_pickup, main_tds, curve="VI")[0]
    t_m_below = ieee_51_trip_time(I_below_50, main_pickup, main_tds, curve="VI")[0]

    # --- Step 3: Automatically solve for 69 kV Primary 51-P TDS ---
    primary_tds = solve_min_tds(
        I_fault_max, t_m_bus, primary_pickup_lv, cti_req=cti_req
    )
    t_p_bus = ieee_51_trip_time(
        I_fault_max, primary_pickup_lv, primary_tds, curve="VI"
    )[0]

    # --- Step 4: Compute full curves ---
    t_feeder_51 = ieee_51_trip_time(I_sweep, feeder_pickup, feeder_tds, curve="VI")
    t_feeder = apply_device_50(
        I_sweep, t_feeder_51, feeder_inst_pickup, inst_clearing_time
    )
    t_main = ieee_51_trip_time(I_sweep, main_pickup, main_tds, curve="VI")
    t_primary = ieee_51_trip_time(I_sweep, primary_pickup_lv, primary_tds, curve="VI")

    # --- Step 5: ANSI C57.109 Thermal Damage Curve & Magnetizing Inrush ---
    i_dmg = np.logspace(np.log10(2.0 * I_FL_LV), np.log10(12.5 * I_FL_LV), 200)
    t_dmg = 1250.0 / ((i_dmg / I_FL_LV) ** 2)

    i_inrush = 8.0 * I_FL_LV  # ~7,408 A (8x FLC magnetizing inrush)
    t_inrush = 0.10

    # --- Step 6: Verify CTI, Inrush, and Thermal Damage Margins ---
    cti_m_f_bus = t_m_bus - t_f_bus
    cti_m_f_below = t_m_below - t_f_below
    cti_p_m_bus = t_p_bus - t_m_bus

    t_m_at_inrush = ieee_51_trip_time(i_inrush, main_pickup, main_tds, curve="VI")[0]
    t_p_at_inrush = ieee_51_trip_time(
        i_inrush, primary_pickup_lv, primary_tds, curve="VI"
    )[0]
    t_tx_dmg_at_bus = 1250.0 / ((I_fault_max / I_FL_LV) ** 2)

    print("=== SUBSTATION RELAY COORDINATION SUMMARY ===")
    print(
        f"Transformer FLC          : {I_FL_HV:.2f} A (69 kV) | {I_FL_LV:.1f} A (12.47 kV)"
    )
    print(
        f"51-P Reflected Pickup    : {primary_pickup_hv:.1f} A HV -> {primary_pickup_lv:.1f} A LV"
    )
    print(
        f"Auto-Sized TDS           : Main 51 = {main_tds:.2f} | Primary 51-P = {primary_tds:.2f}"
    )

    print(f"\nAt {I_fault_max:,} A (3-phase bus fault):")
    print(f"  50/51-F1 trip time     : {t_f_bus:.3f} s")
    print(
        f"  51-M trip time         : {t_m_bus:.3f} s  | CTI (M/F) = {cti_m_f_bus:.3f} s  ({'PASS' if cti_m_f_bus >= cti_req else 'FAIL'})"
    )
    print(
        f"  51-P trip time         : {t_p_bus:.3f} s  | CTI (P/M) = {cti_p_m_bus:.3f} s  ({'PASS' if cti_p_m_bus >= cti_req else 'FAIL'})"
    )

    print(f"\nAt {I_below_50:,} A (just below Feeder 50 pickup):")
    print(
        f"  51-F1 / 51-M CTI       : {cti_m_f_below:.3f} s  ({'PASS' if cti_m_f_below >= cti_req else 'FAIL'})"
    )

    print("\n=== TRANSFORMER PROTECTION CHECKS ===")
    print(
        f"Inrush ({i_inrush:,.0f} A @ {t_inrush:.2f} s) : "
        f"51-M={t_m_at_inrush:.3f} s ({'PASS' if t_m_at_inrush > t_inrush else 'FAIL'}) | "
        f"51-P={t_p_at_inrush:.3f} s ({'PASS' if t_p_at_inrush > t_inrush else 'FAIL'})"
    )
    print(
        f"C57.109 @ {I_fault_max:,} A      : Limit={t_tx_dmg_at_bus:.3f} s vs "
        f"51-P={t_p_bus:.3f} s ({'PASS' if t_p_bus < t_tx_dmg_at_bus else 'FAIL'})"
    )

    # Plot log-log Time-Current Curve (TCC)
    fig, ax = plt.subplots(figsize=(9.5, 6.8))
    ax.loglog(
        I_sweep,
        t_feeder,
        label=f"50/51-F1 Feeder (VI, Ip={feeder_pickup} A, TDS={feeder_tds}, 50={feeder_inst_pickup} A)",
        linewidth=2,
        color="#1f77b4",
    )
    ax.loglog(
        I_sweep,
        t_main,
        label=f"51-M Main Secondary (VI, Ip={main_pickup} A, Auto TDS={main_tds:.2f})",
        linewidth=2,
        color="#2ca02c",
    )
    ax.loglog(
        I_sweep,
        t_primary,
        label=f"51-P Primary 69 kV (VI, Ip={primary_pickup_lv:.0f} A ref, Auto TDS={primary_tds:.2f})",
        linewidth=2,
        color="#d62728",
    )
    ax.loglog(
        i_dmg,
        t_dmg,
        linestyle="--",
        color="black",
        linewidth=2,
        label="ANSI C57.109 Transformer Thermal Damage Limit",
    )
    ax.scatter(
        [i_inrush],
        [t_inrush],
        color="darkorange",
        s=85,
        zorder=5,
        label=f"Magnetizing Inrush (8x FLC = {i_inrush:,.0f} A @ {t_inrush:.2f} s)",
    )
    ax.axvline(
        I_fault_max,
        color="gray",
        linestyle="--",
        label=f"Max 3 phase Fault ({I_fault_max:,} A)",
    )
    ax.axvline(
        feeder_inst_pickup,
        color="purple",
        linestyle=":",
        label=f"Feeder 50 Pickup ({feeder_inst_pickup:,} A)",
    )

    ax.set_xlim(200, 20_000)
    ax.set_ylim(0.01, 100)
    ax.set_xlabel("Current (Primary Amps @ 12.47 kV Base)")
    ax.set_ylabel("Operating Time (Seconds)")
    ax.set_title(
        "69 kV / 12.47 kV Substation Overcurrent TCC (50/51-F1, 51-M, 51-P + C57.109)"
    )
    ax.grid(True, which="both", linestyle=":", alpha=0.7)
    ax.legend(fontsize=8.2, loc="lower left")
    plt.tight_layout()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    plt.savefig(OUTPUT_DIR / "tcc_coordination_curve.png", dpi=300)
    feeder_ctr = 600 / 5
    main_ctr = 1200 / 5
    primary_ctr = 300 / 5

    schedule_rows = [
        {
            "ANSI_Device": "50/51-F1",
            "Location": "12.47 kV Feeder 1 Breaker",
            "Voltage_Base_kV": V_LV_KV,
            "CT_Ratio": "600:5",
            "Curve_Type": "IEEE VI (C37.112)",
            "Pickup_51_Primary_A": feeder_pickup,
            "Pickup_51_Secondary_A": round(feeder_pickup / feeder_ctr, 2),
            "TDS": round(feeder_tds, 2),
            "Pickup_50_Primary_A": feeder_inst_pickup,
            "Pickup_50_Secondary_A": round(feeder_inst_pickup / feeder_ctr, 2),
            "Trip_Time_at_12345A_s": round(float(t_f_bus), 3),
            "CTI_Margin_Bus_Fault_s": "N/A (Primary)",
            "CTI_Margin_4499A_s": "N/A (Primary)",
            "Status": "BASELINE",
        },
        {
            "ANSI_Device": "51-M",
            "Location": "12.47 kV Main Secondary Breaker",
            "Voltage_Base_kV": V_LV_KV,
            "CT_Ratio": "1200:5",
            "Curve_Type": "IEEE VI (C37.112)",
            "Pickup_51_Primary_A": main_pickup,
            "Pickup_51_Secondary_A": round(main_pickup / main_ctr, 2),
            "TDS": round(main_tds, 2),
            "Pickup_50_Primary_A": "Disabled",
            "Pickup_50_Secondary_A": "Disabled",
            "Trip_Time_at_12345A_s": round(float(t_m_bus), 3),
            "CTI_Margin_Bus_Fault_s": round(float(cti_m_f_bus), 3),
            "CTI_Margin_4499A_s": round(float(cti_m_f_below), 3),
            "Status": "PASS"
            if (cti_m_f_bus >= cti_req and cti_m_f_below >= cti_req)
            else "FAIL",
        },
        {
            "ANSI_Device": "51-P",
            "Location": "69 kV Transformer Primary Breaker",
            "Voltage_Base_kV": V_HV_KV,
            "CT_Ratio": "300:5",
            "Curve_Type": "IEEE VI (C37.112)",
            "Pickup_51_Primary_A": round(primary_pickup_hv, 1),
            "Pickup_51_Secondary_A": round(primary_pickup_hv / primary_ctr, 2),
            "TDS": round(primary_tds, 2),
            "Pickup_50_Primary_A": "Disabled",
            "Pickup_50_Secondary_A": "Disabled",
            "Trip_Time_at_12345A_s": round(float(t_p_bus), 3),
            "CTI_Margin_Bus_Fault_s": round(float(cti_p_m_bus), 3),
            "CTI_Margin_4499A_s": "N/A",
            "Status": "PASS" if cti_p_m_bus >= cti_req else "FAIL",
        },
    ]
    df_schedule = pd.DataFrame(schedule_rows)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    df_schedule.to_csv(OUTPUT_DIR / "relay_settings_schedule.csv", index=False)
