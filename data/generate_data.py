"""Generate synthetic ISP NOC incidents. No real customer, employer or network data is used."""
import csv
import random
from pathlib import Path

TEAMS = {
    "Core_IP": (["core router", "edge router", "route reflector"],
                ["BGP session flapping", "OSPF adjacency down", "prefix count dropped on upstream peer",
                 "high CPU on routing engine", "MPLS LSP down", "IPv6 routes not advertised"]),
    "Broadband": (["BNG", "OLT", "DSLAM"],
                  ["PPPoE sessions dropping", "subscribers unable to authenticate", "DHCPv6 prefix delegation failing",
                   "ONT offline in bulk", "RADIUS timeout for subscribers", "slow speed complaints from one exchange"]),
    "Transport": (["DWDM node", "microwave link", "aggregation switch"],
                  ["loss of signal on fibre", "optical power below threshold", "CRC errors increasing",
                   "link down between sites", "protection switch triggered", "suspected fibre cut"]),
    "Enterprise": (["customer CPE", "leased line", "VPN PE router"],
                   ["enterprise VPN unreachable", "public IP not reachable for customer", "leased line packet loss",
                    "static route missing for business customer", "SLA latency breach", "reverse DNS request failing"]),
    "Security_GSOC": (["firewall", "DNS resolver", "edge router"],
                      ["volumetric DDoS suspected", "repeated failed admin logins", "unexpected configuration change",
                       "DNS amplification traffic", "possible BGP prefix hijack", "malware beaconing from subnet"]),
}
# Symptoms that several teams see, so the problem is not trivially separable.
SHARED = ["high latency reported", "intermittent packet loss", "device unreachable from NMS",
          "interface flapping", "traffic drop on graph"]
EXTRA = ["since morning", "after maintenance window", "reported by monitoring", "multiple tickets raised",
         "no recent change noted", "issue is intermittent", "impacting one region"]


def make_row(i, rng):
    team = rng.choice(list(TEAMS))
    devices, symptoms = TEAMS[team]
    shared_case = rng.random() < 0.15
    symptom = rng.choice(SHARED if shared_case else symptoms)
    text = f"{symptom} {rng.choice(EXTRA)}"
    if not shared_case and rng.random() < 0.20:
        text += f"; also {rng.choice(SHARED)}"
    device = rng.choice(devices)
    if rng.random() < 0.08:  # wrong or vague device field, as happens in real tickets
        device = rng.choice([d for t in TEAMS.values() for d in t[0]])
    segment = "enterprise" if team == "Enterprise" else rng.choice(["residential", "enterprise", "internal"])
    affected = rng.randint(1, 30) if team == "Enterprise" else rng.randint(1, 5000)
    if rng.random() < 0.03:  # mis-routed historical tickets (label noise)
        team = rng.choice(list(TEAMS))
    return {"incident_id": f"SYN-{i:05d}", "description": text, "device_role": device,
            "customer_segment": segment, "affected_users": affected, "team": team}


def main(rows=4000, seed=42, out=Path(__file__).with_name("incidents.csv")):
    rng = random.Random(seed)
    records = [make_row(i, rng) for i in range(1, rows + 1)]
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=records[0].keys())
        writer.writeheader()
        writer.writerows(records)
    print(f"wrote {rows} rows to {out}")


if __name__ == "__main__":
    main()
