import json
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request

from . import accounts
from . import planning as calc


def routes(scope, snapshot):
    router = APIRouter(prefix="/api/{b}")

    @router.post("/project")
    def project(
        req: Request, plan: calc.Plan, save: bool = False, b: int = Depends(scope)
    ):
        results = {
            k: calc.project(plan, Decimal(v))
            for k, v in [("low", "0.8"), ("base", "1"), ("high", "1.2")]
        }
        if save:
            with accounts.authorized(req, b) as c:
                c.execute(
                    "INSERT INTO scenarios VALUES(?,?,?)",
                    (b, plan.name, plan.model_dump_json()),
                )
        return results

    @router.put("/plans")
    def update(req: Request, name: str, plan: calc.Plan, b: int = Depends(scope)):
        with accounts.authorized(req, b) as c:
            if not c.execute(
                "UPDATE scenarios SET name=?,assumptions=? WHERE business=? AND name=?",
                (plan.name, plan.model_dump_json(), b, name),
            ).rowcount:
                raise HTTPException(404)
        return True

    @router.get("/plans")
    def plans(req: Request, b: int = Depends(scope)):
        with accounts.authorized(req, b) as c:
            return [
                json.loads(r[0])
                for r in c.execute(
                    "SELECT assumptions FROM scenarios WHERE business=? ORDER BY name",
                    (b,),
                )
            ]

    @router.delete("/plans")
    def delete(req: Request, name: str, b: int = Depends(scope)):
        with accounts.authorized(req, b) as c:
            c.execute("DELETE FROM scenarios WHERE business=? AND name=?", (b, name))
        return True

    @router.post("/investment")
    def investment(p: calc.Investment, b: int = Depends(scope)):
        return calc.investment(p)

    @router.post("/study.xlsx")
    def study(req: Request, plan: calc.Plan, ar: bool = False, b: int = Depends(scope)):
        from fastapi import Response

        from .exchange import study_workbook

        with accounts.authorized(req, b) as c:
            business = c.execute("SELECT * FROM business WHERE id=?", (b,)).fetchone()
        return Response(
            study_workbook(plan, business, ar),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": 'attachment; filename="SirBusiness-study.xlsx"'
            },
        )

    @router.post("/price")
    def price(p: calc.Price, b: int = Depends(scope)):
        try:
            return calc.pricing(p)
        except ValueError:
            raise HTTPException(422)

    @router.post("/loan")
    def loan(p: calc.Loan, b: int = Depends(scope)):
        try:
            return calc.amortize(p)
        except ValueError:
            raise HTTPException(422)

    @router.post("/simulate")
    def simulate(
        req: Request,
        p: calc.Change,
        period: str,
        compare: bool = False,
        b: int = Depends(scope),
    ):
        with accounts.authorized(req, b) as c:
            _, s = snapshot(c, b, period)
        try:
            if not compare:
                return calc.simulate(p, s)
            low = max(Decimal(-100), p.volume - 10)
            high = min(Decimal(300), p.volume + 10)
            neutral = calc.Change(
                price=0, volume=0, cost=0, added=0, purchase=0, funding=0
            )
            return {
                "current": calc.simulate(neutral, s),
                "proposal": calc.simulate(p, s),
                "low": calc.simulate(p.model_copy(update={"volume": low}), s),
                "high": calc.simulate(p.model_copy(update={"volume": high}), s),
                "variants": [float(low), float(high)],
            }
        except ValueError:
            raise HTTPException(422)

    return router
