import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional

DATA_PATH = Path(__file__).with_name("coupons.json")


@dataclass
class Result:
    platform: str
    promo_code: Optional[str]
    promo_discount: float
    bank_code: Optional[str]
    bank_discount: float
    discount: float
    total: float
    tips: List[str] = field(default_factory=list)

    @property
    def label(self) -> str:
        parts = []
        if self.promo_code:
            parts.append(f"{self.promo_code} (-₹{self.promo_discount:.0f})")
        if self.bank_code:
            parts.append(f"{self.bank_code} (-₹{self.bank_discount:.0f})")
        return " + ".join(parts) if parts else "(no coupon)"


def load(path: Path = DATA_PATH) -> list:
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(coupons: list, path: Path = DATA_PATH) -> None:
    with open(path, "w", encoding="utf-8") as f:
        json.dump(coupons, f, indent=2)


def discount_for(c: dict, cart: float, delivery: float) -> Optional[float]:
    if cart < float(c.get("min_order", 0)):
        return None
    t = c.get("type", "").lower()
    val = float(c.get("value", 0))
    if t == "percent":
        d = cart * val / 100.0
        if "cap" in c and c["cap"] is not None:
            d = min(d, float(c["cap"]))
    elif t == "flat":
        d = val
    elif t == "free_delivery":
        d = delivery
    else:
        return None
    return max(0.0, min(d, cart + delivery))


def best_combo(platform: str, cart: float, delivery: float, extra_fees: float, coupons: list) -> Result:
    """Return the lowest-total stackable combo (1 promo + 1 bank/UPI offer) plus threshold-jump tips."""
    base = cart + delivery + extra_fees
    plat_coupons = [c for c in coupons if c.get("platform", "").lower() == platform.lower()]

    promos = []
    banks = []
    for c in plat_coupons:
        d = discount_for(c, cart, delivery)
        if d is None or d <= 0:
            continue
        slot = c.get("stack", "promo").lower()
        if slot == "bank":
            banks.append((c["code"], d))
        else:
            promos.append((c["code"], d))

    best_p = max(promos, key=lambda x: x[1], default=(None, 0.0))
    best_b = max(banks, key=lambda x: x[1], default=(None, 0.0))

    total_disc = min(best_p[1] + best_b[1], cart + delivery)

    # Threshold-jump check: suggest adding a small item if net bill actually drops
    tips = []
    for c in plat_coupons:
        min_ord = float(c.get("min_order", 0))
        if min_ord > cart:
            gap = min_ord - cart
            new_d = discount_for(c, min_ord, delivery) or 0.0
            cur_slot_d = best_b[1] if c.get("stack", "promo").lower() == "bank" else best_p[1]
            net_saving = (new_d - cur_slot_d) - gap
            if net_saving > 0:
                tips.append(
                    f"Add ₹{gap:.0f} to hit ₹{min_ord:.0f} → unlock {c['code']} (save ~₹{net_saving:.0f} net)"
                )

    return Result(
        platform=platform.lower(),
        promo_code=best_p[0],
        promo_discount=best_p[1],
        bank_code=best_b[0],
        bank_discount=best_b[1],
        discount=total_disc,
        total=max(0.0, base - total_disc),
        tips=tips[:1],
    )


def rank_all_single(platform: str, cart: float, delivery: float, extra_fees: float, coupons: list):
    """Return individual valid coupons sorted by lowest total."""
    base = cart + delivery + extra_fees
    out = []
    for c in coupons:
        if c.get("platform", "").lower() != platform.lower():
            continue
        d = discount_for(c, cart, delivery)
        if d is not None and d > 0:
            out.append((c["code"], d, base - d, c.get("stack", "promo"), c.get("note", "")))
    return sorted(out, key=lambda x: x[2])
