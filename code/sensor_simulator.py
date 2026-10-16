"""IoT sensor simulator: replaces MAX30102, MQ-3, MPU-6050 and NEO-6M in the prototype (Section 2.3).

Publishes messages in exactly the same format as the real sensor module (Section 2.6),
so it can be swapped for real hardware without changing other components.

Scenarios: normal, fatigue, alcohol, crash, cardiac.
The scenario can be changed at runtime from the dashboard via topic dms/{vehicle_id}/sim/control.

Usage: python sensor_simulator.py [--scenario normal] [--rate 1.0]
"""
import argparse
import logging
import math
import random
import time

from dms import config
from dms.mqtt import MqttBus

log = logging.getLogger("simulator")
SCENARIOS = ("normal", "fatigue", "alcohol", "crash", "cardiac")

# A loop through central Tashkent (lat, lon)
ROUTE = [(41.3111, 69.2797), (41.3165, 69.2490), (41.3270, 69.2285), (41.3385, 69.2340),
         (41.3410, 69.2690), (41.3260, 69.2890), (41.3111, 69.2797)]


def haversine_m(a, b):
    lat1, lon1, lat2, lon2 = map(math.radians, (*a, *b))
    h = math.sin((lat2 - lat1) / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin((lon2 - lon1) / 2) ** 2
    return 2 * 6371000 * math.asin(math.sqrt(h))


class VehicleModel:
    def __init__(self, seed=None):
        self.rng = random.Random(seed)
        self.scenario, self.t_scenario = "normal", time.time()
        self.seg, self.seg_pos = 0, 0.0
        self.speed = 55.0
        self.hr = 72.0
        self.alcohol = 0.02
        self.crashed = False

    def set_scenario(self, name: str):
        if name not in SCENARIOS:
            log.warning("Unknown scenario %s", name)
            return
        log.info("Scenario -> %s", name)
        self.scenario, self.t_scenario = name, time.time()
        self.crashed = False
        if name == "normal":
            self.alcohol = 0.02

    def _advance_gps(self, dt):
        dist = self.speed / 3.6 * dt
        while dist > 0:
            a, b = ROUTE[self.seg], ROUTE[self.seg + 1]
            seg_len = haversine_m(a, b)
            remaining = seg_len * (1 - self.seg_pos)
            if dist < remaining:
                self.seg_pos += dist / seg_len
                dist = 0
            else:
                dist -= remaining
                self.seg, self.seg_pos = (self.seg + 1) % (len(ROUTE) - 1), 0.0
        a, b = ROUTE[self.seg], ROUTE[self.seg + 1]
        return (a[0] + (b[0] - a[0]) * self.seg_pos, a[1] + (b[1] - a[1]) * self.seg_pos)

    def step(self, dt: float) -> dict:
        r, t = self.rng, time.time() - self.t_scenario
        ax, ay, az = r.gauss(0, 0.04), r.gauss(0, 0.04), 1.0 + r.gauss(0, 0.03)

        hr_target, alcohol_target = 72.0, 0.02
        if self.scenario == "fatigue":
            hr_target = max(56.0, 72.0 - t * 0.15)          # gradual decrease of heart rate
        elif self.scenario == "alcohol":
            alcohol_target = min(0.35, 0.02 + t * 0.03)     # rising alcohol vapour concentration
        elif self.scenario == "cardiac":
            hr_target = min(170.0, 80.0 + t * 6.0)          # tachycardia
        elif self.scenario == "crash" and not self.crashed and t > 3:
            self.crashed = True
            ax, ay, az = -5.8 + r.gauss(0, 0.5), 2.1 + r.gauss(0, 0.3), 1.6   # frontal impact ~6 g
            log.info("Crash impulse generated")

        self.hr += (hr_target - self.hr) * 0.2 + r.gauss(0, 1.2)
        self.alcohol += (alcohol_target - self.alcohol) * 0.5 + r.gauss(0, 0.004)
        if self.crashed:
            self.speed = max(0.0, self.speed - 40)
        else:
            target = 60 + 10 * math.sin(time.time() / 40)
            self.speed += (target - self.speed) * 0.1 + r.gauss(0, 1.0)
            if r.random() < 0.03:           # occasional hard braking (must not be detected as a crash)
                ax -= 0.5
        lat, lon = self._advance_gps(dt)
        return {
            "ts": time.time(), "vehicle_id": config.VEHICLE_ID, "scenario": self.scenario,
            "heart_rate": round(self.hr, 1),
            "alcohol_mg_l": round(max(self.alcohol, 0.0), 3),
            "accel_g": {"x": round(ax, 3), "y": round(ay, 3), "z": round(az, 3)},
            "gps": {"lat": round(lat, 6), "lon": round(lon, 6), "speed_kmh": round(max(self.speed, 0), 1)},
        }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", default="normal", choices=SCENARIOS)
    ap.add_argument("--rate", type=float, default=1.0, help="messages per second")
    ap.add_argument("--vehicle-id", default=config.VEHICLE_ID)
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(message)s")

    model = VehicleModel()
    model.set_scenario(args.scenario)
    bus = MqttBus(f"sensors-{args.vehicle_id}")
    bus.subscribe(config.topic("sim/control", args.vehicle_id),
                  lambda _t, p: model.set_scenario(p.get("scenario", "") if isinstance(p, dict) else str(p)))
    bus.connect()
    dt = 1.0 / args.rate
    try:
        while True:
            msg = model.step(dt)
            msg["vehicle_id"] = args.vehicle_id
            bus.publish(config.topic("sensors", args.vehicle_id), msg, qos=0)
            time.sleep(dt)
    except KeyboardInterrupt:
        pass
    finally:
        bus.close()


if __name__ == "__main__":
    main()
