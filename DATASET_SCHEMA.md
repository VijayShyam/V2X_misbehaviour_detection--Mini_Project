# VeReMi NextGen Schema (Verified)

Verified against the local `data/raw/` archives (`InTAS_highway_2` subset) and the official VeReMi NextGen documentation (`https://veremi-dataset.github.io/veremi-nextgen/`, Zenodo record `19665762`, `https://github.com/VeReMi-dataset/VeReMi-NextGen`).

## Directory Structure (`data/raw/`)

- Benign scenario: `InTAS_highway_2/{Train,Validation,Test}/InTAS_highway_2.zip`
- Attack scenarios (each with `{Train,Validation,Test}/InTAS_highway_2_<attack>.zip`):
  - `InTAS_highway_2_constantPositionOffset`
  - `InTAS_highway_2_constantSpeedOffset`
  - `InTAS_highway_2_feignedBraking` (note: `InTAS_highway_2_feignedBraking (1)` is a byte-identical duplicate)
  - `InTAS_highway_2_randomPositionOffset`
  - `InTAS_highway_2_reversedHeading`
- Official ground-truth files:
  - `InTAS_highway_2_Train_groundTruth.json` (19,186 unique transmitted messages)
  - `InTAS_highway_2_Validation_groundTruth.json` (7,023 unique transmitted messages)
  - `InTAS_highway_2_Test_ground_truth.json` (18,892 unique transmitted messages)

Inside each `.zip`, per-receiver JSON files are named `veh_<receiver_id>.json` (e.g., `veh_4079.json`), each containing a JSON array of received CAM/BSM records.

## Verified Field Mapping

| Logical Field | Raw Path / Source | Type in Benign | Type in Attack Logs | Unit / Semantics |
|---|---|---|---|---|
| `message_id` | `messageID` | `str` (digits) | `int` | Transmitted message ID |
| `sender_id` | `sender_id` | `str` (`veh_XXXX`) | `str` (`veh_XXXX`) | True simulator vehicle ID |
| `pseudonym` | `sender_alias` | `str` (digits) | `int` | Broadcast pseudonym/alias |
| `receiver_id` | Filename stem (`veh_XXXX`) | `str` | `str` | Receiving vehicle ID |
| `send_time_ns` | `sendTime` | `str` (int ns) | `int` | Simulation send timestamp (nanoseconds, 1 Hz) |
| `receive_time_ns` | `rcvTime` | `str` (int ns) | `int` | Simulation receive timestamp (nanoseconds) |
| `pos` | `sender.pos` | `str` (`"x,y,z"`) | `str` (`"x,y,z"`) | SUMO UTM Cartesian meters (`z=0.0`) |
| `pos_noise` | `sender.pos_noise` | `str` (`"dx,dy,dz"`) | `str` (`"dx,dy,dz"`) | Sensor position noise (meters) |
| `speed` | `sender.spd` | `str` (float) | `float` | Speed in m/s |
| `acceleration` | `sender.acl` | `str` (float) | `float` | Longitudinal acceleration in m/s^2 |
| `heading` | `sender.hed` | `str` (float) | `float` | Compass degrees (0=North/+y, 90=East/+x, CW) |
| `drivers_profile` | `sender.driversProfile` | `str` | `str` | `NORMAL`, `CAUTIOUS`, `AGGRESSIVE` |
| `attacker` | `attacker` | absent (`0`) | `int` (`0` or `1`) | Ground-truth attack indicator (isolated from detector) |

## Ground-Truth Join Key & Duplicate Reception

- **Official join key**: `(sender_id, int(messageID))` (100% overlap across Train=19,186, Validation=7,023, Test=18,892).
- **Duplicate reception**: A single transmitted message `(sender_id, messageID)` is logged by every neighbor within communication range (e.g., 7,023 unique transmissions produce 17,977 receiver-log observations in Validation).
- **Ground-truth file schema**: Train and Validation GT files nest `sender` and `receiver` objects; `InTAS_highway_2_Test_ground_truth.json` places `pos`, `spd`, `acl`, `hed` at the top level.
