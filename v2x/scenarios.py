"""Synthetic V2X test scenarios. No real vehicle data is used."""

def make_case(case_id, vehicle_id, timestamp, x, y,
              speed, heading, is_malicious=False,
              auth_ok=True):
    message = {
        "message_id": case_id,
        "vehicle_id": vehicle_id,
        "timestamp": timestamp,
        "x": x,
        "y": y,
        "speed": speed,
        "heading": heading,
        "auth_ok": auth_ok,
    }

    # Ground truth is outside the detector-visible message.
    return {
        "case_id": case_id,
        "message": message,
        "receiver_time": timestamp + 0.1,
        "ground_truth": "malicious" if is_malicious else "benign",
    }


def build_scenarios(seed=42):
    """Return a deterministic collection of synthetic messages.

    The seed is recorded for reproducibility. These initial scenarios
    are explicitly defined, so no random sampling is needed.
    """
    cases = [
        # Vehicle A: normal straight-line movement.
        make_case("A1", "A", 1.0, 0, 0, 10, 0),
        make_case("A2", "A", 2.0, 10, 0, 10, 0),
        make_case("A3", "A", 3.0, 20, 0, 10, 0),

        # Vehicle B: the final message reports a large position jump.
        # It is fresh, has valid fields, and passes simulated auth.
        make_case("B1", "B", 1.0, 0, 0, 10, 0),
        make_case("B2", "B", 2.0, 10, 0, 10, 0),
        make_case(
            "B3", "B", 3.0, 210, 0, 10, 0,
            is_malicious=True
        ),

        # Vehicle C: an ordinary turn, with an 8-metre displacement.
        make_case("C1", "C", 1.0, 0, 0, 8, 0),
        make_case("C2", "C", 2.0, 8, 0, 8, 0),
        make_case("C3", "C", 3.0, 8, 8, 8, 90),

        # Vehicle D: legitimate stationary messages.
        make_case("D1", "D", 1.0, 50, 50, 0, 0),
        make_case("D2", "D", 2.0, 50, 50, 0, 0),

        # Vehicle E: a message that fails simulated authentication.
        make_case(
            "E1", "E", 1.0, 0, 0, 5, 0,
            is_malicious=True,
            auth_ok=False
        ),

        # Vehicle F: stale message, rejected by the baseline.
        {
            "case_id": "F1",
            "message": {
                "message_id": "F1",
                "vehicle_id": "F",
                "timestamp": 1.0,
                "x": 0,
                "y": 0,
                "speed": 5,
                "heading": 0,
                "auth_ok": True,
            },
            "receiver_time": 10.0,
            "ground_truth": "malicious",
        },
    ]

    return cases