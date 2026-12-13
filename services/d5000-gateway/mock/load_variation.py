from datetime import datetime

import numpy as np


class LoadVariationModel:
    DAILY_PROFILE = [
        0.65,
        0.60,
        0.58,
        0.57,
        0.58,
        0.62,
        0.72,
        0.85,
        0.95,
        0.97,
        0.98,
        0.96,
        0.92,
        0.88,
        0.86,
        0.88,
        0.90,
        0.97,
        1.00,
        0.98,
        0.92,
        0.85,
        0.78,
        0.70,
    ]
    NOISE_STD = 0.03

    def get_current_load_factor(self) -> float:
        hour = datetime.now().hour
        base = self.DAILY_PROFILE[hour]
        noise = np.random.normal(0, self.NOISE_STD)
        return float(np.clip(base + noise, 0.3, 1.5))

    def apply_to_network(self, net) -> None:
        if len(net.load) == 0:
            return
        factor = self.get_current_load_factor()
        if "p_mw_base" in net.load.columns:
            net.load["p_mw"] = net.load["p_mw_base"] * factor
            net.load["q_mvar"] = net.load["q_mvar_base"] * factor
        else:
            net.load["p_mw_base"] = net.load["p_mw"].copy()
            net.load["q_mvar_base"] = net.load["q_mvar"].copy()
            net.load["p_mw"] = net.load["p_mw"] * factor
            net.load["q_mvar"] = net.load["q_mvar"] * factor
