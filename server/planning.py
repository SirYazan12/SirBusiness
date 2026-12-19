"""Independent monthly projections. User inputs in major currency units."""

from decimal import ROUND_CEILING, ROUND_HALF_UP
from decimal import Decimal as D
from typing import Annotated

from pydantic import Field, model_validator

from .finance import ratio
from .store import Model

Money = Annotated[D, Field(ge=0, le=100000000, decimal_places=2)]
Rate = Annotated[D, Field(ge=0, le=100, decimal_places=3)]


def cents(v):
    return int((v * 100).quantize(D(1), ROUND_HALF_UP))


def ceil(x):
    return int(x.to_integral_value(rounding=ROUND_CEILING))


def npv(flows, rate):
    return sum(D(v) / (1 + rate) ** i for i, v in enumerate(flows))


def irr(flows):
    """Solve only conventional cash flows. A sign reversal after positive inflows is ambiguous."""
    if not flows or flows[0] >= 0 or not any(v > 0 for v in flows):
        return None
    if any(v < 0 for v in flows[1:]):
        return None
    low, high = D("-.9999"), D(1)
    while npv(flows, high) > 0 and high < 10**12:
        high *= 2
    if npv(flows, high) > 0 or npv(flows, low) < 0:
        return None
    for _ in range(90):
        mid = (low + high) / 2
        if npv(flows, mid) > 0:
            low = mid
        else:
            high = mid
    return float((mid * 100).quantize(D(".01"), ROUND_HALF_UP))


def payback(flows, rate=D(0)):
    balance = D(flows[0])
    if balance >= 0:
        return 0
    for i, v in enumerate(flows[1:], 1):
        pv = D(v) / (1 + rate) ** i
        if balance + pv >= 0:
            return float((D(i - 1) - balance / pv).quantize(D(".01"), ROUND_HALF_UP))
        balance += pv
    return None


class Plan(Model):
    name: str = Field(min_length=1, max_length=60)
    model: str = Field(default="", max_length=400)
    idea: str = Field(default="", max_length=400)
    customers: str = Field(default="", max_length=400)
    market: str = Field(default="", max_length=400)
    risks: str = Field(default="", max_length=400)
    startup: Money
    reserve: Money
    fixed: Money
    price: Money
    unit: Money
    units: int = Field(ge=0, le=1000000)
    months: int = Field(ge=1, le=120)
    annual: Rate
    growth: D = Field(ge=-50, le=10, decimal_places=2)

    @model_validator(mode="after")
    def reasonable(self):
        if (
            self.price <= 0
            or (
                self.price > self.unit
                and self.fixed * self.price / (self.price - self.unit) > D(10) ** 12
            )
            or max(self.price, self.unit)
            * max(self.units, 1)
            * (1 + self.growth / 100) ** max(0, self.months - 1)
            > D(10) ** 10
        ):
            raise ValueError("range")
        return self


def project(plan, scale=D(1)):
    p = plan
    initial = cents(p.startup + p.reserve)
    flows = [-initial]
    series = []
    total = 0
    cumulative = -initial
    for i in range(p.months):
        qty = int(
            (p.units * scale * (1 + p.growth / 100) ** i).quantize(1, ROUND_HALF_UP)
        )
        sales = cents(p.price * qty)
        costs = cents(p.fixed + p.unit * qty)
        profit = sales - costs
        cash = profit + (cents(p.reserve) if i == p.months - 1 else 0)
        flows.append(cash)
        total += profit
        cumulative += cash
        series.append(
            {
                "units": qty,
                "revenue": sales,
                "expenses": costs,
                "profit": profit,
                "netFlow": cash,
                "cumulative": cumulative,
            }
        )
    discount = p.annual / 1200
    cm = p.price - p.unit
    return {
        "capital": initial,
        "contribution": cents(cm),
        "breakUnits": ceil(p.fixed / cm) if cm > 0 else None,
        "breakRevenue": cents(p.fixed * p.price / cm) if cm > 0 else None,
        "wholeRevenue": cents(p.price * ceil(p.fixed / cm)) if cm > 0 else None,
        "total": total,
        "roi": ratio(sum(flows), initial),
        "npv": int(npv(flows, discount).quantize(1, ROUND_HALF_UP)),
        "irr": irr(flows),
        "payback": payback(flows),
        "discounted": payback(flows, discount),
        "series": series,
    }


class Price(Model):
    materials: Money
    labor: Money
    packaging: Money
    delivery: Money
    overhead: Money
    monthlyFixed: Money = D(0)
    fee: Rate
    target: Rate
    discount: Rate
    tax: Rate
    units: int = Field(ge=0, le=1000000)

    @model_validator(mode="after")
    def possible(self):
        if (
            self.target + self.fee >= 100
            or self.materials
            + self.labor
            + self.packaging
            + self.delivery
            + self.overhead
            <= 0
        ):
            raise ValueError("infeasible")
        return self


def pricing(p):
    variable = p.materials + p.labor + p.packaging + p.delivery
    cost = variable + p.overhead
    price = ceil(cost * 100 / (1 - (p.target + p.fee) / 100))
    actual = D(cents(D(price) / 100 * (1 - p.discount / 100))) / 100
    charge = cents(actual * p.fee / 100)
    profit = cents(actual - cost) - charge
    if max(abs(profit) * p.units, price * p.units, price) > 10**15:
        raise ValueError("out of range")
    return {
        "unit": cents(cost),
        "floor": ceil(cost * 100 / (1 - p.fee / 100)),
        "price": price,
        "actual": cents(actual),
        "taxed": cents(actual * (1 + p.tax / 100)),
        "contribution": cents(actual - variable) - charge,
        "revenue": cents(actual) * p.units,
        "breakUnits": ceil(D(cents(p.monthlyFixed)) / profit) if profit > 0 else None,
        "profit": profit,
        "margin": ratio(profit, cents(actual)),
        "markup": ratio(cents(actual - cost), cents(cost)),
        "monthly": profit * p.units - cents(p.monthlyFixed),
    }


class Investment(Model):
    startup: Money = Field(gt=0)
    annual: Rate
    flows: list[Annotated[D, Field(ge=-100000000, le=100000000, decimal_places=2)]] = (
        Field(min_length=1, max_length=120)
    )


def investment(p):
    flows = [-cents(p.startup), *[cents(v) for v in p.flows]]
    rate = p.annual / 1200
    cumulative = flows[0]
    series = []
    for v in flows[1:]:
        cumulative += v
        series.append({"netFlow": v, "cumulative": cumulative})
    return {
        "npv": round_minor(npv(flows, rate)),
        "irr": irr(flows),
        "roi": ratio(sum(flows), -flows[0]),
        "payback": payback(flows),
        "discounted": payback(flows, rate),
        "series": series,
    }


class Loan(Model):
    principal: Money
    annual: Rate
    months: int = Field(ge=1, le=480)


def amortize(p):
    r = p.annual / 1200
    factor = (1 + r) ** p.months
    if p.principal * factor > D(9000000000000):
        raise ValueError("Amount exceeds display precision")
    annuity = (1 - 1 / factor) / r if r else D(p.months)
    payment = cents(p.principal / annuity)
    balance = cents(p.principal)
    series = []
    for i in range(p.months):
        interest = int((balance * r).quantize(D(1), ROUND_HALF_UP))
        paid = (
            balance if i + 1 == p.months else min(balance, max(0, payment - interest))
        )
        balance -= paid
        series.append(
            {
                "payment": paid + interest,
                "principal": paid,
                "interest": interest,
                "balance": balance,
            }
        )
    return {
        "payment": payment,
        "effective": float(
            (((1 + r) ** 12 - 1) * 100).quantize(D(".01"), ROUND_HALF_UP)
        ),
        "interest": sum(x["interest"] for x in series),
        "future": cents(p.principal * factor),
        "present": cents(p.principal / factor),
        "series": series,
    }


class Change(Model):
    volume: D = Field(ge=-100, le=300, decimal_places=2)
    price: D = Field(ge=-100, le=300, decimal_places=2)
    cost: D = Field(ge=-100, le=300, decimal_places=2)
    added: D = Field(ge=-100000000, le=100000000, decimal_places=2)
    purchase: Money
    funding: Money
    expenses: D = Field(default=D(0), ge=-100, le=300, decimal_places=2)
    revenue: D = Field(default=D(0), ge=-100, le=300, decimal_places=2)
    fixedRate: D = Field(default=D(0), ge=-100, le=300, decimal_places=2)
    variableRate: D = Field(default=D(0), ge=-100, le=300, decimal_places=2)
    salaries: Money = D(0)
    advertising: Money = D(0)
    branch: Money = D(0)


def simulate(p, s, *, cost_volume=None):
    fixed = round_minor(
        s["fixed"] * (1 + p.expenses / 100) * (1 + p.fixedRate / 100)
    ) + cents(p.added + p.salaries + p.advertising + p.branch)
    if fixed < 0:
        raise ValueError("negative fixed cost")
    revenue = round_minor(
        s["revenue"]
        * (1 + p.volume / 100)
        * (1 + p.price / 100)
        * (1 + p.revenue / 100)
    )
    variable = round_minor(
        (s["expenses"] - s["fixed"])
        * (1 + (p.volume if cost_volume is None else cost_volume) / 100)
        * (1 + p.variableRate / 100)
        * (1 + p.cost / 100)
        * (1 + p.expenses / 100)
    )
    profit = revenue - variable - fixed
    flow = s["netFlow"] + profit - s["profit"] + cents(p.funding - p.purchase)
    threshold = (
        round_minor(D(fixed) * revenue / (revenue - variable))
        if revenue > variable
        else None
    )
    if (
        max(
            abs(v)
            for v in (
                revenue,
                fixed + variable,
                profit,
                flow,
                s["opening"] + flow,
                threshold or 0,
            )
        )
        > 10**15
    ):
        raise ValueError("out of range")
    return {
        "revenue": revenue,
        "expenses": fixed + variable,
        "profit": profit,
        "netFlow": flow,
        "cash": s["opening"] + flow,
        "breakRevenue": threshold,
    }


def round_minor(v):
    return int(v.quantize(1, ROUND_HALF_UP))
