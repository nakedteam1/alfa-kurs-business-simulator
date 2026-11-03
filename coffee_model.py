"""Transparent, educational coffee shop financial model.

All amounts are illustrative RUB assumptions for a small takeaway coffee shop.
No claim is made that the amounts represent actual market prices.
Expenses are booked once and cash reconciles with operating result and capex.
"""
PRODUCTS = [
    {"name":"Кофе с собой", "price":260,"costs":[("Кофейные зёрна",31),("Молоко и сахар",36),("Стакан и крышка",17)],
     "setup":[("Кофемолка и допоборудование",45000),("Вывеска и меню",15000)],"base":720},
    {"name":"Кофе + завтрак", "price":390,"costs":[("Кофе и молоко",45),("Ингредиенты завтрака",85),("Упаковка и расходники",20)],
     "setup":[("Гриль для завтраков",45000),("Холодильник и хранение",25000),("Посуда и инвентарь",15000)],"base":620},
    {"name":"Авторские напитки", "price":490,"costs":[("Кофе, сиропы, фрукты",125),("Молоко и топпинги",60),("Стакан и расходники",25)],
     "setup":[("Профессиональный блендер",65000),("Холодильная витрина",35000),("Инвентарь бариста",10000)],"base":470},
]
FIXED = [("Аренда точки",55000),("Зарплата бариста",72000),("Коммунальные услуги",12000),("Касса, связь и учёт",6000)]
INITIAL_CASH = 650000
MONTH_CAPACITY = 760

def fmt(v):
    return f"{int(round(v)):,}".replace(",", " ") + " ₽"

def item_lines(items):
    return "\n".join(f"• {title}: {fmt(amount)}" for title,amount in items)

def init(g):
    g.update({"capital":INITIAL_CASH,"cash":INITIAL_CASH,"fixed":sum(v for _,v in FIXED),
              "capacity":MONTH_CAPACITY,"coffee_setup":[],"coffee_costs":[],"coffee_log":[],
              "coffee_demand_base":0,"coffee_demand_multiplier":1.0,"coffee_extra_orders":0,
              "coffee_month_costs":[],"coffee_capex":0,"coffee_running_costs":list(FIXED),
              "coffee_next_price_adjustment":0,"coffee_last_extra":[],"coffee_promo_rate":0.0,
              "coffee_current_product":None,"coffee_month_count":0,"coffee_trust_modifier":0,
              "coffee_story_version":2,"coffee_choices":[],
              "coffee_cash_open":INITIAL_CASH,"coffee_month1_checked":False,"coffee_loyalty_multiplier":1.0,"coffee_loyalty_monthly_cost":0,
              "coffee_month_risks":[],"monthly":[],"history":[],"stage":0,"finished":False,
              "trust":56,"price":0,"cogs":0,"product":-1,"debt":0,
              "investments":0,"crisis_expense":0})

def snapshot(g):
    return {"cash":g["cash"],"profit":sum(m["profit"] for m in g["monthly"]),
            "capex":g["investments"],"trust":g["trust"],"orders":sum(m["orders"] for m in g["monthly"])}

def options(g):
    """Short, concrete actions; outcome is only shown after selection."""
    stage = g["stage"]
    if stage == 0:
        return [p["name"] for p in PRODUCTS]
    if stage == 1:
        p = PRODUCTS[g["product"]]
        prices = [round(p["price"]*.9/10)*10, p["price"],
                  round(p["price"]*1.17/10)*10, max(10,int(g["cogs"]*.83))]
        return [f"Написать на ценнике {fmt(price)}" for price in prices]
    if stage == 2:
        return ["Позвать помощника на утро",
                "Готовить заготовки до открытия",
                "Сделать отдельную стойку выдачи",
                "Оставить всё как есть"]
    if stage == 3:
        return ["Взять холодильник напрокат и вызвать мастера",
                "Купить новый холодильник",
                "Закрыться на день"]
    if stage == 4:
        return ["Нанять второго бариста",
                "Подключить предзаказ",
                "Работать меньше часов",
                "Перевести бариста на полставки"]
    if stage == 5:
        return ["Реклама поблизости · 30 000 ₽",
                "Купоны в соседних офисах · 15 000 ₽",
                "SMS прежним гостям · 8 000 ₽",
                "Не запускать рекламу",
                "Реклама по всему городу · 90 000 ₽"]
    return []

def scene(g):
    """One vivid moment, one decision; never an accounting lecture."""
    stage = g["stage"]
    if stage == 0:
        return ("За три дня до открытия", "Что будет главным в меню?",
                "☕ На двери новой кофейни уже висит «Скоро открытие». "
                "Кофемашина на месте. Осталось решить, за чем гости будут заходить.")
    if stage == 1:
        p = PRODUCTS[g["product"]]
        return ("Утро открытия", "Какую цену напишете на ценнике?",
                f"Первый гость ждёт у стойки. Вы готовите «{p['name']}». "
                f"Ингредиенты и упаковка обходятся в {fmt(g['cogs'])} за чек.")
    if stage == 2:
        m = g["monthly"][-1]
        return ("08:40. Очередь у двери", "Что ответите бариста?",
                f"За первый месяц вы продали {m['orders']} чеков. "
                "Сегодня бариста пишет: «Очередь до двери. Двое ушли, не дождавшись!»")
    if stage == 3:
        return ("07:10. Срочное сообщение", "Ваше решение?",
                "Холодильник перестал охлаждать. До открытия меньше часа, "
                "а молоко и продукты для завтраков начинают портиться.")
    if stage == 4:
        m = g["monthly"][-1]
        previous = g.get("coffee_choices",[])
        after_crisis = ("После вынужденного выходного кофейня снова открылась."
                        if len(previous)>3 and previous[3]==2 else
                        "После поломки кофейня вернулась к обычной работе.")
        if m["lost"] > 0:
            trigger = f"Но за месяц вы не успели обслужить {m['lost']} гостей."
        else:
            trigger = "Утром посетителей становится больше, и бариста едва справляется."
        return ("Пятница, час пик", "Как перестроите смены?",
                f"{after_crisis} {trigger}")
    if stage == 5:
        previous = g.get("coffee_choices",[])
        last = previous[4] if len(previous)>4 else 0
        team_note = [
            "Новый бариста уже в команде.",
            "Гости привыкли заказывать заранее.",
            "Точка теперь закрывается раньше.",
            "После сокращения смены очередь иногда возвращается.",
        ][last]
        return ("Последний месяц", "Как будете привлекать гостей?",
                f"{team_note} Через дорогу открылся конкурент с яркой вывеской. "
                f"На вашем счёте {fmt(g['cash'])}.")
    raise ValueError("game finished")

def record(g,label,consequence,learning,dimension,risky=False):
    g["history"].append({"stage":g["stage"]+1,"choice":label,"consequence":consequence,
                         "learning":learning,"dimension":dimension,"trait":"impulse" if risky else "care",
                         "risky":risky,"topic":dimension,"immediate_cost":0})
    g["last_explanation"]=consequence

def debit_capex(g,items):
    amount=sum(v for _,v in items)
    g["cash"]-=amount
    g["investments"]+=amount
    g["coffee_capex"]+=amount

def operating_month(g):
    month=len(g["monthly"])+1
    if month>5: raise ValueError("too many months")
    p=PRODUCTS[g["product"]]
    # Explicit deterministic assumptions. No random noise or unexplained percentage multipliers.
    base=p["base"]
    price_ratio=g["price"]/p["price"]
    # Every 10% higher price is modelled as 6% fewer potential orders.
    price_factor=max(.55,1-(price_ratio-1)*.6)
    trust_factor=max(.65,1+(g["trust"]-56)/300)
    demand=max(0,round(base*price_factor*trust_factor*g["coffee_demand_multiplier"]*g["coffee_loyalty_multiplier"])+g["coffee_extra_orders"])
    capacity=g["capacity"]
    orders=min(demand,capacity)
    revenue=orders*g["price"]
    variable=orders*g["cogs"]
    recurring_promo = ([("Бонусные чашки по программе лояльности",g["coffee_loyalty_monthly_cost"])]
                       if g["coffee_loyalty_monthly_cost"] else [])
    period_costs=list(g["coffee_month_costs"])+recurring_promo
    extra=sum(v for _,v in period_costs)
    fixed=g["fixed"]
    profit=revenue-variable-fixed-extra
    cash_before=g["cash"]
    g["cash"]+=profit
    row={"month":month,"demand":demand,"orders":orders,"lost":max(0,demand-orders),
         "price":g["price"],"cogs_per":g["cogs"],"revenue":revenue,"variable":variable,
         "fixed":fixed,"marketing":extra,"other_expenses":0,"profit":profit,
         "cash_end":g["cash"],"cash_before":cash_before,"trust_end":g["trust"],
         "unit_margin":g["price"]-g["cogs"],"capacity":capacity,
         "cost_items":period_costs,"fixed_items":list(g["coffee_running_costs"]),
         "demand_baseline":base,"demand_price_factor":price_factor,
         "demand_trust_factor":trust_factor,"demand_extra":g["coffee_extra_orders"],
         "demand_multiplier":g["coffee_demand_multiplier"]*g["coffee_loyalty_multiplier"]}
    g["monthly"].append(row)
    g["coffee_month_costs"]=[]
    g["coffee_extra_orders"]=0
    g["coffee_demand_multiplier"]=1.0
    if row["lost"]>0: g["trust"]=max(15,g["trust"]-4)
    elif row["orders"]>0: g["trust"]=min(95,g["trust"]+1)
    return row

def apply(g,index):
    step=g["stage"]
    labels=options(g)
    if not 0<=index<len(labels):raise IndexError("invalid option")
    label=labels[index]
    g["coffee_last_choice"]=index
    if step==0:
        p=PRODUCTS[index]
        g["product"]=index
        g["coffee_current_product"]=p["name"]
        g["price"]=p["price"]; g["cogs"]=sum(v for _,v in p["costs"])
        g["coffee_costs"]=list(p["costs"])
        g["coffee_setup"]=list(p["setup"])
        debit_capex(g,p["setup"])
        record(g,label,
            f"Для продукта «{p['name']}» куплено оборудование:\n{item_lines(p['setup'])}\n"
            f"Итого {fmt(sum(v for _,v in p['setup']))}. На счёте осталось {fmt(g['cash'])}. "
            "Оборудование — вложение в бизнес, поэтому эта сумма не повторится в ежемесячных расходах.",
            "Вложения в оборудование уменьшают деньги на счёте, а ингредиенты учитываются только при продаже.",
            "strategy")
    elif step==1:
        p=PRODUCTS[g["product"]]
        price=[round(p["price"]*.9/10)*10,p["price"],round(p["price"]*1.17/10)*10,
               max(10,int(g["cogs"]*.83))][index]
        g["price"]=price
        risky=price<g["cogs"]
        record(g,label,
            f"Цена одного чека — {fmt(price)}. Продукты и упаковка — {fmt(g['cogs'])}. "
            f"Разница с одного чека до оплаты аренды и зарплаты — {fmt(price-g['cogs'])}. "
            + ("Каждый чек теперь приносит отрицательную маржу." if risky else
               "Этих денег ещё должно хватить на постоянные расходы."),
            "Не путайте выручку и прибыль: из маржи нужно оплатить аренду, сотрудников и другие постоянные расходы.",
            "finance",risky)
        operating_month(g)
    elif step==2:
        if index==0:
            g["fixed"]+=18000; g["capacity"]+=110; g["trust"]+=7
            g["coffee_running_costs"].append(("Помощник по утрам: 12 смен × 1 500 ₽",18000))
            explanation="Помощник работает 12 утренних смен по 1 500 ₽. Это 18 000 ₽ ежемесячно. Мощность выросла на 110 чеков."
        elif index==1:
            g["fixed"]+=9000; g["capacity"]+=80; g["trust"]+=3
            g["coffee_running_costs"].append(("Дополнительные часы на подготовку ингредиентов",9000))
            explanation="Теперь ингредиенты готовят до открытия. Дополнительные часы стоят 9 000 ₽ в месяц. В часы пик можно обслужить на 80 гостей больше."
        elif index==2:
            debit_capex(g,[("Стойка выдачи и маркировка заказов",10000)])
            g["capacity"]+=60; g["trust"]+=4
            explanation="Отдельная стойка выдачи обошлась в 10 000 ₽. Её установили один раз, а пропускная способность выросла на 60 чеков в месяц."
        else:
            g["trust"]-=9
            explanation="График не изменился. Очереди остались, и несколько гостей перестали возвращаться. Дополнительных расходов нет."
        g["trust"]=max(15,min(95,g["trust"]))
        record(g,label,explanation,
               "Расходы на смены повторяются ежемесячно. Покупка стойки — разовое вложение.",
               "customers",index==3)
        operating_month(g)
    elif step==3:
        if index==0:
            expense=[("Аренда холодильника на три дня",12000),("Срочный ремонт",15000)]
            g["trust"]+=5
            note="Холодильник заменили на время ремонта. Кофейня открылась вовремя."
        elif index==1:
            expense=[("Новый холодильник",75000)]
            g["trust"]+=2
            note="Купили новый холодильник и сохранили рабочий день. Это покупка оборудования."
        else:
            expense=[("Списанные продукты",18000)]
            g["trust"]-=5
            g["coffee_demand_multiplier"]*=.96  # one day closed in a 24-day working month
            note="Кофейня закрылась на день. Продукты пришлось списать, а продажи за месяц снизились примерно на один рабочий день."
        if index==1:
            debit_capex(g,expense)
        else:
            crisis_cost=sum(v for _,v in expense)
            g["cash"]-=crisis_cost
            g["crisis_expense"]+=crisis_cost
        g["trust"]=max(15,min(95,g["trust"]))
        record(g,label,f"{note}\n{item_lines(expense)}\nИтого {fmt(sum(v for _,v in expense))}.",
               "Разовые потери и вложения в оборудование учитываются отдельно от обычных расходов.",
               "resilience",index==2)
        operating_month(g)
    elif step==4:
        if index==0:
            g["fixed"]+=38000;g["capacity"]+=170
            g["coffee_running_costs"].append(("Второй бариста",38000))
            note="Второй бариста обходится в 38 000 ₽ в месяц. Теперь можно обслужить на 170 гостей больше."
        elif index==1:
            debit_capex(g,[("Настройка системы предзаказа",25000)])
            g["capacity"]+=120;g["fixed"]+=2000
            g["coffee_running_costs"].append(("Сервис предзаказа",2000))
            note="Система предзаказа стоила 25 000 ₽ на запуск и ещё 2 000 ₽ в месяц. Очередь сократилась, мощность выросла на 120 заказов."
        elif index==2:
            g["fixed"]-=12000;g["capacity"]-=100
            g["coffee_running_costs"].append(("Экономия от сокращения часов", -12000))
            note="Сокращён график: экономия на сменах и коммунальных услугах 12 000 ₽ в месяц, но можно обслужить на 100 гостей меньше."
        else:
            g["fixed"]-=36000;g["capacity"]-=220;g["trust"]-=8
            g["coffee_running_costs"].append(("Экономия на сотруднике", -36000))
            note="Сэкономили 36 000 ₽ в месяц, но число обслуживаемых гостей уменьшилось на 220. Очереди выросли."
        g["capacity"]=max(120,g["capacity"]);g["trust"]=max(15,g["trust"])
        record(g,label,note,"Изменение нагрузки влияет на число выполненных заказов, а зарплата — на ежемесячные расходы.",
               "team",index==3)
        operating_month(g)
    elif step==5:
        campaigns=[
            ([("Реклама в районе: 500 переходов по 60 ₽",30000)],60,
             "Учебное допущение: из 500 переходов 12% закончились покупкой — 60 дополнительных заказов."),
            ([("Плакаты и купоны в соседних офисах",15000)],35,
             "Учебное допущение: партнёрство с офисами принесло 35 дополнительных заказов."),
            ([("SMS-рассылка прежним гостям",4000),("Погашение купонов",4000)],25,
             "Учебное допущение: SMS и купоны вернули 25 гостей."),
            ([],0,"Вы не потратили деньги на привлечение, спрос остался базовым."),
            ([("Широкая рекламная кампания",90000)],90,
             "Учебное допущение: широкая кампания принесла 90 дополнительных заказов, но стоила 90 000 ₽."),
        ]
        costs,extra,note=campaigns[index]
        g["coffee_month_costs"].extend(costs)
        g["coffee_extra_orders"]=extra
        record(g,label,note+("\n"+item_lines(costs) if costs else ""),
               "Сравните дополнительные заказы с расходами и маржинальным доходом с одного чека.",
               "growth",index==4)
        operating_month(g)
    else: raise ValueError("game finished")
    g.setdefault("coffee_choices",[]).append(index)
    g["stage"]+=1
    g["finished"]=g["stage"]==6

def story_feedback(g):
    """One outcome beat and one financial pulse, with full ledger on demand."""
    step=g["stage"]-1
    ix=g.get("coffee_last_choice",0)
    if step==0:
        product=PRODUCTS[g["product"]]
        cost=sum(x for _,x in product["setup"])
        text=(f"Меню готово: «{product['name']}».\n"
              f"Оборудование для запуска обошлось в {fmt(cost)}.")
    elif step==1:
        text=(f"Ценник повесили: {fmt(g['price'])}.\n"
              f"Из каждого чека {fmt(g['cogs'])} уходит на продукты и упаковку.")
    elif step==2:
        text=[
            "На утренние смены вышел помощник за 18 000 ₽ в месяц. Очередь стала короче.",
            "Бариста готовит заготовки заранее. Дополнительные часы — 9 000 ₽ в месяц.",
            "Стойка выдачи обошлась в 10 000 ₽. Гости получают заказы быстрее.",
            "Вы решили ничего не менять. Некоторые гости больше не возвращаются.",
        ][ix]
    elif step==3:
        text=[
            "Аренда и ремонт стоили 27 000 ₽. Кофейня открылась вовремя.",
            "Новый холодильник стоил 75 000 ₽. Кофейня работает без перерыва.",
            "Закрылись на день. Списали продуктов на 18 000 ₽ и потеряли часть продаж.",
        ][ix]
    elif step==4:
        text=[
            "Второй бариста обойдётся в 38 000 ₽ в месяц. Очередь сокращается.",
            "Предзаказ обошёлся в 25 000 ₽ на запуск. Гости забирают кофе быстрее.",
            "Сократили часы работы. Экономия — 12 000 ₽ в месяц, но продаж может стать меньше.",
            "Бариста работает полдня. Экономия — 36 000 ₽ в месяц, очередь длиннее.",
        ][ix]
    else:
        text=[
            "Реклама появилась рядом с кофейней. Новые гости заметили вывеску.",
            "В офисах по соседству раздали купоны на кофе.",
            "Постоянным гостям отправили SMS с купоном.",
            "Дополнительную рекламу не запускали. Деньги остались на счёте.",
            "В городе появилась большая рекламная кампания кофейни.",
        ][ix]
    if step==0:
        pulse=f"💰 На счёте: {fmt(g['cash'])}"
    else:
        row=g["monthly"][-1]
        pulse=(f"📊 Месяц {row['month']}: {row['orders']} чеков · "
               f"прибыль {fmt(row['profit'])}\n"
               f"💰 На счёте: {fmt(g['cash'])}")
    return f"☕ <b>{'Открытие' if step==0 else 'Что произошло'}</b>\n\n{text}\n\n{pulse}"


def stats(g):
    """Optional, detailed ledger. Keep it out of the story chat."""
    product=PRODUCTS[g["product"]] if g["product"]>=0 else None
    if not g["monthly"]:
        lines=["☕ <b>Экономика вашей кофейни</b>",
               f"На счёте: {fmt(g['cash'])}"]
        if product is not None:
            lines.extend([
                "",
                "<b>Оборудование для старта</b>",
                item_lines(g["coffee_setup"]),
                f"Всего: {fmt(g['investments'])}",
                "",
                "<b>Себестоимость одного чека</b>",
                item_lines(g["coffee_costs"]),
                f"Всего: {fmt(g['cogs'])}",
                "",
                "<b>Ежемесячные расходы</b>",
                item_lines(FIXED),
                f"Всего: {fmt(sum(x for _,x in FIXED))}",
            ])
        lines.append("\n<i>Это учебная модель. После установки цены появится отчёт о продажах.</i>")
        return "\n".join(lines)
    m=g["monthly"][-1]
    lines=[
        f"☕ <b>Экономика кофейни · месяц {m['month']}</b>",
        f"Продажи: {m['orders']} чеков из {m['demand']} возможных.",
        f"Выручка: {m['orders']} × {fmt(m['price'])} = {fmt(m['revenue'])}",
        "",
        "<b>Себестоимость одного чека</b>",
        item_lines(g["coffee_costs"]),
        f"Всего за {m['orders']} чеков: −{fmt(m['variable'])}",
        "",
        "<b>Постоянные расходы</b>",
        item_lines(m["fixed_items"]),
        f"Всего: −{fmt(m['fixed'])}",
    ]
    if m["cost_items"]:
        lines.extend(["","<b>Акции и продвижение</b>",item_lines(m["cost_items"])])
    lines.extend([
        "",
        f"<b>Результат месяца: {fmt(m['profit'])}</b>",
        f"На счёте: {fmt(g['cash'])}",
        "",
        f"Разовые вложения в оборудование за игру: {fmt(g['investments'])}",
        f"Разовые потери от кризиса: {fmt(g['crisis_expense'])}",
        "",
        "<i>Спрос — учебное допущение: базовый поток, цена, доверие и выбранные действия. "
        "Это не реальные рыночные данные.</i>",
    ])
    return "\n".join(lines)


def reconcile(g):
    profits=sum(m["profit"] for m in g["monthly"])
    expected=g["capital"]-g["investments"]+profits-g["crisis_expense"]
    assert abs(expected-g["cash"])<.01,(expected,g["cash"])
    assert len(g["history"])==g["stage"]
    assert all(m["profit"]==m["revenue"]-m["variable"]-m["fixed"]-m["marketing"] for m in g["monthly"])
    assert all(m["fixed"]==sum(v for _,v in m["fixed_items"]) for m in g["monthly"])
    return True
