"""Seven business-specific educational simulations with short, branching Telegram stories.

All numbers are illustrative teaching assumptions, not verified market statistics.
Separate equipment/investments, monthly overhead, per-sale costs, crisis loss and campaigns.
"""
import json
from pathlib import Path

SCENARIOS = json.loads(Path(__file__).with_name("sector_scenarios.json").read_text(encoding="utf-8"))
MODEL_VERSION = 3
PRICE_SENSITIVITY = {
    "beauty": (1.9, 1.5, .95),
    "app": (1.8, 1.35, .9),
}

def money(value):
    value=int(round(value))
    return f"{value:,}".replace(",", " ") + " ₽"

def items_text(items):
    return "\n".join(f"• {name}: {money(amount)}" for name,amount in items)

def unit(g,n):
    one,few,many=SCENARIOS[g["business"]]["unit"]
    n=int(n); a=abs(n)
    word=(many if 11<=a%100<=14 else
          one if a%10==1 else few if 2<=a%10<=4 else many)
    return f"{n} {word}"

def cfg(g):
    return SCENARIOS[g["business"]]

def product(g):
    return cfg(g)["products"][g["product"]]

def init(g,legacy_business):
    """Copy only original capital and base prices; all other economics are sector-specific."""
    sc=cfg(g)
    fixed_items = [list(item) for item in sc["fixed"]]
    if g.get("editorial_pricing") and g["business"] == "beauty":
        fixed_items.append(["Оплата вечерних смен мастеров", 30000])
    g.update({
        "industry_story_version":MODEL_VERSION,
        "industry_prices":[int(p[1]) for p in legacy_business["products"]],
        "industry_choices":[],
        "industry_costs":[],
        "industry_setup":[],
        "industry_fixed_items":fixed_items,
        "industry_month_costs":[],
        "industry_extra_orders":0,
        "industry_recurring_orders":0,
        "industry_month_factor":1.0,
        "industry_crisis_note":"",
        "industry_team_note":"",
        "industry_last_choice":0,
        "stage":0,
        "finished":False,
        "cash":g["capital"],
        "fixed":sum(v for _,v in fixed_items),
        "capacity":sc["capacity"],
        "trust":56,
        "price":0,
        "cogs":0,
        "product":-1,
        "history":[],
        "monthly":[],
        "investments":0,
        "crisis_expense":0,
        "debt":0,
    })

def price_values(g):
    original=g["industry_prices"][g["product"]]
    return [max(10,int(round(original*rate/10)*10)) for rate in (.90,1.0,1.17)]

def options(g):
    sc=cfg(g)
    turn=g["stage"]
    if turn==0: return [p["name"] for p in sc["products"]]
    if turn==1: return [f"Указать цену {money(v)}" for v in price_values(g)]
    if turn==2: return [a["label"] for a in sc["service"]]
    if turn==3: return [a["label"] for a in sc["crisisActions"]]
    if turn==4: return [a["label"] for a in sc["customerActions"]]
    if turn==5: return [a["label"] for a in sc["campaigns"]]
    return []

def scene(g):
    sc=cfg(g)
    turn=g["stage"]
    if turn==0:
        return ("Перед запуском","Что предложите покупателям?",sc["start"])
    if turn==1:
        return ("Первые продажи","Какую цену укажете?",
                f"{sc['price']} Себестоимость одной продажи — {money(g['cogs'])}. "
                "Постоянные расходы учтём отдельно.")
    if turn==2:
        m=g["monthly"][-1]
        return (sc["problemTitle"],"Как будете развивать бизнес?",
                f"Первый месяц: {unit(g,m['orders'])}. "
                f"Прибыль после расходов — {money(m['profit'])}. {sc['problem']}")
    if turn==3:
        prior=g["history"][-1]["consequence"].split(".")[0] if len(g["history"])>=3 else ""
        bridge=(f"{prior}. " if prior else "")
        return (sc["crisisTitle"],"Как поступите?",
                f"{bridge}{sc['crisis']}")
    if turn==4:
        recent=g.get("industry_crisis_note","")
        bridge=f"{recent} " if recent else ""
        return ("Сообщение от клиента","Что ответите?",
                f"{bridge}{sc['customerCase']}")
    if turn==5:
        context=g.get("industry_team_note","")
        bridge=f"{context} " if context else ""
        last=g["monthly"][-1]
        return ("Следующий месяц","Как привлечёте покупателей?",
                f"{bridge}{sc['competitor']} "
                f"В прошлом месяце — {unit(g,last['orders'])}. "
                f"На счёте: {money(g['cash'])}.")
    raise ValueError("game finished")
def record(g,label,consequence,dimension,risky=False):
    g["history"].append({
        "stage":g["stage"]+1,"choice":label,"consequence":consequence,
        "learning":"Подробные суммы и расчёт результата — в /stats.",
        "topic":dimension,"dimension":dimension,"trait":"impulse" if risky else "care",
        "immediate_cost":0,"risky":risky,
    })
    g["last_explanation"]=consequence

def invest(g,amount):
    g["cash"]-=amount
    g["investments"]+=amount

def apply_effect(g,action):
    """An action is billed exactly once, in the correct accounting category."""
    amount=int(action["amount"])
    kind=action["kind"]
    if kind=="capex":
        invest(g,amount)
    elif kind=="crisis":
        g["cash"]-=amount
        g["crisis_expense"]+=amount
    elif kind=="monthly":
        g["fixed"]+=amount
        g["industry_fixed_items"].append([action["label"],amount])
    elif kind in ("promo","once"):
        if amount:
            g["industry_month_costs"].append([action["label"],amount])
    elif kind not in ("none","capacity"):
        raise ValueError(f"Unknown cost kind: {kind}")
    g["capacity"]=max(1,g["capacity"]+int(action.get("capacity",0)))
    g["trust"]=max(15,min(95,g["trust"]+int(action.get("trust",0))))
    g["industry_extra_orders"]+=int(action.get("extra",0))
    g["industry_month_factor"]*=float(action.get("scale",1))
    return action["text"]

def operating_month(g):
    sc=cfg(g)
    month=len(g["monthly"])+1
    if month>5: raise ValueError("Maximum five simulated months")
    p=product(g)
    regular=g["industry_fixed_items"]
    per_sale=sum(v for _,v in p["costs"])
    base_price=g["industry_prices"][g["product"]]
    sensitivity = .6
    if g.get("editorial_pricing"):
        sensitivity = PRICE_SENSITIVITY[g["business"]][g["product"]]
    price_factor=max(.55,1-(g["price"]/base_price-1)*sensitivity)
    trust_factor=max(.65,1+(g["trust"]-56)/300)
    demand=max(0,round(p["base"]*price_factor*trust_factor*g["industry_month_factor"])+g["industry_extra_orders"]+g.get("industry_recurring_orders",0))
    orders=min(demand,g["capacity"])
    revenue=orders*g["price"]
    variable=orders*per_sale
    expenses=sum(x[1] for x in regular)
    actions=sum(x[1] for x in g["industry_month_costs"])
    profit=revenue-variable-expenses-actions
    g["cash"]+=profit
    g["monthly"].append({
        "month":month,"demand":demand,"orders":orders,"lost":max(0,demand-orders),
        "price":g["price"],"revenue":revenue,"variable":variable,"contribution":revenue-variable,"fixed":expenses,
        "marketing":actions,"other_expenses":0,"profit":profit,"cash_end":g["cash"],
        "capacity":g["capacity"],"cost_items":[list(x) for x in g["industry_month_costs"]],
        "fixed_items":[list(x) for x in regular],"unit_margin":g["price"]-per_sale,
        "trust_end":g["trust"],"demand_baseline":p["base"],
        "price_factor":price_factor,"trust_factor":trust_factor,
        "demand_extra":g["industry_extra_orders"]+g.get("industry_recurring_orders",0),
    })
    g["industry_extra_orders"]=0
    g["industry_month_factor"]=1.0
    g["industry_month_costs"]=[]
    if demand>g["capacity"]:g["trust"]=max(15,g["trust"]-4)
    elif orders:g["trust"]=min(95,g["trust"]+1)

def apply(g,index):
    turn=g["stage"]
    labels=options(g)
    if index<0 or index>=len(labels):raise IndexError("Invalid decision")
    label=labels[index]
    g["industry_last_choice"]=index
    if turn==0:
        p=cfg(g)["products"][index]
        g["product"]=index
        g["industry_costs"]=[list(x) for x in p["costs"]]
        g["industry_setup"]=[list(x) for x in p["setup"]]
        g["price"]=g["industry_prices"][index]
        g["cogs"]=sum(x[1] for x in p["costs"])
        total=sum(x[1] for x in p["setup"])
        invest(g,total)
        record(g,label,
               f"Для запуска предложения «{p['name']}» потрачено {money(total)} на подготовку и оборудование."
               f"\n{items_text(p['setup'])}",
               "strategy")
    elif turn==1:
        g["price"]=price_values(g)[index]
        margin=g["price"]-g["cogs"]
        record(g,label,
               f"Цена на витрине: {money(g['price'])}. "
               f"Затраты на одну продажу: {money(g['cogs'])}. "
               f"До постоянных расходов остаётся {money(margin)}.",
               "finance",margin<0)
        operating_month(g)
    elif turn==2:
        action=cfg(g)["service"][index]
        note=apply_effect(g,action)
        g["industry_recurring_orders"]+=g["industry_extra_orders"]
        g["industry_extra_orders"]=0
        record(g,label,note,"growth",False)
        operating_month(g)
    elif turn==3:
        action=cfg(g)["crisisActions"][index]
        note=apply_effect(g,action)
        g["industry_crisis_note"]=note
        record(g,label,note,"resilience",index==2)
        operating_month(g)
    elif turn==4:
        action=cfg(g)["customerActions"][index]
        note=apply_effect(g,action)
        g["industry_recurring_orders"]+=g["industry_extra_orders"]
        g["industry_extra_orders"]=0
        g["industry_team_note"]=note
        record(g,label,note,"customers",index==3)
        operating_month(g)
    elif turn==5:
        action=cfg(g)["campaigns"][index]
        note=apply_effect(g,action)
        record(g,label,note,"growth",index==4)
        operating_month(g)
    else:raise ValueError("Game already finished")
    g["industry_choices"].append(index)
    g["stage"]+=1
    g["finished"]=g["stage"]==6

def story_feedback(g):
    step=g["stage"]-1
    note=g["history"][-1]["consequence"].split("\n")[0]
    if step==0:
        return (f"<b>Предложение выбрано</b>\n\n"
                f"{product(g)['name']}. На запуск потрачено {money(g['investments'])}.\n"
                f"На счёте: {money(g['cash'])}")
    m=g["monthly"][-1]
    previous=g["monthly"][-2] if len(g["monthly"])>1 else None
    if step==1:
        contribution=m["revenue"]-m["variable"]
        details=(f"Продано: {unit(g,m['orders'])}.\n"
                 f"({money(m['price'])} − {money(g['cogs'])}) × {m['orders']} "
                 f"= {money(contribution)} после затрат на продажу.\n"
                 f"После постоянных расходов ({money(m['fixed'])}) прибыль составила "
                 f"<b>{money(m['profit'])}</b>.")
    else:
        delta=m["orders"]-previous["orders"]
        profit_delta=m["profit"]-previous["profit"]
        change=(f"на {abs(delta)} больше, чем месяц назад" if delta>0 else
                f"на {abs(delta)} меньше, чем месяц назад" if delta<0 else
                "столько же, сколько месяц назад")
        profit_change=(f"выросла на {money(profit_delta)}" if profit_delta>0 else
                       f"снизилась на {money(abs(profit_delta))}" if profit_delta<0 else
                       "не изменилась")
        details=(f"Продажи: {unit(g,m['orders'])} ({change}).\n"
                 f"Прибыль: <b>{money(m['profit'])}</b> ({profit_change}).")
        if step==2 and g.get("industry_recurring_orders"):
            details=(f"Решение добавило {g['industry_recurring_orders']} потенциальных продаж "
                     "в месяц. Фактические продажи зависят от спроса и возможностей команды.\n"
                     +details)
    return (f"<b>Что изменилось</b>\n\n{note}\n\n{details}\n"
            f"На счёте: {money(g['cash'])}.\n"
            "<i>Подробные расходы — /stats</i>")
def stats(g):
    sc=cfg(g)
    head=f"{sc['name']} · учебная экономика"
    lines=[f"<b>{head}</b>",f"На счёте: {money(g['cash'])}"]
    if g["product"]<0:
        lines.append("Выберите первое предложение, чтобы открыть смету.")
        return "\n".join(lines)
    lines.extend(["","<b>Вложения в запуск</b>",items_text(g["industry_setup"]),
                  f"Итого оборудование и подготовка: {money(sum(x[1] for x in g['industry_setup']))}",
                  "","<b>Себестоимость одной продажи</b>",items_text(g["industry_costs"]),
                  f"Всего за одну продажу: {money(g['cogs'])}"])
    if g["monthly"]:
        m=g["monthly"][-1]
        lines.extend(["",f"<b>Месяц {m['month']}</b>",
            f"Продано: {unit(g,m['orders'])}, спрос по модели: {unit(g,m['demand'])}",
            f"Выручка: {m['orders']} × {money(m['price'])} = {money(m['revenue'])}",
            f"Переменные расходы: {money(m['variable'])}",
            f"Маржинальный доход: {money(m['revenue']-m['variable'])}",
            "<b>Постоянные расходы</b>",items_text(m["fixed_items"]),
            f"Всего постоянные расходы: {money(m['fixed'])}"])
        if m["cost_items"]:
            lines.extend(["<b>Разовые расходы на действия</b>",items_text(m["cost_items"])])
        lines.extend([f"Прибыль за месяц: {money(m['profit'])}",
                      f"Вложения в оборудование за игру: {money(g['investments'])}",
                      f"Разовые потери в кризисах: {money(g['crisis_expense'])}"])
    else:
        lines.extend(["","<b>Ежемесячные расходы</b>",items_text(sc["fixed"])])
    lines.append("\n<i>Это учебный расчёт. Цены и спрос заданы для игры и не основаны на фактических продажах.</i>")
    return "\n".join(lines)

def reconcile(g):
    operating=sum(m["profit"] for m in g["monthly"])
    expected=g["capital"]-g["investments"]+operating-g["crisis_expense"]
    assert abs(expected-g["cash"])<.01,(g["business"],expected,g["cash"])
    assert len(g["history"])==g["stage"]
    assert all(m["profit"]==m["revenue"]-m["variable"]-m["fixed"]-m["marketing"] for m in g["monthly"])
    assert all(m["fixed"]==sum(x[1] for x in m["fixed_items"]) for m in g["monthly"])
    assert all(m["marketing"]==sum(x[1] for x in m["cost_items"]) for m in g["monthly"])
    return True
