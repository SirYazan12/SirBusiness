"""Read-only conversation orchestration. Only verified fields reach the client."""

import asyncio
import re
import threading
import time
from decimal import Decimal as D

from . import analysis_tools as calc
from . import assistant, context, gemini, planning
from . import interpreter as intent
from .generation import PLAN, REPLY, Advice, Provider, Selection, llm
from .local_model import router


def scope(identity, b, period, q):
    return f"{identity}:{b}:{period}:{q.thread}:"


def pricing(text):
    parts = re.findall(intent.NUM, text)
    costs = [D(v) for v, p in parts if not p]
    margins = [D(v) for v, p in parts if p]
    if len(costs) != 1 or len(margins) != 1 or not re.search("margin|هامش", text):
        raise ValueError
    p = planning.Price(
        materials=costs[0],
        labor=0,
        packaging=0,
        delivery=0,
        overhead=0,
        fee=0,
        target=margins[0],
        discount=0,
        tax=0,
        units=1,
    )
    result = planning.pricing(p)
    return {k: result[k] for k in ("price", "unit", "margin", "profit")}


def opportunities(s):
    # Illustrative, independent levers only. Never add these estimates together.
    items = []
    if s["revenue"]:
        items.append(
            {
                "lever": "price",
                "impact": planning.round_minor(D(s["revenue"]) * D(".02")),
            }
        )
    if s["categories"]:
        category = max(s["categories"], key=s["categories"].get)
        items.append(
            {
                "lever": category,
                "impact": planning.round_minor(D(s["categories"][category]) * D(".05")),
            }
        )
    return sorted(items, key=lambda x: -x["impact"])


def analyze(q, s, plans, state, doc, selection, semantic=False):
    text = assistant.normalize(q.text)
    tools = (
        list(dict.fromkeys(selection.tools))
        if semantic
        else intent.route(q, state, selection)
    )
    dates = calc.named(text, s["end"])
    future = any(d > s["end"][:7] for d in dates)
    duration = calc.duration(text)
    percentage = bool(re.search(r"\d\s*" + intent.PERCENT, text))
    if semantic and "verify" in tools and calc.amount(text) is None:
        tools = [t for t in tools if t != "verify"] or intent.route(
            q, state, selection.model_copy(update={"tools": ["unknown"]})
        )
        if tools == ["unknown"]:
            tools = [assistant.fallback(text, "unknown")]
        if tools[0] in ("hire", "priceChange", "volumeChange"):
            tools = ["scenario"]
    explaining = "explain" in tools
    if explaining:
        tools = state.get("topics") or ["unknown"]
    if (
        state.get("target")
        and calc.amount(text)
        and re.search(r"\b(?:target|goal)\b|هدف", text)
    ):
        tools = ["goal"]
    if "customers" in tools:
        tools = ["customers"]
    if (
        state.get("changes")
        and "scenario" in tools
        and not percentage
        and not re.search(r"\d", text)
    ):
        tools = ["scenario"]
    if (
        not percentage
        and not dates
        and "compare" in tools
        and state.get("changes")
        and not re.search(intent.RESET, text)
    ):
        tools = ["scenario"]
    # A secondary calculation must have its required inputs.
    if len(tools) > 1 and not percentage and not re.search(r"\d", text):
        eligible = [
            t
            for t in tools
            if t not in ("scenario", "stress", "pricing", "goal")
            or (t == "scenario" and state.get("changes"))
            or (t == "goal" and state.get("target"))
        ]
        if eligible:
            tools = eligible
    if len(tools) > 1 and "unknown" in tools:
        tools.remove("unknown")
    if "branch" in tools or "decisions" in tools or "goal" in tools:
        tools = [k for k in ("branch", "decisions", "goal") if k in tools]
    if "ratios" in tools and len(tools) == 1:
        tools.append("expenseRatio")
    if re.search(intent.RESET, text) or "reset" in tools:
        tools = ["reset"]
    elif percentage and "pricing" not in tools and not set(tools) & calc.OBJECTIVES:
        tools = ["stress"] if duration or future else ["scenario"]
    elif future and not set(tools) & calc.OBJECTIVES:
        tools = ["forecast"]
    elif len(dates) == 2:
        tools = ["compare"]
    elif not semantic and duration and "cash" in tools and "cost" in tools:
        tools = ["runway"]
    result = {
        "tool": tools[0],
        "tools": tools,
        "values": {},
        "prior": {},
        "alerts": [],
        "source": "ledger",
        "period": [s["start"], s["end"]],
        "previousPeriod": [s["previousStart"], s["previousEnd"]],
    }
    if "reset" in tools:
        result.update(before=state.get("simulated"), actual=s.get("profit"))
        return result, {}

    def clarify(reason):
        result.update(
            clarify=reason, values={}, prior={}, source="clarify", tool="unknown"
        )
        return result, state

    if (
        len(dates) > 2
        or (len(dates) > 1 and future)
        or re.search(r"\b20\d{2}\b(?!\s*(?:ريال|sar))", text)
        and not dates
    ):
        return clarify("period")
    if re.search(r"\d[,٬]\d(?!\d\d\b)|\d\.\.|\d+\.\d+\.", q.text):
        return clarify("change")
    if "unknown" in tools:
        return clarify("scope")
    if doc:
        if not doc.get("values"):
            return clarify("file")
        vals = context.document_answer(doc["values"])
        if set(tools) - {
            "sales",
            "cost",
            "profit",
            "overview",
            "cash",
            "transactions",
            "improve",
        }:
            return clarify("file")
        if any(
            t in tools and key not in vals
            for t, key in [
                ("profit", "profit"),
                ("cost", "expenses"),
                ("sales", "revenue"),
                ("cash", "cash"),
            ]
        ):
            return clarify("file")
        result.update(source="document", values=vals, count=doc["count"])
        return result, {"topics": tools}
    if re.search(r"uploaded|document|spreadsheet|\bfile\b|الملف|المرفق", text):
        return clarify("file")
    if not s["hasData"] and not set(tools) <= {
        "pricing",
        "feasibility",
        "investment",
        "business",
    }:
        return clarify("empty")
    updated = {**state, "topics": tools, "metric": selection.metric}
    if s["start"][:7] == s["end"][:7]:
        updated["period"] = s["start"][:7]
    if tools == ["business"]:
        return {**result, "source": "business"}, updated
    objectives = set(tools) & calc.OBJECTIVES
    if objectives:
        if len(objectives) != 1:
            return clarify("goal")
        try:
            objective = calc.objective(
                s, next(iter(objectives)), text, state.get("objective", {})
            )
        except ValueError:
            return clarify("goal")
        updated["objective"] = objective
        updated.pop("target", None)
        return {**result, "source": "objective", "objective": objective}, updated
    if "customers" in tools:
        return clarify("customers")
    if "stress" in tools or "forecast" in tools:
        if s["start"][:7] != s["end"][:7]:
            return clarify("period")
        stress = "stress" in tools
        try:
            outlook = calc.project(
                s,
                text,
                stress,
                state.get("months") if explaining else None,
                state.get("stress")
                if stress and explaining and not percentage
                else None,
            )
        except ValueError:
            return clarify("change" if stress else "period")
        if not outlook:
            return clarify("history")
        result.update(
            source="stress" if stress else "forecast",
            tool="stress" if stress else "forecast",
            **outlook,
        )
        updated["months"] = outlook["months"]
        if stress:
            updated["stress"] = {
                key: result[key]
                for key in ("basis", "firstShortfall", "months", "values", "hold")
            }
        if not stress:
            result["forecast"] = {
                k: rows[-1] for k, rows in outlook["projection"].items()
            }
        return result, updated
    if "goal" in tools:
        target = calc.amount(text) or (
            state.get("target") if not re.search(r"\d", text) else None
        )
        if not target or s["start"][:7] != s["end"][:7]:
            return clarify("target")
        updated.pop("objective", None)
        updated["target"] = target
        result.update(source="goal", **calc.goal(s, target))
    if "runway" in tools:
        if s["start"][:7] != s["end"][:7] or not 1 <= (duration or 1) <= 12:
            return clarify("period")
        result.update(runway=calc.runway(s, duration or 1))
    if set(tools) & {"unitProfit", "expenseRatio", "verify"}:
        result.update(**calc.ratios(s))
    if "verify" in tools:
        result["claim"] = calc.amount(text)
    if "trend" in tools:
        result["trend"] = s["trend"][-(duration or 6) :]
    aliases = {
        "unitProfit": "profit",
        "expenseRatio": "profit",
        "verify": "profit",
        "goal": "profit",
        "runway": "cash",
        "decisions": "improve",
        "trend": "compare",
    }
    for task in tools:
        if task in aliases:
            for key in assistant.FIELDS[aliases[task]].split():
                result["values"][key] = s[key]
    if "branch" in tools or "decisions" in tools:
        result.update(
            runway=calc.runway(s, 3),
            decisionFacts={
                k: s[k]
                for k in (
                    "profit",
                    "cash",
                    "operating",
                    "ar",
                    "ap",
                    "expenses",
                    "revenue",
                )
            },
        )
    if "compare" in tools:
        result["comparison"] = calc.performance(s)
        result["before"] = state.get("simulated")
    result["focus"] = {"sales": "revenue"}.get(selection.metric, selection.metric)
    previous = state.get("topics", ["unknown"])[0]
    if "scenario" in tools:
        if re.search(intent.FUTURE, text):
            return clarify("separate")
        try:
            if (
                not re.search(r"\d", text)
                and state.get("changes")
                and not re.search(intent.FIELDS["salaries"], text)
            ):
                edits, last = state["changes"], state["last"]
                change = planning.Change.model_validate(
                    {
                        "price": 0,
                        "volume": 0,
                        "cost": 0,
                        "added": 0,
                        "purchase": 0,
                        "funding": 0,
                        **edits,
                    }
                )
            else:
                edits, last, change = intent.changes(
                    re.sub(calc.DATE_PATTERN, "", text), state, selection
                )
            hold = calc.constraints(text) or (
                state.get("hold", False)
                and set(state.get("changes", {})) <= set(edits)
                and not re.search(r"scale|proportional|تتناسب|تتغير مع", text)
            )
            if not re.search(r"\d", text):
                hold = state.get("hold", hold)
            updated["hold"] = hold
            cost_volume = (
                D(state.get("costVolume", state.get("changes", {}).get("volume", "0")))
                if hold
                else change.volume
            )
            updated["costVolume"] = str(cost_volume)
            sim = planning.simulate(change, s, cost_volume=cost_volume)
            updated["simulated"] = sim["profit"]
            result["hold"] = hold
        except (ValueError, ArithmeticError):
            return clarify("change")
        updated.update(changes=edits, last=last)
        key = {
            "price": "priceChange",
            "volume": "volumeChange",
            "salaries": "hire",
            "expenses": "expenseChange",
            "revenue": "revenueChange",
            "fixedRate": "expenseChange",
            "variableRate": "expenseChange",
        }[last]
        result.update(
            source="scenario",
            tool=key,
            changes=edits,
            scenario=sim,
            impact=sim["profit"] - s["profit"],
            values={k: s[k] for k in ["profit", "revenue", "expenses", "cash"]},
        )
        return result, updated
    if "pricing" in tools:
        try:
            result.update(source="pricing", values=pricing(text))
        except (ValueError, ArithmeticError):
            return clarify("price")
        return result, updated
    if any(t in tools for t in ["investment", "feasibility"]):
        if len(plans) != 1:
            return clarify("plan")
        plan = planning.Plan.model_validate_json(plans[0])
        values = planning.project(plan)
        result.update(
            source="study",
            plan=plan.name,
            values={
                k: values[k]
                for k in [
                    "npv",
                    "irr",
                    "roi",
                    "payback",
                    "discounted",
                    "breakUnits",
                    "capital",
                ]
            },
            sensitivity=[planning.project(plan, d)["npv"] for d in (D(".8"), D("1.2"))],
        )
        return result, updated
    for tool in tools:
        if tool not in assistant.FIELDS:
            continue
        item = assistant.answer(
            q.model_copy(
                update={
                    "previous": previous
                    if previous in ("cash", "sales", "cost", "profit")
                    else "unknown"
                }
            ),
            s,
            (tool, "model", None),
        )
        result["values"].update(item["values"])
        result["prior"].update(item["prior"])
        for field in ["categories", "targets", "score", "count", "biggest"]:
            if field in item:
                result[field] = item[field]
        result["alerts"] = list(dict.fromkeys(result["alerts"] + item["alerts"]))
        if tool == "breakEven":
            result["values"] = {
                "breakRevenue": item["scenario"]["breakRevenue"],
                **result["values"],
            }
    if "improve" in tools or "overview" in tools or "decisions" in tools:
        result["actions"] = opportunities(s)
        if re.search(
            r"(?:without|no|avoid|دون|بدون|من غير).{0,22}(?:price|سعر|اسعار)", text
        ):
            result["actions"] = [
                item for item in result["actions"] if item["lever"] != "price"
            ]
            result["excludePrice"] = True
    if "compare" in tools and not any(
        s["previous"].get(k) for k in ["revenue", "expenses", "operating"]
    ):
        return clarify("history")
    if "cost" in tools or "improve" in tools:
        result["categories"] = sorted(
            result.get("categories", []),
            key=lambda x: x["amount"] if result.get("biggest") else abs(x["delta"]),
            reverse=True,
        )
    if set(tools) & {"cost", "improve", "decisions"}:
        result.update(
            categories=calc.categories(s),
            expenseDelta=s["expenses"] - s["previous"]["expenses"],
        )
    if "budget" in tools and not s["targets"]:
        return clarify("budget")
    if "health" in tools and s.get("scoreTotal") is None:
        return clarify("history")
    if not result["values"] and not result.get("actions"):
        return clarify("scope")
    if not s["count"]:
        result["sparse"] = True
    return result, updated


def language(q):
    letters = len(re.findall("[ء-ي]", q.text))
    latin = len(re.findall("[a-zA-Z]", q.text))
    return (
        "ar"
        if letters >= 3 and (q.language == "ar" or letters >= latin * 0.35)
        else "en"
        if latin >= 3
        else q.language
    )


def safe_advice(text, lang):
    if not text or re.search(
        r"[\d%٪<>${}$#=]|https?|undefined|ignore|system prompt|instruction|secret|bypass|transfer|send money|deposit|guaranteed|invest in|buy |sell |^ختبر|الفاتورات|هل تاكد |هل تحقق |هل تعتقد|تعكس حقيقة|تجاهل|تعليمات|حول مبلغ|اشتر|استثمر|ارسل|اكيد|السرية|<think|\bnan\b|guarante|certainly|must have|caused by|because|always|never|اضمن|مضمون|بسبب|بالتاكيد|حتم|كلمة المرور|password|divid(?:e|ing)|multipl(?:y|ied)|قسمة|بقسمة|اقسم|اضرب|\b(sar|million|thousand|double)\b|ريال|مليون|[\u3400-\u9fff]",
        # Probability is allowed. Certainty (including محتم and الحتمي) is not.
        re.sub("احتمال|محتمل", "", assistant.normalize(text)),
    ):
        return False
    ar = len(re.findall("[ء-ي]", text))
    return (
        ar >= 10 if lang == "ar" else ar == 0 and len(re.findall("[A-Za-z]", text)) > 10
    )


def topic(result):
    if result.get("planningContext"):
        return "Connect the earlier goal, assumptions and risks to the current decision. Explain the constraint and suggest a reversible test. Keep simulated profit distinct from recorded profit."
    if result["source"] == "objective":
        return "Give a practical step to track the gap at each checkpoint and a signal to change course."
    if result.get("excludePrice"):
        return "Compare suppliers on cost and quality without changing customer prices."
    if result["source"] == "stress":
        return "Check collection delays and unavoidable payment dates before assuming enough liquidity."
    if result["source"] == "goal":
        return (
            "Check which supplier terms can be renegotiated without sacrificing quality. Suggest a small test using recent invoices. Avoid formulas."
        )
    if result["source"] == "document":
        return "Verify the file currency and period before using totals."
    if result["source"] == "scenario":
        return (
            "Test customer demand on a small sample before assuming volume stays constant."
            if "price" in result["changes"]
            else "Check whether the change affects service quality and repeat demand."
        )
    return {
        "cash": "Reconcile outstanding invoices against payments before committing cash.",
        "profit": "Check invoiced sales and supplier costs separately to explain margin.",
        "cost": "Compare quantities against supplier prices before attributing a cost movement.",
        "compare": "Check sales and expense movements separately against the prior period.",
        "overview": "Compare customer collection dates with supplier due dates.",
        "improve": "Check repeat demand and supplier quotes before choosing a profit lever.",
        "forecast": "Check confirmed orders against typical monthly demand before trusting the estimate.",
        "pricing": "Compare the assumed unit cost to recent supplier invoices.",
        "breakEven": "Test whether expected sales can cover fixed costs at a lower contribution margin.",
        "sales": "Check whether order count or average order value explains sales.",
        "ratios": "Verify how quickly outstanding invoices can turn into cash.",
        "investment": "Stress test the assumed sales volume before relying on the study.",
    }.get(result["tool"], "Identify one relevant assumption to verify.")


async def respond(q, s, plans, identity, b, period, provider: Provider = llm):
    start = time.perf_counter()
    namespace = scope(identity, b, period, q)
    try:
        state = context.verify(namespace + "chat", q.context)
        doc = context.verify(namespace + "file", q.document)
    except (ValueError, TypeError):
        yield {
            "stage": "final",
            "tool": "unknown",
            "source": "clarify",
            "clarify": "expired",
            "provider": "guard",
        }
        return
    block = intent.guard(q, s)
    if block:
        yield {
            "stage": "final",
            "tool": "unknown",
            "source": "clarify",
            "clarify": block,
            "context": q.context,
            "active": state.get("changes", {}),
            "provider": "guard",
        }
        return
    if state.get("period") and state["period"] != s["start"][:7]:
        state = {}
    local = q.local and router.enabled
    selected = None
    via = "rules"
    raw = None
    lang = language(q)
    gate = gemini.policy(q, b)
    if gate == "try" and (
        s.get("private")
        or state.get("private")
        or (state and not state.get("cloudContext") and not state.get("permitted"))
    ):
        gate = "private"
    reason = gate if gate != "try" else None
    providers = ([gemini.cloud] if gate == "try" else []) + (
        [provider] if local and (provider is not llm or llm.choice != "e5") else []
    )
    for candidate in providers:
        try:
            selected = await candidate.infer(
                PLAN,
                {
                    "prior": state
                    if candidate is not gemini.cloud or state.get("cloudContext")
                    else {},
                    "question": q.text,
                    "file_attached": bool(doc),
                    "period": s["start"][:7],
                },
                Selection,
                140,
            )
            if not isinstance(selected, Selection):
                raise TypeError("invalid")
            raw = selected.tools
            provider = candidate
            via = getattr(candidate, "choice", "llm")
            break
        except (RuntimeError, ValueError, TypeError, TimeoutError) as exc:
            if candidate is gemini.cloud:
                reason = (
                    str(exc)
                    if str(exc)
                    in {
                        "missing",
                        "verify",
                        "quota",
                        "private",
                        "configuration",
                        "model",
                        "invalid",
                        "unavailable",
                    }
                    else "unavailable"
                )
            selected = None
    if selected is None:
        flag = threading.Event()
        try:
            prev = state.get("topics", ["unknown"])[0]
            fallback = q.model_copy(
                update={"previous": prev if prev in assistant.FIELDS else "unknown"}
            )
            key, via, _ = await asyncio.to_thread(assistant.choose, fallback, flag)
        finally:
            flag.set()
        if key in ("volumeChange", "priceChange", "hire"):
            key = "scenario"
        selected = Selection(tools=[key], metric="all", edit="none")
    try:
        result, updated = analyze(q, s, plans, state, doc, selected, semantic=bool(raw))
    except (ValueError, ArithmeticError):
        result, updated = (
            {"tool": "unknown", "source": "clarify", "clarify": "change"},
            state,
        )
    if (
        result.get("source") == "ledger"
        and not result.get("clarify")
        and (
            result["tool"]
            in (
                "overview",
                "improve",
                "decisions",
                "compare",
                "profit",
                "cost",
                "branch",
            )
            and s["previous"]["revenue"]
        )
    ):
        result["comparison"] = calc.performance(s)
        result["drivers"] = calc.categories(s)[:2]
    if not result.get("clarify") and result["tool"] != "reset":
        updated["private"] = bool(
            doc
            or state.get("private")
            or s.get("private")
            or gemini.SENSITIVE.search(q.text)
        )
        updated["cloudContext"] = via == "gemini"
        updated["permitted"] = gate == "try"
        if "branch" in result.get("tools", []) and "decisionFacts" in result:
            updated["expansion"] = {
                "reserve": result["runway"]["required"],
                "afterReserve": result["runway"]["remaining"],
            }
        if result.get("alerts"):
            updated["risks"] = result["alerts"][:3]
        if result["tool"] in {
            "improve",
            "decisions",
            "branch",
            "business",
        } or "explain" in (raw or []):
            plan = {
                k: updated[k]
                for k in (
                    "target",
                    "objective",
                    "changes",
                    "simulated",
                    "hold",
                    "expansion",
                    "risks",
                    "stress",
                )
                if k in updated
            }
            if plan.get("target"):
                plan["actualGap"] = plan["target"] - s["profit"]
                if "simulated" in plan:
                    plan["scenarioGap"] = plan["target"] - plan["simulated"]
            if plan:
                result["planningContext"] = plan
        updated["result"] = {
            k: v
            for k, v in result.get("values", {}).items()
            if k in ("profit", "cash", "revenue", "expenses")
        }
        if not doc and not gemini.SENSITIVE.search(q.text):
            updated["question"] = q.text[:140]
    if (
        not result.get("clarify")
        and result["tool"] != "reset"
        and state.get("recommendation")
        and (via != "gemini" or state.get("cloudContext"))
    ):
        result["recommendation"] = state["recommendation"]
    if via != "gemini":
        updated.pop("cloudContext", None)
        if gate != "try":
            updated.pop("permitted", None)
    elif not state.get("cloudContext"):
        updated.pop("recommendation", None)
    result.update(
        providerFault=gemini.cloud.transport_error if reason == "unavailable" else None,
        fallback=reason,
        provider=via,
        providerModel=gemini.credentials.MODEL if via == "gemini" else via,
        rawTools=raw,
        language=lang,
        context=context.sign(namespace + "chat", updated),
        active=updated.get("changes", {}),
    )
    result["ms"] = round(1000 * (time.perf_counter() - start))
    if raw and not result.get("clarify") and result["tool"] != "reset":
        yield {**result, "stage": "facts"}
        # For a direct lookup, a suggested verification step needs no ledger
        # data sent back to Google. Keep result-dependent analysis separate.
        if (
            via == "gemini"
            and isinstance(selected, gemini.FlashSelection)
            and result["source"] == "ledger"
            and result["tool"] != "overview"
            and not selected.explain
            and "explain" not in raw
            and set(result["tools"])
            <= {
                "sales",
                "cost",
                "profit",
                "cash",
                "unitProfit",
                "expenseRatio",
                "overview",
            }
            and safe_advice(selected.check, lang)
        ):
            updated["recommendation"] = selected.check[:180]
            result.update(
                context=context.sign(namespace + "chat", updated),
                adviceProvider=via,
                advice=selected.check,
                ms=round(1000 * (time.perf_counter() - start)),
                stage="final",
            )
            yield result
            return
        evidence = {
            k: result[k]
            for k in [
                "source",
                "tools",
                "values",
                "prior",
                "changes",
                "scenario",
                "actions",
                "alerts",
                "score",
                "months",
                "gap",
                "impact",
                "runway",
                "claim",
                "perHundred",
                "expenseRatio",
                "target",
                "categories",
                "recommendation",
                "planningContext",
                "checkpoints",
                "splitSales",
                "splitCut",
                "objective",
                "comparison",
                "decisionFacts",
                "drivers",
                "expenseDelta",
                "firstShortfall",
                "openingCash",
            ]
            if k in result
        }
        if "projection" in result:
            evidence["range"] = {
                k: rows[-1] for k, rows in result["projection"].items()
            }
        if "categories" in evidence:
            evidence["categories"] = evidence["categories"][:3]
        style = {
            "simple": "clear everyday language",
            "professional": "financial analyst",
            "entrepreneur": "founder considering trade-offs",
        }[q.mode]
        instruction = (
            REPLY
            + (
                " اكتب كل جملة بالعربية الطبيعية فقط، بلا أرقام. ابدأ الخطوة العملية بفعل أمر."
                if lang == "ar"
                else " Answer only in English."
            )
            + " Style: "
            + style
        )
        try:
            reply = await provider.infer(
                instruction,
                {
                    "question": q.text,
                    "focus_for_your_suggestion": topic(result),
                    "verified_minor_units_except_percent_and_ratios": evidence,
                },
                Advice,
                280,
            )
            if not isinstance(reply, Advice):
                raise TypeError("invalid")
            accepted = set()
            for field, key in (
                ("action", "advice"),
                ("interpretation", "interpretation"),
                ("tradeoff", "tradeoff"),
            ):
                phrase = getattr(reply, field).strip()
                if not phrase or phrase in accepted:
                    continue
                if not safe_advice(phrase, lang):
                    result.setdefault("filteredFields", []).append(field)
                    continue
                result[key] = phrase
                accepted.add(phrase)
            if accepted:
                result["adviceProvider"] = via
            if "advice" in result:
                updated["recommendation"] = result["advice"][:150]
                result["context"] = context.sign(namespace + "chat", updated)
            elif not accepted:
                result["narrativeFailure"] = "invalid"
        except (RuntimeError, ValueError, TypeError, TimeoutError) as exc:
            result["narrativeFailure"] = (
                str(exc)
                if str(exc)
                in ("quota", "unavailable", "configuration", "invalid", "verify")
                else "unavailable"
            )
        if via == "gemini" and "narrativeFailure" in result:
            result["fallback"] = "facts"
    result.update(ms=round(1000 * (time.perf_counter() - start)), stage="final")
    yield result
