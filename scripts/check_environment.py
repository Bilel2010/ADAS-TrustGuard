"""J01 environment verification; no communication with a physical vehicle."""
from __future__ import annotations

import importlib
import importlib.metadata
import sys
from uuid import uuid4

DEPENDENCIES = {
    "numpy": "numpy", "pandas": "pandas", "scikit-learn": "sklearn",
    "python-can": "can", "cantools": "cantools", "matplotlib": "matplotlib",
    "plotly": "plotly", "streamlit": "streamlit", "pytest": "pytest",
    "joblib": "joblib", "pydantic": "pydantic", "PyYAML": "yaml",
}


def can_smoke() -> None:
    import can
    channel = f"trustguard-j01-{uuid4().hex}"
    # A synthetic frame on two in-process virtual bus instances only.
    with can.Bus(interface="virtual", channel=channel, ignore_config=True) as sender:
        with can.Bus(interface="virtual", channel=channel, ignore_config=True) as receiver:
            sender.send(can.Message(arbitration_id=0x123, data=[1, 2], is_extended_id=False))
            message = receiver.recv(timeout=1.0)
            if message is None or message.arbitration_id != 0x123 or bytes(message.data) != b"\x01\x02":
                raise RuntimeError("Virtual CAN round-trip failed")


def ml_smoke() -> None:
    from sklearn.ensemble import IsolationForest
    model = IsolationForest(n_estimators=8, random_state=42)
    model.fit([[0.0], [0.1], [0.2], [0.3]])
    prediction = model.predict([[0.15]])
    if len(prediction) != 1 or int(prediction[0]) not in {-1, 1}:
        raise RuntimeError("IsolationForest smoke test failed")


def main() -> int:
    failures = []
    print(f"[INFO] Python {sys.version.split()[0]} | {sys.executable}", flush=True)
    if sys.version_info[:2] != (3, 11):
        failures.append("Python 3.11 required")
        print("[FAIL] Python 3.11 required", flush=True)
    else:
        print("[OK] Python version", flush=True)
    for dist, module in DEPENDENCIES.items():
        try:
            importlib.import_module(module)
            print(f"[OK] {dist} {importlib.metadata.version(dist)}", flush=True)
        except Exception as exc:
            failures.append(dist)
            print(f"[FAIL] {dist}: {exc}", flush=True)
    for name, check in [("Virtual CAN", can_smoke), ("IsolationForest", ml_smoke)]:
        try:
            check()
            print(f"[OK] {name} smoke test", flush=True)
        except Exception as exc:
            failures.append(name)
            print(f"[FAIL] {name}: {exc}", flush=True)
    print("[FAIL] " + ", ".join(failures) if failures else "[PASS] J01 environment checks", flush=True)
    return int(bool(failures))


if __name__ == "__main__":
    raise SystemExit(main())
